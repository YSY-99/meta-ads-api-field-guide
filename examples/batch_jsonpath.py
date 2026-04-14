"""
Batch requests with JSONPath dependencies.

Meta's batch endpoint accepts up to 50 operations in one HTTP call.
Independent operations run in parallel; dependent ones run sequentially
when you reference an earlier operation's output via {result=name:$.path}.

Each sub-call still counts individually toward rate limits — batching
reduces HTTP overhead, not the quota.

Use for:
- Bulk ad creation where ad set must exist first
- Chained reads (fetch account → fetch its campaigns → fetch their ads)
- Any sequence where naive code does N round-trips
"""

import json
import os
import requests

META_API_BASE = "https://graph.facebook.com/v24.0"


def send_batch(operations: list[dict], access_token: str) -> list[dict]:
    """Send a batch of operations. Returns list of per-operation responses.

    Operation shape:
        {
            "method": "GET" | "POST" | "DELETE",
            "relative_url": "path?params",
            "body": "form-encoded body",  # for POST
            "name": "op1",                # optional, for JSONPath refs
        }

    Reference a previous op's result: {result=op1:$.id}
    """
    resp = requests.post(
        f"{META_API_BASE}/",
        data={
            "access_token": access_token,
            "batch": json.dumps(operations),
        },
    )
    resp.raise_for_status()
    return resp.json()


def bulk_create_ads_in_new_adset(
    account_id: str,
    campaign_id: str,
    adset_params: dict,
    ads: list[dict],
    access_token: str,
) -> list[dict]:
    """Create an ad set and N ads inside it — one HTTP call.

    `ads` is a list of {"name": ..., "creative": {...}} dicts.
    """
    from urllib.parse import urlencode

    operations = [
        {
            "method": "POST",
            "relative_url": f"{account_id}/adsets",
            "body": urlencode({**adset_params, "campaign_id": campaign_id}),
            "name": "create-adset",
        }
    ]

    for ad in ads:
        operations.append(
            {
                "method": "POST",
                "relative_url": f"{account_id}/ads",
                "body": urlencode(
                    {
                        "adset_id": "{result=create-adset:$.id}",
                        "name": ad["name"],
                        "status": "PAUSED",
                        "creative": json.dumps(ad["creative"]),
                    }
                ),
            }
        )

    return send_batch(operations, access_token)


def parse_batch_response(results: list[dict]) -> tuple[list[dict], list[dict]]:
    """Split batch results into successes and failures."""
    successes, failures = [], []
    for i, op in enumerate(results):
        if op is None:
            failures.append({"index": i, "error": "null response (possibly timed out)"})
            continue
        status = op.get("code", 200)
        body = json.loads(op.get("body", "{}")) if op.get("body") else {}
        if 200 <= status < 300 and "error" not in body:
            successes.append({"index": i, "data": body})
        else:
            failures.append({"index": i, "status": status, "error": body.get("error", body)})
    return successes, failures


if __name__ == "__main__":
    token = os.environ.get("META_ACCESS_TOKEN")
    if not token:
        raise SystemExit("Set META_ACCESS_TOKEN env var")

    # Example — read-only chain: account details, its first 5 campaigns, each campaign's ad count
    account_id = "act_YOUR_ACCOUNT_ID"

    ops = [
        {
            "method": "GET",
            "relative_url": f"{account_id}?fields=name,account_status,currency",
            "name": "account",
        },
        {
            "method": "GET",
            "relative_url": f"{account_id}/campaigns?fields=id,name&limit=5",
            "name": "campaigns",
        },
    ]

    results = send_batch(ops, token)
    successes, failures = parse_batch_response(results)

    print(f"Batch results: {len(successes)} ok, {len(failures)} failed")
    for s in successes:
        print(f"  [{s['index']}]", s["data"])
    for f in failures:
        print(f"  ❌ [{f['index']}]", f.get("error"))

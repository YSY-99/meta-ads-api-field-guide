"""
Fetch multiple objects in a single API call using the ?ids= parameter.

Most code does: N separate GET /object_id requests.
Better: one GET /?ids=id1,id2,id3 request.

For 4 ad accounts, this is 1 call instead of 4. For 50 campaigns, 1 instead of 50.
"""

import os
import requests

META_API_BASE = "https://graph.facebook.com/v24.0"


def fetch_multi(object_ids: list[str], fields: str, access_token: str) -> dict:
    """Fetch multiple Meta objects in one call.

    Returns a dict keyed by object ID.
    Meta's limit is roughly 50 IDs per call, though practical reliability
    drops above 30. Chunk if you have more.
    """
    resp = requests.get(
        f"{META_API_BASE}/",
        params={
            "ids": ",".join(object_ids),
            "fields": fields,
            "access_token": access_token,
        },
    )
    resp.raise_for_status()
    return resp.json()


def max_campaign_number_across_accounts(
    account_ids: list[str], name_prefix: str, access_token: str
) -> int:
    """Find the maximum numeric suffix in campaign names across several accounts.

    Example: campaigns named `brand_001`, `brand_002`, ... across 4 accounts.
    Returns the highest N. Useful for global campaign numbering.

    This is ONE API call to fetch campaigns from ALL accounts.
    """
    # Single call, all accounts
    result = fetch_multi(
        account_ids,
        fields=f"campaigns.limit(100){{name}}",
        access_token=access_token,
    )

    max_n = 0
    import re
    pattern = re.compile(rf"{re.escape(name_prefix)}_?(\d+)")

    for account_id, account_data in result.items():
        for camp in account_data.get("campaigns", {}).get("data", []):
            match = pattern.search(camp.get("name", ""))
            if match:
                n = int(match.group(1))
                if n > max_n:
                    max_n = n

    return max_n


if __name__ == "__main__":
    token = os.environ.get("META_ACCESS_TOKEN")
    if not token:
        raise SystemExit("Set META_ACCESS_TOKEN env var")

    # Example: get account info for 4 accounts in one call
    account_ids = [
        "act_YOUR_ACCOUNT_A",
        "act_YOUR_ACCOUNT_B",
        "act_YOUR_ACCOUNT_C",
        "act_YOUR_ACCOUNT_D",
    ]

    data = fetch_multi(
        account_ids,
        fields="name,account_status,currency,balance",
        access_token=token,
    )

    for acc_id, info in data.items():
        print(f"{acc_id}: {info.get('name')} | {info.get('currency')} | status={info.get('account_status')}")

    # Example: find highest campaign number across all accounts
    # max_n = max_campaign_number_across_accounts(account_ids, "brand", token)
    # print(f"Next campaign number: {max_n + 1}")

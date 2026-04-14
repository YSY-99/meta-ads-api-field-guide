"""
Async Insights workflow with report_run_id polling.

Sync /insights calls time out on:
- Lifetime date ranges
- Multiple breakdowns
- Many accounts at once
- Heavy unique metrics

Async flow:
    1. POST /{account_id}/insights → get report_run_id
    2. Poll GET /{report_run_id} until async_status == "Job Completed"
    3. GET /{report_run_id}/insights for the actual data

Bonus: with `notification_uri`, skip polling entirely and get a webhook
callback when the job completes.

Note: report_run_id expires after 30 days. Don't store long-term.
"""

import os
import time
import logging
from typing import Optional

import requests

logger = logging.getLogger(__name__)

META_API_BASE = "https://graph.facebook.com/v24.0"

POLL_INTERVAL_SECONDS = 10
POLL_MAX_WAIT_SECONDS = 3600  # 1 hour — async jobs can take this long


def submit_async_insights(
    account_id: str,
    fields: list[str],
    params: dict,
    access_token: str,
    notification_uri: Optional[str] = None,
) -> str:
    """Submit an async insights job. Returns report_run_id."""
    body = {
        "fields": ",".join(fields),
        **params,
        "access_token": access_token,
    }
    if notification_uri:
        body["notification_uri"] = notification_uri

    resp = requests.post(f"{META_API_BASE}/{account_id}/insights", data=body)
    resp.raise_for_status()
    return resp.json()["report_run_id"]


def poll_until_complete(
    report_run_id: str,
    access_token: str,
    interval_seconds: int = POLL_INTERVAL_SECONDS,
    max_wait_seconds: int = POLL_MAX_WAIT_SECONDS,
) -> dict:
    """Poll report status. Returns final status dict.

    Uses adaptive backoff: interval doubles up to 60s if job runs long.
    """
    deadline = time.time() + max_wait_seconds
    current_interval = interval_seconds

    while time.time() < deadline:
        resp = requests.get(
            f"{META_API_BASE}/{report_run_id}",
            params={"access_token": access_token},
        )
        resp.raise_for_status()
        status = resp.json()
        state = status.get("async_status")
        pct = status.get("async_percent_completion", 0)

        logger.info("Report %s: %s (%s%%)", report_run_id, state, pct)

        if state == "Job Completed" and pct == 100:
            return status
        if state in ("Job Failed", "Job Skipped"):
            raise RuntimeError(f"Async job {state}: {status}")

        time.sleep(current_interval)
        current_interval = min(current_interval * 2, 60)

    raise TimeoutError(f"Async job {report_run_id} did not complete in {max_wait_seconds}s")


def fetch_results(report_run_id: str, access_token: str, limit: int = 500) -> list[dict]:
    """Fetch all rows from a completed async job. Paginates if needed."""
    url = f"{META_API_BASE}/{report_run_id}/insights"
    params = {"limit": limit, "access_token": access_token}
    rows = []

    while url:
        resp = requests.get(url, params=params)
        resp.raise_for_status()
        data = resp.json()
        rows.extend(data.get("data", []))
        url = data.get("paging", {}).get("next")
        params = {}  # next URL already includes params

    return rows


def async_insights(
    account_id: str,
    fields: list[str],
    params: dict,
    access_token: str,
) -> list[dict]:
    """Convenience wrapper: submit → poll → fetch."""
    report_run_id = submit_async_insights(account_id, fields, params, access_token)
    logger.info("Submitted async insights: %s", report_run_id)

    poll_until_complete(report_run_id, access_token)

    return fetch_results(report_run_id, access_token)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")

    token = os.environ.get("META_ACCESS_TOKEN")
    if not token:
        raise SystemExit("Set META_ACCESS_TOKEN env var")

    account = os.environ.get("META_ACCOUNT_ID", "act_YOUR_ACCOUNT_ID")

    # Example: lifetime ad-level insights with breakdowns — async territory
    results = async_insights(
        account_id=account,
        fields=["ad_id", "ad_name", "spend", "impressions", "clicks", "actions"],
        params={
            "level": "ad",
            "date_preset": "last_90d",
            "breakdowns": "age,gender",
            "action_attribution_windows": '["1d_click","7d_click"]',
            "filtering": '[{"field":"spend","operator":"GREATER_THAN","value":0}]',
        },
        access_token=token,
    )

    print(f"Fetched {len(results)} rows")
    for row in results[:5]:
        print(row)

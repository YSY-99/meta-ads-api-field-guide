"""
Rate-limit aware request wrapper for the Meta Marketing API.

Reads `X-Business-Use-Case-Usage` and `x-fb-ads-insights-throttle` headers
on every response, tracks usage, and backs off proactively before hitting 100%.

Usage:
    api = MetaAPIClient(access_token=os.environ["META_ACCESS_TOKEN"])
    data = api.get(f"act_{account_id}/campaigns", {"fields": "name,status"})

Thresholds:
    75% usage → sleep(30s) before next call
    95% usage → sleep(estimated_time_to_regain_access * 60s), hard stop retries
"""

import json
import time
import logging
from typing import Any, Optional

import requests

logger = logging.getLogger(__name__)

META_API_BASE = "https://graph.facebook.com/v24.0"
WARN_THRESHOLD = 75
STOP_THRESHOLD = 95


class RateLimitError(Exception):
    """Raised when Meta has blocked further calls."""


class MetaAPIClient:
    def __init__(self, access_token: str, base_url: str = META_API_BASE):
        self.access_token = access_token
        self.base_url = base_url
        self.session = requests.Session()

    # ---- public API ----

    def get(self, path: str, params: Optional[dict] = None) -> dict:
        return self._call("GET", path, params=params)

    def post(self, path: str, data: Optional[dict] = None) -> dict:
        return self._call("POST", path, data=data)

    def delete(self, path: str) -> dict:
        return self._call("DELETE", path)

    # ---- internals ----

    def _call(self, method: str, path: str, **kwargs) -> dict:
        url = f"{self.base_url}/{path.lstrip('/')}"
        kwargs.setdefault("params", {})
        kwargs.setdefault("data", {})
        # Attach token to whichever argument dict Meta expects
        target = kwargs["data"] if method != "GET" else kwargs["params"]
        target["access_token"] = self.access_token

        resp = self.session.request(method, url, **kwargs)
        self._inspect_headers(resp)

        payload = resp.json()
        if "error" in payload:
            err = payload["error"]
            code = err.get("code")
            subcode = err.get("error_subcode")
            if code in (17, 613, 80004):  # rate limit codes
                wait = self._wait_from_headers(resp) or 60
                logger.warning("Rate-limited (code=%s). Sleeping %ss.", code, wait)
                time.sleep(wait)
                raise RateLimitError(f"code={code} subcode={subcode}")
            raise RuntimeError(f"API error code={code} subcode={subcode}: {err}")

        return payload

    def _inspect_headers(self, resp: requests.Response) -> None:
        usage = resp.headers.get("X-Business-Use-Case-Usage")
        throttle = resp.headers.get("x-fb-ads-insights-throttle")

        max_pct = 0

        if usage:
            try:
                data = json.loads(usage)
                for biz_id, entries in data.items():
                    for entry in entries:
                        for field in ("call_count", "total_cputime", "total_time"):
                            pct = entry.get(field, 0)
                            if pct > max_pct:
                                max_pct = pct
                        tier = entry.get("ads_api_access_tier", "?")
                        eta = entry.get("estimated_time_to_regain_access", 0)
                        if eta > 0:
                            logger.warning(
                                "BUC throttle: biz=%s tier=%s eta=%sm", biz_id, tier, eta
                            )
            except (json.JSONDecodeError, AttributeError):
                pass

        if throttle:
            try:
                data = json.loads(throttle)
                for key in ("app_id_util_pct", "acc_id_util_pct"):
                    pct = data.get(key, 0)
                    if pct > max_pct:
                        max_pct = pct
            except (json.JSONDecodeError, AttributeError):
                pass

        if max_pct >= STOP_THRESHOLD:
            wait = self._wait_from_headers(resp) or 60
            logger.error("Usage at %s%% — hard stop for %ss.", max_pct, wait)
            time.sleep(wait)
        elif max_pct >= WARN_THRESHOLD:
            logger.info("Usage at %s%% — backing off 30s.", max_pct)
            time.sleep(30)

    @staticmethod
    def _wait_from_headers(resp: requests.Response) -> Optional[int]:
        usage = resp.headers.get("X-Business-Use-Case-Usage")
        if not usage:
            return None
        try:
            data = json.loads(usage)
            for entries in data.values():
                for entry in entries:
                    eta_minutes = entry.get("estimated_time_to_regain_access", 0)
                    if eta_minutes:
                        return int(eta_minutes) * 60
        except (json.JSONDecodeError, AttributeError):
            pass
        return None


# ---- example usage ----

if __name__ == "__main__":
    import os

    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")

    token = os.environ.get("META_ACCESS_TOKEN")
    if not token:
        raise SystemExit("Set META_ACCESS_TOKEN env var")

    account_id = os.environ.get("META_ACCOUNT_ID", "act_YOUR_ACCOUNT_ID")
    api = MetaAPIClient(access_token=token)

    data = api.get(f"{account_id}/campaigns", {"fields": "id,name,status", "limit": 50})
    for c in data.get("data", []):
        print(f"{c['id']}  {c['name']}  ({c['status']})")

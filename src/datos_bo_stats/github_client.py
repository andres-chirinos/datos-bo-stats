"""Polite sequential HTTP & GitHub API client supporting env tokens and gh CLI."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import time
from dataclasses import dataclass
from typing import Any

import requests

USER_AGENT = "datos-bo-stats/0.1.0 (+https://github.com/andres-chirinos/datos-bo-stats)"


@dataclass
class ApiResult:
    ok: bool
    status_code: int
    data: Any = None
    error: str | None = None


class PoliteHttpClient:
    """Sequential HTTP client with polite delay and exponential backoff."""

    def __init__(self, delay_seconds: float = 0.25, max_retries: int = 3, timeout: int = 20) -> None:
        self.delay_seconds = delay_seconds
        self.max_retries = max_retries
        self.timeout = timeout
        self.session = requests.Session()
        self.session.headers.update({"User-Agent": USER_AGENT})
        self._last_call = 0.0

    def _throttle(self) -> None:
        elapsed = time.monotonic() - self._last_call
        if elapsed < self.delay_seconds:
            time.sleep(self.delay_seconds - elapsed)
        self._last_call = time.monotonic()

    def get_json(
        self,
        url: str,
        headers: dict[str, str] | None = None,
        params: dict[str, Any] | None = None,
    ) -> ApiResult:
        req_headers = dict(self.session.headers)
        if headers:
            req_headers.update(headers)
        for attempt in range(self.max_retries):
            self._throttle()
            try:
                resp = self.session.get(url, headers=req_headers, params=params, timeout=self.timeout)
            except requests.RequestException as exc:
                if attempt + 1 == self.max_retries:
                    return ApiResult(ok=False, status_code=0, error=str(exc))
                time.sleep(1.5 * (2**attempt))
                continue

            if resp.status_code == 200:
                try:
                    return ApiResult(ok=True, status_code=200, data=resp.json())
                except ValueError as exc:
                    return ApiResult(ok=False, status_code=200, error=f"invalid JSON: {exc}")
            if resp.status_code in (429, 500, 502, 503, 504) and attempt + 1 < self.max_retries:
                retry_after = float(resp.headers.get("Retry-After", 2 * (2**attempt)))
                time.sleep(min(retry_after, 30.0))
                continue
            return ApiResult(
                ok=False,
                status_code=resp.status_code,
                error=resp.text[:300].strip(),
            )
        return ApiResult(ok=False, status_code=0, error="max retries exceeded")


class GitHubApiClient:
    """GitHub REST API client that uses token env vars when present, else `gh api`."""

    def __init__(
        self,
        token: str | None = None,
        traffic_token: str | None = None,
        delay_seconds: float = 0.25,
    ) -> None:
        self.token = token or os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
        self.traffic_token = traffic_token or os.environ.get("GH_TRAFFIC_TOKEN") or self.token
        self.http = PoliteHttpClient(delay_seconds=delay_seconds)
        self.gh_path = shutil.which("gh")

    def _use_requests(self, use_traffic_token: bool) -> str | None:
        return self.traffic_token if use_traffic_token else self.token

    def get(
        self,
        endpoint: str,
        accept: str = "application/vnd.github+json",
        paginate: bool = False,
        use_traffic_token: bool = False,
        max_pages: int = 20,
    ) -> ApiResult:
        endpoint = endpoint.lstrip("/")
        tok = self._use_requests(use_traffic_token)
        if tok:
            return self._get_via_requests(
                endpoint=endpoint,
                token=tok,
                accept=accept,
                paginate=paginate,
                max_pages=max_pages,
            )
        if self.gh_path:
            return self._get_via_gh(endpoint=endpoint, accept=accept, paginate=paginate)
        return self._get_via_requests(
            endpoint=endpoint,
            token=None,
            accept=accept,
            paginate=paginate,
            max_pages=max_pages,
        )

    def _get_via_requests(
        self,
        endpoint: str,
        token: str | None,
        accept: str,
        paginate: bool,
        max_pages: int,
    ) -> ApiResult:
        headers = {
            "Accept": accept,
            "X-GitHub-Api-Version": "2022-11-28",
        }
        if token:
            headers["Authorization"] = f"Bearer {token}"

        base_url = f"https://api.github.com/{endpoint}"
        if not paginate:
            return self.http.get_json(base_url, headers=headers)

        all_items: list[Any] = []
        sep = "&" if "?" in base_url else "?"
        for page in range(1, max_pages + 1):
            url = f"{base_url}{sep}per_page=100&page={page}"
            res = self.http.get_json(url, headers=headers)
            if not res.ok:
                if page == 1:
                    return res
                break
            if not isinstance(res.data, list):
                return res
            all_items.extend(res.data)
            if len(res.data) < 100:
                break
        return ApiResult(ok=True, status_code=200, data=all_items)

    def _get_via_gh(self, endpoint: str, accept: str, paginate: bool) -> ApiResult:
        self.http._throttle()
        cmd = [
            self.gh_path or "gh",
            "api",
            endpoint,
            "-H",
            f"Accept: {accept}",
            "-H",
            "X-GitHub-Api-Version: 2022-11-28",
        ]
        if paginate:
            cmd.extend(["--paginate", "--slurp"])
        proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
        if proc.returncode != 0:
            stderr = (proc.stderr or proc.stdout or "").strip()
            status = 404 if "404" in stderr else (403 if "403" in stderr else 500)
            return ApiResult(ok=False, status_code=status, error=stderr[:300])
        try:
            payload = json.loads(proc.stdout)
        except ValueError as exc:
            return ApiResult(ok=False, status_code=200, error=f"invalid JSON from gh: {exc}")
        if paginate and isinstance(payload, list):
            flattened: list[Any] = []
            for chunk in payload:
                if isinstance(chunk, list):
                    flattened.extend(chunk)
                else:
                    flattened.append(chunk)
            payload = flattened
        return ApiResult(ok=True, status_code=200, data=payload)

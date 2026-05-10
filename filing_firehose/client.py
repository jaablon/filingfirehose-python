"""HTTP clients (sync + async) for the FilingFirehose API.

Two tiers:
  - Public (no auth): last 72h of filings, GET /v1/public/{8k,13d,atm}
  - Paid (X-API-Key):  full historical archive, GET /v1/filings/{8-k,13d,s3}

The client picks the right tier automatically based on whether `api_key` is
provided. Methods that require the paid tier raise `RequiresAPIKey` if called
without one.
"""

from __future__ import annotations

from typing import Any, Iterator, AsyncIterator

import httpx

from .models import Filing8K, Filing13, FilingS3, _from_dict


DEFAULT_BASE_URL = "https://filingfirehose.com"
USER_AGENT = "filing-firehose-python/0.1.0 (+https://filingfirehose.com)"


class FilingFirehoseError(Exception):
    """Base error for any HTTP / API failure."""


class RequiresAPIKey(FilingFirehoseError):
    """Raised when a paid-tier method is called without `api_key`."""


def _check_response(r: httpx.Response) -> dict[str, Any]:
    if r.status_code == 401:
        raise FilingFirehoseError("Unauthorized — bad or missing API key")
    if r.status_code == 402:
        raise FilingFirehoseError("Payment required — your tier doesn't include this endpoint")
    if r.status_code >= 400:
        raise FilingFirehoseError(f"HTTP {r.status_code}: {r.text[:200]}")
    return r.json()


class FilingFirehose:
    """Synchronous client.

    Args:
        api_key: Paid-tier API key (`ff_live_...`). Without it, only the
            public last-72h endpoints are available.
        base_url: Override (defaults to https://filingfirehose.com).
        timeout: Per-request timeout in seconds.
    """

    def __init__(
        self,
        api_key: str | None = None,
        *,
        base_url: str = DEFAULT_BASE_URL,
        timeout: float = 15.0,
    ):
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")
        self._client = httpx.Client(
            timeout=timeout,
            headers={"User-Agent": USER_AGENT, **({"X-API-Key": api_key} if api_key else {})},
        )

    def __enter__(self) -> FilingFirehose:
        return self

    def __exit__(self, *exc) -> None:
        self.close()

    def close(self) -> None:
        self._client.close()

    # -- Public (free, last 72h) -------------------------------------------

    def recent_8k(self, *, items: str | None = None, suspected_buried_only: bool = False,
                  limit: int = 25) -> list[Filing8K]:
        """Recent 8-K filings (past 72h), no API key needed."""
        params = {"limit": limit}
        if items:
            params["items"] = items
        if suspected_buried_only:
            params["suspected_buried_only"] = "true"
        r = self._client.get(f"{self.base_url}/v1/public/8k", params=params)
        data = _check_response(r)
        return [_from_dict(Filing8K, f) for f in data.get("filings", [])]

    def recent_13d(self, *, activist: str | None = None, min_percent: float | None = None,
                   include_amendments: bool = True, include_passive_13g: bool = False,
                   limit: int = 25) -> list[Filing13]:
        """Recent Schedule 13D / 13G filings (past 72h)."""
        params: dict[str, Any] = {"limit": limit, "include_amendments": include_amendments,
                                   "include_passive_13g": include_passive_13g}
        if activist:
            params["activist"] = activist
        if min_percent is not None:
            params["min_percent"] = min_percent
        r = self._client.get(f"{self.base_url}/v1/public/13d", params=params)
        data = _check_response(r)
        return [_from_dict(Filing13, f) for f in data.get("filings", [])]

    def recent_atm(self, *, sales_agent: str | None = None,
                   min_shelf_million_usd: float | None = None,
                   limit: int = 25) -> list[FilingS3]:
        """Recent ATM offerings from S-3 / 424B5 family filings (past 72h)."""
        params: dict[str, Any] = {"limit": limit}
        if sales_agent:
            params["sales_agent"] = sales_agent
        if min_shelf_million_usd is not None:
            params["min_shelf_million_usd"] = min_shelf_million_usd
        r = self._client.get(f"{self.base_url}/v1/public/atm", params=params)
        data = _check_response(r)
        return [_from_dict(FilingS3, f) for f in data.get("filings", [])]

    # -- Paid (full historical archive) -----------------------------------

    def search_8k(self, *, items: str | None = None, since: str | None = None,
                  limit: int = 100) -> list[Filing8K]:
        """Search the full historical 8-K archive. Requires API key."""
        if not self.api_key:
            raise RequiresAPIKey("search_8k requires api_key — sign up at https://filingfirehose.com")
        params: dict[str, Any] = {"limit": limit}
        if items:
            params["items"] = items
        if since:
            params["since"] = since
        r = self._client.get(f"{self.base_url}/v1/filings/8-k", params=params)
        data = _check_response(r)
        return [_from_dict(Filing8K, f) for f in data.get("filings", [])]

    def search_13d(self, *, activist: str | None = None, min_percent: float | None = None,
                   form_type: str = "SCHEDULE 13D", since: str | None = None,
                   limit: int = 100) -> list[Filing13]:
        """Search the full historical 13D / 13G archive. Requires API key."""
        if not self.api_key:
            raise RequiresAPIKey("search_13d requires api_key — sign up at https://filingfirehose.com")
        params: dict[str, Any] = {"limit": limit, "form_type": form_type}
        if activist:
            params["activist"] = activist
        if min_percent is not None:
            params["min_percent"] = min_percent
        if since:
            params["since"] = since
        r = self._client.get(f"{self.base_url}/v1/filings/13d", params=params)
        data = _check_response(r)
        return [_from_dict(Filing13, f) for f in data.get("filings", [])]

    def search_s3(self, *, is_atm: bool | None = None,
                  min_shelf_size_million: float | None = None,
                  form_type: str = "424B5", since: str | None = None,
                  limit: int = 100) -> list[FilingS3]:
        """Search the full historical S-3 / 424B archive. Requires API key."""
        if not self.api_key:
            raise RequiresAPIKey("search_s3 requires api_key — sign up at https://filingfirehose.com")
        params: dict[str, Any] = {"limit": limit, "form_type": form_type}
        if is_atm is not None:
            params["is_atm"] = is_atm
        if min_shelf_size_million is not None:
            params["min_shelf_size_million"] = min_shelf_size_million
        if since:
            params["since"] = since
        r = self._client.get(f"{self.base_url}/v1/filings/s3", params=params)
        data = _check_response(r)
        return [_from_dict(FilingS3, f) for f in data.get("filings", [])]


class AsyncFilingFirehose:
    """Async variant — same surface as `FilingFirehose`, all methods are coroutines."""

    def __init__(
        self,
        api_key: str | None = None,
        *,
        base_url: str = DEFAULT_BASE_URL,
        timeout: float = 15.0,
    ):
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")
        self._client = httpx.AsyncClient(
            timeout=timeout,
            headers={"User-Agent": USER_AGENT, **({"X-API-Key": api_key} if api_key else {})},
        )

    async def __aenter__(self) -> AsyncFilingFirehose:
        return self

    async def __aexit__(self, *exc) -> None:
        await self.close()

    async def close(self) -> None:
        await self._client.aclose()

    async def recent_8k(self, *, items: str | None = None,
                        suspected_buried_only: bool = False,
                        limit: int = 25) -> list[Filing8K]:
        params: dict[str, Any] = {"limit": limit}
        if items:
            params["items"] = items
        if suspected_buried_only:
            params["suspected_buried_only"] = "true"
        r = await self._client.get(f"{self.base_url}/v1/public/8k", params=params)
        data = _check_response(r)
        return [_from_dict(Filing8K, f) for f in data.get("filings", [])]

    async def recent_13d(self, *, activist: str | None = None,
                         min_percent: float | None = None,
                         include_amendments: bool = True,
                         include_passive_13g: bool = False,
                         limit: int = 25) -> list[Filing13]:
        params: dict[str, Any] = {"limit": limit, "include_amendments": include_amendments,
                                   "include_passive_13g": include_passive_13g}
        if activist:
            params["activist"] = activist
        if min_percent is not None:
            params["min_percent"] = min_percent
        r = await self._client.get(f"{self.base_url}/v1/public/13d", params=params)
        data = _check_response(r)
        return [_from_dict(Filing13, f) for f in data.get("filings", [])]

    async def recent_atm(self, *, sales_agent: str | None = None,
                         min_shelf_million_usd: float | None = None,
                         limit: int = 25) -> list[FilingS3]:
        params: dict[str, Any] = {"limit": limit}
        if sales_agent:
            params["sales_agent"] = sales_agent
        if min_shelf_million_usd is not None:
            params["min_shelf_million_usd"] = min_shelf_million_usd
        r = await self._client.get(f"{self.base_url}/v1/public/atm", params=params)
        data = _check_response(r)
        return [_from_dict(FilingS3, f) for f in data.get("filings", [])]

    async def search_8k(self, *, items: str | None = None, since: str | None = None,
                        limit: int = 100) -> list[Filing8K]:
        if not self.api_key:
            raise RequiresAPIKey("search_8k requires api_key — sign up at https://filingfirehose.com")
        params: dict[str, Any] = {"limit": limit}
        if items:
            params["items"] = items
        if since:
            params["since"] = since
        r = await self._client.get(f"{self.base_url}/v1/filings/8-k", params=params)
        data = _check_response(r)
        return [_from_dict(Filing8K, f) for f in data.get("filings", [])]

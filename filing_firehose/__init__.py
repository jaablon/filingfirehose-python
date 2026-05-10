"""filing_firehose — Python client for the FilingFirehose SEC EDGAR API.

Quick start:

    from filing_firehose import FilingFirehose

    ff = FilingFirehose()  # free public tier — last 72h of filings
    for f in ff.recent_8k(items="1.05,5.02"):
        print(f.company_name, f.detected_items)

For the paid tier (full historical archive, webhooks, 10× rate limit):

    ff = FilingFirehose(api_key="ff_live_...")
    for f in ff.search_8k(since="2026-01-01", items="1.05"):
        ...

Async:

    from filing_firehose import AsyncFilingFirehose
    async with AsyncFilingFirehose(api_key="ff_live_...") as ff:
        async for f in ff.recent_8k():
            ...

Docs: https://filingfirehose.com/docs
"""

from .client import FilingFirehose, AsyncFilingFirehose
from .models import Filing8K, Filing13, FilingS3

__version__ = "0.1.0"
__all__ = ["FilingFirehose", "AsyncFilingFirehose", "Filing8K", "Filing13", "FilingS3"]

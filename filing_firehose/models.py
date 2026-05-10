"""Response dataclasses. Plain Python — no Pydantic dependency for the client."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class FilingMeta:
    accession_number: str
    company_name: str | None
    filed_at: str | None
    cik: str | None
    form_type: str | None = None


@dataclass
class Filing8K(FilingMeta):
    filer_reported_items: list[str] = field(default_factory=list)
    detected_items: list[str] = field(default_factory=list)
    discrepancy_items: list[str] = field(default_factory=list)
    suspected_buried_events: dict[str, list[str]] = field(default_factory=dict)
    num_sections: int = 0


@dataclass
class FilingS3(FilingMeta):
    shelf_size_usd: int | None = None
    shelf_size_million_usd: float | None = None
    is_atm: bool = False
    sales_agents: list[str] = field(default_factory=list)
    use_of_proceeds_excerpt: str = ""


@dataclass
class Filing13(FilingMeta):
    cusip: str | None = None
    aggregate_amount: int | None = None
    percent_of_class: float | None = None
    activist_filers: list[str] = field(default_factory=list)
    purpose_excerpt: str = ""


def _from_dict(cls, data: dict[str, Any]) -> Any:
    """Light dict → dataclass coercion. Ignores extra fields."""
    valid = {f.name for f in cls.__dataclass_fields__.values()}
    kwargs = {k: v for k, v in data.items() if k in valid}
    # Defensive: convert None → empty container for collection fields
    for fname, fobj in cls.__dataclass_fields__.items():
        if fname in kwargs and kwargs[fname] is None:
            if "list" in str(fobj.type):
                kwargs[fname] = []
            elif "dict" in str(fobj.type):
                kwargs[fname] = {}
    return cls(**kwargs)

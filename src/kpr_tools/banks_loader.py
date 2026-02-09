"""Load bank data from static JSON file."""

import json
from decimal import Decimal
from pathlib import Path

from kpr_tools.models import Bank


def get_banks_json_path() -> Path:
    """Resolve path to data/banks.json relative to package."""
    return Path(__file__).resolve().parent.parent.parent / "data" / "banks.json"


def load_banks() -> list[Bank]:
    """Load banks from static JSON. Returns list of Bank models."""
    path = get_banks_json_path()
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    return [
        Bank(
            bank_id=b["bank_id"],
            bank_name=b["bank_name"],
            floating_rate_assumption=Decimal(str(b["floating_rate_assumption"])),
            reference_type=b["reference_type"],
            source_description=b["source_description"],
            source_url=b["source_url"],
            last_updated=b["last_updated"],
            notes=b.get("notes", ""),
        )
        for b in data["banks"]
    ]


def get_bank_by_id(bank_id: str) -> Bank | None:
    """Get bank by bank_id."""
    for bank in load_banks():
        if bank.bank_id == bank_id:
            return bank
    return None

"""Data models for KPR calculation engine.

All monetary and rate values use Decimal for deterministic rounding.
"""

from dataclasses import dataclass, field
from decimal import Decimal


@dataclass(frozen=True)
class ExtraPrincipalPayment:
    """Extra principal payment (BOM pokok) at a specific month."""

    month: int
    amount: Decimal


@dataclass
class Bank:
    """Bank entry from static JSON - represents rate assumption dataset."""

    bank_id: str
    bank_name: str
    floating_rate_assumption: Decimal
    reference_type: str  # e.g. "SBDK"
    source_description: str
    source_url: str
    last_updated: str  # YYYY-MM
    notes: str = ""


@dataclass
class LoanInputs:
    """Aggregates all user inputs for amortization calculation."""

    property_price: Decimal
    down_payment_amount: Decimal
    loan_tenor_years: int
    fixed_rate_pct: Decimal
    fixed_duration_years: int
    bank_id: str
    extra_payments: list[ExtraPrincipalPayment] = field(default_factory=list)


@dataclass
class CalculationSnapshot:
    """Immutable snapshot created at calculation time.

    Future updates to bank JSON MUST NOT affect past results.
    """

    bank_name: str
    floating_rate_pct: Decimal
    reference_type: str
    source_description: str
    source_url: str
    snapshot_date: str  # ISO format
    engine_version: str
    # Copy of key inputs for audit
    property_price: Decimal
    down_payment_amount: Decimal
    loan_principal: Decimal
    loan_tenor_years: int
    fixed_rate_pct: Decimal
    fixed_duration_years: int


@dataclass
class AmortizationRow:
    """One month in the amortization table.

    Columns: Bulan | Suku bunga (%) | Bayar cicilan | Bunga | Pokok | Sisa hutang pokok
    Invariant: bayar_cicilan = bunga + pokok
    """

    bulan: int
    suku_bunga_pct: Decimal
    bayar_cicilan: Decimal  # Total = bunga + pokok
    bunga: Decimal
    pokok: Decimal  # Regular + extra principal
    sisa_hutang_pokok: Decimal


@dataclass
class AmortizationResult:
    """Complete amortization output with immutable snapshot."""

    rows: list[AmortizationRow]
    snapshot: CalculationSnapshot

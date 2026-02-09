"""KPR Tools - Personal Indonesian mortgage simulator."""

from kpr_tools.models import (
    AmortizationResult,
    AmortizationRow,
    Bank,
    CalculationSnapshot,
    ExtraPrincipalPayment,
    LoanInputs,
)
from kpr_tools.engine import calculate_amortization

__all__ = [
    "Bank",
    "ExtraPrincipalPayment",
    "LoanInputs",
    "CalculationSnapshot",
    "AmortizationRow",
    "AmortizationResult",
    "calculate_amortization",
]
__version__ = "0.1.0"

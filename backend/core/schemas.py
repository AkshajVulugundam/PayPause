"""Shared request and response shapes."""
import re
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

RiskLevel = Literal["GREEN", "AMBER", "RED"]
Language = Literal["en", "hi"]

VPA_PATTERN = re.compile(r"^[a-z0-9][a-z0-9._\-]{1,63}@[a-z][a-z0-9]{1,63}$")
USERNAME_PATTERN = r"^[A-Za-z0-9_.\-]{3,32}$"


def normalise_vpa(value: str) -> str:
    value = value.strip().lower()
    if not VPA_PATTERN.match(value):
        raise ValueError("Enter a UPI ID like name@bank")
    return value


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Credentials(Strict):
    username: str = Field(pattern=USERNAME_PATTERN)
    password: str = Field(min_length=8, max_length=128)


class PaymentContext(Strict):
    """Self-declared or simulated signals. A web page cannot detect these itself."""
    on_call: bool = False
    caller_known: bool | None = None
    screen_sharing: bool = False
    new_device: bool = False


class AssessRequest(Strict):
    payee_vpa: str = Field(max_length=130)
    payee_name: str = Field(default="", max_length=80)
    amount: float = Field(gt=0, le=1_000_000, allow_inf_nan=False)
    txn_type: Literal["PAY", "COLLECT"] = "PAY"
    note: str = Field(default="", max_length=200)
    message: str = Field(default="", max_length=2000)
    context: PaymentContext = Field(default_factory=PaymentContext)
    language: Language = "en"

    _vpa = field_validator("payee_vpa")(normalise_vpa)


class OutcomeRequest(Strict):
    outcome: Literal["PROCEEDED", "CANCELLED", "REPORTED"]
    acknowledged_warning: bool = False


class ReputationLookup(Strict):
    payee_vpa: str = Field(max_length=130)
    _vpa = field_validator("payee_vpa")(normalise_vpa)


class ReputationUpdate(ReputationLookup):
    status: Literal["BLOCKLISTED", "VERIFIED", "NONE"]
    note: str = Field(default="", max_length=200)


class ReportRequest(Strict):
    payee_vpa: str = Field(max_length=130)
    category: Literal["FAKE_COLLECT", "IMPERSONATION", "LOOKALIKE", "PRIZE_OR_REFUND",
                      "INVESTMENT_OR_JOB", "OTHER"]
    description: str = Field(default="", max_length=500)
    assessment_id: str | None = Field(default=None, max_length=64)
    _vpa = field_validator("payee_vpa")(normalise_vpa)


class ReportReview(Strict):
    status: Literal["CONFIRMED", "REJECTED"]

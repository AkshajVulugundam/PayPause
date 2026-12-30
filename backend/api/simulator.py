"""Scenario simulator: fixed, fictitious cases run through the real engine."""
import sqlite3
from dataclasses import replace

from fastapi import APIRouter, Depends, Request

from backend.api.assess import run_assessment, view
from backend.core import assessments
from backend.core.auth import CurrentUser, get_current_user
from backend.core.db import get_db
from backend.core.errors import AppError
from backend.core.schemas import Language
from backend.engine.types import History, PaymentInput

router = APIRouter(prefix="/v1/simulator", tags=["simulator"])

# A made-up persona's habits. Never mixed with the signed-in user's history.
PERSONA = History(
    amounts=(220, 450, 300, 600, 350, 500, 280, 400),
    payees=frozenset({"asha.verma@okdemo", "milkman.raju@paybank", "freshmart.store@okdemo"}),
    hours=(9, 10, 13, 14, 18, 19, 20, 21))


def _s(title_en, title_hi, expected, history=PERSONA, **payment):
    payment.setdefault("hour", 14)
    return {"title": {"en": title_en, "hi": title_hi}, "expected": expected,
            "history": history, "payment": PaymentInput(**payment)}


SCENARIOS = {
    "normal": _s("Normal payment", "सामान्य भुगतान", ["GREEN"],
                 vpa="asha.verma@okdemo", payee_name="Asha Verma", amount=350, note="Lunch share"),
    "fake_collect": _s("Fake collect request", "नकली कलेक्ट रिक्वेस्ट", ["RED"],
                       vpa="cashback.offers@okdemo", payee_name="Cashback Desk", amount=4999,
                       txn_type="COLLECT",
                       message="Congratulations you won a cashback! Accept the request to receive it."),
    "impersonation": _s("Impersonation", "नकली अधिकारी", ["RED"],
                        vpa="verification.cell@okdemo", payee_name="Police Verification",
                        amount=25000, on_call=True, caller_known=False,
                        message="This is CBI. A parcel with drugs is in your name. "
                                "Pay immediately or be arrested. Do not tell anyone."),
    "lookalike": _s("Lookalike UPI ID", "मिलती-जुलती UPI ID", ["AMBER", "RED"],
                    vpa="freshmart.st0re@okdemo", payee_name="FreshMart Store", amount=640),
    "unusual_amount": _s("Unusual payment amount", "असामान्य राशि", ["AMBER"],
                         vpa="asha.verma@okdemo", payee_name="Asha Verma", amount=18000),
    "suspicious_message": _s("Suspicious message", "संदिग्ध संदेश", ["AMBER", "RED"],
                             vpa="kyc.update@okdemo", payee_name="Account Services", amount=10,
                             message="Your account will be blocked today. Update KYC immediately "
                                     "and share OTP: http://bit.ly/demo"),
    "unknown_caller": _s("Unknown caller context", "अनजान कॉलर", ["AMBER"],
                         vpa="ravi.traders@okdemo", payee_name="Ravi Traders", amount=900,
                         on_call=True, caller_known=False),
    "behaviour_anomaly": _s("Behavioural anomaly", "असामान्य व्यवहार", ["AMBER", "RED"],
                            history=replace(PERSONA, recent_count=5),
                            vpa="quick.transfer@okdemo", amount=2400, hour=2, new_device=True),
}


@router.get("/scenarios")
def scenarios(_: CurrentUser = Depends(get_current_user)):
    return {"simulated": True, "items": [
        {"id": key, "title": s["title"], "expected_levels": s["expected"]}
        for key, s in SCENARIOS.items()]}


@router.post("/scenarios/{scenario_id}/run", status_code=201)
def run(scenario_id: str, request: Request, lang: Language = "en",
        user: CurrentUser = Depends(get_current_user), db: sqlite3.Connection = Depends(get_db)):
    request.app.state.limiter.check(f"assess:{user.user_id}",
                                    request.app.state.settings.rate_limit_assess)
    scenario = SCENARIOS.get(scenario_id)
    if not scenario:
        raise AppError(404, "Scenario not found")
    assessment_id = run_assessment(request, db, user.user_id, scenario["payment"],
                                   scenario["history"], scenario_id=scenario_id)
    payment = scenario["payment"]
    return {**view(request, assessments.fetch(db, assessment_id, user.user_id), lang),
            "scenario_input": {"amount": payment.amount, "payee_name": payment.payee_name,
                               "message": payment.message, "txn_type": payment.txn_type}}

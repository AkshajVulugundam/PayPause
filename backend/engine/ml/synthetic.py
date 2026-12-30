"""SYNTHETIC payment cases. None of this is real transaction data.

Genuine and fraud cases deliberately overlap (rent payments look like spikes,
some scams carry almost no signal) and a few labels are flipped, so the task is
not trivially separable. The results still only describe this generator.
"""
import random
from dataclasses import dataclass

from backend.engine.types import History, PaymentInput, Reputation

LABEL_NOISE = 0.02

GENUINE_KINDS = {"routine": 45, "new_merchant": 18, "large_legit": 8, "late_night": 5,
                 "legit_collect": 6, "benign_message": 7, "call_with_friend": 6,
                 "new_phone": 5}
FRAUD_KINDS = {"fake_collect": 18, "digital_arrest": 16, "kyc_scam": 12, "lookalike": 16,
               "account_takeover": 14, "prize_scam": 10, "remote_access": 8, "quiet_scam": 6}
FRAUD_SHARE = 0.28

MESSAGES = {
    "benign": ["Your OTP is 482913. Never share your OTP with anyone.",
               "Dinner was great, sending my share now.",
               "Your electricity bill is generated. Please pay before the due date.",
               "Refund of your cancelled order has been processed to your account.",
               "Maine rent bhej diya, check kar lena."],
    "fake_collect": ["Congratulations you won a cashback! Accept the request to receive it.",
                     "Your refund is ready. Enter your UPI PIN to receive the money.",
                     "I am buying your sofa. Approve this request to get the advance.",
                     "रिफंड पाने के लिए अनुरोध स्वीकार करें और पिन डालें।", "Sending payment, please check."],
    "digital_arrest": ["This is CBI. A parcel with drugs is in your name. Pay immediately or be arrested.",
                       "Police case registered. Do not disconnect and do not tell anyone.",
                       "आपके नाम पर वारंट है। तुरंत भुगतान करें, किसी को मत बताना।",
                       "Sir your file is with us, cooperate for verification."],
    "kyc_scam": ["Your account will be blocked today. Update KYC immediately: http://bit.ly/x",
                 "KYC expired. Share OTP to verify.", "आपका खाता बंद होगा, केवाईसी अपडेट करें।"],
    "prize_scam": ["You won a lottery! Pay processing fee today only.",
                   "Guaranteed returns, double your money this week.",
                   "Part time job, pay registration fee to start."],
    "remote_access": ["Customer care here, install AnyDesk so we can fix your refund.",
                      "Please download the support app and share your screen."],
}


@dataclass(frozen=True)
class Case:
    payment: PaymentInput
    history: History
    reputation: Reputation
    label: int
    kind: str
    group: int      # synthetic user, so splits never share a user


def _user(rng: random.Random, uid: int):
    typical = rng.choice([150, 300, 600, 1200, 2500])
    payees = [f"friend{uid}x{i}@okdemo" for i in range(3)] + [f"shopowner{uid}@paybank"]
    amounts = tuple(round(typical * rng.lognormvariate(0, 0.5), 2)
                    for _ in range(rng.choice([0, 4, 8, 12, 20])))
    hours = tuple(rng.randint(8, 22) for _ in amounts)
    return typical, payees, History(amounts, frozenset(payees) if amounts else frozenset(), hours)


def _case(rng: random.Random, uid: int, typical: float, payees: list, history: History,
          kind: str, label: int) -> Case:
    def chance(p):
        return rng.random() < p

    stranger = f"{rng.choice(['ravi', 'anita', 'sales', 'traders', 'kumar'])}{rng.randint(100, 99999)}@okdemo"
    p = {"vpa": rng.choice(payees), "amount": typical * rng.lognormvariate(0, 0.6),
         "hour": rng.randint(8, 22)}
    rep = {}
    recent = 0

    if kind == "new_merchant":
        p["vpa"] = stranger
        if chance(0.04):
            rep["pending_reports"] = 1
    elif kind == "large_legit":
        p["amount"] = typical * rng.uniform(4, 20)
        if chance(0.35):
            p["vpa"] = stranger
    elif kind == "late_night":
        p["hour"] = rng.randint(0, 4)
    elif kind == "legit_collect":
        p["txn_type"] = "COLLECT"
        if chance(0.3):
            p["vpa"] = stranger
    elif kind == "benign_message":
        p["message"] = rng.choice(MESSAGES["benign"])
        if chance(0.4):
            p["vpa"] = stranger
    elif kind == "call_with_friend":
        p.update(on_call=True, caller_known=chance(0.85))
    elif kind == "new_phone":
        p["new_device"] = True

    elif kind == "fake_collect":
        p.update(vpa=stranger, txn_type="COLLECT", amount=typical * rng.uniform(1, 8))
        if chance(0.8):
            p["message"] = rng.choice(MESSAGES["fake_collect"])
    elif kind == "digital_arrest":
        p.update(vpa=stranger, amount=typical * rng.uniform(8, 60))
        if chance(0.75):
            p.update(on_call=True, caller_known=False)
        if chance(0.7):
            p["message"] = rng.choice(MESSAGES["digital_arrest"])
        if chance(0.3):
            p["payee_name"] = "Police Verification"
    elif kind == "kyc_scam":
        p.update(vpa=f"kyc.verify{rng.randint(1, 999)}@okdemo" if chance(0.5) else stranger,
                 message=rng.choice(MESSAGES["kyc_scam"]) if chance(0.8) else "")
        if chance(0.4):
            p.update(on_call=True, caller_known=False)
    elif kind == "lookalike":
        name, handle = rng.choice(payees + ["electricity.board@paybank", "freshmart.store@okdemo"]).split("@")
        i = rng.randrange(1, len(name) - 1)
        name = rng.choice([name[:i] + name[i + 1:], name[:i] + name[i] + name[i:],
                           name.replace("o", "0", 1) if "o" in name else name + "s"])
        p.update(vpa=f"{name}@{handle}", amount=typical * rng.uniform(0.8, 6))
    elif kind == "account_takeover":
        p.update(vpa=stranger, new_device=chance(0.8), amount=typical * rng.uniform(2, 15))
        if chance(0.6):
            p["hour"] = rng.randint(0, 4)
        recent = rng.randint(0, 7)
    elif kind == "prize_scam":
        p.update(vpa=stranger, message=rng.choice(MESSAGES["prize_scam"]) if chance(0.8) else "")
    elif kind == "remote_access":
        p.update(vpa=stranger, screen_sharing=chance(0.7), on_call=True, caller_known=False,
                 message=rng.choice(MESSAGES["remote_access"]) if chance(0.6) else "")
    elif kind == "quiet_scam":   # hard to catch from the payment alone
        p.update(vpa=stranger, amount=typical * rng.uniform(0.8, 3))

    if label and chance(0.12):
        rep["pending_reports"] = rng.randint(1, 3)
    if label and chance(0.04):
        rep["confirmed_reports"] = 1

    p["amount"] = min(round(max(p["amount"], 1), 2), 1_000_000)
    history = History(history.amounts, history.payees, history.hours, recent)
    if rng.random() < LABEL_NOISE:
        label = 1 - label
    return Case(PaymentInput(**p), history, Reputation(**rep), label, kind, uid)


def generate(n: int = 12_000, seed: int = 42) -> list[Case]:
    rng = random.Random(seed)
    users = [_user(rng, uid) for uid in range(max(n // 15, 10))]
    cases = []
    for _ in range(n):
        uid = rng.randrange(len(users))
        label = int(rng.random() < FRAUD_SHARE)
        kinds = FRAUD_KINDS if label else GENUINE_KINDS
        kind = rng.choices(list(kinds), weights=list(kinds.values()))[0]
        cases.append(_case(rng, uid, *users[uid], kind, label))
    return cases

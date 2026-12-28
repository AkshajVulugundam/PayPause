import json
from pathlib import Path

LOCALES = Path(__file__).resolve().parents[2] / "locales"
LANGUAGES = ("en", "hi", "te")

HELPLINE = "1930"
PORTAL_URL = "https://cybercrime.gov.in/"


def _load(language: str) -> dict:
    """Read the recovery text. An unknown language falls back to English."""
    if language not in LANGUAGES:
        language = "en"
    path = LOCALES / f"{language}.safety.json"
    text = json.loads(path.read_text(encoding="utf-8"))["recovery"]
    return {**text, "language": language}


def get_recovery_pack(language: str = "en") -> dict:
    """Data for GET /v1/recovery-pack."""
    text = _load(language)
    return {
        "language": text["language"],
        "title": text["title"],
        "helpline": {"number": HELPLINE, "link": f"tel:{HELPLINE}"},
        "portal_url": PORTAL_URL,
        "steps": text["steps"],
        "evidence_checklist": [
            {"id": key, "label": label} for key, label in text["evidence"].items()
        ],
        "disclaimer": text["disclaimer"],
    }


def build_summary(
    language: str = "en",
    *,
    date: str | None = None,
    amount: float | None = None,
    masked_payee: str | None = None,
    reference: str | None = None,
) -> str:
    """Text the user can check and copy. Nothing is sent anywhere."""
    labels = _load(language)["summary"]
    values = {"date": date, "amount": amount,
              "payee": masked_payee, "reference": reference}
    lines = [labels["heading"]]
    for key, value in values.items():
        shown = labels["unknown"] if value is None else value
        lines.append(f"{labels[key]}: {shown}")
    return "\n".join(lines)

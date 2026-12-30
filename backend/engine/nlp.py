"""Rule-based scam-message detection for English, Hinglish and Hindi.

This is pattern matching, not a learned language model. It will miss wording it
has no pattern for. The message is analysed in memory and never stored.
"""
import re
import unicodedata

from backend.engine.types import Signal

CATEGORIES: dict[str, tuple[int, list[str]]] = {
    "NLP_CREDENTIAL_REQUEST": (55, [
        r"\b(share|send|tell|give|enter|provide|forward|batao|bataye|bhejo|bhejiye)\b.{0,30}\b(otp|upi pin|pin|cvv|password)\b",
        r"\b(otp|upi pin|cvv|password)\b.{0,30}\b(share|send|tell|batao|bataye|bataiye|bhejo|bhejiye)\b",
        r"(ओटीपी|पिन|पासवर्ड).{0,30}(बताएं|बताइए|भेजें|भेजो|डालें|दर्ज)",
    ]),
    "NLP_PAY_TO_RECEIVE": (60, [
        r"\b(enter|use)\b.{0,20}\bpin\b.{0,30}\b(receive|get|credit|claim)",
        r"\b(accept|approve|pay|scan)\b.{0,40}\b(to (receive|get|claim)|refund|cashback|prize)",
        r"\b(receive|get|claim)\b.{0,40}\b(accept|approve|scan|enter (your )?pin)",
        r"\bpin\b.{0,20}\b(daalo|daale|dalo|dale)\b.{0,30}\b(paise|refund|cashback)",
        r"(पैसे|रिफंड|कैशबैक|इनाम).{0,30}(पिन डालें|अनुरोध स्वीकार|स्कैन करें)",
    ]),
    "NLP_THREAT": (40, [
        r"\b(arrest(ed)?|warrant|fir|police case|legal action|money laundering|narcotics|drugs|seized|illegal (parcel|sim))\b",
        r"\b(account|sim|card|number|connection|service)\b.{0,30}\b(block(ed)?|suspend(ed)?|frozen|disconnect(ed)?|deactivat\w*|band)\b",
        r"\b(girftar|giraftar|kanooni karwai)\b",
        r"(गिरफ्तार|गिरफ़्तार|वारंट|कानूनी कार्रवाई|खाता बंद|ब्लॉक|कनेक्शन काट)",
    ]),
    "NLP_AUTHORITY": (20, [
        r"\b(police|cbi|rbi|customs|income tax|cyber ?cell|court|trai|bank (officer|manager)|customer care|electricity (officer|department|board))\b",
        r"(पुलिस|सीबीआई|आरबीआई|कस्टम|आयकर|अदालत|बैंक अधिकारी|बिजली विभाग)",
    ]),
    "NLP_URGENCY": (15, [
        r"\b(urgent(ly)?|immediately|right now|within \d+ ?(min(ute)?s?|hours?|hrs?)|today only|last chance|before midnight|tonight|turant|abhi|jaldi)\b",
        r"(तुरंत|अभी|जल्दी|आज ही)",
    ]),
    "NLP_PRIZE": (30, [
        r"\b(you (have )?won|winner|lottery|lucky draw|prize|cashback|reward|refund|inaam|inam)\b",
        r"(लॉटरी|इनाम|पुरस्कार|कैशबैक|रिफंड|जीत)",
    ]),
    "NLP_REMOTE_ACCESS": (55, [
        r"\b(anydesk|teamviewer|quick ?support|rustdesk)\b",
        r"\b(install|download)\b.{0,30}\b(app|apk)\b",
        r"\bshare (your )?screen\b",
        r"(ऐप इंस्टॉल|ऐप डाउनलोड|स्क्रीन शेयर)",
    ]),
    "NLP_KYC": (35, [
        r"\bkyc\b.{0,40}\b(update|expir\w*|pending|verify|suspend\w*)",
        r"\b(update|verify|complete)\b.{0,20}\bkyc\b",
        r"केवाईसी",
    ]),
    "NLP_SECRECY": (30, [
        r"\b(do not|don'?t)\b.{0,15}\b(tell|inform)\b.{0,20}\b(anyone|family|bank)\b",
        r"\b(do not|don'?t) (disconnect|hang up|cut the call)\b",
        r"\b(kisi ko (mat|na) bata\w*|call (mat|na) kaat\w*)\b",
        r"(किसी को (मत|न) बता|कॉल (मत|न) काट)",
    ]),
    "NLP_INVESTMENT_JOB": (40, [
        r"\b(guaranteed|assured) (returns?|profit|income)\b",
        r"\bdouble your money\b",
        r"\b(part[- ]?time|work from home) (job|work)\b",
        r"\b(registration|processing|joining) fee\b",
        r"(पैसा दोगुना|गारंटीड रिटर्न|घर बैठे (कमाएं|काम)|रजिस्ट्रेशन फीस)",
    ]),
    "NLP_LINK": (15, [r"https?://|\bbit\.ly/|\btinyurl\.com/"]),
}
_COMPILED = {code: (points, [re.compile(p) for p in patterns])
             for code, (points, patterns) in CATEGORIES.items()}

# "Never share your OTP" is a safety warning, not a request for it.
_WARNING = re.compile(
    r"\b(never|do not|don'?t|will not ask|never asks?)\b.{0,25}\b(share|tell|send|give|disclose|ask)\b"
    r"|(किसी (के साथ|को).{0,20}(साझा न|शेयर न|न बताएं|मत बताएं))"
    r"|\b(otp|pin|cvv)\b.{0,25}\b(mat|na) (batao|bataye|bataiye|share)\b")


def normalise(text: str) -> str:
    text = unicodedata.normalize("NFKC", text or "").lower()
    text = re.sub(r"[\u200b-\u200f\u2060\ufeff]", "", text)
    text = re.sub(r"\bo[\s.\-]+t[\s.\-]+p\b", "otp", text)
    return re.sub(r"[ \t]+", " ", text)


def analyse(message: str) -> list[Signal]:
    found: dict[str, int] = {}
    for sentence in re.split(r"(?<=[.!?।\n])\s+", normalise(message)):
        is_warning = bool(_WARNING.search(sentence))
        for code, (points, patterns) in _COMPILED.items():
            if is_warning and code == "NLP_CREDENTIAL_REQUEST":
                continue
            if any(p.search(sentence) for p in patterns):
                found[code] = points
    return [Signal(code, "nlp", points) for code, points in found.items()]

"""Detect UPI IDs that imitate a trusted or previously paid payee."""
import re

from backend.engine.types import Signal

BAIT = re.compile(r"(kyc|refund|cashback|lottery|reward|prize|helpdesk|support|verify|customercare)")


def skeleton(text: str) -> str:
    """Collapse common visual tricks so that look-alikes compare equal."""
    text = re.sub(r"[._\-]", "", text.lower())
    text = text.replace("rn", "m").replace("vv", "w")
    return text.translate(str.maketrans({"0": "o", "1": "l", "i": "l", "5": "s"}))


def distance(a: str, b: str) -> int:
    """Damerau-Levenshtein distance (a swapped pair counts as one edit)."""
    rows = [[0] * (len(b) + 1) for _ in range(len(a) + 1)]
    for i in range(len(a) + 1):
        rows[i][0] = i
    for j in range(len(b) + 1):
        rows[0][j] = j
    for i in range(1, len(a) + 1):
        for j in range(1, len(b) + 1):
            cost = a[i - 1] != b[j - 1]
            rows[i][j] = min(rows[i - 1][j] + 1, rows[i][j - 1] + 1, rows[i - 1][j - 1] + cost)
            if i > 1 and j > 1 and a[i - 1] == b[j - 2] and a[i - 2] == b[j - 1]:
                rows[i][j] = min(rows[i][j], rows[i - 2][j - 2] + 1)
    return rows[-1][-1]


def _compare(vpa: str, target: str) -> int:
    name, _, handle = vpa.partition("@")
    other, _, other_handle = target.partition("@")
    if skeleton(name) == skeleton(other) and skeleton(handle) == skeleton(other_handle):
        return 65
    if name.isdigit() and other.isdigit():  # phone-number IDs
        return 35 if handle == other_handle and distance(name, other) == 1 else 0
    if handle == other_handle:
        gap = distance(name, other)
        if gap == 1 and len(other) >= 5:
            # rahul1 / rahul2 are often simply different people
            only_digits = re.sub(r"\d", "", name) == re.sub(r"\d", "", other)
            return 25 if only_digits else 55
        if gap == 2 and len(other) >= 8:
            return 35
        return 0
    if skeleton(name) == skeleton(other) and len(other) >= 5:
        return 55 if distance(handle, other_handle) <= 2 else 30
    return 0


def check(vpa: str, trusted: set[str]) -> list[Signal]:
    """`trusted` holds official, verified and previously paid IDs."""
    if vpa in trusted:
        return []
    signals = []
    best_points, best_target = 0, None
    for target in sorted(trusted):
        points = _compare(vpa, target)
        if points > best_points:
            best_points, best_target = points, target
    if best_target:
        signals.append(Signal("LOOKALIKE_PAYEE", "lookalike", best_points,
                              {"similar_to": best_target}))
    bait = BAIT.search(skeleton(vpa.partition("@")[0])) or BAIT.search(vpa.partition("@")[0])
    if bait:
        signals.append(Signal("LOOKALIKE_BAIT_NAME", "lookalike", 30, {"word": bait.group(1)}))
    return signals

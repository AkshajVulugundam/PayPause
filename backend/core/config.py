"""Settings, read from the environment (and an optional .env file)."""
import os
import secrets
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def load_dotenv(path: Path = ROOT / ".env") -> None:
    """Minimal .env loader. Real environment variables win."""
    if not path.is_file():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            key, value = line.split("=", 1)
            value = value.strip().strip("\"'")
            if value:
                os.environ.setdefault(key.strip(), value)


def _int(name: str, default: int) -> int:
    raw = os.environ.get(name)
    try:
        return int(raw) if raw else default
    except ValueError:
        raise RuntimeError(f"{name} must be a whole number") from None


def _bool(name: str, default: bool) -> bool:
    raw = os.environ.get(name)
    if not raw:
        return default
    return raw.lower() in ("1", "true", "yes", "on")


def _persistent_secret(data_dir: Path) -> str:
    """Create a local secret once, so logins survive a restart."""
    path = data_dir / ".auth_secret"
    if not path.exists():
        data_dir.mkdir(parents=True, exist_ok=True)
        path.write_text(secrets.token_hex(32), encoding="utf-8")
        path.chmod(0o600)
    return path.read_text(encoding="utf-8").strip()


@dataclass(frozen=True)
class Settings:
    db_path: Path
    auth_secret: str
    token_ttl_seconds: int = 3600
    amber_threshold: int = 30
    red_threshold: int = 70
    amber_direct_proceed: bool = True
    timezone: str = "Asia/Kolkata"
    rate_limit_login: int = 10      # per minute, per client address
    rate_limit_assess: int = 60     # per minute, per user
    rate_limit_write: int = 30      # per minute, per user

    def __post_init__(self):
        if not 0 < self.amber_threshold < self.red_threshold <= 100:
            raise RuntimeError("Thresholds must satisfy 0 < AMBER < RED <= 100")
        if len(self.auth_secret) < 32:
            raise RuntimeError("PAYPAUSE_AUTH_SECRET must be at least 32 characters")

    @classmethod
    def from_env(cls) -> "Settings":
        load_dotenv()
        db_path = Path(os.environ.get("PAYPAUSE_DB_PATH") or ROOT / "data" / "paypause.db")
        secret = os.environ.get("PAYPAUSE_AUTH_SECRET") or _persistent_secret(db_path.parent)
        return cls(
            db_path=db_path,
            auth_secret=secret,
            token_ttl_seconds=_int("PAYPAUSE_TOKEN_TTL_SECONDS", 3600),
            amber_threshold=_int("PAYPAUSE_AMBER_THRESHOLD", 30),
            red_threshold=_int("PAYPAUSE_RED_THRESHOLD", 70),
            amber_direct_proceed=_bool("PAYPAUSE_AMBER_DIRECT_PROCEED", True),
            timezone=os.environ.get("PAYPAUSE_TIMEZONE") or "Asia/Kolkata",
            rate_limit_login=_int("PAYPAUSE_RATE_LIMIT_LOGIN", 10),
            rate_limit_assess=_int("PAYPAUSE_RATE_LIMIT_ASSESS", 60),
            rate_limit_write=_int("PAYPAUSE_RATE_LIMIT_WRITE", 30),
        )

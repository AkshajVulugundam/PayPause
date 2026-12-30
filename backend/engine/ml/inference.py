"""Run the saved logistic regression. The model is plain JSON (no pickle)."""
import json
import logging
import math
from functools import lru_cache
from pathlib import Path

from backend.engine.ml.features import FEATURES

MODEL_PATH = Path(__file__).parent / "artifacts" / "model.json"


class Model:
    def __init__(self, data: dict):
        if data["features"] != FEATURES:
            raise ValueError("Model features do not match the code; retrain")
        self.version = data["version"]
        self.mean, self.scale = data["mean"], data["scale"]
        self.coef, self.intercept = data["coef"], data["intercept"]

    def predict(self, x: list[float]) -> float:
        """Probability of fraud, as learned from synthetic data."""
        z = self.intercept + sum(
            c * (v - m) / s for c, v, m, s in zip(self.coef, x, self.mean, self.scale))
        return 1 / (1 + math.exp(-max(min(z, 60), -60)))


@lru_cache(maxsize=4)
def load_model(path: Path = MODEL_PATH) -> Model | None:
    """None if unavailable: the engine then runs on rules alone."""
    try:
        return Model(json.loads(Path(path).read_text(encoding="utf-8")))
    except (OSError, ValueError, KeyError) as error:
        logging.getLogger("paypause").warning("ML model unavailable: %s", error)
        return None

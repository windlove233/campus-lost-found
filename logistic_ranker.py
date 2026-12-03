from dataclasses import dataclass
import json
from math import exp, isfinite
from pathlib import Path

from ranking_features import FEATURE_NAMES, MatchFeatures


MODEL_PATH = Path(__file__).resolve().parent / "data" / "ranking-model.local.json"
MODEL_VERSION = 1


@dataclass(frozen=True)
class LogisticRanker:
    coefficients: tuple[float, ...]
    intercept: float
    means: tuple[float, ...]
    scales: tuple[float, ...]

    def logit(self, features: MatchFeatures) -> float:
        return self.intercept + sum(
            weight * ((getattr(features, name) - mean) / scale)
            for name, weight, mean, scale in zip(
                FEATURE_NAMES, self.coefficients, self.means, self.scales, strict=True
            )
        )

    @staticmethod
    def match_score(logit: float) -> float:
        if logit >= 0:
            return 1.0 / (1.0 + exp(-logit))
        numerator = exp(logit)
        return numerator / (1.0 + numerator)

    def to_model_data(self) -> dict:
        return {
            "version": MODEL_VERSION,
            "feature_names": FEATURE_NAMES,
            "coefficients": self.coefficients,
            "intercept": self.intercept,
            "means": self.means,
            "scales": self.scales,
        }


def load_ranker(path: Path = MODEL_PATH) -> LogisticRanker | None:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return None
    if (
        not isinstance(data, dict)
        or data.get("version") != MODEL_VERSION
        or data.get("feature_names") != list(FEATURE_NAMES)
    ):
        raise ValueError("排序模型版本或特征顺序不匹配。")
    intercept = data.get("intercept")
    if not is_finite_number(intercept):
        raise ValueError("排序模型截距无效。")
    values = {}
    for name in ("coefficients", "means", "scales"):
        vector = data.get(name)
        if (
            not isinstance(vector, list)
            or len(vector) != len(FEATURE_NAMES)
            or not all(is_finite_number(value) for value in vector)
        ):
            raise ValueError(f"排序模型的 {name} 无效。")
        values[name] = tuple(vector)
    if any(scale <= 0 for scale in values["scales"]):
        raise ValueError("排序模型的标准化尺度必须为正。")
    return LogisticRanker(intercept=intercept, **values)


def is_finite_number(value) -> bool:
    try:
        return type(value) in (int, float) and isfinite(value)
    except OverflowError:
        return False

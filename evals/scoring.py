"""单岗决策卡用的六维核算，同档判断使用未舍入的分数。"""
from dataclasses import dataclass
from decimal import Decimal
from math import fsum, isfinite
from typing import Optional, Sequence

DEFAULT_WEIGHTS = (25, 25, 15, 15, 10, 10)


@dataclass(frozen=True)
class Result:
    score: Optional[float]
    coverage: float
    low: float
    high: float

    @property
    def insufficient(self) -> bool:
        return self.coverage < 0.7

    @property
    def band(self) -> str:
        if self.insufficient or self.score is None:
            return "信息不足，先补关键信息"
        for minimum, label in ((8.5, "优先沟通"), (7, "值得聊"), (5, "匹配一般")):
            if self.score >= minimum:
                return label
        return "与画像明显错位"


def same_band(a: float, b: float) -> bool:
    return abs(Decimal(str(a)) - Decimal(str(b))) < Decimal("0.15")


def weighted_result(scores: Sequence[Optional[float]], weights: Sequence[float] = DEFAULT_WEIGHTS) -> Result:
    if len(scores) != len(DEFAULT_WEIGHTS) or len(weights) != len(scores):
        raise ValueError("需依次提供方向、技能、年限、薪资、工作制、通勤六维")
    if any(type(w) not in (int, float) or not isfinite(w) or w < 0 for w in weights) or not sum(weights):
        raise ValueError("权重须为非负有限数，且至少一项大于零")
    if any(s is not None and (type(s) not in (int, float) or not 0 <= s <= 10) for s in scores):
        raise ValueError("分数须在 0 到 10 之间，未知请用 None")
    known = [(s, w) for s, w in zip(scores, weights) if s is not None]
    total = fsum(weights)
    weight = fsum(w for _, w in known)
    amount = fsum(s * w for s, w in known)
    return Result(amount / weight if weight else None, weight / total,
                  amount / total, (amount + 10 * (total - weight)) / total)


def summarize(scores: Sequence[Optional[float]], weights: Sequence[float] = DEFAULT_WEIGHTS) -> Result:
    result = weighted_result(scores, weights)
    if weights[0] < weights[1]:
        raise ValueError("岗位决策卡的方向权重不得低于技能权重")
    return result

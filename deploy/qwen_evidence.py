"""Read-only candidate validator. No live route, generated numbers or order tools."""
from dataclasses import dataclass
import math
import re


@dataclass(frozen=True)
class Record:
    key: str
    symbol: str
    source: str
    observed_ms: int
    expires_ms: int
    metric: str
    value: float
    result: str
    verified: bool

    def valid(self, now, symbol):
        return (self.verified is True and self.symbol == symbol
                and re.fullmatch('[A-Z0-9]{3,12}', self.symbol)
                and self.key and self.source and self.metric and self.result
                and type(self.observed_ms) is type(self.expires_ms) is int
                and 0 < self.observed_ms <= now < self.expires_ms
                and type(self.value) in (int, float) and math.isfinite(self.value))


def resolve(original, current, symbol, now, indices, required, relation):
    """Recheck the entire snapshot, including omitted counterevidence.

    required is a trusted mapping of metric to allowed engine results,
    never derived from model output. Only the server supplies the values.
    """
    if not (1 <= len(original) <= 32 and original == current and required
            and len({r.key for r in current}) == len(current)
            and all(r.valid(now, symbol) for r in current)
            and all(type(i) is int and 0 <= i < len(original) for i in indices)
            and len(indices) == len(set(indices)) == len(required)):
        return None
    selected = tuple(current[i] for i in indices)
    if ({r.metric for r in selected} != set(required)
            or any(r.result not in required[r.metric] for r in selected)
            or any(sum(r.metric == m for r in current) != 1 for m in required)):
        return None
    directions = {r.result for r in selected}
    expected = ('çelişki' if {'yukarı', 'aşağı'} <= directions else
                'uyum' if len(selected)>1 and directions in ({'yukarı'}, {'aşağı'}) else
                'birlikte')
    return selected if relation == expected else None

"""Causal exponential moving average with a simple-average seed."""

from collections.abc import Iterable


def ema(values: Iterable[float], period: int = 20) -> tuple[float | None, ...]:
    """Emit no value for the first period minus one observations, then update in order."""
    if type(period) is not int or period < 1:
        raise ValueError("EMA period must be a positive integer")
    alpha = 2 / (period + 1)
    result = []
    seed = 0.0
    average = None
    for index, price in enumerate(values, start=1):
        if index <= period:
            seed += price
            if index == period:
                average = seed / period
        else:
            average += alpha * (price - average)
        result.append(average)
    return tuple(result)

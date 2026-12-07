"""Observers that turn measured tags into fouling and catalyst-health indices."""

from __future__ import annotations

import numpy as np


def apply_observers(samples: list[dict]) -> None:
    production = np.array([row["production_tph"] for row in samples], dtype=float)
    catalyst = np.array([row["catalyst_kg_h"] for row in samples], dtype=float)
    cw = np.array([row["cw_dt"] for row in samples], dtype=float)

    expected = 6.2 * (production / 8.4)
    raw_fouling = np.maximum(0.0, (cw / expected - 1.0) / 4.0)
    fouling = _trailing_mean(raw_fouling, 12)

    ratio = production / np.maximum(catalyst, 1e-3)
    baseline = float(np.median(ratio[: 24 * 12]))
    activity = _trailing_mean(ratio / baseline, 6)

    for row, foul, act in zip(samples, fouling, activity):
        row["fouling_index"] = float(foul)
        row["activity_index"] = float(act)


def _trailing_mean(values: np.ndarray, window: int) -> np.ndarray:
    out = np.empty_like(values)
    running = 0.0
    for index, value in enumerate(values):
        running += value
        if index >= window:
            running -= values[index - window]
            out[index] = running / window
        else:
            out[index] = running / (index + 1)
    return out


def fouling_slope_per_hour(samples: list[dict], as_of_index: int) -> float:
    """Causal slope of the fouling index over the trailing 48 hours, in 1/hour."""
    start = max(0, as_of_index - 48 * 12)
    window = samples[start : as_of_index + 1]
    if len(window) < 12:
        return 0.0
    y = np.array([row["fouling_index"] for row in window], dtype=float)
    x = np.arange(len(y), dtype=float) * (5 / 60)
    x = x - x.mean()
    y = y - y.mean()
    denom = float(np.dot(x, x))
    if denom == 0:
        return 0.0
    return float(np.dot(x, y) / denom)

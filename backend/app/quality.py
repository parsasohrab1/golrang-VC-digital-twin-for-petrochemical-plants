"""Historian cleaning: range checks, repair, and frozen-transmitter detection."""

from __future__ import annotations

from app.catalog import MONITORED_TAGS, TAG_RANGES


def clean(samples: list[dict]) -> float:
    """Repair bad values in place. Returns the fraction of tag-samples that were good."""
    good = 0
    total = 0
    for key in MONITORED_TAGS:
        values = [row[key] for row in samples]
        lo, hi = TAG_RANGES[key]
        repaired, qualities = _repair(values, lo, hi)
        for row, value, quality in zip(samples, repaired, qualities):
            row[key] = value
            total += 1
            if quality == "good":
                good += 1
        if key == "h2_ppm":
            for row, quality in zip(samples, qualities):
                if quality != "good":
                    row["q_h2"] = "bad"
        if key == "temp_c":
            for row, quality in zip(samples, qualities):
                if quality != "good":
                    row["q_temp"] = "bad"

    _mark_frozen_density(samples)
    coverage = good / total if total else 0.0
    # Row coverage is the global ratio; per-row flags still drive the mimic.
    for row in samples:
        flags = [row["q_h2"], row["q_temp"], row["q_density"]]
        # Twelve monitored tags; only three carry an explicit flag. The rest
        # of a row is good unless that row was part of the global faults.
        bad_flags = sum(flag != "good" for flag in flags)
        row["quality_coverage"] = (len(MONITORED_TAGS) - bad_flags) / len(MONITORED_TAGS)
    return coverage


def _repair(values: list[float | None], lo: float, hi: float) -> tuple[list[float], list[str]]:
    cleaned: list[float | None] = []
    qualities: list[str] = []
    last: float | None = None
    for value in values:
        bad = value is None or value < lo or value > hi
        if bad:
            qualities.append("bad")
            cleaned.append(last)
        else:
            qualities.append("good")
            cleaned.append(float(value))
            last = float(value)
    nxt: float | None = None
    for index in range(len(cleaned) - 1, -1, -1):
        if cleaned[index] is None:
            cleaned[index] = nxt
        else:
            nxt = cleaned[index]
    if any(item is None for item in cleaned):
        raise RuntimeError("quality repair left an empty tag")
    return [float(item) for item in cleaned], qualities


def _mark_frozen_density(samples: list[dict], window: int = 12) -> None:
    values = [row["slurry_density"] for row in samples]
    production = [row["production_tph"] for row in samples]
    index = 0
    while index <= len(samples) - window:
        chunk = values[index : index + window]
        if max(chunk) - min(chunk) < 1e-6:
            moved = max(production[index : index + window]) - min(production[index : index + window])
            if moved > 0.05:
                for cursor in range(index, index + window):
                    samples[cursor]["q_density"] = "uncertain"
                index += window
                continue
        index += 1

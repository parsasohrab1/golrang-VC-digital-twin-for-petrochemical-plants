"""Grade-change windows: time-to-spec and off-spec mass."""

from __future__ import annotations

from app.simulate import parse_ts


def analyze_transitions(samples: list[dict]) -> list[dict]:
    changes = [
        index
        for index in range(1, len(samples))
        if samples[index]["grade_code"] != samples[index - 1]["grade_code"]
    ]
    transitions = []
    for position, start in enumerate(changes):
        end_limit = changes[position + 1] if position + 1 < len(changes) else len(samples)
        previous = samples[start - 1]
        current = samples[start]
        true_idx = _onspec_index(samples, start, end_limit, "mfi_true")
        pred_idx = _onspec_index(samples, start, end_limit, "mfi_pred")
        transitions.append(
            {
                "grade_from": previous["grade_code"],
                "grade_from_name": previous["grade_name"],
                "grade_to": current["grade_code"],
                "grade_to_name": current["grade_name"],
                "start_ts": current["ts"],
                "onspec_ts": samples[true_idx]["ts"] if true_idx is not None else None,
                "onspec_ts_pred": samples[pred_idx]["ts"] if pred_idx is not None else None,
                "duration_min": None if true_idx is None else (true_idx - start) * 5,
                "duration_min_pred": None if pred_idx is None else (pred_idx - start) * 5,
                "offspec_ton": round(_offspec(samples, start, true_idx if true_idx is not None else end_limit, "mfi_true"), 2),
                "offspec_ton_pred": round(
                    _offspec(samples, start, pred_idx if pred_idx is not None else end_limit, "mfi_pred"),
                    2,
                ),
                "target": current["mfi_target"],
                "mfi_min": current["mfi_min"],
                "mfi_max": current["mfi_max"],
            }
        )
    return transitions


def _onspec_index(samples: list[dict], start: int, end: int, key: str, hold: int = 6) -> int | None:
    low = samples[start]["mfi_min"]
    high = samples[start]["mfi_max"]
    run = 0
    for index in range(start, end):
        value = samples[index][key]
        if low <= value <= high:
            run += 1
            if run >= hold:
                return index - hold + 1
        else:
            run = 0
    return None


def _offspec(samples: list[dict], start: int, stop: int, key: str) -> float:
    low = samples[start]["mfi_min"]
    high = samples[start]["mfi_max"]
    dt_h = 5 / 60
    mass = 0.0
    for index in range(start, stop):
        value = samples[index][key]
        if value < low or value > high:
            mass += samples[index]["production_tph"] * dt_h
    return mass


def minutes_between(start: str | None, end: str | None) -> float | None:
    if not start or not end:
        return None
    return (parse_ts(end) - parse_ts(start)).total_seconds() / 60

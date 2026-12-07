"""Relevant-environment campaign: a 14-day PP loop with grade changes.

The environment is not a live DCS. It is a dynamic stand-in with the
disturbances a pilot line actually has: analyzer noise, bad OPC quality,
a frozen density transmitter, lab delay, hydrogen ramps, exchanger
fouling, and a catalyst-poison step.
"""

from __future__ import annotations

import math
from datetime import datetime, timedelta, timezone

import numpy as np

from app.catalog import (
    CAMPAIGN_START,
    DURATION_H,
    GRADES,
    LAB_DELAY_MIN,
    LAB_EVERY_MIN,
    POLYMER_TAU_MIN,
    RAMP_H,
    SCHEDULE,
    STEP_MIN,
)
from app.process_model import nominal_h2, steady_mfi, viscosity_from_mfi


def iso(moment: datetime) -> str:
    return moment.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def parse_ts(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def campaign_start() -> datetime:
    return parse_ts(CAMPAIGN_START)


def grade_at(hour: float) -> tuple[str, float]:
    """Return (grade code, hours since that grade's setpoint change)."""
    selected = SCHEDULE[0]
    for start, code in SCHEDULE:
        if hour >= start:
            selected = (start, code)
    return selected[1], hour - selected[0]


def h2_command(hour: float) -> float:
    index = 0
    for i, (start, _code) in enumerate(SCHEDULE):
        if hour >= start:
            index = i
    start, code = SCHEDULE[index]
    h2_new = nominal_h2(code)
    if index == 0 or hour >= start + RAMP_H:
        return h2_new
    h2_old = nominal_h2(SCHEDULE[index - 1][1])
    frac = (hour - start) / RAMP_H
    log_h2 = math.log10(h2_old) + frac * (math.log10(h2_new) - math.log10(h2_old))
    return 10 ** log_h2


def fouling_at(hour: float) -> float:
    # Heat-exchanger clean at hour 190, then fouling grows again.
    if hour < 190:
        return 0.025 + 0.0009 * hour
    return 0.04 + 0.0009 * (hour - 190)


def activity_at(hour: float) -> float:
    base = 1.0 - 0.00015 * hour
    if hour >= 124:
        base *= 0.86
        base += min(0.06, 0.00012 * (hour - 124))
    return max(0.55, base)


def simulate(seed: int = 42) -> tuple[list[dict], list[dict], list[dict]]:
    rng = np.random.default_rng(seed)
    n = int(DURATION_H * 60 / STEP_MIN)
    start = campaign_start()
    alpha_poly = 1 - math.exp(-STEP_MIN / POLYMER_TAU_MIN)
    alpha_h2 = 1 - math.exp(-STEP_MIN / 20)
    alpha_meas = 1 - math.exp(-STEP_MIN / 10)
    alpha_cat = 1 - math.exp(-STEP_MIN / 90)

    grade0 = GRADES["PP-H03"]
    h2_reactor = nominal_h2("PP-H03")
    h2_meas = h2_reactor
    temp_noise = 0.0
    impurity = 0.0
    mfi = steady_mfi(h2_reactor, grade0["temp_sp"], 1.0, 0.0)
    potential0 = max(0.3, activity_at(0) * (1 - 0.45 * fouling_at(0)))
    catalyst = 0.22 / potential0

    samples: list[dict] = []
    for i in range(n):
        hour = i * STEP_MIN / 60
        code, hours_on = grade_at(hour)
        grade = GRADES[code]
        phase = "transition" if hours_on < RAMP_H and hour >= SCHEDULE[1][0] else "steady"
        # The first grade has no transition at t=0.
        if hour < SCHEDULE[1][0]:
            phase = "steady"

        h2_sp = h2_command(hour)
        temp_noise = 0.85 * temp_noise + float(rng.normal(0, 0.12))
        temp_true = grade["temp_sp"] + temp_noise
        donor_true = 1.0 + 0.025 * math.sin(hour / 38.0) + float(rng.normal(0, 0.006))
        # Exogenous impurity: a slow analyzer-invisible drift plus two poison slugs.
        # The slug is a level, not something added again on every time step.
        impurity = 0.985 * impurity + float(rng.normal(0, 0.008))
        impurity_now = impurity + 0.20 * math.exp(-0.5 * ((hour - 48) / 7) ** 2)
        impurity_now += 0.25 * math.exp(-0.5 * ((hour - 300) / 7) ** 2)

        fouling = fouling_at(hour)
        activity = activity_at(hour)
        potential = max(0.3, activity * (1 - 0.45 * fouling))
        catalyst += alpha_cat * ((0.22 / potential) - catalyst)
        production = max(3.0, 8.4 * potential * (catalyst / 0.22))

        h2_reactor += alpha_h2 * (h2_sp - h2_reactor)
        h2_meas += alpha_meas * (h2_reactor - h2_meas)
        mfi_inst = steady_mfi(h2_reactor, temp_true, donor_true, impurity_now)
        mfi += alpha_poly * (mfi_inst - mfi)
        visc = viscosity_from_mfi(mfi)

        flow_factor = 1 + 0.02 * math.sin(hour / 5)
        cw = 6.2 * (production / 8.4) * (1 + 4.0 * fouling) * flow_factor
        cw *= 1 + float(rng.normal(0, 0.01))

        samples.append(
            {
                "ts": iso(start + timedelta(minutes=i * STEP_MIN)),
                "hour": round(hour, 4),
                "h2_ppm": max(5.0, h2_meas * (1 + float(rng.normal(0, 0.012)))),
                "h2_sp": h2_sp,
                "temp_c": temp_true,
                "pressure_bar": 33.8 + 0.35 * math.sin(hour / 10) + float(rng.normal(0, 0.08)),
                "donor_ratio": donor_true + float(rng.normal(0, 0.004)),
                "production_tph": production,
                "catalyst_kg_h": catalyst,
                "slurry_density": 515 + 18 * (production / 8.4) + float(rng.normal(0, 1.5)),
                "extruder_temp": 230 + 8 * fouling + float(rng.normal(0, 0.35)),
                "extruder_torque": 58
                * ((mfi / 12) ** -0.38)
                * (1 + 0.5 * fouling)
                * (1 + float(rng.normal(0, 0.02))),
                "cw_dt": cw,
                "purge_tph": max(0.1, 0.9 + 0.55 * impurity_now + float(rng.normal(0, 0.05))),
                "c3_tph": production / 0.955,
                "grade_code": code,
                "grade_name": grade["name"],
                "mfi_target": grade["mfi"],
                "mfi_min": grade["min"],
                "mfi_max": grade["max"],
                "hours_on_grade": round(hours_on, 4),
                "phase": phase,
                "mfi_true": mfi,
                "visc_true": visc,
                "fouling_true": fouling,
                "activity_true": activity,
                "impurity_true": impurity_now,
                "q_h2": "good",
                "q_temp": "good",
                "q_density": "good",
                "quality_coverage": 1.0,
            }
        )

    events = _inject_faults(samples, rng)
    labs = _labs(samples, rng)
    return samples, labs, events


def _inject_faults(samples: list[dict], rng: np.random.Generator) -> list[dict]:
    events: list[dict] = []
    n = len(samples)
    missing = rng.choice(np.arange(120, n - 20), size=36, replace=False)
    for index in missing:
        samples[int(index)]["h2_ppm"] = None
        samples[int(index)]["q_h2"] = "bad"
        events.append(
            {
                "ts": samples[int(index)]["ts"],
                "tag": "h2_ppm",
                "kind": "missing",
                "action": "کیفیت OPC بد؛ مقدار با آخرین نمونهٔ معتبر پر شد",
            }
        )
    outliers = rng.choice(np.arange(140, n - 20), size=14, replace=False)
    for index in outliers:
        samples[int(index)]["temp_c"] = 140.0
        samples[int(index)]["q_temp"] = "bad"
        events.append(
            {
                "ts": samples[int(index)]["ts"],
                "tag": "temp_c",
                "kind": "outlier",
                "action": "خارج از بازه فیزیکی؛ حذف و جایگزینی",
            }
        )
    # Freeze overlaps the catalyst-poison dip, where production is actually moving.
    freeze_at = int(124 * 60 / STEP_MIN)
    frozen_value = samples[freeze_at]["slurry_density"]
    for index in range(freeze_at, freeze_at + 36):
        samples[index]["slurry_density"] = frozen_value
    events.append(
        {
            "ts": samples[freeze_at]["ts"],
            "tag": "slurry_density",
            "kind": "frozen",
            "action": "فرستنده برای ۳ ساعت ثابت ماند و نامطمئن علامت خورد",
        }
    )
    return events


def _labs(samples: list[dict], rng: np.random.Generator) -> list[dict]:
    labs = []
    step_per_lab = int(LAB_EVERY_MIN / STEP_MIN)
    first = step_per_lab * 2
    for index in range(first, len(samples), step_per_lab):
        row = samples[index]
        taken = parse_ts(row["ts"])
        labs.append(
            {
                "sample_ts": row["ts"],
                "available_ts": iso(taken + timedelta(minutes=LAB_DELAY_MIN)),
                "mfi": row["mfi_true"] * math.exp(float(rng.normal(0, 0.02))),
                "viscosity": row["visc_true"] * math.exp(float(rng.normal(0, 0.025))),
                "grade_code": row["grade_code"],
            }
        )
    return labs

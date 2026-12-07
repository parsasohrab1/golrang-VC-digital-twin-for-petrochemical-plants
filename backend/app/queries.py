"""Read models for the operator console. Hidden plant state stays off these payloads,
except the grade and validation views that compare an estimate with the reference environment.
"""

from __future__ import annotations

import math
from datetime import timedelta

from fastapi import HTTPException

from app.catalog import PLANT, TAG_CATALOG
from app.decisions import alerts, recommendations, run_scenario
from app.observers import fouling_slope_per_hour
from app.process_model import estimate_impurity
from app.simulate import iso, parse_ts
from app.store import STORE


def require_campaign() -> None:
    if not STORE.samples:
        raise HTTPException(status_code=503, detail="کمپین هنوز ساخته نشده است")


def resolve_as_of(as_of: str | None) -> str:
    require_campaign()
    samples = STORE.samples
    if not as_of:
        return samples[-1]["ts"]
    if as_of <= samples[0]["ts"]:
        return samples[0]["ts"]
    if as_of >= samples[-1]["ts"]:
        return samples[-1]["ts"]
    return samples[_index_at(as_of)]["ts"]


def meta() -> dict:
    require_campaign()
    return {
        "plant": PLANT,
        "start": STORE.samples[0]["ts"],
        "end": STORE.samples[-1]["ts"],
        "step_min": 5,
        "duration_h": STORE.report.get("duration_h"),
        "lab_delay_min": STORE.report.get("lab_delay_min"),
        "trl": 5,
        "accepted": STORE.report.get("accepted", False),
        "environment": STORE.report.get("environment"),
    }


def console(as_of: str | None, hours: int) -> dict:
    moment = resolve_as_of(as_of)
    row = _row(moment)
    lab = _lab_view(moment)
    slope = fouling_slope_per_hour(STORE.samples, _index_at(moment))
    rows = _window(moment, hours)
    return {
        "as_of": moment,
        "start": STORE.samples[0]["ts"],
        "end": STORE.samples[-1]["ts"],
        "current": _public_row(row),
        "lab": lab,
        "kpis": _kpis(row, lab),
        "alerts": alerts(row, lab),
        "recommendations": recommendations(row, slope),
        "trend": _points(rows, ["mfi_pred", "mfi_min", "mfi_max", "mfi_target", "h2_ppm", "production_tph", "temp_c"]),
        "labs": _lab_points(rows, moment),
    }


def twin(as_of: str | None) -> dict:
    moment = resolve_as_of(as_of)
    row = _row(moment)
    nodes = []
    for tag in TAG_CATALOG:
        quality = row[tag["quality_key"]] if tag["quality_key"] else "good"
        nodes.append(
            {
                "key": tag["key"],
                "label": tag["label"],
                "unit": tag["unit"],
                "node_id": tag["node_id"],
                "value": row[tag["key"]],
                "quality": quality,
            }
        )
    recent = [event for event in STORE.events if event["ts"] <= moment][-8:]
    return {
        "as_of": moment,
        "current": _public_row(row),
        "nodes": nodes,
        "events": list(reversed(recent)),
        "units": _units(row),
    }


def quality(as_of: str | None, hours: int) -> dict:
    moment = resolve_as_of(as_of)
    row = _row(moment)
    rows = _window(moment, hours)
    labs = _lab_points(rows, moment, include_viscosity=True)
    mape = _window_mape(rows, moment)
    return {
        "as_of": moment,
        "current": _public_row(row),
        "trend": _points(rows, ["mfi_pred", "visc_pred", "mfi_min", "mfi_max", "mfi_target"]),
        "labs": labs,
        "window_mape": mape,
    }


def grades(as_of: str | None) -> dict:
    moment = resolve_as_of(as_of)
    visible = [item for item in STORE.transitions if item["start_ts"] <= moment]
    return {
        "as_of": moment,
        "transitions": visible,
        "totals": {
            "count": len(visible),
            "offspec_ton_pred": round(sum(item["offspec_ton_pred"] for item in visible), 2),
            "offspec_ton_reference": round(sum(item["offspec_ton"] for item in visible), 2),
        },
    }


def condition(as_of: str | None, hours: int) -> dict:
    moment = resolve_as_of(as_of)
    row = _row(moment)
    rows = _window(moment, hours)
    slope = fouling_slope_per_hour(STORE.samples, _index_at(moment))
    hours_to_limit = None
    if slope > 1e-5 and row["fouling_index"] < 0.22:
        hours_to_limit = (0.22 - row["fouling_index"]) / slope
    return {
        "as_of": moment,
        "fouling_index": row["fouling_index"],
        "activity_index": row["activity_index"],
        "extruder_torque": row["extruder_torque"],
        "cw_dt": row["cw_dt"],
        "catalyst_kg_h": row["catalyst_kg_h"],
        "hours_to_fouling_limit": hours_to_limit,
        "slope_per_hour": slope,
        "trend": _points(
            rows,
            ["fouling_index", "activity_index", "extruder_torque", "cw_dt", "catalyst_kg_h", "production_tph"],
        ),
    }


def validation() -> dict:
    require_campaign()
    by_ts = {row["ts"]: row for row in STORE.samples}
    residuals = []
    for lab in STORE.labs:
        if lab.get("split") != "test":
            continue
        row = by_ts[lab["sample_ts"]]
        residuals.append(
            {
                "ts": lab["sample_ts"],
                "mfi": lab["mfi"],
                "mfi_pred": row["mfi_pred"],
                "residual": row["mfi_pred"] - lab["mfi"],
                "viscosity": lab["viscosity"],
                "visc_pred": row["visc_pred"],
            }
        )
    reference = []
    for row in STORE.samples[::12]:
        reference.append(
            {
                "ts": row["ts"],
                "fouling_index": row["fouling_index"],
                "fouling_true": row["fouling_true"],
                "activity_index": row["activity_index"],
                "activity_true": row["activity_true"],
            }
        )
    return {"report": STORE.report, "residuals": residuals, "reference": reference}


def scenario(as_of: str | None, hydrogen_ppm: float, temperature_c: float, donor_ratio: float) -> dict:
    moment = resolve_as_of(as_of)
    row = _row(moment)
    impurity = _impurity(moment)
    result = run_scenario(row, hydrogen_ppm, temperature_c, donor_ratio, impurity)
    result["as_of"] = moment
    result["grade_code"] = row["grade_code"]
    return result


def _public_row(row: dict) -> dict:
    return {
        "ts": row["ts"],
        "grade_code": row["grade_code"],
        "grade_name": row["grade_name"],
        "phase": row["phase"],
        "mfi_pred": row["mfi_pred"],
        "visc_pred": row["visc_pred"],
        "mfi_target": row["mfi_target"],
        "mfi_min": row["mfi_min"],
        "mfi_max": row["mfi_max"],
        "on_spec": row["mfi_min"] <= row["mfi_pred"] <= row["mfi_max"],
        "h2_ppm": row["h2_ppm"],
        "h2_sp": row["h2_sp"],
        "temp_c": row["temp_c"],
        "pressure_bar": row["pressure_bar"],
        "production_tph": row["production_tph"],
        "catalyst_kg_h": row["catalyst_kg_h"],
        "donor_ratio": row["donor_ratio"],
        "fouling_index": row["fouling_index"],
        "activity_index": row["activity_index"],
        "quality_coverage": row["quality_coverage"],
        "hours_on_grade": row["hours_on_grade"],
    }


def _kpis(row: dict, lab: dict | None) -> list[dict]:
    items = [
        {"id": "mfi", "label": "MFI حسگر نرم", "value": row["mfi_pred"], "unit": "g/10min"},
        {"id": "target", "label": "هدف گرید", "value": row["mfi_target"], "unit": row["grade_code"]},
        {"id": "visc", "label": "گرانروی حسگر نرم", "value": row["visc_pred"], "unit": "نسبی"},
        {"id": "fouling", "label": "شاخص گرفتگی", "value": row["fouling_index"], "unit": "—"},
        {"id": "activity", "label": "فعالیت مؤثر", "value": row["activity_index"], "unit": "نسبت"},
        {"id": "production", "label": "تولید", "value": row["production_tph"], "unit": "t/h"},
    ]
    if lab and lab.get("result_mfi") is not None:
        items.insert(2, {"id": "lab", "label": "آخرین MFI آزمایشگاه", "value": lab["result_mfi"], "unit": "g/10min"})
    return items


def _units(row: dict) -> list[dict]:
    spec = "ok" if row["mfi_min"] <= row["mfi_pred"] <= row["mfi_max"] else "alarm"
    if spec == "ok" and row["phase"] == "transition":
        spec = "warn"
    foul = "alarm" if row["fouling_index"] >= 0.22 else "warn" if row["fouling_index"] >= 0.16 else "ok"
    activity = "alarm" if row["activity_index"] < 0.82 else "warn" if row["activity_index"] < 0.90 else "ok"
    return [
        {
            "id": "feed",
            "title": "خوراک",
            "status": "ok",
            "lines": [
                {"label": "پروپیلن", "value": row["c3_tph"], "unit": "t/h"},
                {"label": "هیدروژن", "value": row["h2_ppm"], "unit": "ppm"},
                {"label": "کاتالیست", "value": row["catalyst_kg_h"], "unit": "kg/h"},
                {"label": "دهنده", "value": row["donor_ratio"], "unit": "—"},
            ],
        },
        {
            "id": "loop",
            "title": "راکتور لوپ",
            "status": spec,
            "lines": [
                {"label": "دما", "value": row["temp_c"], "unit": "°C"},
                {"label": "فشار", "value": row["pressure_bar"], "unit": "bar"},
                {"label": "تولید", "value": row["production_tph"], "unit": "t/h"},
                {"label": "MFI نرم", "value": row["mfi_pred"], "unit": "g/10min"},
            ],
        },
        {
            "id": "hx",
            "title": "مبدل خنک‌کن",
            "status": foul,
            "lines": [
                {"label": "ΔT آب", "value": row["cw_dt"], "unit": "°C"},
                {"label": "شاخص گرفتگی", "value": row["fouling_index"], "unit": "—"},
            ],
        },
        {
            "id": "extruder",
            "title": "اکسترودر",
            "status": "ok",
            "lines": [
                {"label": "دمای مذاب", "value": row["extruder_temp"], "unit": "°C"},
                {"label": "گشتاور", "value": row["extruder_torque"], "unit": "%"},
            ],
        },
        {
            "id": "catalyst",
            "title": "کاتالیست",
            "status": activity,
            "lines": [
                {"label": "خوراک", "value": row["catalyst_kg_h"], "unit": "kg/h"},
                {"label": "فعالیت مؤثر", "value": row["activity_index"], "unit": "نسبت"},
            ],
        },
    ]


def _lab_view(moment: str) -> dict | None:
    released = [lab for lab in STORE.labs if lab["available_ts"] <= moment]
    pending = [lab for lab in STORE.labs if lab["sample_ts"] <= moment < lab["available_ts"]]
    if not released and not pending:
        return None
    latest = released[-1] if released else None
    pend = pending[-1] if pending else None
    age_min = None
    if latest:
        age_min = (parse_ts(moment) - parse_ts(latest["sample_ts"])).total_seconds() / 60
    eta = None
    if pend:
        eta = max(0.0, (parse_ts(pend["available_ts"]) - parse_ts(moment)).total_seconds() / 60)
    return {
        "pending": pend is not None,
        "eta_min": eta,
        "age_min": age_min,
        "sample_ts": pend["sample_ts"] if pend else latest["sample_ts"],
        "available_ts": pend["available_ts"] if pend else latest["available_ts"],
        "result_mfi": latest["mfi"] if latest else None,
        "result_viscosity": latest["viscosity"] if latest else None,
        "result_ts": latest["sample_ts"] if latest else None,
    }


def _impurity(moment: str) -> float:
    by_ts = {row["ts"]: row for row in STORE.samples}
    released = [lab for lab in STORE.labs if lab["available_ts"] <= moment]
    for lab in reversed(released):
        row = by_ts[lab["sample_ts"]]
        if row["phase"] == "steady" and row["hours_on_grade"] >= 10:
            return estimate_impurity(lab["mfi"], row["h2_ppm"], row["temp_c"], row["donor_ratio"])
    if released:
        lab = released[-1]
        row = by_ts[lab["sample_ts"]]
        return estimate_impurity(lab["mfi"], row["h2_ppm"], row["temp_c"], row["donor_ratio"])
    row = _row(moment)
    return estimate_impurity(row["mfi_pred"], row["h2_ppm"], row["temp_c"], row["donor_ratio"])


def _window(moment: str, hours: int) -> list[dict]:
    end = _index_at(moment)
    if hours <= 0:
        start = 0
    else:
        cutoff = iso(parse_ts(STORE.samples[end]["ts"]) - timedelta(hours=hours))
        start = _index_at(cutoff)
    return STORE.samples[start : end + 1]


def _points(rows: list[dict], fields: list[str]) -> list[dict]:
    if not rows:
        return []
    origin = parse_ts(rows[0]["ts"])
    stride = max(1, math.ceil(len(rows) / 480))
    picked = rows[::stride]
    if picked[-1] is not rows[-1]:
        picked.append(rows[-1])
    points = []
    for row in picked:
        point = {
            "ts": row["ts"],
            "t": (parse_ts(row["ts"]) - origin).total_seconds() / 60,
        }
        for field in fields:
            point[field] = row[field]
        points.append(point)
    return points


def _lab_points(rows: list[dict], moment: str, include_viscosity: bool = False) -> list[dict]:
    if not rows:
        return []
    origin = parse_ts(rows[0]["ts"])
    start, end = rows[0]["ts"], rows[-1]["ts"]
    points = []
    for lab in STORE.labs:
        if lab["available_ts"] > moment or not (start <= lab["sample_ts"] <= end):
            continue
        point = {
            "ts": lab["sample_ts"],
            "t": (parse_ts(lab["sample_ts"]) - origin).total_seconds() / 60,
            "mfi": lab["mfi"],
        }
        if include_viscosity:
            point["viscosity"] = lab["viscosity"]
        points.append(point)
    return points


def _window_mape(rows: list[dict], moment: str) -> dict | None:
    if not rows:
        return None
    by_ts = {row["ts"]: row for row in rows}
    start, end = rows[0]["ts"], rows[-1]["ts"]
    paired = [
        lab
        for lab in STORE.labs
        if lab["available_ts"] <= moment and start <= lab["sample_ts"] <= end and lab["sample_ts"] in by_ts
    ]
    if len(paired) < 3:
        return None
    mfi_err = [
        abs(by_ts[lab["sample_ts"]]["mfi_pred"] - lab["mfi"]) / abs(lab["mfi"])
        for lab in paired
    ]
    visc_err = [
        abs(by_ts[lab["sample_ts"]]["visc_pred"] - lab["viscosity"]) / abs(lab["viscosity"])
        for lab in paired
    ]
    return {"mfi": sum(mfi_err) / len(mfi_err), "viscosity": sum(visc_err) / len(visc_err), "n": len(paired)}


def _row(moment: str) -> dict:
    return STORE.samples[_index_at(moment)]


def _index_at(moment: str) -> int:
    samples = STORE.samples
    low, high = 0, len(samples) - 1
    answer = 0
    while low <= high:
        mid = (low + high) // 2
        if samples[mid]["ts"] <= moment:
            answer = mid
            low = mid + 1
        else:
            high = mid - 1
    return answer

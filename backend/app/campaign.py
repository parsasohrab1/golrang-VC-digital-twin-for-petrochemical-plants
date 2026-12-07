"""Build the relevant-environment campaign and the TRL 5 evidence report."""

from __future__ import annotations

from dataclasses import dataclass

import joblib
import numpy as np

from app.catalog import CHECKS, DURATION_H, LAB_DELAY_MIN, PLANT, STEP_MIN
from app.config import model_path
from app.grades import analyze_transitions
from app.modeling import interval_coverage, mape, r2_score, train_and_predict
from app.observers import apply_observers
from app.quality import clean
from app.simulate import simulate
from app.store import empty, load, save_campaign


@dataclass
class Campaign:
    samples: list[dict]
    labs: list[dict]
    events: list[dict]
    transitions: list[dict]
    report: dict
    bundle: dict


def run_pipeline(seed: int = 42) -> Campaign:
    samples, labs, events = simulate(seed)
    clean(samples)
    apply_observers(samples)
    trained = train_and_predict(samples, labs)
    transitions = analyze_transitions(samples)
    report = build_report(samples, labs, transitions, events, trained)
    return Campaign(samples, labs, events, transitions, report, trained["bundle"])


def build_and_save(rebuild: bool = False) -> dict:
    if rebuild or empty():
        campaign = run_pipeline()
        joblib.dump(campaign.bundle, model_path())
        save_campaign(
            campaign.samples,
            campaign.labs,
            campaign.transitions,
            campaign.events,
            campaign.report,
        )
        return campaign.report
    load()
    from app.store import STORE

    return STORE.report


def build_report(samples, labs, transitions, events, trained) -> dict:
    by_ts = {row["ts"]: row for row in samples}
    groups = {}
    for name in ("train", "test"):
        subset = [lab for lab in labs if lab.get("split") == name]
        actual_mfi = np.array([lab["mfi"] for lab in subset])
        pred_mfi = np.array([by_ts[lab["sample_ts"]]["mfi_pred"] for lab in subset])
        actual_visc = np.array([lab["viscosity"] for lab in subset])
        pred_visc = np.array([by_ts[lab["sample_ts"]]["visc_pred"] for lab in subset])
        groups[name] = {
            "mape_mfi": mape(actual_mfi, pred_mfi),
            "mape_visc": mape(actual_visc, pred_visc),
            "r2_mfi": r2_score(actual_mfi, pred_mfi),
            "mae_mfi": float(np.mean(np.abs(actual_mfi - pred_mfi))),
        }
    test_labs = [lab for lab in labs if lab.get("split") == "test"]
    coverage_pi = interval_coverage(
        [lab["mfi"] for lab in test_labs],
        [by_ts[lab["sample_ts"]]["mfi_pred"] for lab in test_labs],
        trained["sigma_log_mfi"],
    )
    foul_corr = _corr(
        [row["fouling_index"] for row in samples],
        [row["fouling_true"] for row in samples],
    )
    act_corr = _corr(
        [row["activity_index"] for row in samples],
        [row["activity_true"] for row in samples],
    )
    offspec_errors = []
    timing_errors = []
    for item in transitions:
        denom = max(item["offspec_ton"], 0.5)
        offspec_errors.append(abs(item["offspec_ton_pred"] - item["offspec_ton"]) / denom)
        if item["duration_min"] is None or item["duration_min_pred"] is None:
            timing_errors.append(999.0)
        else:
            timing_errors.append(abs(item["duration_min_pred"] - item["duration_min"]))
    metrics = {
        "mfi_mape_test": groups["test"]["mape_mfi"],
        "mfi_mape_train": groups["train"]["mape_mfi"],
        "mfi_mae_test": groups["test"]["mae_mfi"],
        "viscosity_mape_test": groups["test"]["mape_visc"],
        "viscosity_mape_train": groups["train"]["mape_visc"],
        "mfi_r2_test": groups["test"]["r2_mfi"],
        "interval_coverage": coverage_pi,
        "fouling_correlation": foul_corr,
        "activity_correlation": act_corr,
        "offspec_rel_error": float(np.mean(offspec_errors)) if offspec_errors else 1.0,
        "onspec_mae_min": float(np.mean(timing_errors)) if timing_errors else 999.0,
        "data_coverage": float(np.mean([row["quality_coverage"] for row in samples])),
        "n_train": trained["n_train"],
        "n_test": trained["n_test"],
        "n_samples": len(samples),
        "n_labs": len(labs),
        "n_transitions": len(transitions),
        "train_end_ts": trained["train_end_ts"],
    }
    checks = []
    for key, bound, mode, label in CHECKS:
        value = metrics[key]
        passed = value <= bound if mode == "max" else value >= bound
        checks.append(
            {
                "key": key,
                "label": label,
                "value": value,
                "bound": bound,
                "mode": mode,
                "passed": bool(passed),
            }
        )
    return {
        "product": PLANT["product_name"],
        "trl": 5,
        "trl_label": "اعتبارسنجی در محیط مرتبط",
        "accepted": all(item["passed"] for item in checks),
        "environment": (
            "کمپین ۱۴ روزه خط مرجع PP-1: راکتور لوپ پلی‌پروپیلن با شیب هیدروژن، "
            "تأخیر آزمایشگاه، نویز آنالایزر، خطای OPC، گرفتگی مبدل و افت کاتالیست."
        ),
        "method": (
            "حسگر نرم یک رگرسیون ریدج روی لگاریتم MFI و گرانروی است و فقط تگ‌های راکتور "
            "و تأخیر ۳۰ و ۶۰ دقیقه‌ای آن‌ها را می‌بیند. آموزش و آزمون با برش زمانی جدا شده‌اند. "
            "مشاهده‌گر گرفتگی از موازنه انرژی آب خنک‌کن می‌آید و شاخص فعالیت از تولید به ازای کاتالیست نسبت به روز اول."
        ),
        "limitations": [
            "به DCS واقعی وصل نیست؛ لایه اتصال قرارداد نود OPC-UA و کد کیفیت را پیاده کرده است.",
            "دقت‌ها متعلق به همین محیط مرتبط‌اند. روی خط واقعی، حسگر نرم باید با آزمایشگاه همان واحد دوباره برازش شود.",
            "دوقلو برای سناریو حالت پایدار است و دینامیک را فقط به‌صورت زمان اقامت اعلام می‌کند.",
            "پیشنهاد عملیاتی به سامانه کنترل نوشته نمی‌شود.",
        ],
        "plant": PLANT,
        "step_min": STEP_MIN,
        "duration_h": DURATION_H,
        "lab_delay_min": LAB_DELAY_MIN,
        "metrics": metrics,
        "checks": checks,
        "importances": trained["importances"],
        "faults": {
            "missing": sum(1 for event in events if event["kind"] == "missing"),
            "outlier": sum(1 for event in events if event["kind"] == "outlier"),
            "frozen": sum(1 for event in events if event["kind"] == "frozen"),
        },
        "model": "ridge-log-quality-v1",
    }


def _corr(left, right) -> float:
    a = np.asarray(left, dtype=float)
    b = np.asarray(right, dtype=float)
    a = a - a.mean()
    b = b - b.mean()
    denom = float(np.sqrt(np.dot(a, a) * np.dot(b, b)))
    if denom == 0:
        return 0.0
    return float(np.dot(a, b) / denom)

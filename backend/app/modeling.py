"""Lab-supervised soft sensors for MFI and melt viscosity.

A ridge regression on the log of each lab property, using reactor-side
tags and lags. Torque is not an input: here it is a consequence of MFI.
"""

from __future__ import annotations

import math

import numpy as np
from sklearn.linear_model import Ridge
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from app.catalog import FEATURES, FEATURE_LABELS


def design_matrix(samples: list[dict]) -> np.ndarray:
    h2 = np.array([row["h2_ppm"] for row in samples], dtype=float)
    temp = np.array([row["temp_c"] for row in samples], dtype=float)
    columns = {
        "log10_h2": np.log10(np.maximum(h2, 1.0)),
        "h2_ppm": h2,
        "h2_lag30": _lag(h2, 6),
        "h2_lag60": _lag(h2, 12),
        "h2_delta30": h2 - _lag(h2, 6),
        "h2_sp": np.array([row["h2_sp"] for row in samples], dtype=float),
        "temp_c": temp,
        "temp_lag30": _lag(temp, 6),
        "pressure_bar": np.array([row["pressure_bar"] for row in samples], dtype=float),
        "donor_ratio": np.array([row["donor_ratio"] for row in samples], dtype=float),
        "production_tph": np.array([row["production_tph"] for row in samples], dtype=float),
        "catalyst_kg_h": np.array([row["catalyst_kg_h"] for row in samples], dtype=float),
        "slurry_density": np.array([row["slurry_density"] for row in samples], dtype=float),
        "purge_tph": np.array([row["purge_tph"] for row in samples], dtype=float),
        "c3_tph": np.array([row["c3_tph"] for row in samples], dtype=float),
        "hours_on_grade": np.array([row["hours_on_grade"] for row in samples], dtype=float),
    }
    return np.column_stack([columns[name] for name in FEATURES])


def train_and_predict(samples: list[dict], labs: list[dict]) -> dict:
    by_ts = {row["ts"]: index for index, row in enumerate(samples)}
    matrix = design_matrix(samples)
    paired = [lab for lab in labs if lab["sample_ts"] in by_ts]
    indexes = np.array([by_ts[lab["sample_ts"]] for lab in paired])
    y_mfi = np.log10(np.array([lab["mfi"] for lab in paired], dtype=float))
    y_visc = np.log10(np.array([lab["viscosity"] for lab in paired], dtype=float))
    cut = int(len(paired) * 0.70)
    if cut < 30 or len(paired) - cut < 20:
        raise RuntimeError("not enough lab samples for a temporal split")

    mfi_model = _model()
    visc_model = _model()
    mfi_model.fit(matrix[indexes[:cut]], y_mfi[:cut])
    visc_model.fit(matrix[indexes[:cut]], y_visc[:cut])

    pred_mfi = 10 ** mfi_model.predict(matrix)
    pred_visc = 10 ** visc_model.predict(matrix)
    for row, mfi, visc in zip(samples, pred_mfi, pred_visc):
        row["mfi_pred"] = float(mfi)
        row["visc_pred"] = float(visc)

    train_pred = pred_mfi[indexes[:cut]]
    train_actual = 10 ** y_mfi[:cut]
    sigma = float(np.std(np.log(train_pred) - np.log(train_actual), ddof=1))

    for lab, group in zip(paired, ["train"] * cut + ["test"] * (len(paired) - cut)):
        lab["split"] = group

    coefficients = np.abs(mfi_model.named_steps["ridge"].coef_)
    coefficients = coefficients / max(float(coefficients.sum()), 1e-9)
    importances = [
        {
            "key": name,
            "label": FEATURE_LABELS[name],
            "value": float(score),
        }
        for name, score in sorted(zip(FEATURES, coefficients), key=lambda item: item[1], reverse=True)
    ]
    return {
        "bundle": {
            "features": FEATURES,
            "mfi": mfi_model,
            "viscosity": visc_model,
            "sigma_log_mfi": sigma,
        },
        "importances": importances,
        "sigma_log_mfi": sigma,
        "train_end_ts": paired[cut - 1]["sample_ts"],
        "n_train": cut,
        "n_test": len(paired) - cut,
    }


def _model() -> Pipeline:
    return Pipeline(
        [
            ("scale", StandardScaler()),
            ("ridge", Ridge(alpha=1.0)),
        ]
    )


def _lag(values: np.ndarray, steps: int) -> np.ndarray:
    out = np.empty_like(values)
    out[:steps] = values[0]
    out[steps:] = values[:-steps]
    return out


def mape(actual, predicted) -> float:
    actual = np.asarray(actual, dtype=float)
    predicted = np.asarray(predicted, dtype=float)
    return float(np.mean(np.abs(predicted - actual) / np.clip(np.abs(actual), 1e-6, None)))


def r2_score(actual, predicted) -> float:
    actual = np.asarray(actual, dtype=float)
    predicted = np.asarray(predicted, dtype=float)
    ss_res = float(np.sum((actual - predicted) ** 2))
    ss_tot = float(np.sum((actual - actual.mean()) ** 2))
    if ss_tot == 0:
        return 0.0
    return 1 - ss_res / ss_tot


def interval_coverage(actual, predicted, sigma_log: float) -> float:
    actual = np.asarray(actual, dtype=float)
    predicted = np.asarray(predicted, dtype=float)
    if sigma_log <= 0:
        return 0.0
    low = predicted * math.exp(-2 * sigma_log)
    high = predicted * math.exp(2 * sigma_log)
    return float(np.mean((actual >= low) & (actual <= high)))

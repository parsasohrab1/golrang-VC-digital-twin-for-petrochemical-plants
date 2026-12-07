"""Empirical steady-state twin of the PP loop reactor.

Hydrogen (chain transfer), temperature, donor, and an unmeasured impurity
set the instantaneous melt flow index. The simulator adds residence-time
lag around this steady state. Scenario analysis uses the same equations,
so what-if results stay consistent with the relevant environment.
"""

from __future__ import annotations

import math

from app.catalog import GRADES

LOG_A = -0.62
H2_B = 0.74
TEMP_C = 0.011
IMP_D = 0.22
DONOR_E = -0.12


def log10_mfi(h2_ppm: float, temp_c: float, donor: float, impurity: float) -> float:
    h2 = max(float(h2_ppm), 1.0)
    return (
        LOG_A
        + H2_B * math.log10(h2)
        + TEMP_C * (float(temp_c) - 70.0)
        + IMP_D * float(impurity)
        + DONOR_E * (float(donor) - 1.0)
    )


def steady_mfi(h2_ppm: float, temp_c: float, donor: float, impurity: float) -> float:
    return float(10 ** log10_mfi(h2_ppm, temp_c, donor, impurity))


def hydrogen_for_mfi(mfi: float, temp_c: float, donor: float, impurity: float) -> float:
    log_mfi = math.log10(max(float(mfi), 0.2))
    log_h2 = (
        log_mfi
        - LOG_A
        - TEMP_C * (float(temp_c) - 70.0)
        - IMP_D * float(impurity)
        - DONOR_E * (float(donor) - 1.0)
    ) / H2_B
    return float(10 ** log_h2)


def estimate_impurity(mfi: float, h2_ppm: float, temp_c: float, donor: float) -> float:
    log_mfi = math.log10(max(float(mfi), 0.2))
    impurity = (
        log_mfi
        - LOG_A
        - H2_B * math.log10(max(float(h2_ppm), 1.0))
        - TEMP_C * (float(temp_c) - 70.0)
        - DONOR_E * (float(donor) - 1.0)
    ) / IMP_D
    return float(min(1.5, max(-0.8, impurity)))


def viscosity_from_mfi(mfi: float) -> float:
    return float(1700.0 * (max(float(mfi), 0.2) ** -0.62))


def nominal_h2(grade_code: str) -> float:
    grade = GRADES[grade_code]
    return hydrogen_for_mfi(grade["mfi"], grade["temp_sp"], 1.0, 0.0)


def in_spec(mfi: float, low: float, high: float) -> bool:
    return low <= float(mfi) <= high

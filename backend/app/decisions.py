"""Decision support. Recommendations are read-only; nothing is written to a DCS."""

from __future__ import annotations

from app.process_model import estimate_impurity, hydrogen_for_mfi, steady_mfi, viscosity_from_mfi


FOULING_WATCH = 0.16
FOULING_LIMIT = 0.22
ACTIVITY_WATCH = 0.90


def alerts(row: dict, lab: dict | None) -> list[dict]:
    items: list[dict] = []
    mfi = row["mfi_pred"]
    if mfi < row["mfi_min"] or mfi > row["mfi_max"]:
        items.append(
            {
                "id": "offspec",
                "severity": "critical",
                "title": "کیفیت خارج از مشخصات",
                "detail": (
                    f"MFI حسگر نرم {mfi:.2f} بیرون باند {row['mfi_min']:.1f} تا {row['mfi_max']:.1f} "
                    f"برای {row['grade_code']} است."
                ),
            }
        )
    else:
        span = row["mfi_max"] - row["mfi_min"]
        if mfi < row["mfi_min"] + 0.15 * span or mfi > row["mfi_max"] - 0.15 * span:
            items.append(
                {
                    "id": "near-spec",
                    "severity": "warning",
                    "title": "نزدیک مرز مشخصات",
                    "detail": f"MFI حسگر نرم {mfi:.2f} به لبه باند {row['grade_code']} نزدیک شده است.",
                }
            )
    if row["phase"] == "transition":
        items.append(
            {
                "id": "transition",
                "severity": "info",
                "title": "تغییر گرید در جریان است",
                "detail": f"ست‌پوینت روی {row['grade_code']} است و هیدروژن هنوز در شیب تغییر است.",
            }
        )
    if row["fouling_index"] >= FOULING_LIMIT:
        items.append(
            {
                "id": "fouling-high",
                "severity": "critical",
                "title": "گرفتگی مبدل بالا است",
                "detail": f"شاخص گرفتگی {row['fouling_index']:.2f} به حد {FOULING_LIMIT:.2f} رسیده است.",
            }
        )
    elif row["fouling_index"] >= FOULING_WATCH:
        items.append(
            {
                "id": "fouling-watch",
                "severity": "warning",
                "title": "روند گرفتگی نیاز به مراقبت دارد",
                "detail": f"شاخص گرفتگی {row['fouling_index']:.2f} از آستانه مراقبت گذشته است.",
            }
        )
    if row["activity_index"] < 0.82:
        items.append(
            {
                "id": "activity-low",
                "severity": "critical",
                "title": "افت شدید فعالیت کاتالیست",
                "detail": f"شاخص فعالیت مؤثر {row['activity_index']:.2f} است.",
            }
        )
    elif row["activity_index"] < ACTIVITY_WATCH:
        items.append(
            {
                "id": "activity-watch",
                "severity": "warning",
                "title": "فعالیت کاتالیست پایین‌تر از مبنای ابتدای کمپین است",
                "detail": f"شاخص فعالیت مؤثر {row['activity_index']:.2f} است.",
            }
        )
    if row["quality_coverage"] < 0.95:
        items.append(
            {
                "id": "data-quality",
                "severity": "warning",
                "title": "کیفیت داده این لحظه کامل نیست",
                "detail": "حداقل یک تگ بد یا نامطمئن است. مقدار تعمیرشده را با روند сосед بسنجید.",
            }
        )
    if lab and lab.get("pending"):
        items.append(
            {
                "id": "lab-pending",
                "severity": "info",
                "title": "نتیجه آزمایشگاه هنوز نرسیده",
                "detail": f"نمونه ساعت {lab['sample_ts'][11:16]} گرفته شده و حدود {int(lab['eta_min'])} دقیقه تا ثبت نتیجه مانده است.",
            }
        )
    elif lab and lab.get("age_min", 0) > 180:
        items.append(
            {
                "id": "lab-stale",
                "severity": "warning",
                "title": "فاصله نمونه‌گیری آزمایشگاه زیاد است",
                "detail": "بیش از سه ساعت از آخرین نمونه‌ای که باید گرفته می‌شد گذشته است.",
            }
        )
    if not items:
        items.append(
            {
                "id": "steady-ok",
                "severity": "ok",
                "title": "وضعیت برای تصمیم لحظه‌ای پایدار است",
                "detail": "حسگر نرم داخل مشخصات است و هشدار فعالی دیده نمی‌شود.",
            }
        )
    return items


def recommendations(row: dict, fouling_slope: float) -> list[dict]:
    items: list[dict] = []
    target = row["mfi_target"]
    predicted = row["mfi_pred"]
    relative = (predicted - target) / target if target else 0.0
    if row["phase"] == "transition":
        items.append(
            {
                "id": "hold-ramp",
                "severity": "info",
                "title": "شیب هیدروژن را ناگهان عوض نکنید",
                "action": "تا پایان پنجره تغییر گرید، اصلاح‌های کوچک را نگه دارید و روند MFI را با حسگر نرم ببینید.",
                "impact": "مداخله تند وسط شیب، جرم خارج از مشخصات را بیشتر می‌کند.",
                "suggested_h2_ppm": None,
            }
        )
    elif abs(relative) > 0.08:
        impurity = estimate_impurity(predicted, row["h2_ppm"], row["temp_c"], row["donor_ratio"])
        desired = hydrogen_for_mfi(target, row["temp_c"], row["donor_ratio"], impurity)
        clamped = _clamp_move(row["h2_ppm"], desired)
        direction = "کاهش" if clamped < row["h2_ppm"] else "افزایش"
        items.append(
            {
                "id": "h2-trim",
                "severity": "warning",
                "title": f"{direction} ملایم هیدروژن",
                "action": (
                    f"ست‌پوینت هیدروژن را از {row['h2_ppm']:.0f} به حدود {clamped:.0f} ppm "
                    f"داخل یک گام حداکثر ۲۰ درصدی ببرید."
                ),
                "impact": (
                    f"هدف برگرداندن MFI به {target:.1f} است. اثر روی محصول حدود یک زمان اقامت "
                    "راکتور (نزدیک ۴۵ دقیقه) دیرتر دیده می‌شود. این عدد فرمان کنترل نیست."
                ),
                "suggested_h2_ppm": round(clamped, 1),
            }
        )
    if row["fouling_index"] >= FOULING_WATCH:
        hours = None
        if fouling_slope > 1e-5 and row["fouling_index"] < FOULING_LIMIT:
            hours = (FOULING_LIMIT - row["fouling_index"]) / fouling_slope
        when = f"با شیب فعلی حدود {hours:.0f} ساعت تا حد {FOULING_LIMIT:.2f} مانده است." if hours else "شیب اخیر به حد پاک‌سازی نزدیک است."
        items.append(
            {
                "id": "plan-clean",
                "severity": "warning",
                "title": "پنجره پاک‌سازی مبدل را در برنامه بگذارید",
                "action": "تولید را برای شست‌وشوی مبدل با برنامه‌ریزی شیفت هماهنگ کنید؛ از روی شاخص انرژی، نه از حدس.",
                "impact": when,
                "suggested_h2_ppm": None,
            }
        )
    if row["activity_index"] < ACTIVITY_WATCH:
        items.append(
            {
                "id": "catalyst-health",
                "severity": "warning",
                "title": "سلامت کاتالیست را بررسی کنید",
                "action": "روند خوراک سموم، دهنده و مایلج را ببینید. افزایش کاتالیست فقط داخل حد عملیاتی واحد مجاز است.",
                "impact": f"شاخص فعالیت مؤثر نسبت به روز اول کمپین {row['activity_index']:.0%} است.",
                "suggested_h2_ppm": None,
            }
        )
    if not items:
        items.append(
            {
                "id": "hold",
                "severity": "ok",
                "title": "مداخله‌ای پیشنهاد نمی‌شود",
                "action": "شرایط نزدیک هدف گرید است. پایش را ادامه دهید.",
                "impact": "حسگر نرم و مشاهده‌گرهای تجهیزات هشدار عملیاتی نداده‌اند.",
                "suggested_h2_ppm": None,
            }
        )
    return items


def run_scenario(current: dict, hydrogen_ppm: float, temperature_c: float, donor_ratio: float, impurity: float) -> dict:
    baseline_mfi = steady_mfi(current["h2_ppm"], current["temp_c"], current["donor_ratio"], impurity)
    scenario_mfi = steady_mfi(hydrogen_ppm, temperature_c, donor_ratio, impurity)
    baseline_visc = viscosity_from_mfi(baseline_mfi)
    scenario_visc = viscosity_from_mfi(scenario_mfi)
    low, high = current["mfi_min"], current["mfi_max"]
    return {
        "disclaimer": "نتیجه حالت پایدار دوقلو است، فرمان به DCS نیست، و حدود ۴۵ دقیقه زمان اقامت راکتور را در نظر نمی‌گیرد.",
        "writeback": False,
        "residence_min": 45,
        "impurity_hat": round(impurity, 4),
        "current_soft": {
            "mfi": round(current["mfi_pred"], 3),
            "viscosity": round(current["visc_pred"], 1),
        },
        "baseline": {
            "mfi": round(baseline_mfi, 3),
            "viscosity": round(baseline_visc, 1),
            "on_spec": low <= baseline_mfi <= high,
            "hydrogen_ppm": round(current["h2_ppm"], 1),
            "temperature_c": round(current["temp_c"], 2),
            "donor_ratio": round(current["donor_ratio"], 3),
        },
        "scenario": {
            "mfi": round(scenario_mfi, 3),
            "viscosity": round(scenario_visc, 1),
            "on_spec": low <= scenario_mfi <= high,
            "hydrogen_ppm": round(hydrogen_ppm, 1),
            "temperature_c": round(temperature_c, 2),
            "donor_ratio": round(donor_ratio, 3),
            "delta_mfi": round(scenario_mfi - baseline_mfi, 3),
            "delta_viscosity": round(scenario_visc - baseline_visc, 1),
        },
    }


def _clamp_move(current: float, desired: float) -> float:
    low = current * 0.8
    high = current * 1.2
    return float(min(high, max(low, desired)))

"""Plant, tag, and acceptance constants for the PP-1 relevant environment."""

from __future__ import annotations

STEP_MIN = 5
DURATION_H = 14 * 24
LAB_EVERY_MIN = 60
LAB_DELAY_MIN = 120
RAMP_H = 8
POLYMER_TAU_MIN = 45
CAMPAIGN_START = "2026-11-01T00:00:00Z"

# Acceptance bars for the TRL 5 relevant-environment gate. They are fixed
# before looking at a particular run; the seeded campaign must clear them.
CHECKS = [
    ("mfi_mape_test", 0.10, "max", "MAPE شاخص جریان مذاب روی بازه آزمون"),
    ("viscosity_mape_test", 0.12, "max", "MAPE گرانروی روی بازه آزمون"),
    ("mfi_r2_test", 0.90, "min", "R² حسگر نرم MFI"),
    ("interval_coverage", 0.70, "min", "سهم نمونه‌های آزمون داخل بازه ±۲σ"),
    ("fouling_correlation", 0.85, "min", "همبستگی مشاهده‌گر گرفتگی با حالت مرجع"),
    ("activity_correlation", 0.80, "min", "همبستگی شاخص فعالیت با حالت مرجع"),
    ("offspec_rel_error", 0.35, "max", "خطای نسبی تناژ خارج از مشخصات"),
    ("onspec_mae_min", 120.0, "max", "خطای زمان رسیدن به مشخصات (دقیقه)"),
    ("data_coverage", 0.98, "min", "پوشش دادهٔ سالم"),
]

GRADES = {
    "PP-H03": {
        "name": "رافیا",
        "mfi": 3.0,
        "min": 2.5,
        "max": 3.6,
        "temp_sp": 69.6,
        "use": "نوار و کیسه",
    },
    "PP-H12": {
        "name": "تزریقی",
        "mfi": 12.0,
        "min": 10.0,
        "max": 14.0,
        "temp_sp": 70.2,
        "use": "قطعات تزریقی",
    },
    "PP-H25": {
        "name": "الیاف",
        "mfi": 25.0,
        "min": 21.0,
        "max": 29.0,
        "temp_sp": 70.8,
        "use": "الیاف نساجی",
    },
}

# Hour from campaign start at which the grade setpoint changes.
SCHEDULE = [
    (0, "PP-H03"),
    (72, "PP-H12"),
    (168, "PP-H25"),
    (260, "PP-H03"),
]

PLANT = {
    "id": "PP-1",
    "name": "خط پلی‌پروپیلن PP-1",
    "site": "محیط معتبر شبیه‌سازی‌شده",
    "process": "پلیمریزاسیون توده‌ای در راکتور لوپ",
    "product": "پلی‌پروپیلن هموپلیمر",
    "company": "پتروپالاتوس",
    "product_name": "REASON",
}

# Connection-layer contract. A site OPC-UA adapter should expose these node ids.
TAG_CATALOG = [
    {"key": "h2_ppm", "label": "هیدروژن راکتور", "unit": "ppm", "node_id": "ns=2;s=PP1.Loop.H2", "quality_key": "q_h2"},
    {"key": "h2_sp", "label": "ست‌پوینت هیدروژن", "unit": "ppm", "node_id": "ns=2;s=PP1.Loop.H2_SP", "quality_key": None},
    {"key": "temp_c", "label": "دمای راکتور", "unit": "°C", "node_id": "ns=2;s=PP1.Loop.T", "quality_key": "q_temp"},
    {"key": "pressure_bar", "label": "فشار راکتور", "unit": "bar", "node_id": "ns=2;s=PP1.Loop.P", "quality_key": None},
    {"key": "c3_tph", "label": "خوراک پروپیلن", "unit": "t/h", "node_id": "ns=2;s=PP1.Feed.C3", "quality_key": None},
    {"key": "catalyst_kg_h", "label": "خوراک کاتالیست", "unit": "kg/h", "node_id": "ns=2;s=PP1.Feed.Catalyst", "quality_key": None},
    {"key": "donor_ratio", "label": "نسبت دهنده", "unit": "—", "node_id": "ns=2;s=PP1.Feed.Donor", "quality_key": None},
    {"key": "purge_tph", "label": "خوراک تخلیه", "unit": "t/h", "node_id": "ns=2;s=PP1.Loop.Purge", "quality_key": None},
    {"key": "production_tph", "label": "نرخ تولید", "unit": "t/h", "node_id": "ns=2;s=PP1.Loop.Production", "quality_key": None},
    {"key": "slurry_density", "label": "دانسیته دوغاب", "unit": "kg/m³", "node_id": "ns=2;s=PP1.Loop.Density", "quality_key": "q_density"},
    {"key": "cw_dt", "label": "اختلاف دمای آب خنک‌کن", "unit": "°C", "node_id": "ns=2;s=PP1.HX.CoolingDeltaT", "quality_key": None},
    {"key": "extruder_temp", "label": "دمای مذاب اکسترودر", "unit": "°C", "node_id": "ns=2;s=PP1.Extruder.MeltT", "quality_key": None},
    {"key": "extruder_torque", "label": "گشتاور اکسترودر", "unit": "%", "node_id": "ns=2;s=PP1.Extruder.Torque", "quality_key": None},
]

MONITORED_TAGS = [
    "h2_ppm",
    "temp_c",
    "pressure_bar",
    "donor_ratio",
    "production_tph",
    "catalyst_kg_h",
    "slurry_density",
    "extruder_temp",
    "extruder_torque",
    "cw_dt",
    "purge_tph",
    "c3_tph",
]

TAG_RANGES = {
    "h2_ppm": (5.0, 2000.0),
    "temp_c": (60.0, 85.0),
    "pressure_bar": (20.0, 45.0),
    "donor_ratio": (0.5, 1.5),
    "production_tph": (2.0, 16.0),
    "catalyst_kg_h": (0.05, 1.2),
    "slurry_density": (400.0, 700.0),
    "extruder_temp": (180.0, 280.0),
    "extruder_torque": (10.0, 140.0),
    "cw_dt": (1.0, 30.0),
    "purge_tph": (0.05, 6.0),
    "c3_tph": (2.0, 18.0),
}

# Reactor-side causes of melt flow. Downstream torque and slow inventory
# tags are left out so the sensor cannot latch onto a time trend.
FEATURES = [
    "log10_h2",
    "h2_lag30",
    "h2_lag60",
    "h2_delta30",
    "h2_sp",
    "temp_c",
    "temp_lag30",
    "donor_ratio",
    "purge_tph",
    "pressure_bar",
]

FEATURE_LABELS = {
    "log10_h2": "لگاریتم هیدروژن",
    "h2_ppm": "هیدروژن",
    "h2_lag30": "هیدروژن ۳۰ دقیقه قبل",
    "h2_lag60": "هیدروژن ۶۰ دقیقه قبل",
    "h2_delta30": "تغییر هیدروژن در ۳۰ دقیقه",
    "h2_sp": "ست‌پوینت هیدروژن",
    "temp_c": "دما",
    "temp_lag30": "دما ۳۰ دقیقه قبل",
    "pressure_bar": "فشار",
    "donor_ratio": "نسبت دهنده",
    "production_tph": "نرخ تولید",
    "catalyst_kg_h": "خوراک کاتالیست",
    "slurry_density": "دانسیته دوغاب",
    "purge_tph": "تخلیه",
    "c3_tph": "خوراک پروپیلن",
    "hours_on_grade": "ساعت از تغییر گرید",
}

DEMO_USERS = {
    "operator": {"password": "operator", "role": "operator", "name": "اپراتور شیفت"},
    "engineer": {"password": "engineer", "role": "engineer", "name": "مهندس فرآیند"},
    "manager": {"password": "manager", "role": "manager", "name": "مدیر تولید"},
}

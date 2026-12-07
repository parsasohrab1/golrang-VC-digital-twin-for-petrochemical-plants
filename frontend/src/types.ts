export type Role = "operator" | "engineer" | "manager";

export type User = { username: string; name: string; role: Role };

export type Meta = {
  plant: {
    id: string;
    name: string;
    site: string;
    process: string;
    product: string;
    company: string;
    product_name: string;
  };
  start: string;
  end: string;
  step_min: number;
  duration_h: number;
  lab_delay_min: number;
  trl: number;
  accepted: boolean;
  environment: string;
};

export type Severity = "critical" | "warning" | "info" | "ok";

export type Alert = { id: string; severity: Severity; title: string; detail: string };

export type Recommendation = {
  id: string;
  severity: Severity;
  title: string;
  action: string;
  impact: string;
  suggested_h2_ppm: number | null;
};

export type Current = {
  ts: string;
  grade_code: string;
  grade_name: string;
  phase: string;
  mfi_pred: number;
  visc_pred: number;
  mfi_target: number;
  mfi_min: number;
  mfi_max: number;
  on_spec: boolean;
  h2_ppm: number;
  h2_sp: number;
  temp_c: number;
  pressure_bar: number;
  production_tph: number;
  catalyst_kg_h: number;
  donor_ratio: number;
  fouling_index: number;
  activity_index: number;
  quality_coverage: number;
  hours_on_grade: number;
};

export type LabView = {
  pending: boolean;
  eta_min: number | null;
  age_min: number | null;
  sample_ts: string;
  available_ts: string;
  result_mfi: number | null;
  result_viscosity: number | null;
  result_ts: string | null;
};

export type TrendPoint = {
  t: number;
  ts: string;
  mfi_pred?: number;
  mfi_min?: number;
  mfi_max?: number;
  mfi_target?: number;
  h2_ppm?: number;
  production_tph?: number;
  temp_c?: number;
  visc_pred?: number;
  fouling_index?: number;
  activity_index?: number;
  extruder_torque?: number;
  cw_dt?: number;
  catalyst_kg_h?: number;
};

export type LabPoint = { t: number; ts: string; mfi: number; viscosity?: number };

export type ConsolePayload = {
  as_of: string;
  start: string;
  end: string;
  current: Current;
  lab: LabView | null;
  kpis: { id: string; label: string; value: number; unit: string }[];
  alerts: Alert[];
  recommendations: Recommendation[];
  trend: TrendPoint[];
  labs: LabPoint[];
};

export type TwinPayload = {
  as_of: string;
  current: Current;
  nodes: { key: string; label: string; unit: string; node_id: string; value: number; quality: string }[];
  events: { ts: string; tag: string; kind: string; action: string }[];
  units: { id: string; title: string; status: string; lines: { label: string; value: number; unit: string }[] }[];
};

export type QualityPayload = {
  as_of: string;
  current: Current;
  trend: TrendPoint[];
  labs: LabPoint[];
  window_mape: { mfi: number; viscosity: number; n: number } | null;
};

export type Transition = {
  grade_from: string;
  grade_from_name: string;
  grade_to: string;
  grade_to_name: string;
  start_ts: string;
  onspec_ts: string | null;
  onspec_ts_pred: string | null;
  duration_min: number | null;
  duration_min_pred: number | null;
  offspec_ton: number;
  offspec_ton_pred: number;
  target: number;
  mfi_min: number;
  mfi_max: number;
};

export type GradesPayload = {
  as_of: string;
  transitions: Transition[];
  totals: { count: number; offspec_ton_pred: number; offspec_ton_reference: number };
};

export type ConditionPayload = {
  as_of: string;
  fouling_index: number;
  activity_index: number;
  extruder_torque: number;
  cw_dt: number;
  catalyst_kg_h: number;
  hours_to_fouling_limit: number | null;
  slope_per_hour: number;
  trend: TrendPoint[];
};

export type Check = {
  key: string;
  label: string;
  value: number;
  bound: number;
  mode: "max" | "min";
  passed: boolean;
};

export type ValidationPayload = {
  report: {
    trl: number;
    trl_label: string;
    accepted: boolean;
    environment: string;
    method: string;
    limitations: string[];
    metrics: Record<string, number | string>;
    checks: Check[];
    importances: { key: string; label: string; value: number }[];
    faults: { missing: number; outlier: number; frozen: number };
    model: string;
    lab_delay_min: number;
    duration_h: number;
  };
  residuals: { ts: string; mfi: number; mfi_pred: number; residual: number; viscosity: number; visc_pred: number }[];
  reference: { ts: string; fouling_index: number; fouling_true: number; activity_index: number; activity_true: number }[];
};

export type ScenarioResult = {
  as_of: string;
  grade_code: string;
  disclaimer: string;
  writeback: boolean;
  residence_min: number;
  impurity_hat: number;
  current_soft: { mfi: number; viscosity: number };
  baseline: { mfi: number; viscosity: number; on_spec: boolean; hydrogen_ppm: number; temperature_c: number; donor_ratio: number };
  scenario: {
    mfi: number;
    viscosity: number;
    on_spec: boolean;
    hydrogen_ppm: number;
    temperature_c: number;
    donor_ratio: number;
    delta_mfi: number;
    delta_viscosity: number;
  };
};

import { Trend } from "../components/Charts";
import { useQuery } from "../context";
import { num, pct } from "../format";
import type { ValidationPayload } from "../types";

export function Validation() {
  const { data, error } = useQuery<ValidationPayload>("/api/validation");
  if (error) return <p className="error">{error}</p>;
  if (!data) return <p className="note">در حال جمع کردن شواهد…</p>;
  const report = data.report;
  const maxImportance = Math.max(...report.importances.map((item) => item.value), 0.01);
  const residuals = data.residuals.map((row, index) => ({ ...row, t: index }));
  const reference = data.reference.map((row, index) => ({ ...row, t: index }));
  return (
    <>
      <header className="page-head">
        <div>
          <div className="kicker">۰۷ / اعتبارسنجی TRL 5</div>
          <h1>{report.accepted ? "دروازه محیط مرتبط پاس شده است" : "دروازه هنوز پاس نشده"}</h1>
          <p>{report.environment}</p>
        </div>
        <span className={`pill ${report.accepted ? "ok" : "critical"}`}>TRL {report.trl}</span>
      </header>
      <section className="grid two">
        <article className="card">
          <h2>سنجه‌ها در برابر آستانه ثابت</h2>
          {report.checks.map((check) => (
            <div key={check.key} className="check">
              <span>{check.label}</span>
              <strong className={check.passed ? "good" : "bad"}>
                <span className="num">{formatCheck(check.value, check.key)}</span>
                {" · "}
                {check.passed ? "پاس" : "رد"}
              </strong>
            </div>
          ))}
        </article>
        <article className="card">
          <h2>وزن ویژگی‌های حسگر MFI</h2>
          <div className="bars">
            {report.importances.slice(0, 8).map((item) => (
              <div key={item.key} className="bar">
                <span>{item.label}</span>
                <i><span style={{ width: `${(item.value / maxImportance) * 100}%` }} /></i>
                <em className="num">{pct(item.value, 0)}</em>
              </div>
            ))}
          </div>
          <p className="note">{report.method}</p>
        </article>
      </section>
      <article className="card">
        <h2>باقی‌مانده MFI روی بازه آزمون</h2>
        <Trend data={residuals} lines={[{ key: "residual", name: "پیش‌بینی منهای آزمایشگاه", color: "#f0b45a" }]} />
      </article>
      <article className="card">
        <h2>مشاهده‌گر در برابر حالت مرجع محیط</h2>
        <Trend
          data={reference}
          lines={[
            { key: "fouling_index", name: "گرفتگی مشاهده‌شده", color: "#f0b45a" },
            { key: "fouling_true", name: "گرفتگی مرجع", color: "#8ec9ff", dash: "4 4" },
          ]}
        />
      </article>
      <article className="card">
        <h2>آنچه این سطح هنوز نیست</h2>
        <ul className="note">
          {report.limitations.map((item) => <li key={item}>{item}</li>)}
        </ul>
        <p className="note">مدل {report.model}. خطای داده‌های تزریق‌شده: {report.faults.missing} غایب، {report.faults.outlier} پرت، {report.faults.frozen} ثابت. نمونه‌های آزمون: {num(Number(report.metrics.n_test), 0)}.</p>
      </article>
    </>
  );
}

function formatCheck(value: number, key: string) {
  if (key.includes("mape") || key.includes("coverage") || key.includes("error") && key !== "onspec_mae_min") return pct(value);
  if (key.includes("correlation") || key.includes("r2")) return num(value, 3);
  if (key === "onspec_mae_min") return `${num(value, 0)} min`;
  return num(value, 3);
}

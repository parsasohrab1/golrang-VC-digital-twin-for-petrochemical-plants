import { Trend } from "../components/Charts";
import { usePlant, useQuery } from "../context";
import { num, pct, tehran } from "../format";
import type { ConsolePayload } from "../types";

export function Dashboard() {
  const { asOf, hours } = usePlant();
  const { data, error } = useQuery<ConsolePayload>(asOf ? `/api/console?as_of=${encodeURIComponent(asOf)}&hours=${hours}` : null);
  if (error) return <p className="error">{error}</p>;
  if (!data) return <p className="note">در حال خواندن وضعیت خط…</p>;
  const current = data.current;
  return (
    <>
      <header className="page-head">
        <div>
          <div className="kicker">۰۱ / نمای تصمیم</div>
          <h1>
            {current.grade_code} · {current.grade_name}
          </h1>
          <p>{current.phase === "transition" ? "پنجره تغییر گرید" : "تولید پایدار"} · حسگر نرم جایگزین انتظار آزمایشگاه است، نه جایگزین خود آزمایشگاه.</p>
        </div>
        <span className={`pill ${current.on_spec ? "ok" : "critical"}`}>{current.on_spec ? "داخل مشخصات" : "خارج از مشخصات"}</span>
      </header>
      <section className="grid kpis">
        {data.kpis.map((kpi) => (
          <article key={kpi.id} className="card kpi">
            <div className="label">{kpi.label}</div>
            <div className="value num">{num(kpi.value, kpi.id === "activity" || kpi.id === "fouling" ? 2 : 1)}</div>
            <div className="unit">{kpi.unit}</div>
          </article>
        ))}
      </section>
      <section className="grid two">
        <article className="card">
          <h2>MFI در برابر باند گرید</h2>
          <Trend
            data={data.trend}
            lines={[
              { key: "mfi_pred", name: "حسگر نرم", color: "#3ee0c5" },
              { key: "mfi_target", name: "هدف", color: "#8ec9ff", dash: "4 4" },
              { key: "mfi_min", name: "کف مشخصات", color: "rgba(232,243,244,0.35)", dash: "2 4" },
              { key: "mfi_max", name: "سقف مشخصات", color: "rgba(232,243,244,0.35)", dash: "2 4" },
            ]}
            scatters={[{ data: data.labs, name: "آزمایشگاه", color: "#f0b45a", y: "mfi" }]}
          />
        </article>
        <div className="stack">
          <article className="card">
            <h2>هشدارها</h2>
            <div className="stack">
              {data.alerts.map((alert) => (
                <div key={alert.id} className="alert">
                  <strong className={alert.severity}>{alert.title}</strong>
                  <span className="note">{alert.detail}</span>
                </div>
              ))}
            </div>
          </article>
          <article className="card">
            <h2>پیشنهاد عملیاتی</h2>
            {data.recommendations.map((item) => (
              <div key={item.id} className="rec">
                <strong>{item.title}</strong>
                <p className="note">{item.action}</p>
                <p className="note">{item.impact}</p>
              </div>
            ))}
          </article>
          {data.lab && (
            <article className="card">
              <h2>آزمایشگاه</h2>
              <p className="note">
                آخرین نتیجه ثبت‌شده: <span className="num">{num(data.lab.result_mfi, 2)}</span>
                {data.lab.result_ts ? ` · نمونه ${tehran(data.lab.result_ts)}` : ""}
              </p>
              {data.lab.pending && <p className="note">یک نمونه در راه است و حدود {Math.round(data.lab.eta_min ?? 0)} دقیقه تا ثبت نتیجه مانده.</p>}
              <p className="note">پوشش داده این لحظه {pct(current.quality_coverage)}</p>
            </article>
          )}
        </div>
      </section>
    </>
  );
}

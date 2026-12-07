import { Trend } from "../components/Charts";
import { usePlant, useQuery } from "../context";
import { num, pct } from "../format";
import type { QualityPayload } from "../types";

export function Quality() {
  const { asOf, hours } = usePlant();
  const { data, error } = useQuery<QualityPayload>(asOf ? `/api/quality?as_of=${encodeURIComponent(asOf)}&hours=${hours}` : null);
  if (error) return <p className="error">{error}</p>;
  if (!data) return <p className="note">در حال هم‌تراز کردن آزمایشگاه و حسگر…</p>;
  return (
    <>
      <header className="page-head">
        <div>
          <div className="kicker">۰۳ / حسگر نرم</div>
          <h1>MFI و گرانروی، پیش از برگشت آزمایشگاه</h1>
          <p>
            آزمایشگاه حدود دو ساعت دیرتر ثبت می‌شود. نقطه‌های نارنجی فقط نتیجه‌هایی هستند که تا این لحظه به دست شیفت رسیده‌اند.
            {data.window_mape ? ` خطای این پنجره: MFI ${pct(data.window_mape.mfi)} روی ${data.window_mape.n} نمونه.` : ""}
          </p>
        </div>
        <span className="pill info">هدف {num(data.current.mfi_target, 1)}</span>
      </header>
      <article className="card">
        <h2>شاخص جریان مذاب</h2>
        <Trend
          data={data.trend}
          lines={[
            { key: "mfi_pred", name: "حسگر نرم", color: "#3ee0c5" },
            { key: "mfi_min", name: "کف", color: "rgba(232,243,244,0.35)", dash: "2 4" },
            { key: "mfi_max", name: "سقف", color: "rgba(232,243,244,0.35)", dash: "2 4" },
          ]}
          scatters={[{ data: data.labs, name: "آزمایشگاه", color: "#f0b45a", y: "mfi" }]}
        />
      </article>
      <article className="card">
        <h2>گرانروی مذاب</h2>
        <Trend
          data={data.trend}
          lines={[{ key: "visc_pred", name: "حسگر نرم", color: "#8ec9ff" }]}
          scatters={[{ data: data.labs, name: "آزمایشگاه", color: "#f0b45a", y: "viscosity" }]}
        />
      </article>
    </>
  );
}

import { Trend } from "../components/Charts";
import { usePlant, useQuery } from "../context";
import { num } from "../format";
import type { ConditionPayload } from "../types";

export function Condition() {
  const { asOf, hours } = usePlant();
  const { data, error } = useQuery<ConditionPayload>(asOf ? `/api/condition?as_of=${encodeURIComponent(asOf)}&hours=${hours}` : null);
  if (error) return <p className="error">{error}</p>;
  if (!data) return <p className="note">در حال محاسبه مشاهده‌گرها…</p>;
  return (
    <>
      <header className="page-head">
        <div>
          <div className="kicker">۰۵ / کاتالیست و گرفتگی</div>
          <h1>سلامت تجهیز، از روی همان تگ‌های موجود</h1>
          <p>شاخص گرفتگی از اختلاف دمای آب خنک‌کن و نرخ تولید ساخته می‌شود. فعالیت مؤثر، تولید به ازای کاتالیست نسبت به روز اول کمپین است.</p>
        </div>
      </header>
      <section className="grid cards-3">
        <article className="card kpi">
          <div className="label">شاخص گرفتگی</div>
          <div className="value num">{num(data.fouling_index, 3)}</div>
          <div className="unit">{data.hours_to_fouling_limit ? `حدود ${Math.round(data.hours_to_fouling_limit)} ساعت تا حد ۰٫۲۲` : "زیر حد مراقبت یا بدون شیب صعودی"}</div>
        </article>
        <article className="card kpi">
          <div className="label">فعالیت مؤثر</div>
          <div className="value num">{num(data.activity_index, 2)}</div>
          <div className="unit">خوراک کاتالیست {num(data.catalyst_kg_h, 3)} kg/h</div>
        </article>
        <article className="card kpi">
          <div className="label">گشتاور اکسترودر</div>
          <div className="value num">{num(data.extruder_torque, 1)}</div>
          <div className="unit">ΔT آب {num(data.cw_dt, 1)} °C</div>
        </article>
      </section>
      <article className="card">
        <h2>روند</h2>
        <Trend
          data={data.trend}
          lines={[
            { key: "fouling_index", name: "گرفتگی", color: "#f0b45a" },
            { key: "activity_index", name: "فعالیت", color: "#3ee0c5" },
          ]}
        />
      </article>
    </>
  );
}

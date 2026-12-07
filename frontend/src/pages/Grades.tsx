import { usePlant, useQuery } from "../context";
import { num, tehran } from "../format";
import type { GradesPayload } from "../types";

export function Grades() {
  const { asOf } = usePlant();
  const { data, error } = useQuery<GradesPayload>(asOf ? `/api/grades?as_of=${encodeURIComponent(asOf)}` : null);
  if (error) return <p className="error">{error}</p>;
  if (!data) return <p className="note">در حال بازسازی تغییر گریدها…</p>;
  return (
    <>
      <header className="page-head">
        <div>
          <div className="kicker">۰۴ / تغییر گرید</div>
          <h1>زمان رسیدن به مشخصات و جرم خارج از باند</h1>
          <p>ستون تخمین از حسگر نرم است. ستون مرجع از حالت پنهان محیط معتبر است و در خط واقعی وجود ندارد؛ این‌جا فقط برای سنجش همان محیط آمده.</p>
        </div>
      </header>
      <section className="grid cards-3">
        <article className="card kpi"><div className="label">تعداد گذار</div><div className="value num">{data.totals.count}</div></article>
        <article className="card kpi"><div className="label">تناژ خارج از مشخصات، تخمین</div><div className="value num">{num(data.totals.offspec_ton_pred, 1)}</div><div className="unit">تن</div></article>
        <article className="card kpi"><div className="label">همان تناژ در مرجع محیط</div><div className="value num">{num(data.totals.offspec_ton_reference, 1)}</div><div className="unit">تن</div></article>
      </section>
      <article className="card">
        <table>
          <thead>
            <tr>
              <th>از</th>
              <th>به</th>
              <th>شروع</th>
              <th>دقیقه تا مشخصات، تخمین</th>
              <th>مرجع</th>
              <th>تن خارج، تخمین</th>
              <th>مرجع</th>
            </tr>
          </thead>
          <tbody>
            {data.transitions.map((item) => (
              <tr key={item.start_ts}>
                <td>{item.grade_from_name}</td>
                <td>{item.grade_to} · {item.grade_to_name}</td>
                <td>{tehran(item.start_ts)}</td>
                <td className="num">{item.duration_min_pred ?? "—"}</td>
                <td className="num">{item.duration_min ?? "—"}</td>
                <td className="num">{num(item.offspec_ton_pred, 1)}</td>
                <td className="num">{num(item.offspec_ton, 1)}</td>
              </tr>
            ))}
          </tbody>
        </table>
        {data.transitions.length === 0 && <p className="note">تا این لحظه ست‌پوینت گرید عوض نشده است.</p>}
      </article>
    </>
  );
}

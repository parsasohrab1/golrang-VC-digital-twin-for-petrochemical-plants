import { Mimic } from "../components/Mimic";
import { usePlant, useQuery } from "../context";
import { num, tehran } from "../format";
import type { TwinPayload } from "../types";

const KIND: Record<string, string> = { missing: "داده غایب", outlier: "داده پرت", frozen: "سیگنال ثابت" };

export function Twin() {
  const { asOf } = usePlant();
  const { data, error } = useQuery<TwinPayload>(asOf ? `/api/twin?as_of=${encodeURIComponent(asOf)}` : null);
  if (error) return <p className="error">{error}</p>;
  if (!data) return <p className="note">در حال چیدن نقشه خط…</p>;
  return (
    <>
      <header className="page-head">
        <div>
          <div className="kicker">۰۲ / دوقلوی خط</div>
          <h1>وضعیت واحدها</h1>
          <p>هر مقدار از قرارداد تگ OPC-UA خط PP-1 می‌آید. کیفیت بد یعنی مقدار تعمیر شده و نباید کورکورانه استفاده شود.</p>
        </div>
      </header>
      <Mimic units={data.units} />
      <section className="grid two">
        <article className="card">
          <h2>کاتالوگ تگ</h2>
          <table>
            <thead>
              <tr>
                <th>تگ</th>
                <th>نود</th>
                <th>مقدار</th>
                <th>کیفیت</th>
              </tr>
            </thead>
            <tbody>
              {data.nodes.map((node) => (
                <tr key={node.key}>
                  <td>{node.label}</td>
                  <td className="num">{node.node_id}</td>
                  <td className="num">{num(node.value, 2)} {node.unit}</td>
                  <td className={node.quality}>{node.quality === "good" ? "خوب" : node.quality === "bad" ? "بد" : "نامطمئن"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </article>
        <article className="card">
          <h2>رویدادهای کیفیت داده</h2>
          <div className="stack">
            {data.events.map((event) => (
              <div key={`${event.ts}-${event.kind}`} className="alert">
                <strong>{KIND[event.kind] ?? event.kind} · {event.tag}</strong>
                <span className="note">{tehran(event.ts)} — {event.action}</span>
              </div>
            ))}
            {data.events.length === 0 && <p className="note">تا این لحظه خطای ثبت‌شده‌ای نیست.</p>}
          </div>
        </article>
      </section>
    </>
  );
}

import { useEffect, useState } from "react";
import { api } from "../api";
import { usePlant, useQuery } from "../context";
import { num } from "../format";
import type { ConsolePayload, ScenarioResult } from "../types";

export function Scenario() {
  const { asOf } = usePlant();
  const { data } = useQuery<ConsolePayload>(asOf ? `/api/console?as_of=${encodeURIComponent(asOf)}&hours=12` : null);
  const current = data?.current;
  const [hydrogen, setHydrogen] = useState(200);
  const [temperature, setTemperature] = useState(70);
  const [donor, setDonor] = useState(1);
  const [result, setResult] = useState<ScenarioResult | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    if (!current) return;
    setHydrogen(Number(current.h2_ppm.toFixed(1)));
    setTemperature(Number(current.temp_c.toFixed(2)));
    setDonor(Number(current.donor_ratio.toFixed(3)));
    setResult(null);
  }, [current?.grade_code]);

  async function run() {
    setError("");
    try {
      const body = await api<ScenarioResult>("/api/scenarios", {
        method: "POST",
        body: JSON.stringify({ as_of: asOf, hydrogen_ppm: hydrogen, temperature_c: temperature, donor_ratio: donor }),
      });
      setResult(body);
    } catch (err) {
      setError(err instanceof Error ? err.message : "سناریو اجرا نشد");
    }
  }

  return (
    <>
      <header className="page-head">
        <div>
          <div className="kicker">۰۶ / آزمایش سناریو</div>
          <h1>اگر هیدروژن یا دما را عوض کنیم چه می‌شود؟</h1>
          <p>محاسبه روی حالت پایدار دوقلو است. حدود ۴۵ دقیقه طول می‌کشد تا محصول راکتور به این حالت برسد. هیچ مقداری به کنترل نوشته نمی‌شود.</p>
        </div>
      </header>
      <section className="grid two">
        <article className="card sliders">
          <label>هیدروژن {num(hydrogen, 0)} ppm<input type="range" min={20} max={800} step={1} value={hydrogen} onChange={(event) => setHydrogen(Number(event.target.value))} /></label>
          <label>دما {num(temperature, 2)} °C<input type="range" min={68} max={72} step={0.1} value={temperature} onChange={(event) => setTemperature(Number(event.target.value))} /></label>
          <label>نسبت دهنده {num(donor, 3)}<input type="range" min={0.85} max={1.15} step={0.005} value={donor} onChange={(event) => setDonor(Number(event.target.value))} /></label>
          <button className="primary" onClick={() => void run()} disabled={!current}>اجرای سناریو</button>
          <p className="error">{error}</p>
        </article>
        <article className="card">
          <h2>نتیجه</h2>
          {!result && <p className="note">هنوز سناریویی اجرا نشده. حسگر نرم همین لحظه MFI را {current ? num(current.mfi_pred, 2) : "—"} می‌بیند.</p>}
          {result && (
            <>
              <div className="compare">
                <div>
                  <div className="label">حالت پایدار فعلی</div>
                  <div className="value num">{num(result.baseline.mfi, 2)}</div>
                  <div className="unit">گرانروی {num(result.baseline.viscosity, 0)}</div>
                </div>
                <div>
                  <div className="label">سناریو</div>
                  <div className="value num">{num(result.scenario.mfi, 2)}</div>
                  <div className={`delta ${result.scenario.delta_mfi >= 0 ? "up" : "down"}`}>Δ MFI {num(result.scenario.delta_mfi, 2)}</div>
                </div>
              </div>
              <p className="note" style={{ marginTop: 12 }}>{result.disclaimer}</p>
              <p className={`pill ${result.scenario.on_spec ? "ok" : "critical"}`}>{result.scenario.on_spec ? "سناریو داخل باند گرید است" : "سناریو از باند گرید خارج می‌شود"}</p>
            </>
          )}
        </article>
      </section>
    </>
  );
}

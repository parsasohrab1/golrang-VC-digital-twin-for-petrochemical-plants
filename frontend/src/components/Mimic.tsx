import type { TwinPayload } from "../types";
import { num } from "../format";

export function Mimic({ units }: { units: TwinPayload["units"] }) {
  return (
    <div className="grid flow">
      {units.map((unit, index) => (
        <article key={unit.id} className={`card equip ${unit.status}`}>
          <header>
            <h3>{unit.title}</h3>
            <span className="num">{String(index + 1).padStart(2, "0")}</span>
          </header>
          {unit.lines.map((line) => (
            <p key={line.label}>
              <span>{line.label}</span>
              <strong className="num">
                {num(line.value, line.unit === "kg/h" || line.unit === "نسبت" ? 2 : 1)} <em>{line.unit}</em>
              </strong>
            </p>
          ))}
        </article>
      ))}
    </div>
  );
}

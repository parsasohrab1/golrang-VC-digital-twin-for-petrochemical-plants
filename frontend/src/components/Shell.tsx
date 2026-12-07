import { NavLink, Outlet, useNavigate } from "react-router-dom";
import { logout, storedUser } from "../api";
import { usePlant } from "../context";
import { tehran } from "../format";

const LINKS = [
  { to: "/", label: "نمای تصمیم", index: "01" },
  { to: "/twin", label: "دوقلوی خط", index: "02" },
  { to: "/quality", label: "حسگر نرم", index: "03" },
  { to: "/grades", label: "تغییر گرید", index: "04" },
  { to: "/condition", label: "تجهیزات", index: "05" },
  { to: "/scenario", label: "سناریو", index: "06" },
  { to: "/validation", label: "اعتبارسنجی", index: "07" },
];

const WINDOWS = [
  { hours: 12, label: "۱۲ ساعت" },
  { hours: 48, label: "۴۸ ساعت" },
  { hours: 168, label: "۷ روز" },
  { hours: 0, label: "کل کمپین" },
];

export function Shell() {
  const user = storedUser();
  const navigate = useNavigate();
  const { meta, asOf, setAsOf, playing, setPlaying, hours, setHours } = usePlant();
  const start = meta ? Date.parse(meta.start) : 0;
  const end = meta ? Date.parse(meta.end) : 0;

  return (
    <div className="app">
      <aside className="nav">
        <div className="brand">
          <strong>REASON</strong>
          <span>پتروپالاتوس · خط PP-1</span>
        </div>
        <nav>
          {LINKS.map((link) => (
            <NavLink key={link.to} to={link.to} end={link.to === "/"}>
              <span>{link.label}</span>
              <em>{link.index}</em>
            </NavLink>
          ))}
        </nav>
        <div className="nav-foot">
          <small>{user?.name}</small>
          <button
            className="ghost"
            onClick={() => {
              logout();
              navigate("/login");
            }}
          >
            خروج
          </button>
        </div>
      </aside>
      <section className="main">
        <div className="clock">
          <div>
            <strong className="num">{tehran(asOf)}</strong>
            <span>زمان تهران · بازپخش کمپین مرجع</span>
          </div>
          <input
            type="range"
            min={start}
            max={end}
            step={5 * 60 * 1000}
            value={asOf ? Date.parse(asOf) : start}
            onChange={(event) => setAsOf(new Date(Number(event.target.value)).toISOString().slice(0, 19) + "Z")}
          />
          <div className="windows">
            <button className="ghost" onClick={() => setPlaying(!playing)}>
              {playing ? "توقف" : "پخش"}
            </button>
            {WINDOWS.map((item) => (
              <button key={item.hours} className="ghost" data-on={hours === item.hours} onClick={() => setHours(item.hours)}>
                {item.label}
              </button>
            ))}
          </div>
        </div>
        <Outlet />
      </section>
    </div>
  );
}

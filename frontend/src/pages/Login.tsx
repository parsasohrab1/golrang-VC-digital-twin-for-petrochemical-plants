import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { login } from "../api";

const ACCOUNTS = [
  { username: "operator", password: "operator", label: "ورود به‌عنوان اپراتور شیفت" },
  { username: "engineer", password: "engineer", label: "ورود به‌عنوان مهندس فرآیند" },
  { username: "manager", password: "manager", label: "ورود به‌عنوان مدیر تولید" },
];

export function Login() {
  const navigate = useNavigate();
  const [username, setUsername] = useState("engineer");
  const [password, setPassword] = useState("engineer");
  const [error, setError] = useState("");

  async function submit(nextUser = username, nextPassword = password) {
    setError("");
    try {
      await login(nextUser, nextPassword);
      navigate("/");
    } catch {
      setError("نام کاربری یا رمز نادرست است");
    }
  }

  return (
    <div className="login-wrap">
      <div className="login">
        <div className="kicker">PETROPALATOS · TRL 5</div>
        <h1>REASON</h1>
        <p className="note">لایه تصمیم‌یار روی دوقلوی خط پلی‌پروپیلن. این ورود فقط برای نمونهٔ محیط معتبر است.</p>
        <form
          onSubmit={(event) => {
            event.preventDefault();
            void submit();
          }}
        >
          <label>
            نام کاربری
            <input value={username} onChange={(event) => setUsername(event.target.value)} />
          </label>
          <label>
            رمز
            <input type="password" value={password} onChange={(event) => setPassword(event.target.value)} />
          </label>
          <button className="primary" type="submit">ورود</button>
          <p className="error">{error}</p>
        </form>
        <div className="choices">
          {ACCOUNTS.map((account) => (
            <button key={account.username} className="choice" onClick={() => void submit(account.username, account.password)}>
              {account.label}
            </button>
          ))}
        </div>
      </div>
    </div>
  );
}

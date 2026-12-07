export class ApiError extends Error {
  status: number;
  constructor(status: number, message: string) {
    super(message);
    this.status = status;
  }
}

export async function api<T>(path: string, init?: RequestInit): Promise<T> {
  const headers = new Headers(init?.headers);
  if (init?.body) headers.set("Content-Type", "application/json");
  const token = sessionStorage.getItem("reason_token");
  if (token) headers.set("Authorization", `Bearer ${token}`);
  const response = await fetch(path, { ...init, headers });
  if (response.status === 401 && !window.location.pathname.startsWith("/login")) {
    sessionStorage.removeItem("reason_token");
    sessionStorage.removeItem("reason_user");
    window.location.assign("/login");
  }
  if (!response.ok) {
    let detail = response.statusText;
    try {
      const body = await response.json();
      detail = body.detail || detail;
    } catch {
      detail = await response.text();
    }
    throw new ApiError(response.status, typeof detail === "string" ? detail : "خطای سرویس");
  }
  return response.json() as Promise<T>;
}

export async function login(username: string, password: string) {
  const response = await fetch("/api/login", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ username, password }),
  });
  if (!response.ok) throw new ApiError(response.status, "نام کاربری یا رمز نادرست است");
  const data = (await response.json()) as { token: string; user: { username: string; name: string; role: string } };
  sessionStorage.setItem("reason_token", data.token);
  sessionStorage.setItem("reason_user", JSON.stringify(data.user));
  return data.user;
}

export function storedUser(): { username: string; name: string; role: string } | null {
  const raw = sessionStorage.getItem("reason_user");
  if (!raw) return null;
  try {
    return JSON.parse(raw) as { username: string; name: string; role: string };
  } catch {
    return null;
  }
}

export function logout() {
  sessionStorage.removeItem("reason_token");
  sessionStorage.removeItem("reason_user");
}

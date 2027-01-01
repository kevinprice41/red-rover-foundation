import { useEffect, useState } from "react";
import wordmark from "./assets/red-rover.png";
import { api, beginLogin, finishLogin, loadConfig, readTokens, signOut, type PublicConfig } from "./auth";
import { UsersPage } from "./pages/UsersPage";

function routeName() {
  const hash = location.hash.replace(/^#/, "") || "/users";
  const [, name] = hash.split("/");
  return name || "users";
}

export function App() {
  const [route, setRoute] = useState(routeName);
  const [config, setConfig] = useState<PublicConfig | null>(null);
  const [ready, setReady] = useState(false);
  const [admin, setAdmin] = useState(false);
  const [subject, setSubject] = useState("");
  const [error, setError] = useState("");

  useEffect(() => {
    if (!location.hash) location.hash = "#/users";
    const onHash = () => setRoute(routeName());
    window.addEventListener("hashchange", onHash);
    return () => window.removeEventListener("hashchange", onHash);
  }, []);

  useEffect(() => {
    let cancelled = false;
    (async () => {
      try {
        const loaded = await loadConfig();
        if (cancelled) return;
        setConfig(loaded);
        await finishLogin(loaded);
        if (!readTokens()) {
          await beginLogin(loaded);
          return;
        }
        const me = await api<{ sub: string; admin: boolean }>("/v1/me");
        if (cancelled) return;
        setSubject(me.sub);
        setAdmin(me.admin);
        setReady(true);
      } catch (caught: unknown) {
        if (!cancelled) setError(caught instanceof Error ? caught.message : "sign-in failed");
      }
    })();
    return () => {
      cancelled = true;
    };
  }, []);

  return (
    <div className="shell">
      <aside className="rail">
        <a className="brand" href="#/users" aria-label="Red Rover foundation home">
          <img src={wordmark} alt="Crimson Rover" width="450" height="150" />
          <span>Foundation</span>
        </a>
        <nav className="nav-links" aria-label="Foundation">
          <div className="nav-group">
            <p className="rail-label">Client</p>
            <a href="#/users" aria-current={route === "users" ? "page" : undefined}>
              <svg viewBox="0 0 24 24" width="17" height="17" aria-hidden="true">
                <path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2" />
                <circle cx="9" cy="7" r="4" />
                <path d="M22 21v-2a4 4 0 0 0-3-3.87" />
                <path d="M16 3.13a4 4 0 0 1 0 7.75" />
              </svg>
              Users
            </a>
          </div>
          <div className="nav-group">
            <p className="rail-label">Session</p>
            <p className="review-user">{subject || "Signing in…"}</p>
            {config ? (
              <button className="ghost" type="button" onClick={() => signOut(config)}>
                Sign out
              </button>
            ) : null}
          </div>
        </nav>
      </aside>
      <main className="page">
        {error ? <p className="bad">{error}</p> : null}
        {!ready && !error ? <p className="muted">Signing in…</p> : null}
        {ready && !admin ? <p className="bad">admin action required</p> : null}
        {ready && admin && (route === "users" || route === "") ? <UsersPage /> : null}
      </main>
    </div>
  );
}

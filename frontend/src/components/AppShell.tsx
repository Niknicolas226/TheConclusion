import { useState, type ReactNode } from "react";
import { Link, useLocation } from "react-router-dom";
import { BookmarkIcon, HistoryIcon, HomeIcon, MenuIcon, ScalesIcon, SettingsIcon } from "./Icons";
import { getProfile } from "../lib/store";

export function BrandLogo() {
  return (
    <span style={{ display: "inline-flex", alignItems: "center", gap: 10 }}>
      <span className="brand-mark">
        <ScalesIcon width={17} height={17} />
      </span>
      <span style={{ fontWeight: 700, fontSize: 16, letterSpacing: "-0.02em" }}>TheConclusion</span>
    </span>
  );
}

const NAV = [
  { to: "/new", label: "Home", icon: HomeIcon, match: (p: string) => p === "/new" || p.startsWith("/debate") },
  { to: "/dashboard", label: "History", icon: HistoryIcon, match: (p: string) => p === "/dashboard" || p.startsWith("/report") },
  { to: "/saved", label: "Saved", icon: BookmarkIcon, match: (p: string) => p === "/saved" },
  { to: "/settings", label: "Settings", icon: SettingsIcon, match: (p: string) => p === "/settings" },
];

export function AppShell({ children, wide = false }: { children: ReactNode; wide?: boolean }) {
  const { pathname } = useLocation();
  const [open, setOpen] = useState(false);
  const profile = getProfile();
  const initial = (profile.name || "N").trim().charAt(0).toUpperCase();

  return (
    <div className="app-shell">
      <div className="mobile-header">
        <Link to="/" style={{ color: "inherit" }}>
          <BrandLogo />
        </Link>
        <button className="btn btn-ghost btn-sm" aria-label="Toggle menu" onClick={() => setOpen((o) => !o)}>
          <MenuIcon />
        </button>
      </div>

      {open && (
        <div
          onClick={() => setOpen(false)}
          style={{ position: "fixed", inset: 0, background: "rgba(0,0,0,0.55)", zIndex: 50 }}
        />
      )}

      <aside className={`sidebar ${open ? "open" : ""}`}>
        <Link to="/" className="sidebar-brand" onClick={() => setOpen(false)}>
          <BrandLogo />
        </Link>

        <nav className="sidebar-nav">
          {NAV.map((item) => {
            const Icon = item.icon;
            const active = item.match(pathname);
            return (
              <Link
                key={item.to}
                to={item.to}
                className={`nav-item ${active ? "active" : ""}`}
                onClick={() => setOpen(false)}
              >
                <Icon width={17} height={17} />
                <span>{item.label}</span>
              </Link>
            );
          })}
        </nav>

        <Link to="/settings" className="sidebar-footer" onClick={() => setOpen(false)} style={{ color: "inherit" }}>
          <span className="avatar">{initial}</span>
          <div style={{ minWidth: 0 }}>
            <div style={{ fontSize: 13, fontWeight: 600, color: "var(--text)", whiteSpace: "nowrap", overflow: "hidden", textOverflow: "ellipsis" }}>
              {profile.name}
            </div>
            <div style={{ fontSize: 11, color: "var(--text-muted)", whiteSpace: "nowrap", overflow: "hidden", textOverflow: "ellipsis" }}>
              Local workspace
            </div>
          </div>
        </Link>
      </aside>

      <main className="app-main">
        <div className={wide ? "page-wrap-wide" : "page-wrap"}>{children}</div>
      </main>
    </div>
  );
}


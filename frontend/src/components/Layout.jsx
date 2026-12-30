// The app frame: navigation on the left (a top bar on phones), the page on the right.
import { BarChart3, Bot, CalendarDays, CheckCheck, LayoutGrid, LogOut, Menu, Plug, SlidersHorizontal, Workflow, X } from "lucide-react";
import { useEffect, useState } from "react";
import { NavLink, Outlet, useLocation } from "react-router";

import { usePolling } from "../hooks/usePolling.js";
import { api } from "../services/api.js";
import { sessionStore, useSession } from "../store/authStore.js";

const NAV = [
  { to: "/", label: "Dashboard", icon: LayoutGrid, end: true },
  { to: "/pipeline", label: "Pipeline", icon: Workflow },
  { to: "/approval", label: "Approval desk", icon: CheckCheck, badge: true },
  { to: "/calendar", label: "Calendar", icon: CalendarDays },
  { to: "/agents", label: "Agents", icon: Bot },
  { to: "/analytics", label: "Analytics", icon: BarChart3 },
  { to: "/integrations", label: "Integrations", icon: Plug },
  { to: "/settings", label: "Settings", icon: SlidersHorizontal },
];

function Wordmark() {
  return (
    <span className="flex items-center gap-2.5">
      <span aria-hidden className="flex h-5 items-end gap-[3px]">
        {[1, 2, 3, 4, 5, 6].map((n, i) => (
          <span key={n} className="w-[3px] rounded-full" style={{ height: `${[9, 16, 12, 20, 14, 18][i]}px`, background: `var(--color-t${n})` }} />
        ))}
      </span>
      <span className="condensed text-[19px] font-bold">marketing-driver</span>
    </span>
  );
}

export default function Layout() {
  const session = useSession();
  const location = useLocation();
  const [open, setOpen] = useState(false);
  const [waiting, setWaiting] = useState(0);

  const refreshQueue = () => api.approvalQueue().then((q) => setWaiting(q.length)).catch(() => {});
  useEffect(() => {
    refreshQueue();
    setOpen(false);
  }, [location.pathname]);
  usePolling(refreshQueue, 15000, true);

  return (
    <div className="min-h-screen lg:grid lg:grid-cols-[232px_1fr]">
      <a href="#main" className="sr-only focus:not-sr-only focus:absolute focus:m-2 focus:rounded focus:bg-text focus:px-3 focus:py-2 focus:text-ink">
        Skip to content
      </a>
      <div className="flex items-center justify-between border-b border-line px-4 py-3 lg:hidden">
        <Wordmark />
        <button type="button" onClick={() => setOpen(!open)} aria-expanded={open} aria-controls="nav" className="rounded p-1.5 text-muted">
          {open ? <X className="size-5" /> : <Menu className="size-5" />}
          <span className="sr-only">Menu</span>
        </button>
      </div>

      <aside
        id="nav"
        className={`${open ? "block" : "hidden"} border-b border-line lg:sticky lg:top-0 lg:flex lg:h-screen lg:flex-col lg:border-r lg:border-b-0`}
      >
        <div className="hidden px-5 pt-5 pb-6 lg:block">
          <Wordmark />
        </div>
        <nav className="flex flex-col gap-0.5 px-3 py-3 lg:py-0" aria-label="Main">
          {NAV.map(({ to, label, icon: Icon, end, badge }) => (
            <NavLink
              key={to}
              to={to}
              end={end}
              className={({ isActive }) =>
                `flex items-center gap-3 rounded-md px-2.5 py-2 text-[14px] ${isActive ? "bg-raised font-semibold text-text" : "text-muted hover:text-text"}`
              }
            >
              <Icon aria-hidden className="size-4" />
              <span className="flex-1">{label}</span>
              {badge && waiting > 0 && (
                <span className="tabular rounded-full bg-t2 px-1.5 text-[12px] font-bold text-ink" aria-label={`${waiting} waiting`}>
                  {waiting}
                </span>
              )}
            </NavLink>
          ))}
        </nav>
        <div className="mt-auto flex items-center justify-between gap-2 border-t border-line px-5 py-4 text-[13px]">
          <span className="min-w-0 truncate text-muted" title={session?.user?.email}>
            {session?.user?.email}
          </span>
          <button type="button" onClick={() => sessionStore.clear()} className="flex shrink-0 items-center gap-1.5 whitespace-nowrap text-muted hover:text-text">
            <LogOut aria-hidden className="size-4" />
            Sign out
          </button>
        </div>
      </aside>

      <main id="main" className="mx-auto w-full max-w-[1280px] px-4 py-6 sm:px-6 lg:px-10 lg:py-9">
        <Outlet />
      </main>
    </div>
  );
}

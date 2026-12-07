import {
  Building2,
  Compass,
  Mail,
  Settings,
  Upload,
  UserCircle2,
  Users,
  X,
} from "lucide-react";
import { NavLink } from "react-router-dom";

const NAV_ITEMS = [
  { to: "/", label: "My journey", icon: Compass, end: true },
  { to: "/profile", label: "Profile & resume", icon: UserCircle2 },
];

const ADVANCED_ITEMS = [
  { to: "/overview", label: "Overview", icon: Compass },
  { to: "/discover", label: "All discovery", icon: Users },
  { to: "/founders", label: "Founder records", icon: Users },
  { to: "/startups", label: "Startup records", icon: Building2 },
  { to: "/emails", label: "Email database", icon: Mail },
  { to: "/import", label: "Import data", icon: Upload },
  { to: "/settings", label: "Settings", icon: Settings },
];

export function Sidebar({ isOpen, onClose }) {
  return (
    <>
      {isOpen && (
        <div
          className="fixed inset-0 z-30 bg-slate-900/40 lg:hidden"
          onClick={onClose}
        />
      )}

      <aside
        className={`fixed inset-y-0 left-0 z-40 flex w-64 flex-col border-r border-slate-200 bg-white transition-transform duration-200 lg:static lg:translate-x-0 ${
          isOpen ? "translate-x-0" : "-translate-x-full"
        }`}
      >
        <div className="flex h-16 items-center justify-between border-b border-slate-200 px-5">
          <div className="flex items-center gap-2.5">
            <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-slate-900 text-sm font-bold text-white">
              P
            </div>
            <div>
              <span className="text-base font-bold tracking-tight text-slate-900">
                Proofr
              </span>
              <span className="block text-[11px] font-medium text-slate-400">
                Research & Outreach
              </span>
            </div>
          </div>

          <button
            type="button"
            onClick={onClose}
            aria-label="Close navigation"
            className="rounded-lg p-1 text-slate-400 hover:bg-slate-100 hover:text-slate-600 lg:hidden"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        <nav className="flex-1 space-y-1 px-3 py-4">
          {NAV_ITEMS.map(({ to, label, icon: Icon, end }) => (
            <NavLink
              key={to}
              to={to}
              end={end}
              onClick={onClose}
              className={({ isActive }) =>
                `flex items-center gap-3 rounded-lg px-3 py-2 text-sm font-medium transition-colors ${
                  isActive
                    ? "bg-slate-900 text-white"
                    : "text-slate-600 hover:bg-slate-100 hover:text-slate-900"
                }`
              }
            >
              <Icon className="h-4 w-4 shrink-0" />
              <span>{label}</span>
            </NavLink>
          ))}
          <div className="mt-6 border-t border-slate-100 pt-4">
            <p className="px-3 pb-2 text-[10px] font-semibold uppercase tracking-wider text-slate-400">More tools</p>
            {ADVANCED_ITEMS.map(({ to, label, icon: Icon }) => (
              <NavLink
                key={to}
                to={to}
                onClick={onClose}
                className={({ isActive }) =>
                  `flex items-center gap-3 rounded-lg px-3 py-2 text-sm font-medium transition-colors ${isActive ? "bg-slate-100 text-slate-900" : "text-slate-500 hover:bg-slate-50 hover:text-slate-900"}`
                }
              >
                <Icon className="h-4 w-4 shrink-0" />
                <span>{label}</span>
              </NavLink>
            ))}
          </div>
        </nav>

        <div className="border-t border-slate-200 p-4">
          <div className="flex items-center gap-3 rounded-lg bg-slate-50 px-3 py-2.5">
            <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-slate-200 text-xs font-semibold text-slate-700">
              OP
            </div>
            <div className="min-w-0">
              <p className="truncate text-sm font-medium text-slate-900">
                Research Workspace
              </p>
              <p className="truncate text-xs text-slate-500">
                Phase 1 Operator
              </p>
            </div>
          </div>
        </div>
      </aside>
    </>
  );
}

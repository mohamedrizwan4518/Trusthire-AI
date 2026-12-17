import React, { useEffect, useState } from "react";
import { NavLink, Outlet, useLocation, useNavigate } from "react-router-dom";
import {
  Award,
  Bell,
  Briefcase,
  Command,
  FileSpreadsheet,
  FileText,
  GitCompare,
  Layers,
  LayoutDashboard,
  LogOut,
  Menu,
  Moon,
  Scale,
  Search,
  Settings,
  ShieldCheck,
  Sparkles,
  Sun,
  Users,
  X,
  Zap,
} from "lucide-react";
import { motion } from "framer-motion";
import { useAuth } from "@/context/AuthContext";
import { useTheme } from "@/context/ThemeContext";
import { apiRequest } from "@/lib/api";
import { cn } from "@/lib/utils";
import type { JobDescription, ResumeSummary } from "@/types/api";
import { Badge } from "@/components/ui/primitives";
import { BrandLogo } from "@/components/BrandLogo";
import { QuickMatchPlayground } from "@/components/QuickMatchPlayground";

const NAV_GROUPS = [
  {
    title: "Workspace",
    items: [
      { to: "/", label: "Overview", icon: LayoutDashboard, color: "text-cyan-400" },
      { to: "/resumes", label: "Resume Management", icon: FileText, color: "text-blue-400" },
      { to: "/jobs", label: "Job Management", icon: Briefcase, color: "text-violet-400" },
    ],
  },
  {
    title: "AI & Explainability",
    items: [
      { to: "/matching", label: "Candidate Matching", icon: GitCompare, color: "text-emerald-400" },
      { to: "/candidates", label: "Candidate Profiles", icon: Users, color: "text-cyan-400" },
      { to: "/evidence", label: "Evidence Verification", icon: ShieldCheck, color: "text-teal-400" },
      { to: "/ctfs", label: "CTFS Analysis", icon: Award, color: "text-amber-400" },
      { to: "/explainability", label: "Explainable AI", icon: Sparkles, color: "text-fuchsia-400" },
      { to: "/skill-gaps", label: "Skill Gap Analysis", icon: Layers, color: "text-indigo-400" },
    ],
  },
  {
    title: "Governance & System",
    items: [
      { to: "/fairness", label: "Fairness Evaluation", icon: Scale, color: "text-rose-400" },
      { to: "/reports", label: "Reports", icon: FileSpreadsheet, color: "text-emerald-400" },
      { to: "/settings", label: "Settings", icon: Settings, color: "text-slate-400" },
    ],
  },
];

const ALL_NAV_ITEMS = NAV_GROUPS.flatMap((g) => g.items);

export function AppShell() {
  const { user, logout, notifications } = useAuth();
  const { theme, toggleTheme } = useTheme();
  const navigate = useNavigate();
  const location = useLocation();

  const [mobileOpen, setMobileOpen] = useState(false);
  const [notifOpen, setNotifOpen] = useState(false);
  const [profileOpen, setProfileOpen] = useState(false);
  const [cmdOpen, setCmdOpen] = useState(false);
  const [playgroundOpen, setPlaygroundOpen] = useState(false);
  const [searchQuery, setSearchQuery] = useState("");
  const [searchData, setSearchData] = useState<{ resumes: ResumeSummary[]; jobs: JobDescription[] }>({
    resumes: [],
    jobs: [],
  });

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        setCmdOpen((prev) => !prev);
      } else if (e.key === "Escape") {
        setCmdOpen(false);
        setPlaygroundOpen(false);
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, []);

  useEffect(() => {
    if (!searchQuery.trim() && !cmdOpen) return;
    Promise.all([
      apiRequest<ResumeSummary[]>("/resumes").catch(() => []),
      apiRequest<JobDescription[]>("/jobs").catch(() => []),
    ]).then(([resumes, jobs]) => setSearchData({ resumes, jobs }));
  }, [searchQuery, cmdOpen]);

  const q = searchQuery.trim().toLowerCase();
  const matchedResumes = q
    ? searchData.resumes.filter(
        (r) =>
          (r.candidate_name || "").toLowerCase().includes(q) ||
          r.original_filename.toLowerCase().includes(q)
      )
    : [];
  const matchedJobs = q
    ? searchData.jobs.filter((j) => j.title.toLowerCase().includes(q))
    : [];

  const activeNav = ALL_NAV_ITEMS.find((i) => i.to === location.pathname);

  return (
    <div className="min-h-screen bg-background text-foreground flex mesh-backdrop">
      {/* Desktop Sidebar */}
      <aside className="hidden lg:flex w-64 shrink-0 flex-col border-r bg-card/85 backdrop-blur-md">
        <div className="flex h-16 items-center border-b px-4">
          <BrandLogo size="sm" />
        </div>
        <nav className="flex-1 overflow-y-auto p-3 space-y-5">
          {NAV_GROUPS.map((group) => (
            <div key={group.title} className="space-y-1">
              <div className="px-3 text-[10px] font-semibold uppercase tracking-wider text-muted-foreground/80">
                {group.title}
              </div>
              {group.items.map((item) => (
                <NavLink
                  key={item.to}
                  to={item.to}
                  end={item.to === "/"}
                  className={({ isActive }) =>
                    cn(
                      "flex items-center gap-2.5 rounded-xl px-3 py-2 text-xs font-medium transition-all",
                      isActive
                        ? "bg-gradient-to-r from-cyan-500/15 via-blue-500/15 to-violet-500/15 text-foreground border border-blue-500/30 shadow-sm"
                        : "text-muted-foreground hover:bg-accent/70 hover:text-foreground"
                    )
                  }
                >
                  <item.icon className={cn("h-4 w-4 shrink-0", item.color)} />
                  <span>{item.label}</span>
                </NavLink>
              ))}
            </div>
          ))}
        </nav>
        <div className="border-t p-3">
          <button
            onClick={() => setPlaygroundOpen(true)}
            className="w-full rounded-xl bg-gradient-to-r from-cyan-600 via-blue-600 to-violet-600 p-2.5 text-left text-white shadow-md hover:opacity-95 transition-opacity"
          >
            <div className="flex items-center gap-1.5 text-xs font-semibold">
              <Zap className="h-3.5 w-3.5" /> Live AI Quick-Match
            </div>
            <div className="mt-0.5 text-[10px] text-blue-100">
              Test any resume + job text instantly
            </div>
          </button>
        </div>
      </aside>

      {/* Mobile Sidebar */}
      {mobileOpen && (
        <div className="fixed inset-0 z-50 flex lg:hidden">
          <div className="fixed inset-0 bg-black/50" onClick={() => setMobileOpen(false)} />
          <aside className="relative z-10 flex w-64 flex-col border-r bg-card p-3">
            <div className="flex items-center justify-between pb-3 border-b">
              <BrandLogo size="sm" showTagline={false} />
              <button onClick={() => setMobileOpen(false)} className="p-1 rounded hover:bg-accent">
                <X className="h-4 w-4" />
              </button>
            </div>
            <nav className="mt-3 space-y-1 overflow-y-auto">
              {ALL_NAV_ITEMS.map((item) => (
                <NavLink
                  key={item.to}
                  to={item.to}
                  end={item.to === "/"}
                  onClick={() => setMobileOpen(false)}
                  className={({ isActive }) =>
                    cn(
                      "flex items-center gap-2.5 rounded-lg px-3 py-2 text-xs font-medium",
                      isActive ? "bg-primary/15 text-primary" : "text-muted-foreground hover:bg-accent"
                    )
                  }
                >
                  <item.icon className={cn("h-4 w-4", item.color)} />
                  <span>{item.label}</span>
                </NavLink>
              ))}
            </nav>
          </aside>
        </div>
      )}

      {/* Main Content Area */}
      <div className="flex-1 flex flex-col min-w-0">
        {/* Top Nav */}
        <header className="sticky top-0 z-30 flex h-16 items-center justify-between gap-4 border-b bg-card/80 px-4 lg:px-6 backdrop-blur-md">
          <div className="flex items-center gap-3 flex-1 max-w-xl">
            <button
              onClick={() => setMobileOpen(true)}
              className="lg:hidden p-1.5 rounded-lg border hover:bg-accent"
              aria-label="Open navigation"
            >
              <Menu className="h-4 w-4" />
            </button>
            <div className="hidden md:flex items-center gap-2 text-xs text-muted-foreground shrink-0">
              <span className="h-2 w-2 rounded-full bg-emerald-400 animate-pulse" />
              <span className="font-medium text-foreground">{activeNav?.label || "Workspace"}</span>
            </div>
            <div className="relative w-full">
              <Search className="absolute left-2.5 top-2.5 h-4 w-4 text-muted-foreground" />
              <input
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                placeholder="Search candidates, jobs, or press Ctrl+K..."
                className="h-9 w-full rounded-xl border bg-background/80 pl-9 pr-16 text-xs focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
              />
              <button
                onClick={() => setCmdOpen(true)}
                className="absolute right-1.5 top-1.5 hidden sm:inline-flex items-center gap-1 rounded-md border bg-muted px-1.5 py-0.5 text-[10px] font-mono text-muted-foreground hover:text-foreground"
              >
                <Command className="h-2.5 w-2.5" />K
              </button>
              {q && (
                <div className="absolute left-0 right-0 top-10 z-40 rounded-xl border bg-card p-2 shadow-xl space-y-1">
                  {matchedResumes.length === 0 && matchedJobs.length === 0 ? (
                    <div className="px-2 py-1.5 text-xs text-muted-foreground">No matching candidates or jobs.</div>
                  ) : (
                    <>
                      {matchedResumes.slice(0, 4).map((r) => (
                        <button
                          key={`r-${r.id}`}
                          onClick={() => {
                            setSearchQuery("");
                            navigate("/resumes");
                          }}
                          className="w-full text-left rounded-lg px-2.5 py-1.5 text-xs hover:bg-accent flex items-center justify-between"
                        >
                          <span>{r.candidate_name || r.original_filename}</span>
                          <Badge tone="blue">Resume</Badge>
                        </button>
                      ))}
                      {matchedJobs.slice(0, 4).map((j) => (
                        <button
                          key={`j-${j.id}`}
                          onClick={() => {
                            setSearchQuery("");
                            navigate("/jobs");
                          }}
                          className="w-full text-left rounded-lg px-2.5 py-1.5 text-xs hover:bg-accent flex items-center justify-between"
                        >
                          <span>{j.title}</span>
                          <Badge tone="violet">Job</Badge>
                        </button>
                      ))}
                    </>
                  )}
                </div>
              )}
            </div>
          </div>

          <div className="flex items-center gap-2">
            <button
              onClick={() => setPlaygroundOpen(true)}
              className="hidden sm:inline-flex items-center gap-1.5 rounded-xl border border-cyan-500/30 bg-cyan-500/10 px-3 py-1.5 text-xs font-medium text-cyan-400 hover:bg-cyan-500/20 transition-colors"
            >
              <Zap className="h-3.5 w-3.5" /> Quick Match
            </button>

            <button
              onClick={toggleTheme}
              aria-label="Toggle theme"
              className="flex h-9 w-9 items-center justify-center rounded-xl border hover:bg-accent transition-colors"
            >
              {theme === "dark" ? <Sun className="h-4 w-4 text-amber-400" /> : <Moon className="h-4 w-4 text-blue-600" />}
            </button>

            <div className="relative">
              <button
                onClick={() => {
                  setNotifOpen((p) => !p);
                  setProfileOpen(false);
                }}
                aria-label="Notifications"
                className="relative flex h-9 w-9 items-center justify-center rounded-xl border hover:bg-accent transition-colors"
              >
                <Bell className="h-4 w-4" />
                {notifications.length > 0 && (
                  <span className="absolute right-1.5 top-1.5 h-2 w-2 rounded-full bg-gradient-to-r from-cyan-400 to-blue-500" />
                )}
              </button>
              {notifOpen && (
                <div className="absolute right-0 mt-2 w-72 rounded-xl border bg-card p-3 shadow-xl z-40">
                  <div className="text-xs font-semibold mb-2">Notifications</div>
                  {notifications.length === 0 ? (
                    <div className="text-xs text-muted-foreground py-2">No recent activity yet.</div>
                  ) : (
                    <div className="space-y-2 max-h-60 overflow-y-auto">
                      {notifications.map((n) => (
                        <div key={n.id} className="rounded-lg bg-muted/50 p-2 text-xs">
                          <div className="font-medium">{n.title}</div>
                          <div className="text-[10px] text-muted-foreground mt-0.5">{n.time}</div>
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              )}
            </div>

            <div className="relative">
              <button
                onClick={() => {
                  setProfileOpen((p) => !p);
                  setNotifOpen(false);
                }}
                className="flex items-center gap-2 rounded-xl border px-2.5 py-1.5 text-xs hover:bg-accent transition-colors"
              >
                <div className="flex h-6 w-6 items-center justify-center rounded-full bg-gradient-to-br from-cyan-500 via-blue-600 to-violet-600 text-white font-semibold shadow-xs">
                  {user?.full_name?.[0]?.toUpperCase() || "U"}
                </div>
                <span className="hidden sm:inline font-medium">{user?.full_name}</span>
                <Badge tone={user?.role === "admin" ? "violet" : "blue"}>{user?.role}</Badge>
              </button>
              {profileOpen && (
                <div className="absolute right-0 mt-2 w-56 rounded-xl border bg-card p-2 shadow-xl z-40">
                  <div className="px-2.5 py-2 border-b mb-1">
                    <div className="text-xs font-semibold">{user?.full_name}</div>
                    <div className="text-[11px] text-muted-foreground truncate">{user?.email}</div>
                  </div>
                  <button
                    onClick={() => {
                      setProfileOpen(false);
                      navigate("/settings");
                    }}
                    className="w-full text-left rounded-lg px-2.5 py-1.5 text-xs hover:bg-accent flex items-center gap-2"
                  >
                    <Settings className="h-3.5 w-3.5" /> Account & Settings
                  </button>
                  <button
                    onClick={logout}
                    className="w-full text-left rounded-lg px-2.5 py-1.5 text-xs text-rose-400 hover:bg-rose-500/10 flex items-center gap-2"
                  >
                    <LogOut className="h-3.5 w-3.5" /> Sign Out
                  </button>
                </div>
              )}
            </div>
          </div>
        </header>

        <main className="flex-1 p-4 lg:p-6 max-w-7xl w-full mx-auto">
          <motion.div
            key={location.pathname}
            initial={{ opacity: 0, y: 6 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.18 }}
          >
            <Outlet />
          </motion.div>
        </main>
      </div>

      {/* Quick Command Palette (Ctrl+K) */}
      {cmdOpen && (
        <div className="fixed inset-0 z-50 flex items-start justify-center pt-24 px-4">
          <div className="fixed inset-0 bg-black/60 backdrop-blur-xs" onClick={() => setCmdOpen(false)} />
          <div className="relative z-10 w-full max-w-lg rounded-2xl border bg-card shadow-2xl overflow-hidden">
            <div className="flex items-center justify-between border-b px-4 py-3">
              <div className="flex items-center gap-2 text-xs font-medium text-muted-foreground">
                <Command className="h-4 w-4 text-primary" />
                <span>Quick Navigation & Actions</span>
              </div>
              <button onClick={() => setCmdOpen(false)} className="text-xs text-muted-foreground hover:text-foreground">
                ESC
              </button>
            </div>
            <div className="max-h-80 overflow-y-auto p-2 space-y-1">
              <button
                onClick={() => {
                  setCmdOpen(false);
                  setPlaygroundOpen(true);
                }}
                className="w-full flex items-center gap-2.5 rounded-lg px-3 py-2 text-xs hover:bg-accent font-medium text-cyan-400"
              >
                <Zap className="h-4 w-4" /> Open Live AI Quick-Match Playground
              </button>
              {ALL_NAV_ITEMS.map((item) => (
                <button
                  key={item.to}
                  onClick={() => {
                    navigate(item.to);
                    setCmdOpen(false);
                  }}
                  className="w-full flex items-center justify-between rounded-lg px-3 py-2 text-xs hover:bg-accent"
                >
                  <span className="flex items-center gap-2.5 font-medium">
                    <item.icon className={cn("h-4 w-4", item.color)} />
                    {item.label}
                  </span>
                  <span className="font-mono text-[10px] text-muted-foreground">{item.to}</span>
                </button>
              ))}
              <div className="border-t pt-1 mt-1">
                <button
                  onClick={() => {
                    toggleTheme();
                    setCmdOpen(false);
                  }}
                  className="w-full flex items-center gap-2.5 rounded-lg px-3 py-2 text-xs hover:bg-accent font-medium"
                >
                  {theme === "dark" ? <Sun className="h-4 w-4 text-amber-400" /> : <Moon className="h-4 w-4 text-blue-400" />}
                  Switch to {theme === "dark" ? "Light" : "Dark Navy"} Theme
                </button>
              </div>
            </div>
          </div>
        </div>
      )}

      <QuickMatchPlayground open={playgroundOpen} onClose={() => setPlaygroundOpen(false)} />
    </div>
  );
}

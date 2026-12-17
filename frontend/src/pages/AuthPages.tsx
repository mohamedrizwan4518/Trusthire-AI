import React, { useState } from "react";
import { useLocation, useNavigate } from "react-router-dom";
import { Eye, EyeOff, Moon, Sparkles, Sun } from "lucide-react";
import { motion } from "framer-motion";
import { useAuth } from "@/context/AuthContext";
import { useTheme } from "@/context/ThemeContext";
import { apiRequest } from "@/lib/api";
import { AlertBanner, Button, Card, Input } from "@/components/ui/primitives";
import { BrandLogo } from "@/components/BrandLogo";

function AuthShell({ initialMode }: { initialMode: "login" | "register" }) {
  const { login, register, startDemoSession, pushNotification } = useAuth();
  const { theme, toggleTheme } = useTheme();
  const navigate = useNavigate();

  const [mode, setMode] = useState<"login" | "register">(initialMode);
  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [role, setRole] = useState<"recruiter" | "admin">("recruiter");
  const [showPassword, setShowPassword] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [demoLoading, setDemoLoading] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      if (mode === "login") {
        await login(email, password);
      } else {
        await register(email, fullName, password, role);
      }
      navigate("/");
    } catch (err: any) {
      setError(err.message || "Unable to complete authentication.");
    } finally {
      setSubmitting(false);
    }
  };

  const handleQuickDemo = async () => {
    setError(null);
    setDemoLoading(true);
    try {
      await startDemoSession();
      await apiRequest("/analysis/load-sample-pack", { method: "POST" });
      pushNotification("Sample workspace ready");
      navigate("/");
    } catch (err: any) {
      setError(err.message || "Unable to start demo workspace.");
    } finally {
      setDemoLoading(false);
    }
  };

  return (
    <div className="relative min-h-screen overflow-hidden bg-background text-foreground mesh-backdrop flex flex-col items-center justify-center p-4">
      {/* Subtle animated ambient orbs */}
      <motion.div
        animate={{ scale: [1, 1.08, 1], opacity: [0.35, 0.5, 0.35] }}
        transition={{ duration: 8, repeat: Infinity, ease: "easeInOut" }}
        className="pointer-events-none absolute -top-24 -left-24 h-72 w-72 rounded-full bg-cyan-500/20 blur-3xl"
      />
      <motion.div
        animate={{ scale: [1, 1.1, 1], opacity: [0.3, 0.45, 0.3] }}
        transition={{ duration: 10, repeat: Infinity, ease: "easeInOut" }}
        className="pointer-events-none absolute -bottom-24 -right-24 h-80 w-80 rounded-full bg-violet-500/20 blur-3xl"
      />

      {/* Top right theme switcher */}
      <button
        onClick={toggleTheme}
        aria-label="Toggle theme"
        className="absolute right-5 top-5 flex h-9 w-9 items-center justify-center rounded-xl border bg-card/80 backdrop-blur-md hover:bg-accent transition-colors"
      >
        {theme === "dark" ? <Sun className="h-4 w-4 text-amber-400" /> : <Moon className="h-4 w-4 text-blue-600" />}
      </button>

      <motion.div
        initial={{ opacity: 0, y: 12 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.28 }}
        className="relative z-10 w-full max-w-md space-y-5"
      >
        <div className="flex flex-col items-center text-center space-y-2">
          <BrandLogo size="lg" showTagline={false} />
          <p className="text-xs text-muted-foreground">
            Explainable, Evidence-Driven Recruitment Platform
          </p>
        </div>

        <Card className="p-6 sm:p-7 shadow-xl backdrop-blur-md border-border/80 space-y-5">
          {/* Clean Mode Switcher */}
          <div className="grid grid-cols-2 gap-1 rounded-xl bg-muted/70 p-1">
            <button
              type="button"
              onClick={() => {
                setMode("login");
                setError(null);
              }}
              className={`rounded-lg py-1.5 text-xs font-semibold transition-all ${
                mode === "login"
                  ? "bg-card text-foreground shadow-sm"
                  : "text-muted-foreground hover:text-foreground"
              }`}
            >
              Sign In
            </button>
            <button
              type="button"
              onClick={() => {
                setMode("register");
                setError(null);
              }}
              className={`rounded-lg py-1.5 text-xs font-semibold transition-all ${
                mode === "register"
                  ? "bg-card text-foreground shadow-sm"
                  : "text-muted-foreground hover:text-foreground"
              }`}
            >
              Create Account
            </button>
          </div>

          <div className="sr-only">
            {mode === "login" ? "Sign in to TrustHire AI" : "Create TrustHire Account"}
          </div>

          {error && <AlertBanner tone="warning" title="Please check your details" description={error} />}

          <form onSubmit={handleSubmit} className="space-y-3.5">
            {mode === "register" && (
              <div>
                <label className="block text-xs font-medium mb-1">Full Name</label>
                <Input
                  required
                  value={fullName}
                  onChange={(e) => setFullName(e.target.value)}
                  placeholder="Jane Recruiter"
                />
              </div>
            )}

            <div>
              <label className="block text-xs font-medium mb-1">Work Email</label>
              <Input
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="recruiter@company.com"
              />
            </div>

            <div>
              <label className="block text-xs font-medium mb-1">
                Password {mode === "register" && <span className="text-muted-foreground">(min 8 chars)</span>}
              </label>
              <div className="relative">
                <Input
                  type={showPassword ? "text" : "password"}
                  required
                  minLength={mode === "register" ? 8 : 1}
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="••••••••"
                  className="pr-10"
                />
                <button
                  type="button"
                  onClick={() => setShowPassword((p) => !p)}
                  aria-label="Toggle password visibility"
                  className="absolute right-2.5 top-2 text-muted-foreground hover:text-foreground"
                >
                  {showPassword ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                </button>
              </div>
            </div>

            {mode === "register" && (
              <div>
                <label className="block text-xs font-medium mb-1">Role</label>
                <select
                  value={role}
                  onChange={(e) => setRole(e.target.value as "recruiter" | "admin")}
                  className="flex h-9 w-full rounded-lg border bg-background px-3 text-xs"
                >
                  <option value="recruiter">Recruiter</option>
                  <option value="admin">Administrator (initial setup only)</option>
                </select>
              </div>
            )}

            <Button
              type="submit"
              className="w-full bg-gradient-to-r from-cyan-600 via-blue-600 to-violet-600 text-white shadow-md"
              disabled={submitting || demoLoading}
            >
              {submitting
                ? mode === "login"
                  ? "Signing in..."
                  : "Creating account..."
                : mode === "login"
                  ? "Sign In"
                  : "Create Account"}
            </Button>
          </form>

          <div className="relative py-0.5">
            <div className="absolute inset-0 flex items-center">
              <span className="w-full border-t" />
            </div>
            <div className="relative flex justify-center text-[10px] uppercase">
              <span className="bg-card px-2 text-muted-foreground">Or</span>
            </div>
          </div>

          <Button
            type="button"
            variant="outline"
            className="w-full border-blue-500/30 bg-gradient-to-r from-cyan-500/10 to-violet-500/10 hover:from-cyan-500/20 hover:to-violet-500/20"
            onClick={handleQuickDemo}
            disabled={demoLoading || submitting}
          >
            <Sparkles className="h-4 w-4 text-blue-500" />
            {demoLoading ? "Preparing Live Workspace..." : "Launch Interactive Demo Workspace"}
          </Button>
        </Card>

        <div className="flex items-center justify-center gap-3 text-[11px] text-muted-foreground">
          <span>Semantic Matching</span>
          <span>&bull;</span>
          <span>Evidence Audit</span>
          <span>&bull;</span>
          <span>Fairness Metrics</span>
        </div>
      </motion.div>
    </div>
  );
}

export function LoginPage() {
  const location = useLocation();
  const initial = location.pathname === "/register" ? "register" : "login";
  return <AuthShell key={initial} initialMode={initial} />;
}

export function RegisterPage() {
  return <AuthShell key="register" initialMode="register" />;
}

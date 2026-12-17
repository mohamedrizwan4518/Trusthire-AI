import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  ArrowRight,
  Award,
  Briefcase,
  CheckCircle2,
  Eye,
  FileText,
  GitCompare,
  Scale,
  Sparkles,
  Users,
  Zap,
} from "lucide-react";
import { motion } from "framer-motion";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { apiRequest } from "@/lib/api";
import { useAuth } from "@/context/AuthContext";
import type { CandidateDossier } from "@/types/api";
import { AlertBanner, Badge, Button, Card, EmptyState, LoadingSkeleton } from "@/components/ui/primitives";
import { ScoreRing } from "@/components/ui/ScoreRing";
import { CandidateDossierDrawer } from "@/components/CandidateDossierDrawer";
import { BrandLogo } from "@/components/BrandLogo";
import { QuickMatchPlayground } from "@/components/QuickMatchPlayground";

interface OverviewResponse {
  counts: {
    candidates: number;
    resumes: number;
    jobs: number;
    evaluations: number;
    fairness_runs: number;
  };
  embedding_backend: string;
  recent_evaluations: {
    ctfs_id: number;
    candidate_id: number;
    candidate_name: string | null;
    job_id: number;
    job_title: string | null;
    total_ctfs: number;
    jf_score: number;
    se_score: number;
    review_status: string;
    computed_at: string;
  }[];
  decision_support_only: boolean;
}

const AVATAR_GRADIENTS = [
  "from-cyan-500 to-blue-600",
  "from-violet-500 to-fuchsia-600",
  "from-emerald-500 to-teal-600",
  "from-amber-500 to-orange-600",
];

export function OverviewPage() {
  const { pushNotification } = useAuth();
  const [data, setData] = useState<OverviewResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [seeding, setSeeding] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [inspectDossier, setInspectDossier] = useState<CandidateDossier | null>(null);
  const [playgroundOpen, setPlaygroundOpen] = useState(false);

  const loadOverview = async () => {
    setLoading(true);
    try {
      const res = await apiRequest<OverviewResponse>("/analysis/overview");
      setData(res);
    } catch (e: any) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadOverview();
  }, []);

  const handleLoadSamplePack = async () => {
    setSeeding(true);
    setError(null);
    try {
      const res = await apiRequest<{ created_resumes: number; evaluated_pairs: number }>(
        "/analysis/load-sample-pack",
        { method: "POST" }
      );
      pushNotification(`Sample workspace loaded (${res.evaluated_pairs} evaluations computed)`);
      await loadOverview();
    } catch (e: any) {
      setError(e.message);
    } finally {
      setSeeding(false);
    }
  };

  const openInspect = async (candidateId: number, jobId: number) => {
    try {
      const dossier = await apiRequest<CandidateDossier>(
        `/analysis/candidates/${candidateId}/jobs/${jobId}`
      );
      setInspectDossier(dossier);
    } catch (e: any) {
      setError(e.message);
    }
  };

  const handleReviewChange = async (ctfsId: number, status: string) => {
    try {
      await apiRequest(`/analysis/ctfs/${ctfsId}/review`, {
        method: "PATCH",
        body: JSON.stringify({ review_status: status }),
      });
      setInspectDossier((prev) => (prev ? { ...prev, review_status: status as any } : prev));
      await loadOverview();
    } catch (e: any) {
      setError(e.message);
    }
  };

  if (loading) return <LoadingSkeleton rows={4} />;
  if (error) return <AlertBanner tone="error" title="Failed to load overview" description={error} />;
  if (!data) return null;

  const stats = [
    { label: "Candidates", value: data.counts.candidates, icon: Users, grad: "from-cyan-500 to-blue-500", border: "border-t-cyan-500" },
    { label: "Resumes Parsed", value: data.counts.resumes, icon: FileText, grad: "from-blue-500 to-violet-500", border: "border-t-blue-500" },
    { label: "Active Jobs", value: data.counts.jobs, icon: Briefcase, grad: "from-violet-500 to-fuchsia-500", border: "border-t-violet-500" },
    { label: "CTFS Evaluations", value: data.counts.evaluations, icon: Award, grad: "from-emerald-500 to-teal-500", border: "border-t-emerald-500" },
    { label: "Fairness Audits", value: data.counts.fairness_runs, icon: Scale, grad: "from-amber-500 to-rose-500", border: "border-t-amber-500" },
  ];

  const workflowSteps = [
    { step: "1", title: "Upload Resumes", done: data.counts.resumes > 0, to: "/resumes", cta: "Manage Resumes", accent: "from-cyan-500 to-blue-500" },
    { step: "2", title: "Create Job Opening", done: data.counts.jobs > 0, to: "/jobs", cta: "Manage Jobs", accent: "from-blue-500 to-violet-500" },
    { step: "3", title: "Run AI Matching", done: data.counts.evaluations > 0, to: "/matching", cta: "Run Evaluation", accent: "from-violet-500 to-fuchsia-500" },
    { step: "4", title: "Fairness & Reports", done: data.counts.fairness_runs > 0, to: "/reports", cta: "View Reports", accent: "from-emerald-500 to-teal-500" },
  ];

  const chartData = data.recent_evaluations.slice(0, 6).map((r) => ({
    name: (r.candidate_name || `C#${r.candidate_id}`).split(" ")[0],
    CTFS: Number(r.total_ctfs.toFixed(1)),
    "Job Fit": Number(r.jf_score.toFixed(1)),
    Evidence: Number(r.se_score.toFixed(1)),
  }));

  const tierDistribution = [
    { name: "Strong (>=75)", value: data.recent_evaluations.filter((r) => r.total_ctfs >= 75).length, color: "#10B981" },
    { name: "Moderate (50-74)", value: data.recent_evaluations.filter((r) => r.total_ctfs >= 50 && r.total_ctfs < 75).length, color: "#3B82F6" },
    { name: "Needs Review (<50)", value: data.recent_evaluations.filter((r) => r.total_ctfs < 50).length, color: "#F59E0B" },
  ].filter((d) => d.value > 0);

  return (
    <div className="space-y-6">
      {/* Vibrant Hero Banner */}
      <div className="relative overflow-hidden rounded-2xl border bg-gradient-to-r from-cyan-500/15 via-blue-600/15 to-violet-600/15 p-5 sm:p-6 shadow-sm">
        <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4">
          <div className="space-y-2">
            <BrandLogo size="md" showTagline={false} />
            <h1 className="text-xl sm:text-2xl font-bold tracking-tight">
              Recruitment Intelligence Overview
            </h1>
            <p className="text-xs text-muted-foreground">
              Embedding Engine: <span className="font-mono text-cyan-400">{data.embedding_backend}</span> &middot; Human-in-the-loop Decision Support
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            <Button
              size="sm"
              onClick={() => setPlaygroundOpen(true)}
              className="bg-gradient-to-r from-cyan-600 to-blue-600 text-white shadow-md"
            >
              <Zap className="h-3.5 w-3.5" /> Live Quick-Match
            </Button>
            <Button
              size="sm"
              onClick={handleLoadSamplePack}
              disabled={seeding}
              className="bg-gradient-to-r from-violet-600 to-fuchsia-600 text-white shadow-md"
            >
              <Sparkles className="h-3.5 w-3.5" />
              {seeding ? "Loading Demo..." : "Load Sample Demo Workspace"}
            </Button>
            <Link to="/resumes">
              <Button variant="outline" size="sm">Upload Resumes</Button>
            </Link>
          </div>
        </div>
      </div>

      {/* Guided 4-Step Workflow Bar */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
        {workflowSteps.map((w) => (
          <Link
            key={w.step}
            to={w.to}
            className={`group rounded-xl border p-3.5 transition-all hover:-translate-y-0.5 hover:shadow-md ${
              w.done ? "bg-emerald-500/8 border-emerald-500/30" : "bg-card/90"
            }`}
          >
            <div className="flex items-center justify-between">
              <span className={`inline-flex h-5 items-center rounded-md bg-gradient-to-r ${w.accent} px-2 text-[10px] font-bold text-white`}>
                STEP {w.step}
              </span>
              {w.done ? (
                <CheckCircle2 className="h-4 w-4 text-emerald-400" />
              ) : (
                <ArrowRight className="h-3.5 w-3.5 text-muted-foreground group-hover:translate-x-0.5 transition-transform" />
              )}
            </div>
            <div className="mt-2 text-sm font-semibold">{w.title}</div>
            <div className="mt-0.5 text-[11px] text-primary">{w.cta} &rarr;</div>
          </Link>
        ))}
      </div>

      {/* Colorful KPI Cards */}
      <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-5 gap-4">
        {stats.map((s) => (
          <motion.div key={s.label} whileHover={{ y: -2 }} transition={{ duration: 0.15 }}>
            <Card className={`p-4 flex items-center justify-between border-t-2 ${s.border} shadow-sm`}>
              <div>
                <div className="text-xs text-muted-foreground">{s.label}</div>
                <div className="mt-1 text-2xl font-bold tracking-tight font-mono">{s.value}</div>
              </div>
              <div className={`flex h-10 w-10 items-center justify-center rounded-xl bg-gradient-to-br ${s.grad} text-white shadow-sm`}>
                <s.icon className="h-4 w-4" />
              </div>
            </Card>
          </motion.div>
        ))}
      </div>

      {data.recent_evaluations.length === 0 ? (
        <EmptyState
          icon={GitCompare}
          title="Workspace ready for evaluation"
          description="Upload PDF/DOCX resumes, click 'Live Quick-Match', or load the Sample Demo Workspace to explore all interactive charts and AI engines."
          action={
            <div className="flex flex-wrap justify-center items-center gap-2">
              <Button size="sm" onClick={handleLoadSamplePack} disabled={seeding} className="bg-gradient-to-r from-violet-600 to-fuchsia-600 text-white">
                <Sparkles className="h-3.5 w-3.5" />
                {seeding ? "Loading..." : "Load Sample Demo Workspace"}
              </Button>
              <Button size="sm" variant="outline" onClick={() => setPlaygroundOpen(true)}>
                <Zap className="h-3.5 w-3.5 text-cyan-400" /> Try Live Quick-Match
              </Button>
            </div>
          }
        />
      ) : (
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
          {/* Bar Chart */}
          <Card className="lg:col-span-5 p-5">
            <div className="flex items-center justify-between mb-3">
              <div>
                <h2 className="text-sm font-semibold">CTFS vs Job Fit vs Evidence</h2>
                <p className="text-xs text-muted-foreground">Live multi-signal candidate scores</p>
              </div>
              <Link to="/ctfs" className="text-xs text-primary hover:underline">
                Simulator &rarr;
              </Link>
            </div>
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={chartData}>
                  <CartesianGrid strokeDasharray="3 3" opacity={0.2} />
                  <XAxis dataKey="name" tick={{ fontSize: 11 }} />
                  <YAxis domain={[0, 100]} tick={{ fontSize: 11 }} />
                  <Tooltip />
                  <Legend />
                  <Bar dataKey="CTFS" fill="#06B6D4" radius={[4, 4, 0, 0]} />
                  <Bar dataKey="Job Fit" fill="#8B5CF6" radius={[4, 4, 0, 0]} />
                  <Bar dataKey="Evidence" fill="#10B981" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </Card>

          {/* Tier Donut Chart */}
          <Card className="lg:col-span-3 p-5">
            <div className="mb-3">
              <h2 className="text-sm font-semibold">CTFS Tier Spread</h2>
              <p className="text-xs text-muted-foreground">Score distribution</p>
            </div>
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie
                    data={tierDistribution}
                    dataKey="value"
                    nameKey="name"
                    innerRadius={45}
                    outerRadius={72}
                    paddingAngle={4}
                  >
                    {tierDistribution.map((entry, idx) => (
                      <Cell key={idx} fill={entry.color} />
                    ))}
                  </Pie>
                  <Tooltip />
                  <Legend wrapperStyle={{ fontSize: "11px" }} />
                </PieChart>
              </ResponsiveContainer>
            </div>
          </Card>

          {/* Candidate Spotlight */}
          <Card className="lg:col-span-4 p-5">
            <div className="flex items-center justify-between mb-3">
              <div>
                <h2 className="text-sm font-semibold">Candidate Spotlight</h2>
                <p className="text-xs text-muted-foreground">Click 360° for full dossier</p>
              </div>
              <Link to="/matching" className="text-xs text-primary hover:underline">
                View All &rarr;
              </Link>
            </div>
            <div className="space-y-2.5 max-h-64 overflow-y-auto pr-1">
              {data.recent_evaluations.slice(0, 6).map((row, idx) => {
                const initials = (row.candidate_name || "C")
                  .split(" ")
                  .map((p) => p[0])
                  .join("")
                  .slice(0, 2)
                  .toUpperCase();
                return (
                  <div
                    key={row.ctfs_id}
                    className="rounded-xl border p-2.5 flex items-center justify-between gap-2 hover:border-primary/50 hover:bg-muted/30 transition-all"
                  >
                    <div className="flex items-center gap-2.5 min-w-0">
                      <div className={`flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-gradient-to-br ${AVATAR_GRADIENTS[idx % AVATAR_GRADIENTS.length]} text-xs font-bold text-white`}>
                        {initials}
                      </div>
                      <div className="min-w-0">
                        <div className="text-xs font-semibold truncate">
                          {row.candidate_name || `Candidate #${row.candidate_id}`}
                        </div>
                        <div className="text-[10px] text-muted-foreground truncate">
                          {row.job_title}
                        </div>
                      </div>
                    </div>
                    <div className="flex items-center gap-2 shrink-0">
                      <ScoreRing value={row.total_ctfs} size={40} />
                      <Button
                        size="sm"
                        variant="outline"
                        onClick={() => openInspect(row.candidate_id, row.job_id)}
                      >
                        <Eye className="h-3.5 w-3.5 text-cyan-400" />
                      </Button>
                    </div>
                  </div>
                );
              })}
            </div>
          </Card>
        </div>
      )}

      <CandidateDossierDrawer
        dossier={inspectDossier}
        onClose={() => setInspectDossier(null)}
        onReviewChange={handleReviewChange}
      />
      <QuickMatchPlayground open={playgroundOpen} onClose={() => setPlaygroundOpen(false)} />
    </div>
  );
}

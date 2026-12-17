import { useEffect, useState } from "react";
import { Eye, GitCompare, Play, Search } from "lucide-react";
import { apiRequest } from "@/lib/api";
import { useAuth } from "@/context/AuthContext";
import type { CandidateDossier, JobDescription } from "@/types/api";
import {
  AlertBanner,
  Badge,
  Button,
  Card,
  EmptyState,
  Input,
  LoadingSkeleton,
} from "@/components/ui/primitives";
import { ScoreRing } from "@/components/ui/ScoreRing";
import { SkillBadge } from "@/components/ui/SkillBadge";
import { CandidateDossierDrawer } from "@/components/CandidateDossierDrawer";

export function MatchingPage() {
  const { pushNotification } = useAuth();
  const [jobs, setJobs] = useState<JobDescription[]>([]);
  const [selectedJobId, setSelectedJobId] = useState<number | null>(null);
  const [results, setResults] = useState<CandidateDossier[]>([]);
  const [filterText, setFilterText] = useState("");
  const [sortBy, setSortBy] = useState<"ctfs" | "jf" | "sem" | "se">("ctfs");
  const [statusFilter, setStatusFilter] = useState<string>("all");
  const [loading, setLoading] = useState(true);
  const [running, setRunning] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [activeDrawer, setActiveDrawer] = useState<CandidateDossier | null>(null);

  useEffect(() => {
    apiRequest<JobDescription[]>("/jobs")
      .then((list) => {
        setJobs(list);
        if (list.length > 0) setSelectedJobId(list[0].id);
      })
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
  }, []);

  useEffect(() => {
    if (!selectedJobId) return;
    apiRequest<{ results: CandidateDossier[] }>(`/analysis/jobs/${selectedJobId}/rankings`)
      .then((res) => setResults(res.results))
      .catch(() => setResults([]));
  }, [selectedJobId]);

  const handleEvaluate = async () => {
    if (!selectedJobId) return;
    setRunning(true);
    setError(null);
    try {
      const res = await apiRequest<{ results: CandidateDossier[] }>(
        `/analysis/jobs/${selectedJobId}/evaluate`,
        { method: "POST", body: JSON.stringify({}) }
      );
      setResults(res.results);
      pushNotification(`Evaluated ${res.results.length} candidate(s) for Job #${selectedJobId}`);
    } catch (err: any) {
      setError(err.message);
    } finally {
      setRunning(false);
    }
  };

  const handleReviewChange = async (ctfsId: number, status: string) => {
    try {
      await apiRequest(`/analysis/ctfs/${ctfsId}/review`, {
        method: "PATCH",
        body: JSON.stringify({ review_status: status }),
      });
      setResults((prev) =>
        prev.map((r) => (r.ctfs_id === ctfsId ? { ...r, review_status: status as any } : r))
      );
      setActiveDrawer((prev) => (prev && prev.ctfs_id === ctfsId ? { ...prev, review_status: status as any } : prev));
      pushNotification(`Updated human review status to ${status.replace(/_/g, " ")}`);
    } catch (err: any) {
      setError(err.message);
    }
  };

  if (loading) return <LoadingSkeleton rows={4} />;

  const filtered = results
    .filter((d) => {
      if (statusFilter !== "all" && d.review_status !== statusFilter) return false;
      const q = filterText.trim().toLowerCase();
      if (!q) return true;
      return (
        (d.candidate_name || "").toLowerCase().includes(q) ||
        d.matching.matched_skills.some((s) => s.toLowerCase().includes(q))
      );
    })
    .sort((a, b) => {
      if (sortBy === "jf") return b.matching.overall_job_fit - a.matching.overall_job_fit;
      if (sortBy === "sem") return b.matching.semantic_similarity - a.matching.semantic_similarity;
      if (sortBy === "se") return b.ctfs.se_score - a.ctfs.se_score;
      return b.ctfs.total_ctfs - a.ctfs.total_ctfs;
    });

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div>
          <h1 className="text-xl font-semibold tracking-tight">Candidate Matching & Ranking</h1>
          <p className="text-xs text-muted-foreground">
            Compare Semantic, TF-IDF, Keyword, and CTFS rankings. Click 360° on any candidate for full Evidence & XAI.
          </p>
        </div>
        <div className="flex items-center gap-2 flex-wrap">
          <select
            value={selectedJobId ?? ""}
            onChange={(e) => setSelectedJobId(Number(e.target.value))}
            className="h-9 rounded-lg border bg-background px-3 text-xs"
          >
            {jobs.map((j) => (
              <option key={j.id} value={j.id}>{j.title}</option>
            ))}
          </select>
          <Button size="sm" onClick={handleEvaluate} disabled={!selectedJobId || running}>
            <Play className="h-3.5 w-3.5" />
            {running ? "Evaluating..." : "Run Evaluation"}
          </Button>
        </div>
      </div>

      {error && <AlertBanner tone="error" title="Evaluation Error" description={error} />}

      <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-3">
        <div className="relative max-w-xs w-full">
          <Search className="absolute left-2.5 top-2.5 h-4 w-4 text-muted-foreground" />
          <Input
            value={filterText}
            onChange={(e) => setFilterText(e.target.value)}
            placeholder="Filter by candidate or skill..."
            className="pl-9 text-xs"
          />
        </div>
        <div className="flex flex-wrap items-center gap-2 text-xs">
          <span className="text-muted-foreground">Sort:</span>
          {[
            { id: "ctfs", label: "CTFS" },
            { id: "jf", label: "Job Fit" },
            { id: "sem", label: "Semantic" },
            { id: "se", label: "Evidence" },
          ].map((s) => (
            <button
              key={s.id}
              onClick={() => setSortBy(s.id as any)}
              className={`rounded-lg border px-2.5 py-1 text-xs font-medium transition-colors ${
                sortBy === s.id ? "border-primary bg-primary/15 text-primary" : "hover:bg-accent"
              }`}
            >
              {s.label}
            </button>
          ))}
          <span className="text-muted-foreground ml-2">Status:</span>
          {[
            { id: "all", label: "All" },
            { id: "shortlisted_for_interview", label: "Shortlisted" },
            { id: "pending_review", label: "Pending" },
          ].map((st) => (
            <button
              key={st.id}
              onClick={() => setStatusFilter(st.id)}
              className={`rounded-lg border px-2.5 py-1 text-xs font-medium transition-colors ${
                statusFilter === st.id ? "border-violet-500/40 bg-violet-500/15 text-violet-400" : "hover:bg-accent"
              }`}
            >
              {st.label}
            </button>
          ))}
        </div>
      </div>

      {filtered.length === 0 ? (
        <EmptyState
          icon={GitCompare}
          title="No matching results for this job"
          description="Select a job opening and click 'Run Evaluation' to score uploaded candidates."
        />
      ) : (
        <div className="space-y-3">
          {filtered.map((d) => (
            <Card key={d.candidate_id} className="p-4 hover:border-primary/40 transition-all">
              <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4">
                <div className="flex items-center gap-4">
                  <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-muted font-mono text-xs font-semibold">
                    #{d.rank}
                  </div>
                  <ScoreRing value={d.ctfs.total_ctfs} label="CTFS" size={54} />
                  <div>
                    <div className="text-sm font-semibold">
                      {d.candidate_name || `Candidate #${d.candidate_id}`}
                    </div>
                    <div className="text-xs text-muted-foreground">
                      {d.total_experience_years} yrs exp &middot; Mandatory {d.matching.mandatory_skill_match.toFixed(0)}%
                    </div>
                    <div className="mt-1.5 flex flex-wrap gap-1">
                      {d.matching.matched_skills.slice(0, 5).map((s) => (
                        <SkillBadge key={s} skill={s} />
                      ))}
                      {d.matching.missing_skills.slice(0, 3).map((s) => (
                        <Badge key={s} tone="amber">-{s}</Badge>
                      ))}
                    </div>
                  </div>
                </div>

                <div className="grid grid-cols-4 gap-3 text-center text-xs border-y lg:border-y-0 py-2 lg:py-0">
                  <div>
                    <div className="text-[10px] text-muted-foreground">Job Fit</div>
                    <div className="font-mono font-semibold">{d.matching.overall_job_fit.toFixed(1)}</div>
                  </div>
                  <div>
                    <div className="text-[10px] text-muted-foreground">Semantic</div>
                    <div className="font-mono font-semibold">{d.matching.semantic_similarity.toFixed(1)}</div>
                  </div>
                  <div>
                    <div className="text-[10px] text-muted-foreground">TF-IDF</div>
                    <div className="font-mono font-semibold">{d.matching.tfidf_similarity.toFixed(1)}</div>
                  </div>
                  <div>
                    <div className="text-[10px] text-muted-foreground">Evidence</div>
                    <div className="font-mono font-semibold">{d.ctfs.se_score.toFixed(1)}</div>
                  </div>
                </div>

                <div className="flex items-center gap-2 shrink-0">
                  <select
                    value={d.review_status}
                    onChange={(e) => handleReviewChange(d.ctfs_id, e.target.value)}
                    className="h-8 rounded-lg border bg-background px-2 text-xs"
                  >
                    <option value="pending_review">Pending Review</option>
                    <option value="shortlisted_for_interview">Shortlist</option>
                    <option value="hold_for_review">Hold</option>
                  </select>
                  <Button size="sm" variant="outline" onClick={() => setActiveDrawer(d)}>
                    <Eye className="h-3.5 w-3.5" />
                    Inspect 360°
                  </Button>
                </div>
              </div>
            </Card>
          ))}
        </div>
      )}

      <CandidateDossierDrawer
        dossier={activeDrawer}
        onClose={() => setActiveDrawer(null)}
        onReviewChange={handleReviewChange}
      />
    </div>
  );
}

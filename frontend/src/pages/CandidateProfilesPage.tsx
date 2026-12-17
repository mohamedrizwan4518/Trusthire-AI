import { useEffect, useState } from "react";
import { Eye, Users } from "lucide-react";
import {
  Legend,
  PolarAngleAxis,
  PolarGrid,
  PolarRadiusAxis,
  Radar,
  RadarChart,
  ResponsiveContainer,
  Tooltip,
} from "recharts";
import { apiRequest } from "@/lib/api";
import type { CandidateDossier, JobDescription, ResumeSummary } from "@/types/api";
import { AlertBanner, Badge, Button, Card, EmptyState } from "@/components/ui/primitives";
import { ScoreRing } from "@/components/ui/ScoreRing";
import { SkillBadge } from "@/components/ui/SkillBadge";
import { CandidateDossierDrawer } from "@/components/CandidateDossierDrawer";

const COMPARE_COLORS = ["#3B82F6", "#7C3AED", "#10B981", "#F59E0B"];

export function CandidateProfilesPage() {
  const [jobs, setJobs] = useState<JobDescription[]>([]);
  const [resumes, setResumes] = useState<ResumeSummary[]>([]);
  const [selectedJobId, setSelectedJobId] = useState<number | null>(null);
  const [selectedIds, setSelectedIds] = useState<number[]>([]);
  const [compared, setCompared] = useState<CandidateDossier[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [drawer, setDrawer] = useState<CandidateDossier | null>(null);

  useEffect(() => {
    Promise.all([
      apiRequest<JobDescription[]>("/jobs"),
      apiRequest<ResumeSummary[]>("/resumes"),
    ])
      .then(([j, r]) => {
        setJobs(j);
        setResumes(r);
        if (j.length > 0) setSelectedJobId(j[0].id);
        setSelectedIds(r.slice(0, 3).map((item) => item.candidate_id));
      })
      .catch((e) => setError(e.message));
  }, []);

  const toggleCandidate = (cid: number) => {
    setSelectedIds((prev) =>
      prev.includes(cid) ? prev.filter((id) => id !== cid) : [...prev, cid]
    );
  };

  const runCompare = async () => {
    if (!selectedJobId || selectedIds.length < 2) {
      setError("Select a job and at least 2 candidates to compare.");
      return;
    }
    setError(null);
    try {
      const res = await apiRequest<{ candidates: CandidateDossier[] }>("/analysis/compare", {
        method: "POST",
        body: JSON.stringify({ job_id: selectedJobId, candidate_ids: selectedIds }),
      });
      setCompared(res.candidates);
    } catch (e: any) {
      setError(e.message);
    }
  };

  const radarOverlayData =
    compared.length > 0
      ? [
          {
            axis: "Job Fit",
            ...Object.fromEntries(compared.map((c) => [c.candidate_name || `C#${c.candidate_id}`, c.ctfs.jf_score])),
          },
          {
            axis: "Evidence",
            ...Object.fromEntries(compared.map((c) => [c.candidate_name || `C#${c.candidate_id}`, c.ctfs.se_score])),
          },
          {
            axis: "Experience",
            ...Object.fromEntries(compared.map((c) => [c.candidate_name || `C#${c.candidate_id}`, c.ctfs.er_score])),
          },
          {
            axis: "Consistency",
            ...Object.fromEntries(compared.map((c) => [c.candidate_name || `C#${c.candidate_id}`, c.ctfs.co_score])),
          },
          {
            axis: "Doc Signals",
            ...Object.fromEntries(compared.map((c) => [c.candidate_name || `C#${c.candidate_id}`, c.ctfs.au_score])),
          },
        ]
      : [];

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div>
          <h1 className="text-xl font-semibold tracking-tight">Candidate Profiles & Comparison</h1>
          <p className="text-xs text-muted-foreground">
            Compare candidates side-by-side on multi-axis CTFS radar, evidence, skills, and explanations.
          </p>
        </div>
        <div className="flex items-center gap-2">
          <select
            value={selectedJobId ?? ""}
            onChange={(e) => setSelectedJobId(Number(e.target.value))}
            className="h-9 rounded-lg border bg-background px-3 text-xs"
          >
            {jobs.map((j) => (
              <option key={j.id} value={j.id}>{j.title}</option>
            ))}
          </select>
          <Button size="sm" onClick={runCompare} disabled={selectedIds.length < 2 || !selectedJobId}>
            Compare Selected ({selectedIds.length})
          </Button>
        </div>
      </div>

      {error && <AlertBanner tone="error" title="Comparison Error" description={error} />}

      <Card className="p-4">
        <div className="text-xs font-semibold mb-2">Select Candidates to Compare (minimum 2)</div>
        <div className="flex flex-wrap gap-2">
          {resumes.map((r) => {
            const active = selectedIds.includes(r.candidate_id);
            return (
              <button
                key={r.candidate_id}
                onClick={() => toggleCandidate(r.candidate_id)}
                className={`rounded-lg border px-3 py-1.5 text-xs font-medium transition-colors ${
                  active ? "border-primary bg-primary/10 text-primary" : "hover:bg-muted"
                }`}
              >
                {r.candidate_name || r.original_filename}
              </button>
            );
          })}
        </div>
      </Card>

      {compared.length === 0 ? (
        <EmptyState
          icon={Users}
          title="No comparison matrix loaded"
          description="Choose at least two candidates above and click 'Compare Selected' to review them side-by-side."
        />
      ) : (
        <div className="space-y-6">
          <Card className="p-5">
            <h2 className="text-sm font-semibold mb-2">Multi-Candidate CTFS Overlay</h2>
            <div className="h-72">
              <ResponsiveContainer width="100%" height="100%">
                <RadarChart data={radarOverlayData}>
                  <PolarGrid strokeOpacity={0.25} />
                  <PolarAngleAxis dataKey="axis" tick={{ fontSize: 11 }} />
                  <PolarRadiusAxis domain={[0, 100]} tick={{ fontSize: 10 }} />
                  <Tooltip />
                  <Legend />
                  {compared.slice(0, 4).map((c, idx) => {
                    const key = c.candidate_name || `C#${c.candidate_id}`;
                    const color = COMPARE_COLORS[idx % COMPARE_COLORS.length];
                    return (
                      <Radar key={key} name={key} dataKey={key} stroke={color} fill={color} fillOpacity={0.18} />
                    );
                  })}
                </RadarChart>
              </ResponsiveContainer>
            </div>
          </Card>

          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            {compared.map((c) => (
              <Card key={c.candidate_id} className="p-5 space-y-4">
                <div className="flex items-start justify-between gap-2">
                  <div className="flex items-center gap-3">
                    <ScoreRing value={c.ctfs.total_ctfs} size={50} />
                    <div>
                      <h2 className="text-sm font-semibold">{c.candidate_name || `Candidate #${c.candidate_id}`}</h2>
                      <p className="text-xs text-muted-foreground">{c.total_experience_years} yrs documented exp</p>
                    </div>
                  </div>
                  <Button size="sm" variant="outline" onClick={() => setDrawer(c)}>
                    <Eye className="h-3.5 w-3.5" />
                  </Button>
                </div>

                <div className="grid grid-cols-2 gap-2 text-xs rounded-lg bg-muted/40 p-3">
                  <div>Job Fit: <span className="font-mono font-semibold">{c.ctfs.jf_score.toFixed(1)}</span></div>
                  <div>Evidence: <span className="font-mono font-semibold">{c.ctfs.se_score.toFixed(1)}</span></div>
                  <div>Experience: <span className="font-mono font-semibold">{c.ctfs.er_score.toFixed(1)}</span></div>
                  <div>Consistency: <span className="font-mono font-semibold">{c.ctfs.co_score.toFixed(1)}</span></div>
                </div>

                <div>
                  <div className="text-xs font-medium mb-1">Matched Skills</div>
                  <div className="flex flex-wrap gap-1">
                    {c.matching.matched_skills.map((s) => (
                      <SkillBadge key={s} skill={s} />
                    ))}
                  </div>
                </div>

                <div>
                  <div className="text-xs font-medium mb-1">Missing Requirements</div>
                  <div className="flex flex-wrap gap-1">
                    {c.matching.missing_skills.length > 0 ? (
                      c.matching.missing_skills.map((s) => <Badge key={s} tone="amber">{s}</Badge>)
                    ) : (
                      <span className="text-xs text-muted-foreground">None</span>
                    )}
                  </div>
                </div>

                <div className="text-xs text-muted-foreground border-t pt-3">
                  {c.explainability.narrative_explanation}
                </div>
              </Card>
            ))}
          </div>
        </div>
      )}

      <CandidateDossierDrawer dossier={drawer} onClose={() => setDrawer(null)} />
    </div>
  );
}

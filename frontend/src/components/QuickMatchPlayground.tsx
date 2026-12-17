import { useState } from "react";
import { Play, Sparkles, X, Zap } from "lucide-react";
import { apiRequest } from "@/lib/api";
import { AlertBanner, Badge, Button, Textarea } from "@/components/ui/primitives";
import { ScoreRing } from "@/components/ui/ScoreRing";
import { SkillBadge } from "@/components/ui/SkillBadge";

const DEFAULT_RESUME = `Aarav Mehta
aarav.mehta@example.com
Skills
Python, FastAPI, PyTorch, Docker, PostgreSQL, Natural Language Processing
Experience
ML Engineer - QuantLab | 2022 - 2025
- Built Python FastAPI inference APIs serving PyTorch NLP models in Docker containers.
Projects
Smart Resume Verifier
- Trained Scikit-learn and PyTorch classifiers with PostgreSQL storage.`;

const DEFAULT_JOB = `Senior Applied AI Engineer
Required:
- 2+ years experience with Python, PyTorch, FastAPI, Natural Language Processing
Preferred:
- Docker, PostgreSQL, Explainable AI
Optional:
- Mentoring`;

export function QuickMatchPlayground({
  open,
  onClose,
}: {
  open: boolean;
  onClose: () => void;
}) {
  const [resumeText, setResumeText] = useState(DEFAULT_RESUME);
  const [jobText, setJobText] = useState(DEFAULT_JOB);
  const [running, setRunning] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<any | null>(null);

  if (!open) return null;

  const runPreview = async () => {
    setRunning(true);
    setError(null);
    try {
      const res = await apiRequest<any>("/analysis/quick-preview", {
        method: "POST",
        body: JSON.stringify({ resume_text: resumeText, job_text: jobText }),
      });
      setResult(res);
    } catch (e: any) {
      setError(e.message);
    } finally {
      setRunning(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4">
      <div className="fixed inset-0 bg-black/65 backdrop-blur-sm" onClick={onClose} />
      <div className="relative z-10 flex max-h-[90vh] w-full max-w-4xl flex-col rounded-2xl border bg-card shadow-2xl overflow-hidden">
        <div className="flex items-center justify-between border-b bg-gradient-to-r from-cyan-500/10 via-blue-500/10 to-violet-500/10 px-5 py-4">
          <div className="flex items-center gap-2.5">
            <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-gradient-to-br from-cyan-500 to-violet-600 text-white">
              <Zap className="h-4 w-4" />
            </div>
            <div>
              <h2 className="text-sm font-semibold">Live AI Quick-Match Playground</h2>
              <p className="text-[11px] text-muted-foreground">
                Paste any resume and job text to test real-time Semantic Matching, Evidence Verification & CTFS
              </p>
            </div>
          </div>
          <button onClick={onClose} className="rounded-lg border p-1.5 hover:bg-accent" aria-label="Close playground">
            <X className="h-4 w-4" />
          </button>
        </div>

        <div className="flex-1 overflow-y-auto p-5 space-y-5">
          {error && <AlertBanner tone="error" title="Preview Error" description={error} />}

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div className="space-y-1.5">
              <label className="text-xs font-semibold text-cyan-400">Candidate Resume Text</label>
              <Textarea
                rows={7}
                className="font-mono text-xs"
                value={resumeText}
                onChange={(e) => setResumeText(e.target.value)}
              />
            </div>
            <div className="space-y-1.5">
              <label className="text-xs font-semibold text-violet-400">Job Description Text</label>
              <Textarea
                rows={7}
                className="font-mono text-xs"
                value={jobText}
                onChange={(e) => setJobText(e.target.value)}
              />
            </div>
          </div>

          <div className="flex justify-end">
            <Button onClick={runPreview} disabled={running} className="bg-gradient-to-r from-cyan-600 via-blue-600 to-violet-600 text-white">
              <Play className="h-4 w-4" />
              {running ? "Analyzing with AI Pipeline..." : "Analyze Instantly"}
            </Button>
          </div>

          {result && (
            <div className="rounded-2xl border bg-muted/30 p-5 space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-4">
                <div>
                  <div className="text-xs text-muted-foreground">Instant AI Assessment</div>
                  <div className="text-base font-semibold">
                    {result.candidate_name} &rarr; <span className="text-primary">{result.job_title}</span>
                  </div>
                </div>
                <div className="flex items-center gap-4">
                  <ScoreRing value={result.ctfs.total_ctfs} label="CTFS" size={58} />
                  <ScoreRing value={result.ctfs.jf_score} label="Job Fit" size={58} />
                  <ScoreRing value={result.ctfs.se_score} label="Evidence" size={58} />
                  <ScoreRing value={result.matching.semantic_similarity} label="Semantic" size={58} />
                </div>
              </div>

              <div className="rounded-xl border bg-card p-3.5 text-xs leading-relaxed">
                <span className="inline-flex items-center gap-1 font-semibold text-primary mr-1.5">
                  <Sparkles className="h-3.5 w-3.5" /> XAI Explanation:
                </span>
                {result.explainability.narrative_explanation}
              </div>

              <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-xs">
                <div className="space-y-1.5">
                  <div className="font-semibold text-emerald-400">Matched Skills</div>
                  <div className="flex flex-wrap gap-1.5">
                    {result.matching.matched_skills.map((s: string) => (
                      <SkillBadge key={s} skill={s} />
                    ))}
                  </div>
                </div>
                <div className="space-y-1.5">
                  <div className="font-semibold text-amber-400">Evidence Highlights</div>
                  <div className="flex flex-wrap gap-1.5">
                    {result.evidence.skills_evidence.slice(0, 6).map((e: any) => (
                      <Badge
                        key={e.skill_name}
                        tone={
                          e.classification === "Strong Evidence"
                            ? "emerald"
                            : e.classification === "Moderate Evidence"
                              ? "blue"
                              : "rose"
                        }
                      >
                        {e.skill_name}: {e.classification}
                      </Badge>
                    ))}
                  </div>
                </div>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

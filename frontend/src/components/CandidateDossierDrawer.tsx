import { useState } from "react";
import { Download, Layers, ShieldCheck, Sparkles, X } from "lucide-react";
import {
  PolarAngleAxis,
  PolarGrid,
  PolarRadiusAxis,
  Radar,
  RadarChart,
  ResponsiveContainer,
  Tooltip,
} from "recharts";
import { downloadExportFile } from "@/lib/api";
import type { CandidateDossier } from "@/types/api";
import { AlertBanner, Badge, Button } from "@/components/ui/primitives";
import { ScoreRing } from "@/components/ui/ScoreRing";
import { SkillBadge } from "@/components/ui/SkillBadge";

export function CandidateDossierDrawer({
  dossier,
  onClose,
  onReviewChange,
}: {
  dossier: CandidateDossier | null;
  onClose: () => void;
  onReviewChange?: (ctfsId: number, status: string) => void;
}) {
  const [tab, setTab] = useState<"overview" | "evidence" | "xai" | "gaps">("overview");
  const [exporting, setExporting] = useState(false);

  if (!dossier) return null;

  const radarData = [
    { axis: "Job Fit", score: dossier.ctfs.jf_score },
    { axis: "Evidence", score: dossier.ctfs.se_score },
    { axis: "Experience", score: dossier.ctfs.er_score },
    { axis: "Consistency", score: dossier.ctfs.co_score },
    { axis: "Doc Signals", score: dossier.ctfs.au_score },
  ];

  const handleDownloadPdf = async () => {
    setExporting(true);
    try {
      await downloadExportFile("candidate_analysis", "pdf", dossier.job_id, dossier.candidate_id);
    } finally {
      setExporting(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex justify-end">
      <div className="fixed inset-0 bg-black/60 backdrop-blur-xs" onClick={onClose} />
      <aside className="relative z-10 flex h-full w-full max-w-2xl flex-col border-l bg-card shadow-2xl">
        {/* Header */}
        <div className="flex items-start justify-between gap-4 border-b p-5">
          <div className="flex items-center gap-4">
            <ScoreRing value={dossier.ctfs.total_ctfs} label="CTFS" size={62} />
            <div>
              <div className="flex items-center gap-2 flex-wrap">
                <h2 className="text-base font-semibold tracking-tight">
                  {dossier.candidate_name || `Candidate #${dossier.candidate_id}`}
                </h2>
                <Badge tone="blue">{dossier.job_title}</Badge>
              </div>
              <p className="mt-0.5 text-xs text-muted-foreground">
                {dossier.candidate_email || "Email not listed"} &middot; {dossier.total_experience_years} yrs documented exp
              </p>
              <div className="mt-2 flex items-center gap-2 flex-wrap">
                {(["shortlisted_for_interview", "hold_for_review", "pending_review"] as const).map((st) => (
                  <button
                    key={st}
                    onClick={() => onReviewChange?.(dossier.ctfs_id, st)}
                    className={`rounded-md border px-2 py-0.5 text-[11px] font-medium transition-colors ${
                      dossier.review_status === st
                        ? "border-primary bg-primary/15 text-primary"
                        : "hover:bg-muted text-muted-foreground"
                    }`}
                  >
                    {st.replace(/_/g, " ")}
                  </button>
                ))}
              </div>
            </div>
          </div>
          <div className="flex items-center gap-2">
            <Button variant="outline" size="sm" onClick={handleDownloadPdf} disabled={exporting}>
              <Download className="h-3.5 w-3.5" />
              {exporting ? "Exporting..." : "PDF"}
            </Button>
            <button onClick={onClose} className="rounded-lg border p-1.5 hover:bg-accent" aria-label="Close dossier">
              <X className="h-4 w-4" />
            </button>
          </div>
        </div>

        {/* Tabs */}
        <div className="flex items-center gap-1 border-b px-5 py-2 bg-muted/30">
          {[
            { id: "overview", label: "360° Summary", icon: Sparkles },
            { id: "evidence", label: `Evidence (${dossier.evidence.skills_evidence.length})`, icon: ShieldCheck },
            { id: "xai", label: "Explainability", icon: Sparkles },
            { id: "gaps", label: "Skill Gaps", icon: Layers },
          ].map((item) => (
            <button
              key={item.id}
              onClick={() => setTab(item.id as any)}
              className={`inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-medium transition-colors ${
                tab === item.id ? "bg-background text-foreground shadow-sm border" : "text-muted-foreground hover:text-foreground"
              }`}
            >
              <item.icon className="h-3.5 w-3.5" />
              {item.label}
            </button>
          ))}
        </div>

        {/* Body */}
        <div className="flex-1 overflow-y-auto p-5 space-y-5">
          {tab === "overview" && (
            <>
              <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
                <div className="rounded-xl border p-3">
                  <div className="text-[11px] text-muted-foreground">Job Fit (JF)</div>
                  <div className="mt-1 text-lg font-mono font-semibold">{dossier.matching.overall_job_fit.toFixed(1)}</div>
                </div>
                <div className="rounded-xl border p-3">
                  <div className="text-[11px] text-muted-foreground">Semantic</div>
                  <div className="mt-1 text-lg font-mono font-semibold">{dossier.matching.semantic_similarity.toFixed(1)}</div>
                </div>
                <div className="rounded-xl border p-3">
                  <div className="text-[11px] text-muted-foreground">Skill Evidence (SE)</div>
                  <div className="mt-1 text-lg font-mono font-semibold">{dossier.ctfs.se_score.toFixed(1)}</div>
                </div>
                <div className="rounded-xl border p-3">
                  <div className="text-[11px] text-muted-foreground">Mandatory %</div>
                  <div className="mt-1 text-lg font-mono font-semibold">{dossier.matching.mandatory_skill_match.toFixed(0)}%</div>
                </div>
              </div>

              <div className="rounded-xl border p-4">
                <div className="text-xs font-semibold mb-2">CTFS 5-Pillar Profile</div>
                <div className="h-56">
                  <ResponsiveContainer width="100%" height="100%">
                    <RadarChart data={radarData}>
                      <PolarGrid strokeOpacity={0.25} />
                      <PolarAngleAxis dataKey="axis" tick={{ fontSize: 11 }} />
                      <PolarRadiusAxis domain={[0, 100]} tick={{ fontSize: 10 }} />
                      <Tooltip />
                      <Radar dataKey="score" stroke="#3B82F6" fill="#3B82F6" fillOpacity={0.3} />
                    </RadarChart>
                  </ResponsiveContainer>
                </div>
              </div>

              <div className="rounded-xl border p-4 space-y-3 text-xs">
                <div>
                  <div className="font-semibold mb-1.5">Matched Skills</div>
                  <div className="flex flex-wrap gap-1.5">
                    {dossier.matching.matched_skills.map((s) => (
                      <SkillBadge key={s} skill={s} />
                    ))}
                  </div>
                </div>
                {dossier.matching.related_skills.length > 0 && (
                  <div>
                    <div className="font-semibold mb-1.5">Related / Transferable Skills (0.5x partial credit)</div>
                    <div className="flex flex-wrap gap-1.5">
                      {dossier.matching.related_skills.map((r, i) => (
                        <Badge key={i} tone="blue">
                          {r.required_skill} &larr; {r.candidate_skill}
                        </Badge>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            </>
          )}

          {tab === "evidence" && (
            <div className="space-y-3">
              <AlertBanner
                tone="warning"
                title="Resume-Based Evidence Assessment"
                description={dossier.evidence.limitations}
              />
              {dossier.evidence.skills_evidence.map((ev) => (
                <div key={ev.skill_name} className="rounded-xl border p-3.5 space-y-1.5 text-xs">
                  <div className="flex items-center justify-between gap-2">
                    <span className="font-semibold">{ev.skill_name}</span>
                    <div className="flex items-center gap-1.5">
                      <span className="font-mono text-muted-foreground">{ev.evidence_score.toFixed(1)}/100</span>
                      <Badge
                        tone={
                          ev.classification === "Strong Evidence"
                            ? "emerald"
                            : ev.classification === "Moderate Evidence"
                              ? "blue"
                              : ev.classification === "Limited Evidence"
                                ? "amber"
                                : "rose"
                        }
                      >
                        {ev.classification}
                      </Badge>
                    </div>
                  </div>
                  <div className="text-[11px] text-muted-foreground capitalize">
                    Source: {ev.evidence_source.replace(/_/g, " ")} &middot; Relevance {ev.relevance_score.toFixed(2)}
                  </div>
                  <div className="rounded-lg bg-muted/40 p-2 text-muted-foreground">{ev.snippet}</div>
                </div>
              ))}
            </div>
          )}

          {tab === "xai" && (
            <div className="space-y-4 text-xs">
              <div className="rounded-xl border p-4 space-y-2">
                <div className="font-semibold">Grounded Score Narrative</div>
                <p className="text-sm leading-relaxed">{dossier.explainability.narrative_explanation}</p>
                <p className="text-[11px] text-muted-foreground">{dossier.explainability.decision_support_disclaimer}</p>
              </div>
              <div className="rounded-xl border p-4 space-y-2">
                <div className="font-semibold">Weighted CTFS Factor Contributions</div>
                <div className="text-[11px] font-mono text-muted-foreground">
                  JF = 0.55 ReqMatch + 0.29 Semantic + 0.10 TF-IDF + 0.06 Edu (ER separate at 20%)
                </div>
                {dossier.explainability.score_factors.map((f) => (
                  <div key={f.factor} className="space-y-1">
                    <div className="flex justify-between">
                      <span>{f.factor} (w={f.weight})</span>
                      <span className="font-mono font-semibold">+{f.contribution.toFixed(2)} pts ({f.raw_score.toFixed(1)}/100)</span>
                    </div>
                    <div className="h-2 rounded-full bg-muted overflow-hidden">
                      <div
                        className="h-full rounded-full bg-gradient-to-r from-blue-500 to-violet-500"
                        style={{ width: `${Math.min(100, f.raw_score)}%` }}
                      />
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}

          {tab === "gaps" && (
            <div className="space-y-3 text-xs">
              <AlertBanner
                tone="info"
                title="Non-Disqualifying Skill Gap Guidance"
                description={dossier.skill_gaps.policy_note}
              />
              {dossier.skill_gaps.learning_recommendations.length === 0 ? (
                <div className="rounded-xl border p-4 text-muted-foreground">No skill gaps identified for this job.</div>
              ) : (
                dossier.skill_gaps.learning_recommendations.map((rec) => (
                  <div key={rec.skill} className="rounded-xl border p-3.5 space-y-1">
                    <div className="flex items-center justify-between">
                      <span className="font-semibold">{rec.skill}</span>
                      <Badge tone={rec.priority === "High" ? "rose" : rec.priority === "Medium" ? "amber" : "neutral"}>
                        {rec.priority} ({rec.requirement_tier})
                      </Badge>
                    </div>
                    <div className="text-muted-foreground">{rec.recommended_topic}</div>
                    <div className="text-[11px] text-muted-foreground italic">{rec.note}</div>
                  </div>
                ))
              )}
            </div>
          )}
        </div>
      </aside>
    </div>
  );
}

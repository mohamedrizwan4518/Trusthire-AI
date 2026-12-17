import { Layers } from "lucide-react";
import { useEvaluatedDossiers } from "@/hooks/useEvaluatedDossiers";
import { AlertBanner, Badge, Card, EmptyState, LoadingSkeleton } from "@/components/ui/primitives";
import { DossierSelectorBar } from "@/components/DossierSelectorBar";
import { SkillBadge } from "@/components/ui/SkillBadge";

export function SkillGapsPage() {
  const { jobs, jobId, setJobId, dossiers, selectedCandidateId, setSelectedCandidateId, activeDossier, loading, error } =
    useEvaluatedDossiers();

  if (loading) return <LoadingSkeleton rows={4} />;

  const gaps = activeDossier?.skill_gaps;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-semibold tracking-tight">Skill Gap Analysis</h1>
        <p className="text-xs text-muted-foreground">
          Compare candidate skills against Mandatory, Preferred, and Optional job requirements with prioritized learning recommendations.
        </p>
      </div>

      <DossierSelectorBar
        jobs={jobs}
        jobId={jobId}
        onSelectJob={setJobId}
        dossiers={dossiers}
        selectedCandidateId={selectedCandidateId}
        onSelectCandidate={setSelectedCandidateId}
      />

      {error && <AlertBanner tone="error" title="Error loading skill gaps" description={error} />}

      <AlertBanner
        tone="info"
        title="Non-Disqualification Policy"
        description={gaps?.policy_note || "Candidates are never automatically marked unsuitable due to missing optional or preferred skills."}
      />

      {!activeDossier || !gaps ? (
        <EmptyState
          icon={Layers}
          title="No skill gap analysis available"
          description="Run Candidate Matching for a job opening to inspect missing skills and learning topics."
        />
      ) : (
        <div className="space-y-6">
          <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
            <Card className="p-4 space-y-2">
              <div className="text-xs font-semibold">Existing Skills</div>
              <div className="flex flex-wrap gap-1.5">
                {gaps.existing_skills.map((s) => <SkillBadge key={s} skill={s} />)}
              </div>
            </Card>
            <Card className="p-4 space-y-2">
              <div className="text-xs font-semibold">Missing Mandatory</div>
              <div className="flex flex-wrap gap-1.5">
                {gaps.missing_mandatory.length > 0 ? (
                  gaps.missing_mandatory.map((s) => <Badge key={s} tone="rose">{s}</Badge>)
                ) : (
                  <span className="text-xs text-muted-foreground">None</span>
                )}
              </div>
            </Card>
            <Card className="p-4 space-y-2">
              <div className="text-xs font-semibold">Missing Preferred</div>
              <div className="flex flex-wrap gap-1.5">
                {gaps.missing_preferred.length > 0 ? (
                  gaps.missing_preferred.map((s) => <Badge key={s} tone="amber">{s}</Badge>)
                ) : (
                  <span className="text-xs text-muted-foreground">None</span>
                )}
              </div>
            </Card>
            <Card className="p-4 space-y-2">
              <div className="text-xs font-semibold">Missing Optional</div>
              <div className="flex flex-wrap gap-1.5">
                {gaps.missing_optional.length > 0 ? (
                  gaps.missing_optional.map((s) => <Badge key={s}>{s}</Badge>)
                ) : (
                  <span className="text-xs text-muted-foreground">None</span>
                )}
              </div>
            </Card>
          </div>

          <Card className="p-5">
            <h2 className="text-sm font-semibold mb-3">Prioritized Learning Recommendations</h2>
            {gaps.learning_recommendations.length === 0 ? (
              <p className="text-xs text-muted-foreground">No skill gaps identified for this candidate.</p>
            ) : (
              <div className="space-y-2.5">
                {gaps.learning_recommendations.map((rec) => (
                  <div key={rec.skill} className="rounded-xl border p-3 text-xs flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2">
                    <div>
                      <div className="font-semibold flex items-center gap-2">
                        <span>{rec.skill}</span>
                        <Badge tone={rec.priority === "High" ? "rose" : rec.priority === "Medium" ? "amber" : "neutral"}>
                          {rec.priority} Priority ({rec.requirement_tier})
                        </Badge>
                        {rec.has_related_skill && (
                          <Badge tone="blue">Related: {rec.has_related_skill}</Badge>
                        )}
                      </div>
                      <div className="mt-1 text-muted-foreground">{rec.recommended_topic}</div>
                    </div>
                    <div className="text-[11px] text-muted-foreground sm:text-right max-w-xs">{rec.note}</div>
                  </div>
                ))}
              </div>
            )}
          </Card>
        </div>
      )}
    </div>
  );
}

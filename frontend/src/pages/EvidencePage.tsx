import { ShieldCheck } from "lucide-react";
import { useEvaluatedDossiers } from "@/hooks/useEvaluatedDossiers";
import { AlertBanner, Badge, Card, EmptyState, LoadingSkeleton } from "@/components/ui/primitives";
import { DossierSelectorBar } from "@/components/DossierSelectorBar";

export function EvidencePage() {
  const { jobs, jobId, setJobId, dossiers, selectedCandidateId, setSelectedCandidateId, activeDossier, loading, error } =
    useEvaluatedDossiers();

  if (loading) return <LoadingSkeleton rows={4} />;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-semibold tracking-tight">Skill Evidence Verification</h1>
        <p className="text-xs text-muted-foreground">
          Resume-Based Evidence Assessment across projects, work experience, internships, certifications, and education.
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

      {error && <AlertBanner tone="error" title="Error loading evidence" description={error} />}

      <AlertBanner
        tone="warning"
        title="Resume-Based Evidence Assessment — Limitations"
        description={
          activeDossier?.evidence.limitations ||
          "Evidence checks locate supporting snippets inside the uploaded resume only. Missing evidence does not prove a candidate lacks a skill."
        }
      />

      {!activeDossier ? (
        <EmptyState
          icon={ShieldCheck}
          title="No evaluated candidate evidence"
          description="Run Candidate Matching for a job opening to generate skill evidence assessments."
        />
      ) : (
        <>
          <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
            {Object.entries(activeDossier.evidence.summary_counts).map(([tier, count]) => (
              <Card key={tier} className="p-4">
                <div className="text-xs text-muted-foreground">{tier}</div>
                <div className="mt-1 text-2xl font-mono font-semibold">{count}</div>
              </Card>
            ))}
          </div>

          <Card className="p-4 overflow-x-auto">
            <table className="w-full text-xs">
              <thead>
                <tr className="border-b text-left text-muted-foreground">
                  <th className="py-2 pr-3">Skill Claim</th>
                  <th className="py-2 pr-3">Classification</th>
                  <th className="py-2 pr-3">Evidence Source</th>
                  <th className="py-2 pr-3">Score</th>
                  <th className="py-2 pr-3">Supporting Resume Snippet</th>
                  <th className="py-2">Label</th>
                </tr>
              </thead>
              <tbody className="divide-y">
                {activeDossier.evidence.skills_evidence.map((ev) => (
                  <tr key={ev.skill_name} className="align-top hover:bg-muted/30">
                    <td className="py-3 pr-3 font-medium">{ev.skill_name}</td>
                    <td className="py-3 pr-3">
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
                    </td>
                    <td className="py-3 pr-3 capitalize">{ev.evidence_source.replace(/_/g, " ")}</td>
                    <td className="py-3 pr-3 font-mono">{ev.evidence_score.toFixed(1)}</td>
                    <td className="py-3 pr-3 max-w-md text-muted-foreground">{ev.snippet}</td>
                    <td className="py-3"><Badge tone="violet">{ev.assessment_label}</Badge></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </Card>
        </>
      )}
    </div>
  );
}

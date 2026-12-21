import { Sparkles } from "lucide-react";
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { useEvaluatedDossiers } from "@/hooks/useEvaluatedDossiers";
import { AlertBanner, Badge, Card, EmptyState, LoadingSkeleton } from "@/components/ui/primitives";
import { DossierSelectorBar } from "@/components/DossierSelectorBar";

export function ExplainabilityPage() {
  const { jobs, jobId, setJobId, dossiers, selectedCandidateId, setSelectedCandidateId, activeDossier, loading, error } =
    useEvaluatedDossiers();

  if (loading) return <LoadingSkeleton rows={4} />;

  const xai = activeDossier?.explainability;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-semibold tracking-tight">Explainable AI (XAI)</h1>
        <p className="text-xs text-muted-foreground">
          Deterministic, score-consistent explanations detailing satisfied requirements, evidence, and limiting factors.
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

      {error && <AlertBanner tone="error" title="Error loading XAI" description={error} />}

      {!activeDossier || !xai ? (
        <EmptyState
          icon={Sparkles}
          title="No XAI explanation available"
          description="Run Candidate Matching for a job opening to generate transparent candidate explanations."
        />
      ) : (
        <div className="space-y-6">
          <Card className="p-5 space-y-3">
            <div className="flex items-center justify-between">
              <h2 className="text-sm font-semibold">Grounded Explanation Summary</h2>
              <Badge tone="blue" className="font-mono">CTFS {activeDossier.ctfs.total_ctfs.toFixed(1)}</Badge>
            </div>
            <p className="text-sm leading-relaxed">{xai.narrative_explanation}</p>
            <p className="text-[11px] text-muted-foreground">{xai.decision_support_disclaimer}</p>
          </Card>

          <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
            <Card className="lg:col-span-6 p-5 space-y-3">
              <div>
                <h3 className="text-sm font-semibold">Weighted Score Factor Contributions</h3>
                <p className="text-[11px] font-mono text-muted-foreground">
                  JF = 0.55 ReqMatch + 0.29 Semantic + 0.10 TF-IDF + 0.06 Education (ER kept separate at 0.20 CTFS weight)
                </p>
              </div>
              <div className="h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={xai.score_factors} layout="vertical">
                    <CartesianGrid strokeDasharray="3 3" opacity={0.2} />
                    <XAxis type="number" domain={[0, 35]} tick={{ fontSize: 11 }} />
                    <YAxis type="category" dataKey="factor" width={140} tick={{ fontSize: 11 }} />
                    <Tooltip />
                    <Bar dataKey="contribution" fill="#7C3AED" radius={[0, 6, 6, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </Card>

            <Card className="lg:col-span-6 p-5 space-y-4 text-xs">
              <div>
                <h3 className="text-sm font-semibold mb-1.5">Satisfied Requirements</h3>
                <ul className="list-disc pl-4 space-y-1 text-muted-foreground">
                  {xai.satisfied_requirements.map((req, idx) => (
                    <li key={idx}>{req}</li>
                  ))}
                </ul>
              </div>
              <div>
                <h3 className="text-sm font-semibold mb-1.5">Missing Requirements</h3>
                <div className="flex flex-wrap gap-1.5">
                  {xai.missing_requirements.mandatory.map((m) => (
                    <Badge key={m} tone="rose">Mandatory: {m}</Badge>
                  ))}
                  {xai.missing_requirements.preferred.map((p) => (
                    <Badge key={p} tone="amber">Preferred: {p}</Badge>
                  ))}
                </div>
              </div>
              <div>
                <h3 className="text-sm font-semibold mb-1.5">Unavailable Information</h3>
                <div className="flex flex-wrap gap-1.5">
                  {xai.unavailable_information.length > 0 ? (
                    xai.unavailable_information.map((u) => <Badge key={u}>{u}</Badge>)
                  ) : (
                    <span className="text-muted-foreground">All standard resume sections detected.</span>
                  )}
                </div>
              </div>
            </Card>
          </div>
        </div>
      )}
    </div>
  );
}

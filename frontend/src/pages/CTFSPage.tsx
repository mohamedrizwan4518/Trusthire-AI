import { useState } from "react";
import { Award, RotateCcw, Sliders } from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  PolarAngleAxis,
  PolarGrid,
  PolarRadiusAxis,
  Radar,
  RadarChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { useEvaluatedDossiers } from "@/hooks/useEvaluatedDossiers";
import { AlertBanner, Badge, Button, Card, EmptyState, LoadingSkeleton } from "@/components/ui/primitives";
import { ScoreRing } from "@/components/ui/ScoreRing";
import { DossierSelectorBar } from "@/components/DossierSelectorBar";

const DEFAULT_WEIGHTS = { jf: 35, se: 25, er: 20, co: 10, au: 10 };

export function CTFSPage() {
  const { jobs, jobId, setJobId, dossiers, selectedCandidateId, setSelectedCandidateId, activeDossier, loading, error } =
    useEvaluatedDossiers();
  const [weights, setWeights] = useState(DEFAULT_WEIGHTS);

  if (loading) return <LoadingSkeleton rows={4} />;

  const wSum = Math.max(1, weights.jf + weights.se + weights.er + weights.co + weights.au);
  const norm = {
    jf: weights.jf / wSum,
    se: weights.se / wSum,
    er: weights.er / wSum,
    co: weights.co / wSum,
    au: weights.au / wSum,
  };

  const simulatedCtfs = activeDossier
    ? norm.jf * activeDossier.ctfs.jf_score +
      norm.se * activeDossier.ctfs.se_score +
      norm.er * activeDossier.ctfs.er_score +
      norm.co * activeDossier.ctfs.co_score +
      norm.au * activeDossier.ctfs.au_score
    : 0;

  const isCustomWeights =
    weights.jf !== DEFAULT_WEIGHTS.jf ||
    weights.se !== DEFAULT_WEIGHTS.se ||
    weights.er !== DEFAULT_WEIGHTS.er ||
    weights.co !== DEFAULT_WEIGHTS.co ||
    weights.au !== DEFAULT_WEIGHTS.au;

  const chartData = activeDossier
    ? [
        { name: "Job Fit", score: activeDossier.ctfs.jf_score },
        { name: "Evidence", score: activeDossier.ctfs.se_score },
        { name: "Experience", score: activeDossier.ctfs.er_score },
        { name: "Consistency", score: activeDossier.ctfs.co_score },
        { name: "Doc Signals", score: activeDossier.ctfs.au_score },
      ]
    : [];

  const components = activeDossier?.ctfs.component_breakdown?.components || {};

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-semibold tracking-tight">Candidate Trust & Fit Score (CTFS)</h1>
        <p className="text-xs font-mono text-muted-foreground">
          CTFS = 0.35 JF + 0.25 SE + 0.20 ER + 0.10 CO + 0.10 AU &nbsp;&middot;&nbsp; JF = 0.55 ReqMatch + 0.29 Semantic + 0.10 TF-IDF + 0.06 Education (ER scored independently at 20%)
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

      {error && <AlertBanner tone="error" title="Error loading CTFS" description={error} />}

      <AlertBanner
        tone="info"
        title="Proposed Research Parameters Notice"
        description="CTFS weights (0.35, 0.25, 0.20, 0.10, 0.10) are proposed research parameters pending experimental validation. Use the sensitivity simulator below to explore weight impact without modifying persisted scores."
      />

      {!activeDossier ? (
        <EmptyState
          icon={Award}
          title="No CTFS scores computed"
          description="Run Candidate Matching on a job opening to inspect detailed CTFS component decompositions."
        />
      ) : (
        <>
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
            <Card className="lg:col-span-4 p-5 flex flex-col justify-between space-y-4">
              <div className="flex items-center gap-4">
                <ScoreRing value={activeDossier.ctfs.total_ctfs} label="Official" size={72} />
                <div>
                  <div className="text-xs text-muted-foreground">Total CTFS</div>
                  <div className="text-3xl font-mono font-bold text-primary">
                    {activeDossier.ctfs.total_ctfs.toFixed(1)}
                  </div>
                  {isCustomWeights && (
                    <div className="mt-1 text-xs font-mono text-secondary">
                      Simulated: {simulatedCtfs.toFixed(1)} (
                      {simulatedCtfs >= activeDossier.ctfs.total_ctfs ? "+" : ""}
                      {(simulatedCtfs - activeDossier.ctfs.total_ctfs).toFixed(1)})
                    </div>
                  )}
                </div>
              </div>
              <p className="text-xs text-muted-foreground leading-relaxed">
                {activeDossier.ctfs.narrative_explanation}
              </p>
              {activeDossier.ctfs.missing_information.length > 0 && (
                <div className="pt-3 border-t">
                  <div className="text-xs font-medium mb-1">Missing Information (Transparent)</div>
                  <div className="flex flex-wrap gap-1">
                    {activeDossier.ctfs.missing_information.map((m) => (
                      <Badge key={m} tone="amber">{m}</Badge>
                    ))}
                  </div>
                </div>
              )}
            </Card>

            <Card className="lg:col-span-4 p-5">
              <div className="text-sm font-semibold mb-2">5-Pillar Radar</div>
              <div className="h-60">
                <ResponsiveContainer width="100%" height="100%">
                  <RadarChart data={chartData}>
                    <PolarGrid strokeOpacity={0.25} />
                    <PolarAngleAxis dataKey="name" tick={{ fontSize: 11 }} />
                    <PolarRadiusAxis domain={[0, 100]} tick={{ fontSize: 10 }} />
                    <Tooltip />
                    <Radar dataKey="score" stroke="#7C3AED" fill="#7C3AED" fillOpacity={0.32} />
                  </RadarChart>
                </ResponsiveContainer>
              </div>
            </Card>

            <Card className="lg:col-span-4 p-5">
              <div className="text-sm font-semibold mb-2">Component Scores</div>
              <div className="h-60">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={chartData}>
                    <CartesianGrid strokeDasharray="3 3" opacity={0.2} />
                    <XAxis dataKey="name" tick={{ fontSize: 10 }} />
                    <YAxis domain={[0, 100]} tick={{ fontSize: 10 }} />
                    <Tooltip />
                    <Bar dataKey="score" fill="#3B82F6" radius={[6, 6, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </Card>
          </div>

          {/* Interactive Weight Sensitivity Explorer */}
          <Card className="p-5 space-y-4">
            <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2">
              <div>
                <h2 className="text-sm font-semibold flex items-center gap-2">
                  <Sliders className="h-4 w-4 text-secondary" />
                  Interactive CTFS Weight Sensitivity Explorer
                </h2>
                <p className="text-xs text-muted-foreground">
                  Research Simulation Mode — adjust component priorities and see normalized weights in real time.
                </p>
              </div>
              <Button variant="outline" size="sm" onClick={() => setWeights(DEFAULT_WEIGHTS)}>
                <RotateCcw className="h-3.5 w-3.5" /> Reset Proposed Defaults
              </Button>
            </div>
            <div className="grid grid-cols-1 sm:grid-cols-5 gap-4 text-xs">
              {[
                { key: "jf", label: "Job Fit (JF)", val: norm.jf },
                { key: "se", label: "Skill Evidence (SE)", val: norm.se },
                { key: "er", label: "Experience (ER)", val: norm.er },
                { key: "co", label: "Consistency (CO)", val: norm.co },
                { key: "au", label: "Doc Signals (AU)", val: norm.au },
              ].map((slider) => (
                <div key={slider.key} className="rounded-xl border p-3 space-y-2">
                  <div className="flex justify-between font-medium">
                    <span>{slider.label}</span>
                    <span className="font-mono text-primary">{(slider.val * 100).toFixed(0)}%</span>
                  </div>
                  <input
                    type="range"
                    min={0}
                    max={100}
                    value={weights[slider.key as keyof typeof weights]}
                    onChange={(e) =>
                      setWeights((prev) => ({ ...prev, [slider.key]: Number(e.target.value) }))
                    }
                    className="w-full accent-blue-600"
                  />
                </div>
              ))}
            </div>
          </Card>

          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            {Object.entries(components).map(([code, comp]: [string, any]) => (
              <Card key={code} className="p-4 space-y-2 text-xs">
                <div className="flex items-center justify-between">
                  <span className="font-semibold">{code}: {comp.name}</span>
                  <Badge tone="violet" className="font-mono">{comp.score.toFixed(1)} (w={comp.weight})</Badge>
                </div>
                <div><span className="text-muted-foreground">Method:</span> {comp.calculation_method}</div>
                <div><span className="text-muted-foreground">Normalization:</span> {comp.normalization}</div>
                <div className="text-muted-foreground italic">{comp.limitations}</div>
              </Card>
            ))}
          </div>
        </>
      )}
    </div>
  );
}

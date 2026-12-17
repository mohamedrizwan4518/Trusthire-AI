import { useEffect, useState } from "react";
import { Scale } from "lucide-react";
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { apiRequest } from "@/lib/api";
import { useAuth } from "@/context/AuthContext";
import type { FairnessEvaluationResult } from "@/types/api";
import {
  AlertBanner,
  Badge,
  Button,
  Card,
  EmptyState,
  Input,
  Textarea,
} from "@/components/ui/primitives";

const SAMPLE_SYNTHETIC_DATASET = JSON.stringify(
  [
    { protected_group: "Cohort A", score: 82.5, qualified: 1 },
    { protected_group: "Cohort A", score: 74.0, qualified: 1 },
    { protected_group: "Cohort A", score: 63.0, qualified: 0 },
    { protected_group: "Cohort A", score: 48.0, qualified: 0 },
    { protected_group: "Cohort B", score: 79.0, qualified: 1 },
    { protected_group: "Cohort B", score: 66.5, qualified: 1 },
    { protected_group: "Cohort B", score: 54.0, qualified: 0 },
    { protected_group: "Cohort B", score: 45.0, qualified: 0 },
  ],
  null,
  2
);

export function FairnessPage() {
  const { pushNotification } = useAuth();
  const [datasetName, setDatasetName] = useState("synthetic_audit_cohort");
  const [recordsJson, setRecordsJson] = useState(SAMPLE_SYNTHETIC_DATASET);
  const [result, setResult] = useState<FairnessEvaluationResult | null>(null);
  const [history, setHistory] = useState<FairnessEvaluationResult[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [running, setRunning] = useState(false);

  const loadHistory = () => {
    apiRequest<FairnessEvaluationResult[]>("/fairness/history")
      .then((h) => {
        setHistory(h);
        if (h.length > 0 && !result) setResult(h[0]);
      })
      .catch(() => {});
  };

  useEffect(() => {
    loadHistory();
  }, []);

  const runFairness = async (recordsOverride?: any[]) => {
    setError(null);
    setRunning(true);
    try {
      const parsed = recordsOverride ?? JSON.parse(recordsJson);
      const res = await apiRequest<FairnessEvaluationResult>("/fairness/evaluate", {
        method: "POST",
        body: JSON.stringify({
          dataset_name: datasetName,
          protected_attribute: "protected_group",
          score_threshold: 60,
          records: parsed,
        }),
      });
      setResult(res);
      pushNotification(`Fairness audit complete: ${res.dataset_name}`);
      loadHistory();
    } catch (e: any) {
      setError(e.message || "Invalid JSON or fairness request.");
    } finally {
      setRunning(false);
    }
  };

  const chartData = result?.data_available
    ? Object.entries(result.group_metrics).map(([grp, m]) => ({
        group: grp,
        selection_rate: Number((m.selection_rate * 100).toFixed(1)),
        tpr: m.true_positive_rate !== null ? Number((m.true_positive_rate * 100).toFixed(1)) : 0,
      }))
    : [];

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-semibold tracking-tight">Fairness & Bias Evaluation</h1>
        <p className="text-xs text-muted-foreground">
          Separate fairness measurement module using consented or synthetic benchmark cohorts. Protected traits are never inferred or used in scoring.
        </p>
      </div>

      {error && <AlertBanner tone="error" title="Fairness Evaluation Error" description={error} />}

      <Card className="p-5 space-y-3">
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
          <div>
            <label className="block text-xs font-medium mb-1">Dataset Name</label>
            <Input value={datasetName} onChange={(e) => setDatasetName(e.target.value)} />
          </div>
          <div className="flex items-end gap-2">
            <Button size="sm" onClick={() => runFairness()} disabled={running}>
              {running ? "Evaluating..." : "Run Fairness Audit"}
            </Button>
            <Button
              size="sm"
              variant="outline"
              onClick={() => runFairness([{ score: 80 }, { score: 65 }])}
              disabled={running}
            >
              Test Unlabeled Dataset
            </Button>
          </div>
        </div>
        <div>
          <label className="block text-xs font-medium mb-1">
            Evaluation Cohort JSON (synthetic/consented labels only)
          </label>
          <Textarea
            rows={5}
            className="font-mono text-xs"
            value={recordsJson}
            onChange={(e) => setRecordsJson(e.target.value)}
          />
        </div>
      </Card>

      {!result ? (
        <EmptyState
          icon={Scale}
          title="No fairness audit run yet"
          description="Run an audit using the synthetic evaluation cohort above to compute Selection Rate, Demographic Parity Difference, and Equal Opportunity Difference."
        />
      ) : !result.data_available ? (
        <AlertBanner tone="warning" title={result.status_message} description={result.mitigation_recommendations[0]} />
      ) : (
        <div className="space-y-6">
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
            <Card className="p-4">
              <div className="text-xs text-muted-foreground">Overall Selection Rate</div>
              <div className="mt-1 text-2xl font-mono font-semibold">
                {((result.selection_rate_overall ?? 0) * 100).toFixed(1)}%
              </div>
            </Card>
            <Card className="p-4">
              <div className="text-xs text-muted-foreground">Demographic Parity Diff (DPD)</div>
              <div className="mt-1 text-2xl font-mono font-semibold">
                {result.demographic_parity_diff?.toFixed(3)}
              </div>
            </Card>
            <Card className="p-4">
              <div className="text-xs text-muted-foreground">Equal Opportunity Diff (EOD)</div>
              <div className="mt-1 text-2xl font-mono font-semibold">
                {result.equal_opportunity_diff !== null ? result.equal_opportunity_diff.toFixed(3) : "N/A"}
              </div>
            </Card>
          </div>

          {result.bias_alerts.length > 0 ? (
            <div className="space-y-2">
              {result.bias_alerts.map((a, idx) => (
                <AlertBanner key={idx} tone="warning" title={`Bias Alert: ${a.metric}`} description={a.message} />
              ))}
            </div>
          ) : (
            <AlertBanner
              tone="success"
              title="No Disparity Alerts Above 0.10 Threshold"
              description="Note: Passing group thresholds on a sample cohort does not guarantee absence of bias across all subgroups."
            />
          )}

          <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
            <Card className="lg:col-span-6 p-5">
              <h2 className="text-sm font-semibold mb-3">Group Comparison (%)</h2>
              <div className="h-60">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={chartData}>
                    <CartesianGrid strokeDasharray="3 3" opacity={0.2} />
                    <XAxis dataKey="group" tick={{ fontSize: 11 }} />
                    <YAxis domain={[0, 100]} tick={{ fontSize: 11 }} />
                    <Tooltip />
                    <Bar dataKey="selection_rate" name="Selection Rate %" fill="#2563EB" radius={[4, 4, 0, 0]} />
                    <Bar dataKey="tpr" name="True Positive Rate %" fill="#7C3AED" radius={[4, 4, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </Card>

            <Card className="lg:col-span-6 p-5 space-y-3 text-xs">
              <h2 className="text-sm font-semibold">Mitigation & Limitations</h2>
              <div>
                <div className="font-medium mb-1">Recommended Mitigations</div>
                <ul className="list-disc pl-4 space-y-1 text-muted-foreground">
                  {result.mitigation_recommendations.map((m, i) => (
                    <li key={i}>{m}</li>
                  ))}
                </ul>
              </div>
              {history.length > 0 && (
                <div className="pt-2 border-t flex items-center gap-2 flex-wrap">
                  <span className="text-muted-foreground">Recent runs:</span>
                  {history.slice(0, 4).map((h) => (
                    <Badge key={h.id} tone={h.data_available ? "blue" : "neutral"}>
                      {h.dataset_name}
                    </Badge>
                  ))}
                </div>
              )}
            </Card>
          </div>
        </div>
      )}
    </div>
  );
}

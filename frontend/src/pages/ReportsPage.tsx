import { useEffect, useState } from "react";
import { Download, FlaskConical } from "lucide-react";
import { Bar, BarChart, CartesianGrid, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { apiRequest, downloadExportFile } from "@/lib/api";
import { useAuth } from "@/context/AuthContext";
import type { EvaluationStatusResponse, JobDescription } from "@/types/api";
import { AlertBanner, Badge, Button, Card } from "@/components/ui/primitives";

const REPORT_TYPES = [
  { key: "candidate_analysis", label: "Candidate Analysis Report" },
  { key: "resume_extraction", label: "Resume Extraction Report" },
  { key: "job_matching", label: "Job Matching Report" },
  { key: "ctfs", label: "CTFS Report" },
  { key: "evidence_assessment", label: "Evidence Assessment Report" },
  { key: "fairness_evaluation", label: "Fairness Evaluation Report" },
  { key: "skill_gap", label: "Skill Gap Report" },
];

export function ReportsPage() {
  const { pushNotification } = useAuth();
  const [jobs, setJobs] = useState<JobDescription[]>([]);
  const [jobId, setJobId] = useState<number | null>(null);
  const [evalStatus, setEvalStatus] = useState<EvaluationStatusResponse | null>(null);
  const [runningEval, setRunningEval] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    apiRequest<JobDescription[]>("/jobs")
      .then((list) => {
        setJobs(list);
        if (list.length > 0) setJobId(list[0].id);
      })
      .catch(() => {});

    apiRequest<EvaluationStatusResponse>("/evaluation/status")
      .then(setEvalStatus)
      .catch(() => {});
  }, []);

  const handleDownload = async (reportType: string, fmt: "pdf" | "csv" | "xlsx") => {
    setError(null);
    try {
      await downloadExportFile(reportType, fmt, jobId);
      pushNotification(`Exported ${reportType}.${fmt}`);
    } catch (e: any) {
      setError(e.message);
    }
  };

  const handleRunEvaluation = async () => {
    setError(null);
    setRunningEval(true);
    try {
      const res = await apiRequest<EvaluationStatusResponse>("/evaluation/run", { method: "POST" });
      setEvalStatus(res);
      pushNotification("Experimental benchmark evaluation completed");
    } catch (e: any) {
      setError(e.message);
    } finally {
      setRunningEval(false);
    }
  };

  const chartData =
    evalStatus?.results?.method_comparison.map((m) => ({
      method: m.method_name.replace(" Matching", "").replace("Proposed TrustHire AI ", "TrustHire "),
      "Precision@5": Number((m.precision_at_5 * 100).toFixed(1)),
      "Recall@5": Number((m.recall_at_5 * 100).toFixed(1)),
      "NDCG@5": Number((m.ndcg_at_5 * 100).toFixed(1)),
    })) || [];

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div>
          <h1 className="text-xl font-semibold tracking-tight">Reports & Experimental Evaluation</h1>
          <p className="text-xs text-muted-foreground">
            Export PDF, CSV, and Excel reports from actual persisted results, or run the reproducible IEEE benchmark.
          </p>
        </div>
        {jobs.length > 0 && (
          <select
            value={jobId ?? ""}
            onChange={(e) => setJobId(Number(e.target.value))}
            className="h-9 rounded-lg border bg-background px-3 text-xs"
          >
            {jobs.map((j) => (
              <option key={j.id} value={j.id}>{j.title}</option>
            ))}
          </select>
        )}
      </div>

      {error && <AlertBanner tone="error" title="Export / Evaluation Error" description={error} />}

      <Card className="p-5 space-y-4">
        <h2 className="text-sm font-semibold">Download Analytical Reports</h2>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
          {REPORT_TYPES.map((rt) => (
            <div key={rt.key} className="rounded-xl border p-3.5 flex items-center justify-between gap-2">
              <span className="text-xs font-medium">{rt.label}</span>
              <div className="flex items-center gap-1.5">
                {(["pdf", "csv", "xlsx"] as const).map((fmt) => (
                  <Button
                    key={fmt}
                    variant="outline"
                    size="sm"
                    onClick={() => handleDownload(rt.key, fmt)}
                  >
                    <Download className="h-3 w-3" />
                    {fmt.toUpperCase()}
                  </Button>
                ))}
              </div>
            </div>
          ))}
        </div>
      </Card>

      <Card className="p-5 space-y-4">
        <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
          <div>
            <h2 className="text-sm font-semibold flex items-center gap-2">
              <FlaskConical className="h-4 w-4 text-secondary" />
              IEEE Experimental Evaluation (TrustHire-Bench-v1)
            </h2>
            <p className="text-xs text-muted-foreground">
              Metrics are computed live from actual pipeline execution; never hardcoded or fabricated.
            </p>
          </div>
          <div className="flex items-center gap-2">
            <Badge tone={evalStatus?.status === "Evaluated" ? "emerald" : "amber"}>
              {evalStatus?.status || "Not Evaluated"}
            </Badge>
            <Button size="sm" onClick={handleRunEvaluation} disabled={runningEval}>
              {runningEval ? "Running Benchmark..." : "Run Reproducible Benchmark"}
            </Button>
          </div>
        </div>

        {evalStatus?.status !== "Evaluated" || !evalStatus.results ? (
          <AlertBanner
            tone="warning"
            title="Not Evaluated"
            description="Click 'Run Reproducible Benchmark' to execute Keyword, TF-IDF, Semantic, and Proposed CTFS on TrustHire-Bench-v1."
          />
        ) : (
          <div className="space-y-5">
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 text-xs">
              <Card className="p-3.5">
                <div className="text-muted-foreground">Evidence Classification Accuracy</div>
                <div className="mt-1 text-xl font-mono font-semibold">
                  {(evalStatus.results.evidence_evaluation.classification_accuracy * 100).toFixed(1)}%
                </div>
              </Card>
              <Card className="p-3.5">
                <div className="text-muted-foreground">Evidence Coverage Ratio</div>
                <div className="mt-1 text-xl font-mono font-semibold">
                  {(evalStatus.results.evidence_evaluation.evidence_coverage_ratio * 100).toFixed(1)}%
                </div>
              </Card>
              <Card className="p-3.5">
                <div className="text-muted-foreground">Total Runtime</div>
                <div className="mt-1 text-xl font-mono font-semibold">
                  {evalStatus.results.total_runtime_ms} ms
                </div>
              </Card>
            </div>

            <div className="overflow-x-auto">
              <table className="w-full text-xs">
                <thead>
                  <tr className="border-b text-left text-muted-foreground">
                    <th className="py-2 pr-3">Method</th>
                    <th className="py-2 pr-3">Precision@5</th>
                    <th className="py-2 pr-3">Recall@5</th>
                    <th className="py-2 pr-3">NDCG@5</th>
                    <th className="py-2 pr-3">F1 Score</th>
                    <th className="py-2">Avg Latency (ms)</th>
                  </tr>
                </thead>
                <tbody className="divide-y font-mono">
                  {evalStatus.results.method_comparison.map((row) => (
                    <tr key={row.method_key}>
                      <td className="py-2.5 pr-3 font-sans font-medium">{row.method_name}</td>
                      <td className="py-2.5 pr-3">{row.precision_at_5.toFixed(4)}</td>
                      <td className="py-2.5 pr-3">{row.recall_at_5.toFixed(4)}</td>
                      <td className="py-2.5 pr-3">{row.ndcg_at_5.toFixed(4)}</td>
                      <td className="py-2.5 pr-3">{row.f1_score.toFixed(4)}</td>
                      <td className="py-2.5">{row.avg_processing_ms.toFixed(2)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={chartData}>
                  <CartesianGrid strokeDasharray="3 3" opacity={0.2} />
                  <XAxis dataKey="method" tick={{ fontSize: 11 }} />
                  <YAxis domain={[0, 100]} tick={{ fontSize: 11 }} />
                  <Tooltip />
                  <Legend />
                  <Bar dataKey="Precision@5" fill="#2563EB" radius={[4, 4, 0, 0]} />
                  <Bar dataKey="Recall@5" fill="#7C3AED" radius={[4, 4, 0, 0]} />
                  <Bar dataKey="NDCG@5" fill="#10B981" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>
        )}
      </Card>
    </div>
  );
}

import type { CandidateDossier, JobDescription } from "@/types/api";
import { Badge } from "@/components/ui/primitives";

export function DossierSelectorBar({
  jobs,
  jobId,
  onSelectJob,
  dossiers,
  selectedCandidateId,
  onSelectCandidate,
}: {
  jobs: JobDescription[];
  jobId: number | null;
  onSelectJob: (id: number) => void;
  dossiers: CandidateDossier[];
  selectedCandidateId: number | null;
  onSelectCandidate: (id: number) => void;
}) {
  return (
    <div className="space-y-3">
      {jobs.length > 0 && (
        <div className="flex flex-wrap items-center gap-2">
          <span className="text-[11px] font-semibold uppercase tracking-wider text-muted-foreground">
            Job Role:
          </span>
          {jobs.map((j) => (
            <button
              key={j.id}
              onClick={() => onSelectJob(j.id)}
              className={`rounded-xl border px-3 py-1.5 text-xs font-medium transition-all ${
                jobId === j.id
                  ? "border-blue-500/40 bg-gradient-to-r from-cyan-500/15 to-blue-500/15 text-foreground shadow-xs"
                  : "bg-card hover:bg-accent text-muted-foreground"
              }`}
            >
              {j.title}
            </button>
          ))}
        </div>
      )}

      {dossiers.length > 0 && (
        <div className="flex flex-wrap items-center gap-2">
          <span className="text-[11px] font-semibold uppercase tracking-wider text-muted-foreground">
            Candidate:
          </span>
          {dossiers.map((d) => {
            const active = selectedCandidateId === d.candidate_id;
            return (
              <button
                key={d.candidate_id}
                onClick={() => onSelectCandidate(d.candidate_id)}
                className={`inline-flex items-center gap-2 rounded-xl border px-3 py-1.5 text-xs font-medium transition-all ${
                  active
                    ? "border-violet-500/40 bg-gradient-to-r from-blue-500/15 to-violet-500/15 text-foreground shadow-xs"
                    : "bg-card hover:bg-accent text-muted-foreground"
                }`}
              >
                <span>{d.candidate_name || `Candidate #${d.candidate_id}`}</span>
                <Badge tone={d.ctfs.total_ctfs >= 75 ? "emerald" : d.ctfs.total_ctfs >= 50 ? "blue" : "amber"}>
                  {d.ctfs.total_ctfs.toFixed(0)}
                </Badge>
              </button>
            );
          })}
        </div>
      )}
    </div>
  );
}

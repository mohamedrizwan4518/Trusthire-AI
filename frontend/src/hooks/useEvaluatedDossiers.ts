import { useEffect, useState } from "react";
import { apiRequest } from "@/lib/api";
import type { CandidateDossier, JobDescription } from "@/types/api";

export function useEvaluatedDossiers() {
  const [jobs, setJobs] = useState<JobDescription[]>([]);
  const [jobId, setJobId] = useState<number | null>(null);
  const [dossiers, setDossiers] = useState<CandidateDossier[]>([]);
  const [selectedCandidateId, setSelectedCandidateId] = useState<number | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    apiRequest<JobDescription[]>("/jobs")
      .then((list) => {
        setJobs(list);
        if (list.length > 0) setJobId(list[0].id);
        else setLoading(false);
      })
      .catch((e) => {
        setError(e.message);
        setLoading(false);
      });
  }, []);

  useEffect(() => {
    if (!jobId) return;
    setLoading(true);
    apiRequest<{ results: CandidateDossier[] }>(`/analysis/jobs/${jobId}/rankings`)
      .then((res) => {
        setDossiers(res.results);
        if (res.results.length > 0) {
          setSelectedCandidateId(res.results[0].candidate_id);
        } else {
          setSelectedCandidateId(null);
        }
      })
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
  }, [jobId]);

  const activeDossier =
    dossiers.find((d) => d.candidate_id === selectedCandidateId) || dossiers[0] || null;

  return {
    jobs,
    jobId,
    setJobId,
    dossiers,
    selectedCandidateId,
    setSelectedCandidateId,
    activeDossier,
    loading,
    error,
  };
}

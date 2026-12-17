export interface User {
  id: number;
  email: string;
  full_name: string;
  role: "recruiter" | "admin";
  is_active: boolean;
  created_at: string;
}

export interface ResumeSummary {
  id: number;
  candidate_id: number;
  original_filename: string;
  file_type: string;
  file_size_bytes: number;
  sha256_hash: string;
  used_ocr: boolean;
  extraction_confidence: number;
  candidate_name: string | null;
  candidate_email: string | null;
  total_experience_years: number;
  skills_count: number;
  uploaded_at: string;
}

export interface ResumeDetail extends ResumeSummary {
  extracted_text: string;
  structured_payload: Record<string, any>;
  candidate_phone: string | null;
  skills: {
    canonical_name: string;
    category: string;
    raw_mention: string;
    source_section: string;
    confidence: number;
    is_manually_edited: boolean;
  }[];
  missing_fields: string[];
}

export interface ResumeUploadItem {
  filename: string;
  status: "created" | "duplicate" | "error";
  resume_id: number | null;
  candidate_id: number | null;
  used_ocr: boolean;
  extraction_confidence: number | null;
  error_detail: string | null;
}

export interface JobDescription {
  id: number;
  created_by: number;
  title: string;
  department: string | null;
  raw_text: string;
  mandatory_skills: string[];
  preferred_skills: string[];
  optional_skills: string[];
  min_experience_years: number;
  education_requirements: string[];
  responsibilities: string[];
  technical_qualifications: string[];
  created_at: string;
  updated_at: string;
}

export interface SkillEvidenceItem {
  skill_name: string;
  evidence_source: string;
  snippet: string;
  relevance_score: number;
  evidence_score: number;
  classification: "Strong Evidence" | "Moderate Evidence" | "Limited Evidence" | "No Supporting Evidence Found";
  explanation: string;
  assessment_label: string;
}

export interface CandidateDossier {
  rank?: number;
  candidate_id: number;
  candidate_name: string | null;
  candidate_email: string | null;
  total_experience_years: number;
  job_id: number;
  job_title: string;
  ctfs_id: number;
  review_status: "pending_review" | "shortlisted_for_interview" | "hold_for_review";
  matching: {
    overall_job_fit: number;
    semantic_similarity: number;
    tfidf_similarity: number;
    keyword_score: number;
    mandatory_skill_match: number;
    preferred_skill_match: number;
    experience_relevance: number;
    education_relevance: number;
    matched_skills: string[];
    missing_skills: string[];
    related_skills: {
      required_skill: string;
      candidate_skill: string;
      similarity: number;
      basis: string;
      tier?: string;
    }[];
    score_explanation: Record<string, any>;
  };
  evidence: {
    overall_se_score: number;
    assessment_label: string;
    limitations: string;
    summary_counts: Record<string, number>;
    skills_evidence: SkillEvidenceItem[];
  };
  ctfs: {
    jf_score: number;
    se_score: number;
    er_score: number;
    co_score: number;
    au_score: number;
    total_ctfs: number;
    component_breakdown: Record<string, any>;
    missing_information: string[];
    narrative_explanation: string;
  };
  explainability: {
    narrative_explanation: string;
    satisfied_requirements: string[];
    evidence_supported_skills: {
      skill_name: string;
      classification: string;
      evidence_source: string;
      evidence_score: number;
    }[];
    missing_requirements: {
      mandatory: string[];
      preferred: string[];
      optional: string[];
    };
    score_factors: {
      factor: string;
      raw_score: number;
      weight: number;
      contribution: number;
      impact: string;
    }[];
    unavailable_information: string[];
    decision_support_disclaimer: string;
  };
  skill_gaps: {
    existing_skills: string[];
    missing_mandatory: string[];
    missing_preferred: string[];
    missing_optional: string[];
    related_skills: any[];
    learning_recommendations: {
      skill: string;
      requirement_tier: string;
      priority: string;
      has_related_skill: string | null;
      recommended_topic: string;
      note: string;
    }[];
    priority_order: string[];
    policy_note: string;
  };
  computed_at: string;
}

export interface FairnessEvaluationResult {
  id?: number;
  dataset_name: string;
  protected_attribute: string;
  data_available: boolean;
  status_message: string;
  selection_rate_overall: number | null;
  demographic_parity_diff: number | null;
  equal_opportunity_diff: number | null;
  group_metrics: Record<
    string,
    {
      count: number;
      selected_count: number;
      selection_rate: number;
      true_positive_rate: number | null;
      false_positive_rate: number | null;
      average_score: number;
    }
  >;
  bias_alerts: {
    metric: string;
    value: number;
    threshold: number;
    severity: string;
    message: string;
  }[];
  mitigation_recommendations: string[];
  definitions?: Record<string, string>;
  limitations?: string[];
  evaluated_at?: string;
}

export interface EvaluationStatusResponse {
  status: "Not Evaluated" | "Evaluated";
  message?: string;
  results: null | {
    dataset: Record<string, any>;
    embedding_backend: string;
    total_runtime_ms: number;
    method_comparison: {
      method_key: string;
      method_name: string;
      precision_at_5: number;
      recall_at_5: number;
      ndcg_at_5: number;
      f1_score: number;
      avg_processing_ms: number;
    }[];
    evidence_evaluation: {
      annotated_claims: number;
      evidence_coverage_ratio: number;
      classification_accuracy: number;
    };
    fairness_evaluation: FairnessEvaluationResult;
  };
}

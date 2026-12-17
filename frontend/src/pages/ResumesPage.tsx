import React, { useEffect, useState } from "react";
import { FileText, Pencil, Trash2, UploadCloud } from "lucide-react";
import { apiRequest } from "@/lib/api";
import { useAuth } from "@/context/AuthContext";
import type { ResumeDetail, ResumeSummary, ResumeUploadItem } from "@/types/api";
import {
  AlertBanner,
  Badge,
  Button,
  Card,
  EmptyState,
  Input,
  LoadingSkeleton,
} from "@/components/ui/primitives";
import { SkillBadge } from "@/components/ui/SkillBadge";

export function ResumesPage() {
  const { pushNotification } = useAuth();
  const [resumes, setResumes] = useState<ResumeSummary[]>([]);
  const [selected, setSelected] = useState<ResumeDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [uploading, setUploading] = useState(false);
  const [dragging, setDragging] = useState(false);
  const [uploadResults, setUploadResults] = useState<ResumeUploadItem[]>([]);
  const [error, setError] = useState<string | null>(null);

  const [editing, setEditing] = useState(false);
  const [editName, setEditName] = useState("");
  const [editEmail, setEditEmail] = useState("");
  const [editPhone, setEditPhone] = useState("");
  const [editYears, setEditYears] = useState("0");
  const [editSkills, setEditSkills] = useState("");

  const fetchResumes = async () => {
    setLoading(true);
    try {
      const list = await apiRequest<ResumeSummary[]>("/resumes");
      setResumes(list);
    } catch (e: any) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchResumes();
  }, []);

  const openDetail = async (id: number) => {
    setError(null);
    try {
      const detail = await apiRequest<ResumeDetail>(`/resumes/${id}`);
      setSelected(detail);
      setEditing(false);
      setEditName(detail.candidate_name || "");
      setEditEmail(detail.candidate_email || "");
      setEditPhone(detail.candidate_phone || "");
      setEditYears(String(detail.total_experience_years));
      setEditSkills(detail.skills.map((s) => s.canonical_name).join(", "));
    } catch (e: any) {
      setError(e.message);
    }
  };

  const uploadFileList = async (fileList: FileList | File[]) => {
    const files = Array.from(fileList);
    if (files.length === 0) return;
    setUploading(true);
    setError(null);
    const form = new FormData();
    files.forEach((f) => form.append("files", f));
    try {
      const res = await apiRequest<ResumeUploadItem[]>("/resumes/upload", {
        method: "POST",
        body: form,
      });
      setUploadResults(res);
      const createdCount = res.filter((r) => r.status === "created").length;
      if (createdCount > 0) {
        pushNotification(`Uploaded & parsed ${createdCount} resume(s)`);
      }
      await fetchResumes();
    } catch (err: any) {
      setError(err.message);
    } finally {
      setUploading(false);
    }
  };

  const handleSaveCorrection = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selected) return;
    setError(null);
    try {
      const updated = await apiRequest<ResumeDetail>(`/resumes/${selected.id}/correction`, {
        method: "PATCH",
        body: JSON.stringify({
          full_name: editName || null,
          email: editEmail || null,
          phone: editPhone || null,
          total_experience_years: Number(editYears) || 0,
          skills: editSkills.split(",").map((s) => s.trim()).filter(Boolean),
        }),
      });
      setSelected(updated);
      setEditing(false);
      pushNotification(`Updated extraction for ${updated.candidate_name || updated.original_filename}`);
      await fetchResumes();
    } catch (err: any) {
      setError(err.message);
    }
  };

  const handleDelete = async (id: number) => {
    setError(null);
    try {
      await apiRequest(`/resumes/${id}`, { method: "DELETE" });
      if (selected?.id === id) setSelected(null);
      pushNotification(`Deleted resume #${id}`);
      await fetchResumes();
    } catch (err: any) {
      setError(err.message);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-semibold tracking-tight">Resume Management</h1>
        <p className="text-xs text-muted-foreground">
          Drag & drop PDF or DOCX resumes with automatic OCR fallback, SHA-256 deduplication, and inline correction.
        </p>
      </div>

      {/* Drag & Drop Zone */}
      <label
        onDragOver={(e) => {
          e.preventDefault();
          setDragging(true);
        }}
        onDragLeave={() => setDragging(false)}
        onDrop={(e) => {
          e.preventDefault();
          setDragging(false);
          if (e.dataTransfer.files) uploadFileList(e.dataTransfer.files);
        }}
        className={`flex flex-col items-center justify-center rounded-2xl border-2 border-dashed p-6 text-center cursor-pointer transition-all ${
          dragging
            ? "border-primary bg-primary/10 scale-[1.01]"
            : "border-border bg-card/60 hover:border-primary/50 hover:bg-muted/30"
        }`}
      >
        <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-primary/10 text-primary">
          <UploadCloud className="h-5 w-5" />
        </div>
        <div className="mt-3 text-sm font-semibold">
          {uploading ? "Extracting & analyzing resumes..." : "Drop PDF or DOCX resumes here, or click to browse"}
        </div>
        <div className="mt-1 text-xs text-muted-foreground">
          Supports multi-file upload, scanned PDFs (RapidOCR), and duplicate SHA-256 detection (max 10 MB)
        </div>
        <input
          type="file"
          multiple
          accept=".pdf,.docx"
          onChange={(e) => {
            if (e.target.files) uploadFileList(e.target.files);
            e.target.value = "";
          }}
          className="hidden"
          disabled={uploading}
        />
      </label>

      {error && <AlertBanner tone="error" title="Resume Operation Error" description={error} />}

      {uploadResults.length > 0 && (
        <Card className="p-4 space-y-2">
          <div className="text-xs font-semibold">Latest Upload Diagnostics</div>
          <div className="space-y-1.5">
            {uploadResults.map((item, i) => (
              <div key={i} className="flex items-center justify-between text-xs rounded-lg bg-muted/40 px-3 py-2">
                <span className="font-medium">{item.filename}</span>
                <div className="flex items-center gap-2">
                  {item.used_ocr && <Badge tone="violet">OCR Used</Badge>}
                  <Badge
                    tone={item.status === "created" ? "emerald" : item.status === "duplicate" ? "amber" : "rose"}
                  >
                    {item.status}
                  </Badge>
                  {item.error_detail && <span className="text-muted-foreground">{item.error_detail}</span>}
                </div>
              </div>
            ))}
          </div>
        </Card>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        <Card className="lg:col-span-6 p-4">
          <h2 className="text-sm font-semibold mb-3">Uploaded Resumes ({resumes.length})</h2>
          {loading ? (
            <LoadingSkeleton rows={4} />
          ) : resumes.length === 0 ? (
            <EmptyState
              icon={FileText}
              title="No resumes uploaded"
              description="Drag and drop PDF or DOCX resumes above to run structured extraction."
            />
          ) : (
            <div className="space-y-2.5 max-h-[540px] overflow-y-auto pr-1">
              {resumes.map((r) => (
                <div
                  key={r.id}
                  onClick={() => openDetail(r.id)}
                  className={`cursor-pointer rounded-xl border p-3.5 transition-all ${
                    selected?.id === r.id ? "border-primary bg-primary/5 shadow-xs" : "hover:bg-muted/40"
                  }`}
                >
                  <div className="flex items-start justify-between gap-2">
                    <div>
                      <div className="text-sm font-medium">{r.candidate_name || "Unnamed Candidate"}</div>
                      <div className="text-xs text-muted-foreground">{r.original_filename}</div>
                    </div>
                    <div className="flex items-center gap-1.5">
                      {r.used_ocr && <Badge tone="violet">OCR</Badge>}
                      <Badge tone="blue">{Math.round(r.extraction_confidence * 100)}% conf</Badge>
                      <button
                        onClick={(ev) => {
                          ev.stopPropagation();
                          handleDelete(r.id);
                        }}
                        aria-label={`Delete ${r.original_filename}`}
                        className="p-1 rounded hover:bg-rose-500/10 text-rose-400"
                      >
                        <Trash2 className="h-3.5 w-3.5" />
                      </button>
                    </div>
                  </div>
                  <div className="mt-2.5 h-1.5 w-full rounded-full bg-muted overflow-hidden">
                    <div
                      className="h-full rounded-full bg-gradient-to-r from-blue-500 to-emerald-500"
                      style={{ width: `${Math.round(r.extraction_confidence * 100)}%` }}
                    />
                  </div>
                  <div className="mt-2 flex items-center gap-3 text-[11px] text-muted-foreground">
                    <span>{r.skills_count} skills</span>
                    <span>&middot;</span>
                    <span>{r.total_experience_years} yrs exp</span>
                    <span>&middot;</span>
                    <span>{r.file_type.toUpperCase()}</span>
                  </div>
                </div>
              ))}
            </div>
          )}
        </Card>

        <Card className="lg:col-span-6 p-5">
          {!selected ? (
            <EmptyState
              icon={FileText}
              title="Select a resume"
              description="Inspect extracted fields, missing information flags, and make manual corrections if needed."
            />
          ) : (
            <div className="space-y-4">
              <div className="flex items-center justify-between">
                <div>
                  <h2 className="text-sm font-semibold">{selected.candidate_name || "Unnamed Candidate"}</h2>
                  <p className="text-xs text-muted-foreground">
                    Confidence: {(selected.extraction_confidence * 100).toFixed(0)}% &middot; SHA-256:{" "}
                    <span className="font-mono">{selected.sha256_hash.slice(0, 12)}...</span>
                  </p>
                </div>
                <Button variant="outline" size="sm" onClick={() => setEditing((v) => !v)}>
                  <Pencil className="h-3.5 w-3.5" />
                  {editing ? "Cancel" : "Correct Extraction"}
                </Button>
              </div>

              {selected.missing_fields.length > 0 && (
                <AlertBanner
                  tone="warning"
                  title="Fields not detected in document"
                  description={`Missing: ${selected.missing_fields.join(", ")}. TrustHire AI never invents missing candidate details.`}
                />
              )}

              {editing ? (
                <form onSubmit={handleSaveCorrection} className="space-y-3 border-t pt-3">
                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                    <div>
                      <label className="block text-xs font-medium mb-1">Full Name</label>
                      <Input value={editName} onChange={(e) => setEditName(e.target.value)} />
                    </div>
                    <div>
                      <label className="block text-xs font-medium mb-1">Email</label>
                      <Input value={editEmail} onChange={(e) => setEditEmail(e.target.value)} />
                    </div>
                    <div>
                      <label className="block text-xs font-medium mb-1">Phone</label>
                      <Input value={editPhone} onChange={(e) => setEditPhone(e.target.value)} />
                    </div>
                    <div>
                      <label className="block text-xs font-medium mb-1">Experience (Years)</label>
                      <Input type="number" step="0.5" value={editYears} onChange={(e) => setEditYears(e.target.value)} />
                    </div>
                  </div>
                  <div>
                    <label className="block text-xs font-medium mb-1">Skills (comma-separated)</label>
                    <Input value={editSkills} onChange={(e) => setEditSkills(e.target.value)} />
                  </div>
                  <Button type="submit" size="sm">Save Manual Corrections</Button>
                </form>
              ) : (
                <div className="space-y-3 text-xs">
                  <div className="grid grid-cols-2 gap-2 rounded-lg bg-muted/40 p-3">
                    <div><span className="text-muted-foreground">Email:</span> {selected.candidate_email || "Not detected"}</div>
                    <div><span className="text-muted-foreground">Phone:</span> {selected.candidate_phone || "Not detected"}</div>
                    <div><span className="text-muted-foreground">Experience:</span> {selected.total_experience_years} yrs</div>
                    <div><span className="text-muted-foreground">OCR:</span> {selected.used_ocr ? "Yes" : "Native text"}</div>
                  </div>
                  <div>
                    <div className="font-medium mb-1.5">Extracted Skills</div>
                    <div className="flex flex-wrap gap-1.5">
                      {selected.skills.map((s) => (
                        <SkillBadge key={s.canonical_name} skill={s.canonical_name} category={s.category} />
                      ))}
                    </div>
                  </div>
                  <div>
                    <div className="font-medium mb-1">Raw Extracted Text Preview</div>
                    <pre className="max-h-52 overflow-y-auto whitespace-pre-wrap rounded-lg border bg-background p-3 font-mono text-[11px]">
                      {selected.extracted_text}
                    </pre>
                  </div>
                </div>
              )}
            </div>
          )}
        </Card>
      </div>
    </div>
  );
}

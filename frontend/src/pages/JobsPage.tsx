import React, { useEffect, useState } from "react";
import { Briefcase, Pencil, Plus, Sparkles, Trash2, Upload } from "lucide-react";
import { apiRequest } from "@/lib/api";
import { useAuth } from "@/context/AuthContext";
import type { JobDescription } from "@/types/api";
import {
  AlertBanner,
  Badge,
  Button,
  Card,
  EmptyState,
  Input,
  LoadingSkeleton,
  Textarea,
} from "@/components/ui/primitives";
import { SkillBadge } from "@/components/ui/SkillBadge";

const JD_TEMPLATES = [
  {
    label: "ML Engineer",
    title: "Machine Learning Engineer",
    department: "Applied AI",
    raw_text:
      "Machine Learning Engineer\nDepartment: Applied AI\n" +
      "Required:\n- 2+ years of experience with Python, PyTorch, Scikit-learn, and Natural Language Processing.\n" +
      "- Bachelor's degree in Computer Science.\n" +
      "Preferred:\n- FastAPI, Docker, PostgreSQL, Explainable AI\n" +
      "Optional:\n- Mentoring",
  },
  {
    label: "Full-Stack TS",
    title: "Full-Stack TypeScript Engineer",
    department: "Product Engineering",
    raw_text:
      "Full-Stack TypeScript Engineer\nDepartment: Product Engineering\n" +
      "Required:\n- 2+ years of experience with TypeScript, React, Node.js, and PostgreSQL.\n" +
      "- Bachelor's degree in Computer Science or Software Engineering.\n" +
      "Preferred:\n- Docker, Tailwind CSS, CI/CD\n" +
      "Optional:\n- Agile",
  },
  {
    label: "Data Engineer",
    title: "Data & Analytics Engineer",
    department: "Data Platform",
    raw_text:
      "Data & Analytics Engineer\nDepartment: Data Platform\n" +
      "Required:\n- 2+ years of experience with Python, SQL, Apache Spark, and PostgreSQL.\n" +
      "- Bachelor's degree in Computer Science or Data Science.\n" +
      "Preferred:\n- Docker, AWS, Apache Kafka\n" +
      "Optional:\n- Communication",
  },
];

export function JobsPage() {
  const { pushNotification } = useAuth();
  const [jobs, setJobs] = useState<JobDescription[]>([]);
  const [selected, setSelected] = useState<JobDescription | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [title, setTitle] = useState("");
  const [department, setDepartment] = useState("");
  const [rawText, setRawText] = useState("");
  const [creating, setCreating] = useState(false);

  const [editing, setEditing] = useState(false);
  const [editMand, setEditMand] = useState("");
  const [editPref, setEditPref] = useState("");
  const [editOpt, setEditOpt] = useState("");
  const [editMinExp, setEditMinExp] = useState("0");

  const loadJobs = async () => {
    setLoading(true);
    try {
      const list = await apiRequest<JobDescription[]>("/jobs");
      setJobs(list);
      if (list.length > 0 && !selected) {
        selectJob(list[0]);
      }
    } catch (e: any) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  };

  const selectJob = (job: JobDescription) => {
    setSelected(job);
    setEditing(false);
    setEditMand(job.mandatory_skills.join(", "));
    setEditPref(job.preferred_skills.join(", "));
    setEditOpt(job.optional_skills.join(", "));
    setEditMinExp(String(job.min_experience_years));
  };

  useEffect(() => {
    loadJobs();
  }, []);

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setCreating(true);
    try {
      const created = await apiRequest<JobDescription>("/jobs", {
        method: "POST",
        body: JSON.stringify({
          title: title.trim() || null,
          department: department.trim() || null,
          raw_text: rawText,
        }),
      });
      setTitle("");
      setDepartment("");
      setRawText("");
      pushNotification(`Created job opening: ${created.title}`);
      await loadJobs();
      selectJob(created);
    } catch (err: any) {
      setError(err.message);
    } finally {
      setCreating(false);
    }
  };

  const handleFileUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setError(null);
    const form = new FormData();
    form.append("file", file);
    try {
      const created = await apiRequest<JobDescription>("/jobs/upload", { method: "POST", body: form });
      pushNotification(`Uploaded JD: ${created.title}`);
      await loadJobs();
      selectJob(created);
    } catch (err: any) {
      setError(err.message);
    } finally {
      e.target.value = "";
    }
  };

  const handleSaveRequirements = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selected) return;
    const split = (v: string) => v.split(",").map((s) => s.trim()).filter(Boolean);
    try {
      const updated = await apiRequest<JobDescription>(`/jobs/${selected.id}`, {
        method: "PATCH",
        body: JSON.stringify({
          mandatory_skills: split(editMand),
          preferred_skills: split(editPref),
          optional_skills: split(editOpt),
          min_experience_years: Number(editMinExp) || 0,
        }),
      });
      selectJob(updated);
      await loadJobs();
      pushNotification(`Updated requirements for ${updated.title}`);
    } catch (err: any) {
      setError(err.message);
    }
  };

  const handleDelete = async (id: number) => {
    try {
      await apiRequest(`/jobs/${id}`, { method: "DELETE" });
      if (selected?.id === id) setSelected(null);
      await loadJobs();
    } catch (err: any) {
      setError(err.message);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div>
          <h1 className="text-xl font-semibold tracking-tight">Job Description Intelligence</h1>
          <p className="text-xs text-muted-foreground">
            Automatically categorize Mandatory, Preferred, and Optional skills or start from a quick template.
          </p>
        </div>
        <label className="cursor-pointer inline-flex items-center gap-2 rounded-lg border px-3 py-2 text-xs font-medium hover:bg-accent">
          <Upload className="h-4 w-4" />
          <span>Upload JD (PDF/DOCX/TXT)</span>
          <input type="file" accept=".pdf,.docx,.txt" onChange={handleFileUpload} className="hidden" />
        </label>
      </div>

      {error && <AlertBanner tone="error" title="Job Management Error" description={error} />}

      <Card className="p-5 space-y-3">
        <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2">
          <h2 className="text-sm font-semibold flex items-center gap-2">
            <Plus className="h-4 w-4 text-primary" /> Create New Job Opening
          </h2>
          <div className="flex items-center gap-1.5 flex-wrap">
            <span className="text-[11px] text-muted-foreground flex items-center gap-1">
              <Sparkles className="h-3 w-3 text-secondary" /> Templates:
            </span>
            {JD_TEMPLATES.map((tpl) => (
              <button
                key={tpl.label}
                type="button"
                onClick={() => {
                  setTitle(tpl.title);
                  setDepartment(tpl.department);
                  setRawText(tpl.raw_text);
                }}
                className="rounded-md border px-2 py-1 text-[11px] font-medium hover:bg-accent transition-colors"
              >
                {tpl.label}
              </button>
            ))}
          </div>
        </div>
        <form onSubmit={handleCreate} className="space-y-3">
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <Input
              placeholder="Job Title (optional — auto-extracted if omitted)"
              value={title}
              onChange={(e) => setTitle(e.target.value)}
            />
            <Input
              placeholder="Department (e.g. Applied AI)"
              value={department}
              onChange={(e) => setDepartment(e.target.value)}
            />
          </div>
          <Textarea
            rows={4}
            required
            placeholder="Paste job description including Required, Preferred, and Optional qualifications..."
            value={rawText}
            onChange={(e) => setRawText(e.target.value)}
          />
          <Button type="submit" size="sm" disabled={creating}>
            {creating ? "Analyzing JD..." : "Create & Parse Job Description"}
          </Button>
        </form>
      </Card>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        <Card className="lg:col-span-5 p-4">
          <h2 className="text-sm font-semibold mb-3">Job Openings ({jobs.length})</h2>
          {loading ? (
            <LoadingSkeleton rows={3} />
          ) : jobs.length === 0 ? (
            <EmptyState
              icon={Briefcase}
              title="No jobs created"
              description="Use a quick template above or paste a job description to begin semantic matching."
            />
          ) : (
            <div className="space-y-2">
              {jobs.map((j) => (
                <div
                  key={j.id}
                  onClick={() => selectJob(j)}
                  className={`cursor-pointer rounded-xl border p-3.5 transition-colors ${
                    selected?.id === j.id ? "border-primary bg-primary/5" : "hover:bg-muted/40"
                  }`}
                >
                  <div className="flex items-start justify-between">
                    <div>
                      <div className="text-sm font-medium">{j.title}</div>
                      <div className="text-xs text-muted-foreground">
                        {j.department || "General"} &middot; Min {j.min_experience_years} yrs &middot;{" "}
                        {j.mandatory_skills.length} mandatory
                      </div>
                    </div>
                    <button
                      onClick={(ev) => {
                        ev.stopPropagation();
                        handleDelete(j.id);
                      }}
                      className="p-1 rounded text-rose-400 hover:bg-rose-500/10"
                      aria-label={`Delete ${j.title}`}
                    >
                      <Trash2 className="h-3.5 w-3.5" />
                    </button>
                  </div>
                </div>
              ))}
            </div>
          )}
        </Card>

        <Card className="lg:col-span-7 p-5">
          {!selected ? (
            <EmptyState
              icon={Briefcase}
              title="Select a job description"
              description="Inspect extracted skill tiers and adjust Mandatory, Preferred, or Optional weights."
            />
          ) : (
            <div className="space-y-4">
              <div className="flex items-center justify-between">
                <div>
                  <h2 className="text-sm font-semibold">{selected.title}</h2>
                  <p className="text-xs text-muted-foreground">
                    {selected.department || "General"} &middot; Minimum Experience: {selected.min_experience_years} yrs
                  </p>
                </div>
                <Button variant="outline" size="sm" onClick={() => setEditing((v) => !v)}>
                  <Pencil className="h-3.5 w-3.5" /> {editing ? "Cancel" : "Edit Requirements"}
                </Button>
              </div>

              {editing ? (
                <form onSubmit={handleSaveRequirements} className="space-y-3 border-t pt-3">
                  <div>
                    <label className="block text-xs font-medium mb-1">Mandatory Skills</label>
                    <Input value={editMand} onChange={(e) => setEditMand(e.target.value)} />
                  </div>
                  <div>
                    <label className="block text-xs font-medium mb-1">Preferred Skills</label>
                    <Input value={editPref} onChange={(e) => setEditPref(e.target.value)} />
                  </div>
                  <div>
                    <label className="block text-xs font-medium mb-1">Optional Skills</label>
                    <Input value={editOpt} onChange={(e) => setEditOpt(e.target.value)} />
                  </div>
                  <div>
                    <label className="block text-xs font-medium mb-1">Min Experience (Years)</label>
                    <Input type="number" step="0.5" value={editMinExp} onChange={(e) => setEditMinExp(e.target.value)} />
                  </div>
                  <Button type="submit" size="sm">Save Requirement Weights</Button>
                </form>
              ) : (
                <div className="space-y-3 text-xs">
                  <div>
                    <div className="font-medium mb-1">Mandatory Skills (Tier 1)</div>
                    <div className="flex flex-wrap gap-1.5">
                      {selected.mandatory_skills.length > 0 ? (
                        selected.mandatory_skills.map((s) => <Badge key={s} tone="rose">{s}</Badge>)
                      ) : (
                        <span className="text-muted-foreground">None listed</span>
                      )}
                    </div>
                  </div>
                  <div>
                    <div className="font-medium mb-1">Preferred Skills (Tier 2)</div>
                    <div className="flex flex-wrap gap-1.5">
                      {selected.preferred_skills.length > 0 ? (
                        selected.preferred_skills.map((s) => <SkillBadge key={s} skill={s} />)
                      ) : (
                        <span className="text-muted-foreground">None listed</span>
                      )}
                    </div>
                  </div>
                  <div>
                    <div className="font-medium mb-1">Optional Skills (Tier 3 — non-disqualifying)</div>
                    <div className="flex flex-wrap gap-1.5">
                      {selected.optional_skills.length > 0 ? (
                        selected.optional_skills.map((s) => <Badge key={s} tone="neutral">{s}</Badge>)
                      ) : (
                        <span className="text-muted-foreground">None listed</span>
                      )}
                    </div>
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

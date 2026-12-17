import { Brain, Cloud, Code2, Cpu, Database, Layers, Wrench } from "lucide-react";

const CATEGORY_STYLES: Record<string, { bg: string; Icon: typeof Code2 }> = {
  programming_languages: {
    bg: "bg-cyan-500/12 text-cyan-700 dark:text-cyan-300 border-cyan-500/30",
    Icon: Code2,
  },
  frameworks: {
    bg: "bg-violet-500/12 text-violet-700 dark:text-violet-300 border-violet-500/30",
    Icon: Layers,
  },
  databases: {
    bg: "bg-emerald-500/12 text-emerald-700 dark:text-emerald-300 border-emerald-500/30",
    Icon: Database,
  },
  tools: {
    bg: "bg-amber-500/12 text-amber-700 dark:text-amber-300 border-amber-500/30",
    Icon: Cloud,
  },
  domain: {
    bg: "bg-fuchsia-500/12 text-fuchsia-700 dark:text-fuchsia-300 border-fuchsia-500/30",
    Icon: Brain,
  },
  soft_skills: {
    bg: "bg-rose-500/12 text-rose-700 dark:text-rose-300 border-rose-500/30",
    Icon: Cpu,
  },
};

function inferCategory(skill: string): string {
  const s = skill.toLowerCase();
  if (["python", "typescript", "javascript", "java", "c++", "sql", "go", "rust"].includes(s)) {
    return "programming_languages";
  }
  if (["react", "fastapi", "pytorch", "tensorflow", "scikit-learn", "django", "flask", "node.js", "tailwind css", "spacy"].includes(s)) {
    return "frameworks";
  }
  if (["mysql", "postgresql", "mongodb", "redis", "sqlite"].includes(s)) {
    return "databases";
  }
  if (["docker", "kubernetes", "aws", "azure", "gcp", "git", "ci/cd", "power bi"].includes(s)) {
    return "tools";
  }
  if (["machine learning", "deep learning", "natural language processing", "explainable ai", "data science", "cloud computing"].includes(s)) {
    return "domain";
  }
  if (["mentoring", "leadership", "communication", "agile", "teamwork"].includes(s)) {
    return "soft_skills";
  }
  return "default";
}

export function SkillBadge({
  skill,
  category,
  prefix,
}: {
  skill: string;
  category?: string;
  prefix?: string;
}) {
  const key = category && CATEGORY_STYLES[category] ? category : inferCategory(skill);
  const style = CATEGORY_STYLES[key] || {
    bg: "bg-blue-500/12 text-blue-700 dark:text-blue-300 border-blue-500/30",
    Icon: Wrench,
  };
  const Icon = style.Icon;

  return (
    <span
      className={`inline-flex items-center gap-1 rounded-md border px-2 py-0.5 text-[11px] font-medium transition-transform hover:scale-[1.03] ${style.bg}`}
    >
      <Icon className="h-3 w-3 shrink-0" />
      <span>{prefix ? `${prefix}${skill}` : skill}</span>
    </span>
  );
}

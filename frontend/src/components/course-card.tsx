import { Link } from "react-router-dom";
import type { Course } from "../lib/api";

const CATEGORY_ACCENTS: Record<string, string> = {
  "Artificial Intelligence": "#C9FF3D",
  "Generative AI": "#B28DFF",
  "Machine Learning": "#7FE7FF",
  "Deep Learning": "#FF9E6B",
  "Prompt Engineering": "#F5D76E",
  "AI Automation": "#7CFFB2",
  "Python Programming": "#7FE7FF",
  "Web Development": "#B28DFF",
  "Data Science": "#C9FF3D",
  "Cloud Computing": "#9AD1FF",
  Cybersecurity: "#FF7A9E",
  Robotics: "#FFD166",
  "Emerging Technologies": "#B28DFF",
};

export function accentFor(categoryName: string): string {
  return CATEGORY_ACCENTS[categoryName] ?? "#C9FF3D";
}

export function durationFor(course: Course): string {
  const minutes = (course.modules ?? []).reduce(
    (sum, m) => sum + (m.lessons ?? []).reduce((s, l) => s + (l.duration_minutes ?? 0), 0),
    0,
  );
  if (minutes === 0) return "Self-paced";
  const weeks = Math.max(1, Math.round(minutes / 60));
  return `${weeks} ${weeks === 1 ? "week" : "weeks"}`;
}

export function CourseCard({ course }: { course: Course }) {
  const accent = accentFor(course.category_name);

  return (
    <Link
      to={`/courses/${course.slug}`}
      className="card group flex flex-col p-6"
      style={{ ["--accent" as string]: accent }}
    >
      <div className="flex items-center justify-between">
        <span className="eyebrow">{course.category_name}</span>
        <span className="font-mono text-[10px] uppercase tracking-[0.14em] text-slate">
          {course.difficulty}
        </span>
      </div>
      <h3 className="mt-6 text-xl font-medium tracking-[-0.02em] text-balance transition-colors group-hover:text-lime">
        {course.title}
      </h3>
      <p className="mt-3 text-sm leading-relaxed text-slate">{course.description}</p>
      <div className="mt-8 flex items-center justify-between border-t hairline pt-5 font-mono text-[10px] uppercase tracking-[0.14em] text-slate">
        <span>{durationFor(course)}</span>
        <span className={course.access === "free" ? "text-lime" : "text-bone"}>
          {course.access === "free" ? "Free" : `$${course.price ?? 0}`}
        </span>
      </div>
    </Link>
  );
}

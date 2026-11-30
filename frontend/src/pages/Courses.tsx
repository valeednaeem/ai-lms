import { useEffect, useMemo, useState } from "react";
import { Reveal } from "../components/reveal";
import { SectionHead } from "../components/section-head";
import { CourseCard } from "../components/course-card";
import { apiCategories, apiCourses, type Category, type Course } from "../lib/api";

export function Courses() {
  const [courses, setCourses] = useState<Course[]>([]);
  const [categories, setCategories] = useState<Category[]>([]);
  const [category, setCategory] = useState<string>("All");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let cancelled = false;
    (async () => {
      try {
        const [c, cat] = await Promise.all([apiCourses(), apiCategories()]);
        if (!cancelled) {
          setCourses(c.results);
          setCategories(cat.results);
        }
      } finally {
        if (!cancelled) setLoading(false);
      }
    })();
    return () => {
      cancelled = true;
    };
  }, []);

  const filtered = useMemo(
    () =>
      category === "All"
        ? courses
        : courses.filter((c) => c.category_name === category),
    [courses, category],
  );

  return (
    <section className="mx-auto max-w-[1400px] px-5 py-20 sm:px-8 sm:py-24">
      <SectionHead index="01" title="Course catalog" description="Browse the full AI and emerging technology catalog." />
      <div className="mb-12 flex flex-wrap gap-2">
        {["All", ...categories.map((c) => c.name)].map((cat) => (
          <button
            key={cat}
            onClick={() => setCategory(cat)}
            className={`btn !py-2 !px-4 text-[10px] ${category === cat ? "btn-primary" : ""}`}
          >
            {cat}
          </button>
        ))}
      </div>
      {loading ? (
        <p className="font-mono text-xs uppercase tracking-[0.14em] text-slate">Loading catalog…</p>
      ) : filtered.length === 0 ? (
        <p className="font-mono text-xs uppercase tracking-[0.14em] text-slate">No courses in this category yet.</p>
      ) : (
        <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
          {filtered.map((course, i) => (
            <Reveal key={course.id} delay={(i % 3) * 0.07}>
              <CourseCard course={course} />
            </Reveal>
          ))}
        </div>
      )}
    </section>
  );
}

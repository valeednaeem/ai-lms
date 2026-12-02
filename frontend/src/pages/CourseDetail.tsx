import { useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { Reveal } from "../components/reveal";
import { SectionHead } from "../components/section-head";
import { CourseCard, accentFor, durationFor } from "../components/course-card";
import { apiCourseBySlug, apiCourses, apiEnroll, apiMyEnrollments, type Course } from "../lib/api";
import { useAuth } from "../lib/auth";

export function CourseDetail() {
  const { slug } = useParams();
  const navigate = useNavigate();
  const { user, refresh } = useAuth();
  const [course, setCourse] = useState<Course | null>(null);
  const [related, setRelated] = useState<Course[]>([]);
  const [loading, setLoading] = useState(true);
  const [enrolling, setEnrolling] = useState(false);
  const [enrolled, setEnrolled] = useState(false);
  const [enrollError, setEnrollError] = useState<string | null>(null);

  // Load course + check existing enrollment for the logged-in student.
  useEffect(() => {
    let cancelled = false;
    (async () => {
      if (!slug) return;
      setLoading(true);
      try {
        const found = await apiCourseBySlug(slug);
        if (!cancelled) setCourse(found);
        const all = await apiCourses();
        if (!cancelled) {
          setRelated(all.results.filter((c) => c.slug !== slug).slice(0, 3));
        }
        if (found && user) {
          const mine = await apiMyEnrollments().catch(() => null);
          if (!cancelled && mine) {
            setEnrolled(mine.results.some((e) => e.course === found.id && e.status !== "cancelled"));
          }
        } else if (!cancelled) {
          setEnrolled(false);
        }
      } catch {
        if (!cancelled) setCourse(null);
      } finally {
        if (!cancelled) setLoading(false);
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [slug, user]);

  async function onEnroll() {
    if (!user) {
      navigate("/register");
      return;
    }
    if (!course || enrolling) return;
    if (enrolled) {
      navigate(`/learn/${course.slug}`);
      return;
    }
    setEnrolling(true);
    setEnrollError(null);
    try {
      await apiEnroll(course.id);
      setEnrolled(true);
      await refresh(); // sync My Courses / dashboard stats
      navigate(`/learn/${course.slug}`);
    } catch (e) {
      // Do NOT present failed enrollment as successful; clear loading + surface error.
      setEnrolling(false);
      setEnrollError(e instanceof Error ? e.message : "Could not enroll. Please try again.");
    }
  }

  if (loading) {
    return (
      <section className="mx-auto max-w-[1400px] px-5 py-32">
        <p className="font-mono text-xs uppercase tracking-[0.14em] text-slate">Loading course…</p>
      </section>
    );
  }

  if (!course) {
    return (
      <section className="mx-auto max-w-[1400px] px-5 py-32 text-center">
        <h1 className="display text-4xl">Course not found</h1>
        <p className="mt-4 text-slate">The course you are looking for does not exist.</p>
        <Link to="/courses" className="btn btn-primary mt-8">
          Back to catalog
        </Link>
      </section>
    );
  }

  return (
    <section className="mx-auto max-w-[1400px] px-5 py-20 sm:px-8 sm:py-24">
      <div className="grid gap-12 lg:grid-cols-[1.6fr_1fr]">
        <div>
          <p className="eyebrow mb-3">{course.category_name}</p>
          <h1 className="display text-4xl font-medium tracking-[-0.03em] text-balance sm:text-6xl">{course.title}</h1>
          <p className="mt-5 max-w-2xl text-sm leading-relaxed text-slate">{course.description}</p>

          {course.objectives.length > 0 && (
            <div className="mt-8">
              <p className="eyebrow mb-3">What you'll learn</p>
              <ul className="space-y-2">
                {course.objectives.map((o) => (
                  <li key={o} className="flex items-start gap-3 text-sm text-slate">
                    <span className="mt-1 h-1.5 w-1.5 shrink-0 rounded-full bg-lime" />
                    {o}
                  </li>
                ))}
              </ul>
            </div>
          )}

          <div className="mt-10">
            <SectionHead index="02" title="Curriculum" />
            <ol className="border-t hairline">
              {course.modules?.map((module) => (
                <li key={module.id} className="border-b hairline py-5">
                  <p className="eyebrow mb-1">{module.title}</p>
                  <ul className="mt-2 space-y-2">
                    {module.lessons?.map((lesson) => (
                      <li key={lesson.id} className="flex items-center justify-between gap-4 font-mono text-xs uppercase tracking-wider text-slate">
                        <span>{lesson.title}</span>
                        <span>{lesson.duration_minutes} min</span>
                      </li>
                    ))}
                  </ul>
                </li>
              ))}
            </ol>
          </div>
        </div>

        <aside
          className="h-fit rounded-lg border border-[var(--line)] bg-[var(--color-carbon)] p-8 lg:sticky lg:top-32"
          style={{ ["--accent" as string]: accentFor(course.category_name) }}
        >
          <p className="eyebrow mb-2">Level</p>
          <p className="display text-5xl font-medium text-lime">{course.difficulty}</p>
          <p className="mt-2 text-xs uppercase tracking-[0.14em] text-slate">
            {durationFor(course)} · {course.access === "free" ? "Free" : `$${course.price ?? 0}`}
          </p>
          <button
            onClick={onEnroll}
            disabled={enrolling}
            className="btn btn-primary mt-8 w-full disabled:opacity-50"
          >
            {enrolling ? "Enrolling…" : enrolled ? "Continue Learning" : user ? "Enroll now" : "Enroll for free"}
          </button>
          {enrollError && <p className="mt-3 text-sm text-ember" role="alert">{enrollError}</p>}
          <div className="mt-8 space-y-3 border-t hairline pt-6 font-mono text-[11px] uppercase tracking-[0.12em] text-slate">
            <p>Difficulty · {course.difficulty}</p>
            <p>Language · English</p>
            <p>Access · {course.access}</p>
            <p>Modules · {course.modules?.length ?? 0}</p>
          </div>
        </aside>
      </div>

      <div className="mt-20">
        <SectionHead index="03" title="Related courses" />
        <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
          {related.map((rc, i) => (
            <Reveal key={rc.id} delay={i * 0.07}>
              <CourseCard course={rc} />
            </Reveal>
          ))}
        </div>
      </div>
    </section>
  );
}

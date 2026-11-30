import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Reveal } from "../components/reveal";
import { SectionHead } from "../components/section-head";
import { CourseCard } from "../components/course-card";
import {
  apiGenerateRecommendations,
  apiMyCertificates,
  apiMyEnrollments,
  apiRecommendations,
  type Certificate,
  type Enrollment,
  type Recommendation,
} from "../lib/api";
import { useAuth } from "../lib/auth";

export function Dashboard() {
  const { user, dashboard, loading, refresh } = useAuth();
  const [enrollments, setEnrollments] = useState<Enrollment[]>([]);
  const [recommendations, setRecommendations] = useState<Recommendation[]>([]);
  const [certificates, setCertificates] = useState<Certificate[]>([]);
  const [regenerating, setRegenerating] = useState(false);

  useEffect(() => {
    if (!user) return;
    let cancelled = false;
    (async () => {
      try {
        const [enr, recs, certs] = await Promise.all([
          apiMyEnrollments(),
          apiRecommendations(),
          apiMyCertificates(),
        ]);
        if (!cancelled) {
          setEnrollments(enr.results);
          setRecommendations(recs.results);
          setCertificates(certs.results);
        }
      } catch {
        /* ignore */
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [user]);

  async function regenerate() {
    setRegenerating(true);
    try {
      const res = await apiGenerateRecommendations();
      setRecommendations(res.results);
      await refresh();
    } catch {
      /* ignore */
    } finally {
      setRegenerating(false);
    }
  }

  if (loading) {
    return (
      <section className="mx-auto max-w-[1400px] px-5 py-32">
        <p className="font-mono text-xs uppercase tracking-[0.14em] text-slate">Loading dashboard…</p>
      </section>
    );
  }

  if (!user) {
    return (
      <section className="mx-auto max-w-[1400px] px-5 py-32 text-center">
        <h1 className="display text-4xl">Sign in to view your dashboard</h1>
        <Link to="/login" className="btn btn-primary mt-8">Student Login</Link>
      </section>
    );
  }

  const stats = [
    { label: "Active courses", value: String(dashboard?.enrollments_active ?? 0) },
    { label: "Completed", value: String(dashboard?.enrollments_completed ?? 0) },
    { label: "Certificates", value: String(dashboard?.certificates ?? 0) },
    { label: "Recommendations", value: String(dashboard?.recommendations ?? 0) },
  ];

  return (
    <section className="mx-auto max-w-[1400px] px-5 py-20 sm:px-8 sm:py-24">
      <div className="flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <p className="eyebrow mb-3">Student Portal</p>
          <h1 className="display text-4xl font-medium tracking-[-0.03em]">
            Welcome back, <span className="text-lime">{user.email.split("@")[0]}</span>
          </h1>
        </div>
        <Link to="/courses" className="btn btn-primary self-start">Browse courses</Link>
      </div>

      <div className="mt-12 grid gap-5 sm:grid-cols-2 lg:grid-cols-4">
        {stats.map((stat) => (
          <div key={stat.label} className="card card-spine p-8">
            <p className="display text-4xl font-medium text-lime">{stat.value}</p>
            <p className="eyebrow mt-2">{stat.label}</p>
          </div>
        ))}
      </div>

      {enrollments.length > 0 && (
        <div className="mt-16">
          <SectionHead index="01" title="Continue learning" />
          <div className="mt-6 grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
            {enrollments.map((enr) => (
              <div key={enr.id} className="card p-6">
                <p className="eyebrow mb-2">{enr.status === "completed" ? "Completed" : "In progress"}</p>
                <h3 className="text-lg font-medium tracking-[-0.02em]">{enr.course_title}</h3>
                <Link
                  to={`/learn/${enr.course_slug}`}
                  className="btn mt-5"
                >
                  {enr.status === "completed" ? "Review" : "Resume"}
                </Link>
              </div>
            ))}
          </div>
        </div>
      )}

      <div className="mt-16">
        <div className="flex items-end justify-between">
          <SectionHead index="02" title="Recommended for you" />
          <button onClick={regenerate} disabled={regenerating} className="btn mb-6 disabled:opacity-50">
            {regenerating ? "Refreshing…" : "Refresh"}
          </button>
        </div>
        {recommendations.length === 0 ? (
          <p className="mt-6 text-sm text-slate">
            No recommendations yet — update your interests or complete a lesson to get started.
          </p>
        ) : (
          <div className="mt-6 grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
            {recommendations.map((rec, i) => (
              <Reveal key={rec.id} delay={(i % 3) * 0.07}>
                <div>
                  <CourseCard
                    course={{
                      id: rec.course,
                      title: rec.course_title,
                      slug: rec.course_slug,
                      category: 0,
                      category_name: rec.course_category,
                      description: rec.course_description,
                      objectives: [],
                      skills: [],
                      prerequisites: [],
                      difficulty: rec.course_difficulty as "Beginner" | "Intermediate" | "Advanced",
                      language: "en",
                      access: rec.course_access as "free" | "paid" | "private",
                      status: "published",
                      modules: [],
                      created_at: rec.created_at,
                      updated_at: rec.created_at,
                    }}
                  />
                  <p className="mt-2 px-1 font-mono text-[10px] uppercase tracking-[0.12em] text-lime">
                    {rec.reason.reasons?.[0] ?? "Recommended"}
                  </p>
                </div>
              </Reveal>
            ))}
          </div>
        )}
      </div>

      {certificates.length > 0 && (
        <div className="mt-16">
          <SectionHead index="03" title="Your certificates" />
          <div className="mt-6 grid gap-5 sm:grid-cols-2">
            {certificates.map((cert) => (
              <div key={cert.id} className="card p-6">
                <p className="eyebrow mb-2">Certificate</p>
                <p className="display text-xl">{cert.course_title}</p>
                <p className="mt-3 font-mono text-[11px] uppercase tracking-[0.12em] text-lime">
                  {cert.certificate_id}
                </p>
                <p className="mt-1 font-mono text-[10px] uppercase tracking-[0.12em] text-slate">
                  Issued {new Date(cert.issued_at).toLocaleDateString()}
                </p>
              </div>
            ))}
          </div>
        </div>
      )}

      {dashboard && dashboard.recent_events.length > 0 && (
        <div className="mt-16">
          <SectionHead index="04" title="Recent activity" />
          <ul className="mt-6 border-t hairline">
            {dashboard.recent_events.map((ev, i) => (
              <li key={i} className="flex items-center justify-between border-b hairline py-3 font-mono text-[11px] uppercase tracking-[0.12em] text-slate">
                <span>{ev.event_type.replace(/_/g, " ")}</span>
                <span>{new Date(ev.created_at).toLocaleString()}</span>
              </li>
            ))}
          </ul>
        </div>
      )}
    </section>
  );
}

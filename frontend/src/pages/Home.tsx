import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Hero } from "../components/hero";
import { Reveal } from "../components/reveal";
import { SectionHead } from "../components/section-head";
import { CourseCard } from "../components/course-card";
import { apiFeaturedCourses, type Course } from "../lib/api";

const FEATURES = [
  {
    icon: "⌨️",
    title: "Learn by doing",
    body: "Interactive code editors, runnable examples, and exercises inside every lesson — inspired by W3Schools, rebuilt for AI education.",
    to: "/courses",
    cta: "Start building",
  },
  {
    icon: "📐",
    title: "Structured paths",
    body: "Cisco Networking Academy-style learning paths with modules, assessments, projects, and certificates.",
    to: "/paths",
    cta: "Explore paths",
  },
  {
    icon: "🤖",
    title: "Personalized AI",
    body: "An event-driven personalization engine builds a learning profile from your activity and recommends what comes next.",
    to: "/dashboard",
    cta: "View dashboard",
  },
];

export function Home() {
  const [featured, setFeatured] = useState<Course[]>([]);

  useEffect(() => {
    let cancelled = false;
    apiFeaturedCourses()
      .then((courses) => {
        if (!cancelled) setFeatured(courses);
      })
      .catch(() => {
        /* keep empty on failure */
      });
    return () => {
      cancelled = true;
    };
  }, []);

  return (
    <>
      <Hero />

      <section className="mx-auto max-w-[1400px] px-5 py-20 sm:px-8 sm:py-24">
        <SectionHead
          index="01"
          title="Featured courses"
          description="Hand-picked AI courses from the catalog."
          href="/courses"
          linkLabel="Browse all courses"
        />
        {featured.length === 0 ? (
          <p className="font-mono text-xs uppercase tracking-[0.14em] text-slate">Loading courses…</p>
        ) : (
          <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
            {featured.map((course, i) => (
              <Reveal key={course.id} delay={i * 0.07}>
                <CourseCard course={course} />
              </Reveal>
            ))}
          </div>
        )}
      </section>

      <section className="border-y border-[var(--line)] bg-carbon/40">
        <div className="mx-auto max-w-[1400px] px-5 py-20 sm:px-8 sm:py-24">
          <SectionHead index="02" title="Why Nightshift Academy" />
          <div className="grid gap-5 md:grid-cols-3">
            {FEATURES.map((feature, i) => (
              <Reveal key={feature.title} delay={i * 0.1}>
                <div className="card p-8">
                  <div className="text-2xl">{feature.icon}</div>
                  <h3 className="mt-5 text-lg font-medium">{feature.title}</h3>
                  <p className="mt-3 text-sm leading-relaxed text-slate">{feature.body}</p>
                  <Link to={feature.to} className="btn mt-6">
                    {feature.cta}
                  </Link>
                </div>
              </Reveal>
            ))}
          </div>
        </div>
      </section>
    </>
  );
}

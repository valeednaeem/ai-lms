import { Link } from "react-router-dom";

export function Teacher() {
  return (
    <section className="mx-auto max-w-[1400px] px-5 py-20 sm:px-8 sm:py-24">
      <p className="eyebrow mb-3">Instructor Portal</p>
      <h1 className="display text-4xl font-medium tracking-[-0.03em]">Teacher dashboard</h1>
      <p className="mt-4 max-w-2xl text-sm leading-relaxed text-slate">
        Manage your courses, review student progress, grade assignments, and provide feedback.
      </p>
      <div className="mt-12 grid gap-5 md:grid-cols-3">
        {[
          { label: "My courses", value: "2" },
          { label: "Enrolled students", value: "148" },
          { label: "Pending submissions", value: "7" },
        ].map((stat) => (
          <div key={stat.label} className="card card-spine p-8">
            <p className="display text-4xl font-medium text-lime">{stat.value}</p>
            <p className="eyebrow mt-2">{stat.label}</p>
          </div>
        ))}
      </div>
      <div className="mt-12">
        <Link to="/courses" className="btn">Back to catalog</Link>
      </div>
    </section>
  );
}

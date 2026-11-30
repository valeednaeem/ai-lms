import { Link } from "react-router-dom";

export function SiteFooter() {
  return (
    <footer className="border-t border-[var(--line)] bg-carbon/40">
      <div className="mx-auto grid max-w-[1400px] gap-10 px-5 py-16 sm:px-8 md:grid-cols-[1.4fr_1fr_1fr]">
        <div>
          <p className="eyebrow mb-3">Nightshift Academy</p>
          <p className="max-w-sm text-sm leading-relaxed text-slate">
            Learn AI by building. Interactive tutorials, structured paths, and a
            personalization engine that learns how you learn.
          </p>
        </div>
        <div>
          <p className="eyebrow mb-4">Platform</p>
          <ul className="space-y-2 font-mono text-xs uppercase tracking-wider text-slate">
            <li>
              <Link to="/courses" className="hover:text-bone">Courses</Link>
            </li>
            <li>
              <Link to="/categories" className="hover:text-bone">Categories</Link>
            </li>
            <li>
              <Link to="/paths" className="hover:text-bone">Learning Paths</Link>
            </li>
            <li>
              <Link to="/about" className="hover:text-bone">About</Link>
            </li>
          </ul>
        </div>
        <div>
          <p className="eyebrow mb-4">Account</p>
          <ul className="space-y-2 font-mono text-xs uppercase tracking-wider text-slate">
            <li>
              <Link to="/login" className="hover:text-bone">Student Login</Link>
            </li>
            <li>
              <Link to="/register" className="hover:text-bone">Register</Link>
            </li>
            <li>
              <Link to="/teacher" className="hover:text-bone">Teacher Portal</Link>
            </li>
            <li>
              <Link to="/admin" className="hover:text-bone">Admin Portal</Link>
            </li>
          </ul>
        </div>
      </div>
      <div className="border-t border-[var(--line)] py-6">
        <p className="mx-auto max-w-[1400px] px-5 font-mono text-[10px] uppercase tracking-[0.14em] text-slate sm:px-8">
          © {new Date().getFullYear()} Nightshift Academy. All rights reserved.
        </p>
      </div>
    </footer>
  );
}

import { Link } from "react-router-dom";
import { useAuth } from "../lib/auth";

const NAV = [
  { label: "Home", to: "/" },
  { label: "Courses", to: "/courses" },
  { label: "Categories", to: "/categories" },
  { label: "Learning Paths", to: "/paths" },
  { label: "About", to: "/about" },
];

export function SiteHeader() {
  const { user, logout } = useAuth();

  return (
    <header className="glass sticky top-0 z-50">
      <div className="mx-auto flex max-w-[1400px] items-center justify-between gap-6 px-5 py-4 sm:px-8">
        <Link to="/" className="group flex items-center gap-3">
          <span className="dot-live" />
          <span className="font-mono text-xs uppercase tracking-[0.18em] text-bone transition-colors group-hover:text-lime">
            Nightshift<span className="text-lime">.</span>Academy
          </span>
        </Link>

        <nav className="hidden items-center gap-7 md:flex">
          {NAV.map((item) => (
            <Link
              key={item.to}
              to={item.to}
              className="font-mono text-[11px] uppercase tracking-[0.14em] text-slate transition-colors hover:text-bone"
            >
              {item.label}
            </Link>
          ))}
        </nav>

        <div className="flex items-center gap-3">
          {user ? (
            <>
              <Link to="/dashboard" className="btn hidden sm:inline-flex">
                Dashboard
              </Link>
              <button
                onClick={() => void logout()}
                className="btn"
              >
                Sign out
              </button>
            </>
          ) : (
            <>
              <Link to="/login" className="btn hidden sm:inline-flex">
                Student Login
              </Link>
              <Link to="/register" className="btn btn-primary">
                Start Learning
              </Link>
            </>
          )}
        </div>
      </div>
    </header>
  );
}

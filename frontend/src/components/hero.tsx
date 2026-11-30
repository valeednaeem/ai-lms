import { Link } from "react-router-dom";
import { motion } from "motion/react";

export function Hero() {
  return (
    <section className="relative overflow-hidden">
      <div className="pointer-events-none absolute inset-0 halftone opacity-[0.06]" />
      <div className="pointer-events-none absolute left-1/2 top-1/2 h-[420px] w-[820px] -translate-x-1/2 -translate-y-1/2 rounded-full bg-lime/[0.06] blur-[120px]" />
      <div className="pointer-events-none absolute inset-0 grid-lines opacity-40" />
      <div className="relative mx-auto max-w-[1400px] px-5 py-24 text-center sm:px-8 sm:py-32">
        <p className="eyebrow mb-5">Interactive AI education</p>
        <motion.h1
          className="display mx-auto max-w-3xl text-balance text-[clamp(2.2rem,6vw,4.5rem)]"
          initial={{ opacity: 0, y: 24 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.6, ease: "easeOut" }}
        >
          Learn AI by <span className="text-lime">building</span>
        </motion.h1>
        <p className="mx-auto mt-5 max-w-md text-sm leading-relaxed text-slate">
          Interactive tutorials, structured learning paths, and a personalization
          engine that learns how you learn.
        </p>
        <div className="mt-9 flex flex-wrap justify-center gap-3">
          <Link to="/courses" className="btn btn-primary">
            Explore courses
          </Link>
          <Link to="/register" className="btn">
            Create free account
          </Link>
        </div>
      </div>
    </section>
  );
}

import { Link } from "react-router-dom";

export function SectionHead({
  index,
  eyebrow,
  title,
  description,
  href,
  linkLabel,
}: {
  index: string;
  eyebrow?: string;
  title: string;
  description?: string;
  href?: string;
  linkLabel?: string;
}) {
  return (
    <div className="mb-12 flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
      <div className="max-w-2xl">
        <p className="eyebrow mb-3">
          {index} · {eyebrow ?? "Section"}
        </p>
        <h2 className="display text-3xl font-medium tracking-[-0.03em] text-balance sm:text-4xl">{title}</h2>
        {description ? <p className="mt-3 text-sm leading-relaxed text-slate">{description}</p> : null}
      </div>
      {href ? (
        <Link to={href} className="btn self-start">
          {linkLabel ?? "Explore"}
        </Link>
      ) : null}
    </div>
  );
}

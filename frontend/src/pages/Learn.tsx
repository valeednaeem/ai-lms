import { useCallback, useEffect, useMemo, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { Reveal } from "../components/reveal";
import {
  apiAssessments,
  apiCourseBySlug,
  apiEnroll,
  apiLessonProgress,
  apiMyCertificates,
  apiMyEnrollments,
  apiQuestions,
  apiStartAttempt,
  apiSubmitAttempt,
  apiUpdateLessonProgress,
  type Assessment,
  type Course,
  type Lesson,
  type LessonProgress,
  type Module,
  type Question,
} from "../lib/api";
import { useAuth } from "../lib/auth";

interface FlatLesson extends Lesson {
  module: Module;
}

export function Learn() {
  const { slug } = useParams();
  const navigate = useNavigate();
  const { user } = useAuth();

  const [course, setCourse] = useState<Course | null>(null);
  const [enrollmentId, setEnrollmentId] = useState<number | null>(null);
  const [progress, setProgress] = useState<Map<number, LessonProgress>>(new Map());
  const [lessonIndex, setLessonIndex] = useState(0);
  const [loading, setLoading] = useState(true);
  const [certificate, setCertificate] = useState<{ certificate_id: string } | null>(null);
  const [enrolling, setEnrolling] = useState(false);

  const flatLessons = useMemo<FlatLesson[]>(
    () =>
      course
        ? (course.modules ?? []).flatMap((m) => (m.lessons ?? []).map((l) => ({ ...l, module: m })))
        : [],
    [course],
  );

  const load = useCallback(async () => {
    if (!slug) return;
    setLoading(true);
    try {
      const found = await apiCourseBySlug(slug);
      setCourse(found);
      if (found && user) {
        const [enrollments, progressList] = await Promise.all([
          apiMyEnrollments(),
          apiLessonProgress(),
        ]);
        const enrollment = enrollments.results.find((e) => e.course === found.id);
        setEnrollmentId(enrollment?.id ?? null);
        const map = new Map<number, LessonProgress>();
        for (const p of progressList.results) map.set(p.lesson, p);
        setProgress(map);
      }
    } catch {
      setCourse(null);
    } finally {
      setLoading(false);
    }
  }, [slug, user]);

  useEffect(() => {
    void load();
  }, [load]);

  const lesson = flatLessons[lessonIndex];
  const module = lesson?.module;

  const completedCount = useMemo(
    () => flatLessons.filter((l) => progress.get(l.id)?.status === "completed").length,
    [flatLessons, progress],
  );
  const percent = flatLessons.length
    ? Math.round((completedCount / flatLessons.length) * 100)
    : 0;

  async function markComplete() {
    if (!lesson) return;
    const p = progress.get(lesson.id);
    if (!p || p.status === "completed") return;
    const updated = await apiUpdateLessonProgress(p.id, "completed");
    setProgress((prev) => new Map(prev).set(lesson.id, updated));
    // Check for a freshly issued certificate.
    try {
      const certs = await apiMyCertificates();
      if (certs.count > 0) setCertificate({ certificate_id: certs.results[0].certificate_id });
    } catch {
      /* ignore */
    }
  }

  async function startLesson() {
    if (!lesson) return;
    const p = progress.get(lesson.id);
    if (p && p.status === "not_started") {
      const updated = await apiUpdateLessonProgress(p.id, "in_progress");
      setProgress((prev) => new Map(prev).set(lesson.id, updated));
    }
  }

  async function onEnroll() {
    if (!user) {
      navigate("/register");
      return;
    }
    if (!course) return;
    setEnrolling(true);
    try {
      await apiEnroll(course.id);
      await load();
    } catch {
      setEnrolling(false);
    }
  }

  if (loading) {
    return (
      <section className="mx-auto max-w-[1400px] px-5 py-32">
        <p className="font-mono text-xs uppercase tracking-[0.14em] text-slate">Loading lesson…</p>
      </section>
    );
  }

  if (!course) {
    return (
      <section className="mx-auto max-w-[1400px] px-5 py-32 text-center">
        <h1 className="display text-4xl">Lesson not found</h1>
        <Link to="/courses" className="btn btn-primary mt-8">Back to catalog</Link>
      </section>
    );
  }

  if (!user) {
    return (
      <section className="mx-auto max-w-[1400px] px-5 py-32 text-center">
        <h1 className="display text-4xl">Sign in to learn</h1>
        <p className="mt-4 text-slate">Create a free account to start this course.</p>
        <Link to="/register" className="btn btn-primary mt-8">Start Learning</Link>
      </section>
    );
  }

  if (enrollmentId === null) {
    return (
      <section className="mx-auto max-w-[1400px] px-5 py-32 text-center">
        <h1 className="display text-4xl">{course.title}</h1>
        <p className="mt-4 text-slate">Enroll to unlock the lessons, quizzes, and progress tracking.</p>
        <button onClick={onEnroll} disabled={enrolling} className="btn btn-primary mt-8 disabled:opacity-50">
          {enrolling ? "Enrolling…" : "Enroll now"}
        </button>
      </section>
    );
  }

  if (!lesson) {
    return (
      <section className="mx-auto max-w-[1400px] px-5 py-32 text-center">
        <h1 className="display text-4xl">No lessons yet</h1>
        <Link to="/courses" className="btn btn-primary mt-8">Back to catalog</Link>
      </section>
    );
  }

  const lessonProgress = progress.get(lesson.id);
  const isCompleted = lessonProgress?.status === "completed";

  return (
    <section className="flex h-[calc(100dvh-64px)] flex-col bg-ink">
      {/* Left sidebar */}
      <aside className="hidden w-72 overflow-y-auto border-r border-[var(--line)] lg:block">
        <div className="p-6">
          <p className="eyebrow mb-2">Course content</p>
          <h1 className="text-lg font-medium tracking-[-0.02em]">{course.title}</h1>
          <div className="mt-4">
            <div className="h-1.5 w-full overflow-hidden rounded-full bg-[var(--line)]">
              <div className="h-full bg-lime transition-all" style={{ width: `${percent}%` }} />
            </div>
            <p className="mt-2 font-mono text-[10px] uppercase tracking-[0.14em] text-slate">
              {completedCount}/{flatLessons.length} lessons · {percent}%
            </p>
          </div>
        </div>
        <ol className="space-y-6 px-6 pb-10">
          {(course.modules ?? []).map((m) => (
            <li key={m.id}>
              <p className="eyebrow mb-3">{m.title}</p>
              <ul className="space-y-1">
                {(m.lessons ?? []).map((l) => {
                  const idx = flatLessons.findIndex((x) => x.id === l.id);
                  const done = progress.get(l.id)?.status === "completed";
                  return (
                    <li key={l.id}>
                      <button
                        onClick={() => setLessonIndex(idx)}
                        className={`block w-full border-l-2 px-3 py-2 text-left font-mono text-[11px] uppercase tracking-[0.12em] transition-colors ${
                          l.id === lesson.id
                            ? "border-lime text-bone"
                            : "border-transparent text-slate hover:text-bone"
                        }`}
                      >
                        <span className="flex items-center justify-between gap-2">
                          <span className="truncate">{l.title}</span>
                          {done && <span className="text-lime">✓</span>}
                        </span>
                      </button>
                    </li>
                  );
                })}
              </ul>
            </li>
          ))}
        </ol>
      </aside>

      {/* Center */}
      <main className="flex-1 overflow-y-auto">
        <div className="mx-auto max-w-3xl px-6 py-12">
          <Reveal>
            <p className="eyebrow mb-3">
              {module?.title} · {lesson.type}
            </p>
            <h1 className="display text-3xl font-medium tracking-[-0.03em] text-balance sm:text-4xl">
              {lesson.title}
            </h1>
            <p className="mt-4 text-sm text-slate">Estimated time · {lesson.duration_minutes} min</p>
          </Reveal>

          <div className="card mt-10 p-8">
            {lesson.type === "code" ? (
              <CodeLesson />
            ) : lesson.type === "quiz" ? (
              <QuizLesson courseId={course.id} />
            ) : (
              <p className="text-sm leading-relaxed text-slate">
                {typeof lesson.content?.text === "string"
                  ? lesson.content.text
                  : "Lesson content goes here. This is where the text, video, interactive tutorial, or assessment content renders for students."}
              </p>
            )}
          </div>

          {certificate && (
            <div className="card mt-8 border-lime/40 p-8 text-center">
              <p className="eyebrow mb-2">Certificate issued</p>
              <p className="display text-2xl text-lime">{certificate.certificate_id}</p>
              <p className="mt-2 text-sm text-slate">Course complete — your certificate is in your dashboard.</p>
              <Link to="/dashboard" className="btn btn-primary mt-6">View dashboard</Link>
            </div>
          )}
        </div>
      </main>

      {/* Right panel */}
      <aside className="hidden w-80 overflow-y-auto border-l border-[var(--line)] lg:block">
        <div className="p-6">
          <p className="eyebrow mb-3">Resources & AI</p>
          <div className="card p-5">
            <p className="text-sm font-medium">AI Assistant</p>
            <p className="mt-2 text-xs leading-relaxed text-slate">Ask questions about this lesson.</p>
            <textarea
              className="no-scrollbar mt-4 h-24 w-full resize-none rounded bg-ink p-3 font-mono text-xs text-bone"
              placeholder="Ask the AI…"
            />
          </div>
        </div>
      </aside>

      {/* Bottom bar */}
      <footer className="border-t border-[var(--line)]">
        <div className="mx-auto flex max-w-[1400px] items-center justify-between gap-4 px-5 py-4 sm:px-8">
          <button
            onClick={() => setLessonIndex((i) => Math.max(0, i - 1))}
            disabled={lessonIndex === 0}
            className="btn disabled:opacity-30"
          >
            ← Previous Lesson
          </button>
          <div className="flex items-center gap-4">
            <button
              onClick={() => void markComplete()}
              disabled={isCompleted}
              className={`btn ${isCompleted ? "btn-primary" : ""} disabled:opacity-70`}
            >
              {isCompleted ? "Completed ✓" : "Mark Complete"}
            </button>
            <button
              onClick={() => setLessonIndex((i) => Math.min(flatLessons.length - 1, i + 1))}
              disabled={lessonIndex === flatLessons.length - 1}
              className="btn disabled:opacity-30"
            >
              Next Lesson →
            </button>
          </div>
        </div>
      </footer>
    </section>
  );
}

function CodeLesson() {
  const [code, setCode] = useState('print("hello, ai")');
  const [output, setOutput] = useState<string | null>(null);

  function run() {
    // Client-side simulation until the sandbox executor is connected.
    setOutput(`$ python main.py\n${code.split("\n").map(() => "…").join("\n")}\n[execution sandbox offline — output simulated]`);
  }

  return (
    <div>
      <p className="eyebrow mb-4">Interactive editor</p>
      <textarea
        value={code}
        onChange={(e) => setCode(e.target.value)}
        spellCheck={false}
        className="no-scrollbar h-56 w-full resize-none rounded bg-ink p-5 font-mono text-sm text-bone focus:outline-none"
      />
      <button onClick={run} className="btn mt-4">Run code</button>
      {output && (
        <pre className="no-scrollbar mt-4 max-h-40 overflow-auto rounded bg-ink p-4 font-mono text-xs text-lime">
          {output}
        </pre>
      )}
    </div>
  );
}

function QuizLesson({ courseId }: { courseId: number }) {
  const [assessment, setAssessment] = useState<Assessment | null>(null);
  const [questions, setQuestions] = useState<Question[]>([]);
  const [answers, setAnswers] = useState<Record<number, string>>({});
  const [attemptId, setAttemptId] = useState<number | null>(null);
  const [result, setResult] = useState<{ score: number; passed: boolean } | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    (async () => {
      try {
        const list = await apiAssessments(courseId);
        if (cancelled || list.count === 0) return;
        const a = list.results[0];
        setAssessment(a);
        const qs = await apiQuestions(a.id);
        if (!cancelled) setQuestions(qs.results);
      } catch {
        /* ignore */
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [courseId]);

  async function start() {
    if (!assessment) return;
    setBusy(true);
    setError(null);
    try {
      const attempt = await apiStartAttempt(assessment.id);
      setAttemptId(attempt.id);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Could not start quiz.");
    } finally {
      setBusy(false);
    }
  }

  async function submit() {
    if (attemptId === null) return;
    setBusy(true);
    setError(null);
    try {
      const payload = questions.map((q) => ({ question: q.id, answer: answers[q.id] ?? "" }));
      const graded = await apiSubmitAttempt(attemptId, payload);
      setResult({ score: graded.score ?? 0, passed: graded.passed });
    } catch (e) {
      setError(e instanceof Error ? e.message : "Could not submit quiz.");
    } finally {
      setBusy(false);
    }
  }

  if (!assessment) return <p className="text-sm text-slate">No quiz available for this lesson yet.</p>;

  if (result) {
    return (
      <div className="text-center">
        <p className="eyebrow mb-2">{result.passed ? "Passed" : "Not passed"}</p>
        <p className="display text-5xl text-lime">{result.score}%</p>
        <p className="mt-3 text-sm text-slate">
          {result.passed
            ? "Great work — you cleared the passing score."
            : `Passing score is ${assessment.passing_score}%. Review the lesson and try again.`}
        </p>
        <button onClick={() => { setResult(null); setAttemptId(null); setAnswers({}); }} className="btn mt-6">
          Retake quiz
        </button>
      </div>
    );
  }

  if (attemptId === null) {
    return (
      <div>
        <p className="eyebrow mb-3">{assessment.title}</p>
        <p className="text-sm text-slate">{assessment.description}</p>
        <p className="mt-3 font-mono text-[11px] uppercase tracking-[0.12em] text-slate">
          {assessment.question_count} questions · passing {assessment.passing_score}%
        </p>
        {error && <p className="mt-3 text-sm text-ember">{error}</p>}
        <button onClick={start} disabled={busy} className="btn btn-primary mt-6 disabled:opacity-50">
          {busy ? "Starting…" : "Start quiz"}
        </button>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {questions.map((q, i) => (
        <div key={q.id} className="border-b hairline pb-5 last:border-0">
          <p className="text-sm font-medium">
            {i + 1}. {q.prompt}
          </p>
          <div className="mt-3 space-y-2">
            {q.options.map((opt) => (
              <label key={opt} className="flex cursor-pointer items-center gap-3 text-sm text-slate">
                <input
                  type="radio"
                  name={`q-${q.id}`}
                  checked={answers[q.id] === opt}
                  onChange={() => setAnswers((prev) => ({ ...prev, [q.id]: opt }))}
                  className="accent-lime"
                />
                {opt}
              </label>
            ))}
          </div>
        </div>
      ))}
      {error && <p className="text-sm text-ember">{error}</p>}
      <button onClick={submit} disabled={busy} className="btn btn-primary disabled:opacity-50">
        {busy ? "Grading…" : "Submit answers"}
      </button>
    </div>
  );
}

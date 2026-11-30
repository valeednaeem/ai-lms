# Phase 0 — Project Research & Implementation Proposal

**Project:** AI Learning Platform (working title — final brand TBD)
**Prepared by:** Senior EdTech Product Architect (lead agent)
**Date:** 2026-11-30
**Status:** Research complete — **NO CODING HAS STARTED. AWAITING APPROVAL.**

---

## 1. Project Assessment

### 1.1 What exists today

The repository at `C:\Users\Valeed Naeem\Projects\nightshift` is **not an LMS**. It is:

- **NIGHTSHIFT** — a curated arcade of eight original browser games.
- Stack: Next.js 15 (App Router) + React 19 + TypeScript + Tailwind CSS v4 + Motion (`^14.14.0`) + React 19.
- Static export configured (`output: "export"`, `images: { unoptimized: true }`, `trailingSlash: true`).
- Fonts: Space Grotesk (display) + JetBrains Mono (mono) via `next/font/google`.
- Design tokens in `src/app/globals.css` (`@theme` + CSS vars): ink `#07080a`, carbon `#0e1014`, panel, bone `#f4f5f0`, slate `#8b9099`, lime `#c9ff3d`, ember `#ff5a2b`, ice `#7fe7ff`, plus `--line`, `--line-strong`, `--accent`.
- Animation strategy already in place: Motion library + CSS keyframes (`ns-pulse`, `ns-float`, `ns-marquee`, `ns-scan`, `ns-shimmer`), `prefers-reduced-motion` fallback, scroll via `Reveal` component.
- Feature modules: `src/app/{page,games/[slug],category/[slug],about,contact,privacy,terms}`, `src/components/*`, `src/games/{engine,registry,types,<slug>}`, `src/lib/catalog.ts`.
- Deployment shape today: static export + `serve out` (per README). No server, no database, no auth.

### 1.2 What does not exist

- Backend of any kind (no API routes, no server components fetching remote data beyond static catalog).
- Database (no ORM, no migrations, no seed).
- Authentication / authorization of any kind.
- Course, lesson, enrollment, progress, assessment, certificate domain.
- Tests of any kind (placeholder `test` script).

### 1.3 Implications for the LMS build

The LMS work is therefore **predominantly greenfield**, but it sits on top of a **highly reusable design system and proven frontend architecture**. The `next.config.ts` static-export posture must change for any authenticated, database-backed product. The frontend framework choice (React/Next) is compatible with the "frontend may use React" clause of the backend restriction, provided Django (or Laravel) is the **backend** and Next.js is not used as the backend.

---

## 2. Product Vision and Positioning

**Vision:** An international, professional, scalable, personalized LMS focused on AI and emerging technologies, combining W3Schools-style interactive learning with NetAcad-style structure, but with its own identity and an AI-native differentiator.

**Positioning draft:** *"The learning platform for people who build with AI."*

**Differentiators (from user's prioritization):**
1. Interactive, W3Schools-like learning surface (code editors, runnable examples, learning-by-doing).
2. NetAcad-like structure (paths, modules, assessments, certificates, instructor workflow).
3. **Personalized learning** — evolving learner profile, event-driven history, explainable recommendations, personalized paths.
4. AI/emerging-tech subject focus.

---

## 3. Recommended UI/UX Design

- **Reuse** the existing design language as the seed: dark ink canvas, lime accent, mono display accents, Space Grotesk + JetBrains Mono, Motion micro-interactions, texture overlays. Evolve rather than discard — this de-risks design consistency.
- **Evolve identity for EdTech:** consider an AI-violet/ice accent alongside lime; keep lime as primary CTA. Keep dark-first; consider light "textbook" mode later.
- **Separate design patterns per experience** while keeping a shared token layer:
  - Public website: discovery-led, lime CTA, hero, cards, categories, testimonials, CTA.
  - Student portal: progress-centric, lime accents on progress, warm but techy.
  - Teacher dashboard: data-dense, denser tables, stats.
  - Admin dashboard: dense operational UI, data grids.
- **Learning interface (highest priority):** left sidebar (modules/lessons + progress), center (content/video/code), right panel (resources/notes/AI assistant), bottom bar (Previous / Mark Complete / Next). Mobile-responsive collapse of panels.

## 4–7. Portal Architectures (summary of required surfaces)

- **Public website:** homepage (hero, search, featured/latest/popular/trending, learning paths, categories, instructors, testimonials, resources, CTA), category pages, course listing (search/filter/sort/difficulty/type/free-paid), course detail (objectives, skills, prerequisites, curriculum, preview, related).
- **Student portal:** dashboard (welcome, enrolled, continue, recently accessed, overall progress, completed, upcoming assessments, certificates, recommendations, paths, activity/achievements), auth (email, login, reset, verify, profile), enrollment (free/paid, restricted access, resume, progress, quizzes, grades, certificates).
- **Learning experience:** Course → Modules → Lessons → Materials → Activities → Assessments; lesson types: text, video, interactive tutorial, code examples, resources, quizzes, assignments, projects, external links; prev/next, sidebar, completion, bookmarks, resume, mobile-friendly.
- **Teacher portal:** dashboard (assigned courses, students, engagement, pending assignments, recent activity, performance), course management (create/edit modules/lessons/resources/videos/quizzes/assignments, preview, submit for approval, view enrollments), student management (progress, submissions, grading, feedback).
- **Admin portal:** dashboard analytics, user management (roles, activation, teacher applications, history), course management (publish/approve/delete/categories/thumbnails/prereqs/privacy/free-paid), student management, teacher management, content management (homepage, featured, paths, banners, announcements, testimonials, pages, resources), platform settings (branding, registration, enrollment, publishing rules, notifications, email templates, certificates, payments, personalization, retention).

## 5. Course & Lesson Architecture

Hierarchy: `Platform → Categories → Courses → Modules → Lessons → (Text | Video | Code | Interactive | Resources | Assessments)`.

Must support: drafts, published, private/restricted, free/paid, prerequisites, module sequencing, lesson sequencing, enrollment restrictions, progress, completion requirements, certificates; extensible to new formats.

## 6. Database Design (proposed core entities)

- `users` (id, email, password_hash, status, timestamps) + `roles`/`permissions` (RBAC, configurable).
- `student_profiles` (user FK, education/pro background, skills, interests, preferences, goals).
- `teacher_profiles` (user FK, bio, verification status, assigned courses).
- `categories` (id, name, slug, description, status, order).
- `courses` (id, category FK, teacher FK, title, slug, description, objectives[], skills[], prerequisites[], difficulty, language, access (free|paid|private), price, status, thumbnail, timestamps).
- `modules` (id, course FK, title, description, order).
- `lessons` (id, module FK, title, type, content, duration, order, video_url, resources[], etc.).
- `enrollments` (id, user FK, course FK, status, timestamps, payment ref).
- `lesson_progress` / `course_progress` (user, lesson, status, percent, timestamps, last_accessed).
- `assessments` (id, course FK, title, type, passing_score, instructions, settings).
- `assessment_attempts` (id, user, assessment, answers, score, passed, feedback, attempts).
- `assignments` / `submissions` (course, title, instructions, grading fields).
- `certificates` (id, user, course, completion criteria, cert_code, issued_at, verify path).
- `learning_events` (id, user, event_type, entity_type, entity_id, payload jsonb, created_at, idempotency_key) — **event history**.
- `recommendations`, `recommendation_impressions`, `recommendation_feedback`.
- `notifications`, `audit_logs`.

**Key decision:** keep a separate **current progress state** store from the **event history** store; event history authoritative for analytics/personalization, progress state for UX resume.

## 7. Authentication & Permission Model

Roles: Super Administrator, Administrator, Teacher/Instructor, Student (+ guest/public, teacher pending verification). Configurable permission sets; server-side enforcement (Django permissions/groups or equivalent) — never frontend-only.

## 8. Enrollment & Progress Tracking

Free + paid enrollment, prerequisite gating, enrollment status, course/lesson progress, completion requirements (lessons + assessments), resume-last-lesson, certificate issuance on completion.

## 9. Learning History, Events & Pub/Sub

- **Event catalog:** UserRegistered, ProfileUpdated, CourseViewed, CourseSearched, CategoryExplored, CourseEnrolled, CourseStarted, LessonStarted, LessonCompleted, CourseCompleted, QuizAttempted, AssessmentCompleted, CourseBookmarked, CourseRated, RecommendationClicked, RecommendationDismissed, LessonBookmarked, etc.
- **Flow:** action validated → event published → subscribers process → history/progress updated → recommendation engine re-evaluates.
- **Subscribers:** Learning History Service, Progress Tracking Service, Recommendation Engine, Notification Service, Analytics Service, Student Engagement Service.
- **Broker choice (to be finalized):** Redis Streams or RabbitMQ; via **Celery** (Python) / Laravel Queues (PHP). Reliability: durable outbox pattern + retries + idempotency for critical events (enrollments, completions).

## 10. Personalized Recommendation Engine

- **Learner profile:** voluntary education/professional background, skills, interests, preferred formats/difficulty, goals, career interests, language, categories of interest, learning objectives.
- **Signals:** profile, interests, history, views, searches, enrollments, progress, ratings, assessment performance, goals, preferences, popularity, freshness, similar-learner affinity (later).
- **Initial implementation:** transparent weighted rule-based engine.
- **Evolution:** content-based → collaborative → hybrid → ML/AI paths (later, only with sufficient data).
- **Interface:** "Recommended for You", "Continue Your Learning Journey", "Because You Studied X", "Suggested Next Course", reasons per recommendation, bookmark/dismiss/rate, preference controls, personalization settings, fallback recommendations for cold start.
- **Continuous improvement:** impressions/clicks/enrollments/completions; avoid duplicates of completed courses; handle stale recommendations.

## 11. Backend Technology Recommendation (Python vs PHP)

**Analysis from user's brief:** Django vs Laravel across REST, jobs, AI-ML ecosystem, pub/sub, admin, long-term LMS.

**Recommendation: PYTHON + Django + Django REST Framework + PostgreSQL + Celery + Redis/RabbitMQ.**

Justification:
- Superior ML/AI ecosystem (scikit-learn, PyTorch, transformers, vector DB clients) for the personalization + future AI roadmap.
- Django admin (excellent built-in) for teacher/admin content management.
- Django ORM + signals + Celery integration mature.
- REST: DRF first-class.
- PostgreSQL relational fit for courses/lessons/progress hierarchy.
- Celery for background jobs (recommendation evaluation, notifications, AI tasks, analytics).
- Redis (Streams) or RabbitMQ for pub/sub.

**Laravel** remains a strong alternative if future PHP team/skillset dominates, but Django is recommended as primary for this AI-first roadmap.

**Constraint check:** existing backend is Next.js — but the requirement says no Node backend. Therefore: **Django becomes the sole backend**; Next.js remains a **frontend** (server-rendered public pages; client/SSR fetch to Django REST API). Static export mode must be disabled for the LMS frontend deployment.

## 12. REST API Architecture

- Base: `/api/v1/`.
- Auth: Django session/JWT; secure cookie or bearer tokens; refresh rotation, revocation.
- Conventions: resource-oriented URLs, JSON:API-ish or simple JSON, pagination, filtering, sorting, ETag/If-None-Match for progress, error envelope, idempotency keys for event creation.
- Endpoint groups: auth, users, roles/permissions, categories, courses, modules, lessons, enrollments, progress, assessments, attempts, assignments/submissions, certificates, recommendations, events, notifications, admin, settings, health.

## 13. Animation & Interaction Strategy

- Keep **Motion** for React components (already installed) — hero, reveals, card hover, dashboard counters, progress rings.
- Keep CSS keyframes (`ns-*`) for canvas/game layers and ambient effects.
- Purposeful animations only; `prefers-reduced-motion` respected (already in globals).
- Animated progress indicators, micro-interactions, scroll-triggered, animated dashboards; code editor interactions; mobile-safe.

## 14. AI-Powered Feature Roadmap

- Phase order: core LMS first, then recommendation engine, then AI assistant, quiz generation, coding assistance, personalized paths, ML recs, etc.
- AI-generated content must be teacher/admin reviewed and controlled.
- AI coding assistance: modular; never execute untrusted student code on app server (sandboxed env/Pyodide/serverless sandbox).

## 15. Development Phases (final, condensed)

0. Research (this phase) → 1. Product design → 2. Core foundation (auth/RBAC/DB/APIs/layout) → 3. Course management → 4. Student learning → 5. Event-driven learning architecture → 6. Personalization & recommendations → 7. Teacher & admin → 8. Assessments → 9. Advanced features → 10. Testing & deployment.

## 16. Technical Risks & Mitigation

- **Static-export → backend migration risk:** mitigate by keeping frontend components/design system intact; treat backend as new service; phased cutover.
- **Greenfield auth/DB:** allocate dedicated phase; use Django best practices (hashing, MFA-ready, email verification, password reset).
- **Event reliability:** outbox + idempotent consumers + retries (no loss of critical events).
- **Code execution safety:** never server-execute untrusted code; sandbox.
- **AI content safety:** review workflow before any AI generation goes live.
- **Scope:** keep MVP tight.

## 17. Testing & Deployment Strategy

- Django: unit + integration tests (auth, RBAC, courses, enrollments, progress, events, recommendations).
- DRF: API contract tests, permission tests.
- Frontend: component tests + Playwright E2E (auth, enrollment, lesson flow, quiz, dashboard).
- Security: dependency audit, OWASP checks, rate limiting, audit logs.
- Deployment: Django + PostgreSQL + Redis + Celery + frontend service; reverse proxy, HTTPS, backups.

## 18. MVP Recommendation

**MVP scope (first shippable version):**
1. Public course discovery (categories, listing, detail, previews).
2. Auth + RBAC + profiles/preferences.
3. Course → modules → lessons content model; admin/teacher content creation basics.
4. Enrollment, progress tracking, student dashboard, learning interface (sidebar/center/content, code editor UI, prev/next/mark-complete, resume).
5. Assessments + certificates (basic quiz engine + completion cert).
6. Teacher + admin portals (core).
7. Event publishing (lesson/completion/enroll) + learning history + basic weighted recommendation engine.

**Explicitly deferred to later phases:** AI assistant runtime, AI quiz generation, personalized AI paths, ML recommendation models, interactive code execution, payments, advanced analytics.

## 19. Future Enhancements

- AI learning assistant, AI explanations, AI coding assistance, personalized learning paths, advanced recs, analytics, multi-tenancy/institutions, social auth, notes, advanced certificates, payments integration.

---

**Awaiting Phase 0 approval before any implementation begins.**

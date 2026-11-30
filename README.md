# Nightshift Academy — AI LMS Platform

An international, professional, scalable, **personalized** Learning Management
System specializing in Artificial Intelligence and emerging technologies.

Combines the interactive learning of W3Schools with the structured paths,
courses, assessments, and professional environment of Cisco Networking Academy —
with its own identity and an AI-native differentiator: a personalized learning
engine with event-driven history and explainable recommendations.

**Stack:** Python + Django 6.1 + Django REST Framework + Celery + Redis/RabbitMQ +
PostgreSQL · React 19 + Vite 8 + TypeScript + Tailwind CSS v4 + Motion.
Backend is **not** Next.js/Node — Python/Django only.

**Backend must be Python or PHP only.** Backend stack is Python/Django; frontend
may be React over REST.

## Project layout

```
ai-lms/
├── backend/                 # Django 6 + DRF API + Celery
│   ├── ai_lms/              # settings, urls, celery app
│   ├── users/               # custom email User + LearningProfile, auth, profile, /me dashboard
│   ├── courses/             # Category/Course/Module/Lesson + seed
│   ├── enrollments/         # Enrollment/LessonProgress/Certificate + completion services
│   ├── assessments/         # Assessment/Question/AssessmentAttempt + grading
│   ├── events/              # LearningEvent + OutboxEvent + BrokerSubscription + pipeline
│   ├── recommendations/     # rule-based recommender + feedback
│   ├── notifications/       # in-app notifications
│   └── ...
└── frontend/                # React 19 + Vite 8 + TS + Tailwind v4 + Motion
    └── src/                 # design system, pages, API client, auth context
```

## Personalized learning engine (core requirement)

- **Evolving learner profile** — `LearningProfile` (skills, interests, preferred
  difficulty/formats, career interests, learning goals) updated via `PATCH
  /api/users/me/`, which emits `profile_updated` and regenerates recommendations.
- **Learning events (Pub/Sub)** — append-only `LearningEvent` (immutable history,
  idempotency keys) separate from **current progress** (`Enrollment`,
  `LessonProgress`, `AssessmentAttempt`). Events published on
  `course_viewed`, `course_enrolled`, `lesson_started`, `lesson_completed`,
  `course_completed`, `quiz_attempted`, `assessment_completed`, `profile_updated`, etc.
- **Reliable event processing** — transactional **outbox** (`OutboxEvent`),
  idempotent delivery, ordered draining, `processing`/`processed`/`failed`
  states, subscriber fan-out (history, recommendations, notifications). Dev mode
  works without a broker; production uses **Celery + Redis/RabbitMQ**.
- **Explainable recommendations** — rule-based engine emits per-recommendation
  `reason` (matched interests, difficulty, baseline popularity, score). Feedback
  endpoint + stale-recommendation cleanup. `POST /api/recommendations/generate/`
  to refresh on demand.

## API surface (DRF router under `/api/`)

- **Auth:** `POST /api/users/register/`, `POST /api/auth/login/`, `POST
  /api/auth/logout/`, `GET|PATCH /api/users/me/` (+ dashboard stats)
- **Profiles:** `GET|PATCH /api/profiles/`
- **Catalog:** `GET /api/categories/`, `GET /api/courses/` (published-only for
  students; `?slug=`, `?status=`), `GET /api/courses/<id>/`,
  `GET /api/courses/featured/`, modules, lessons
- **Enrollments:** `POST /api/enrollments/course/<id>/`, `GET /api/enrollments/`,
  lesson-progress list/update (`PATCH` → completion → event → certificate),
  `GET /api/certificates/`
- **Assessments:** assessments, questions (answers hidden from students),
  `POST /api/attempts/start/`, `POST /api/attempts/<id>/submit/` (auto-graded,
  `assessment_completed` event + outbox), `GET /api/attempts/`
- **Personalization:** `GET /api/recommendations/`, `POST
  /api/recommendations/generate/`, `POST /api/recommendation-feedback/`,
  `GET /api/events/` (`?event_type=`,`?entity_type=`), `GET /api/outbox-events/`,
  `POST /api/outbox-events/drain/`, `GET /api/broker-subscriptions/`
- **Notifications:** `GET /api/notifications/`, `POST /api/notifications/<id>/read/`,
  `POST /api/notifications/read-all/`, `GET /api/notifications/unread-count/`

## Run locally

### Backend
```bash
cd backend
pip install -r requirements.txt   # or pip install django djangorestframework django-cors-headers celery redis pillow
python manage.py migrate
python manage.py seed             # seed categories, courses, lessons, quizzes
python manage.py runserver 127.0.0.1:8765
# optional event worker (production):
# celery -A ai_lms worker -l info
# drain pending events in dev:
# python manage.py process_events
```

### Frontend
```bash
cd frontend
npm install
npm run dev        # http://localhost:5173 (proxies /api → 127.0.0.1:8765)
npm run build      # production build (passes)
```

Session-based auth uses cookies; the Vite dev proxy makes `/api` same-origin.

## Status

- Backend `manage.py check` passes; migrations applied; seed works.
- Full flow verified: register → login → enroll → mark lessons complete →
  course completion → **certificate issued** → events recorded → outbox drained →
  recommendations generated with reasons → notifications → `/api/users/me/`
  dashboard. Assessment start/submit grading verified (100% path, answers hidden
  from students).
- Frontend builds cleanly; auth, catalog, course detail, learn (progress +
  quiz), dashboard, recommendations, certificates, notifications wired.

## Next sprint targets

- Content-based + collaborative + AI hybrid recommendations.
- Real Celery worker + Redis/RabbitMQ in dev & prod; `course_completed` event.
- Teacher/admin management APIs + analytics.
- Interactive code-execution sandbox integration.
- AI assistant integration in lessons.
- PostgreSQL + production deployment; `/api/v1/`.

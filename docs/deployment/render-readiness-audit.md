# Render Deployment Readiness Audit — Django + React/Vite LMS

**Phase 1 — inspection & planning only.** No application source, dependencies,
database, Git history, GitHub settings, Render services, DNS, or production
infrastructure were modified. No migrations executed. No secrets printed. This
report proposes changes for owner approval; **stop after this report.**

> **Correction of scope:** This audit targets **Render**, superseding any
> previous Vercel analysis. Architecture unchanged (no framework migration).
> Findings below are **actual current code + runtime evidence**, not generic
> checklists. Official references cited at the end.

---

## Executive summary

**Verdict: NOT production-ready.** Core app + enrollment work, but several
**release blockers** remain, plus **production infra is not configured**.

**What's verified working (local):** `python manage.py check` ✓; `npm run build`
✓; `manage.py makemigrations --check` → **No changes detected**; **no
`RunPython`/`RunSQL`** in migrations → reversible schema migrations; **15
migrations** applied locally; no pending model changes; 27 Django tests passed
(enrollment/CSRF suite); **original enrollment/CSRF bug FIXED + verified** incl.
real headless-Chrome + Vite proxy; `tsc` **FAILS (2 pre-existing `Learn.tsx`
errors, E)**; `npm test` **stub**; **no Playwright**; **no CI**; `check
--deploy` → **5 warnings**.

**Blocked for production:** **content not access-controlled (D1), global lesson
leak (D2), paid not payment-gated, student can `DELETE` own enrollment (B),
`LessonProgress` completion not fully hardened, prerequisites (D3) unenforced,
2 TypeScript errors, no real browser tests, production security not verified,
no PostgreSQL/`DATABASE_URL`, no WhiteNoise/`STATIC_ROOT`, no health endpoint,
no `VITE_API_URL`, `CORS_ALLOWED_ORIGINS` hardcoded, no payment provider.**

**Nothing is deployed.** Git: **8 uncommitted changes** (enrollment fix), not
pushed.

---

## 1. Actual repository structure

```
ai-lms/                         # repo root (C:\Users\Valeed Naeem\Projects\ai-lms)
├── .gitignore  .env.example  LICENSE  README.md  docs/  tests/ (empty .gitkeep)
├── backend/                    # DJANGO backend root
│   ├── manage.py               # DJANGO_SETTINGS_MODULE=ai_lms.settings
│   ├── requirements.txt        # pip; no pyproject/Pipfile/lock
│   ├── db.sqlite3              # LOCAL dev only; NOT tracked; *.sqlite3 ignored
│   ├── .venv/                  # local venv; ignored
│   ├── .gitignore
│   ├── ai_lms/                 # settings.py wsgi.py asgi.py urls.py celery.py __init__.py
│   ├── users/ courses/ enrollments/ assessments/ recommendations/ events/ notifications/
│   └── (migrations in each app; 15 total; no RunPython/RunSQL; reversible)
└── frontend/                   # REACT + VITE frontend root
    ├── package.json package-lock.json   # npm; NO engines/packageManager
    ├── vite.config.ts  tsconfig.json  index.html  dist/  node_modules/  .gitignore
    └── src/  (React Router SPA; lib/api.ts; pages; components)
```

**NOT present:** `render.yaml`, `Dockerfile`, `.dockerignore`, `build.sh`,
`.github/workflows`, CI, `STATIC_ROOT`, `MEDIA_*`, `WhiteNoise`, `django-storages`,
`dj_database_url`, `psycopg2`, `DATABASE_URL`, `health` endpoint, `VITE_*`.

**Git:** branch `main`, HEAD `58a0a10d1bbb710f592de0a0e684ab0da13daeca`, remote
`git@github.com:valeednaeem/ai-lms.git`, **8 uncommitted** (`backend/ai_lms/settings.py`,
`users/views.py`, `enrollments/{serializers,views,tests}.py`, `frontend/src/lib/api.ts`,
`frontend/src/pages/CourseDetail.tsx`, `frontend/vite.config.ts`), **not pushed**.
**Recommended deployment branch:** owner-created `main`→`render-preview` PR
branch; `main` stays clean; deploy `main`→prod after gates. (No git changes
made.)

## 2. Backend deployment configuration (actual)

- **Python 3.15.2** local. `django>=6.0,<7` + `djangorestframework>=3.15` +
  `django-cors-headers>=4.0` + `celery>=5.3` + `redis>=5.0` + `Pillow>=10.0`
  (**`requirements.txt`**, pip; no lock; **gunicorn/uvicorn NOT listed**;
  **no psycopg2/dj-database-url**; no `.python-version`/`runtime.txt`). Django
  **6.1** ran on 3.15.2 locally; **Render `PYTHON_VERSION` must match a
  Render-supported Python compatible with Django 6.1 — NOT assumed; owner to
  pin.** 
- **Backend root:** `backend/`. **Settings:** `ai_lms.settings`. **WSGI:**
  `WSGI_APPLICATION='ai_lms.wsgi.application'`, `backend/ai_lms/wsgi.py`. 
  **ASGI file exists** `backend/ai_lms/asgi.py` but **`ASGI_APPLICATION` NOT
  set**, **no Django Channels**, **no WebSockets**. 
- **API:** `ROOT_URLCONF='ai_lms.urls'`; `/api/` DRF router + `/admin/`;
  `rest_framework.authentication.SessionAuthentication` + `BasicAuthentication`;
  **`DEFAULT_PERMISSION_CLASSES=AllowAny`** (most viewsets set per-view, but
  **`Course/Lesson/Module/Category/Assessment/Question` `AllowAny`, no content
  gating**). 
- **App type:** **WSGI** app. Render official example uses **gunicorn +
  uvicorn ASGI**, but this app needs no ASGI/WebSockets. 
- **Correct production server command (NOT `runserver`, NOT assumed):**
  - WSGI (simplest, matches app): `gunicorn ai_lms.wsgi:application --bind 0.0.0.0:$PORT` 
  - **OR** ASGI `gunicorn ai_lms.asgi:application -k uvicorn.workers.UvicornWorker` (add `ASGI_APPLICATION`, add `gunicorn`,`uvicorn`).
  - **Render auto-sets `GUNICORN_CMD_ARGS=--preload --access-logfile - --bind=0.0.0.0:10000`, `PORT`, `WEB_CONCURRENCY`, `FORWARDED_ALLOW_IPS=*`.** 
  - **gunicorn NOT in requirements** → proposed add `gunicorn` (+`uvicorn` for ASGI). **Needs approval.**

### Task B — Django deployment readiness (actual vs required)

| Area | Current | Render requirement |
|---|---|---|
| **PostgreSQL** | **sqlite3** `BASE_DIR/'db.sqlite3'`, **no `DATABASE_URL`, no `postgresql` engine, no `dj_database_url`, no `psycopg2`.** PostgreSQL-compatible code-wise (Django ORM, no raw SQL, no SQLite-only fields); **not wired.** | **Add `dj_database_url` + `psycopg2-binary`, `DATABASES['default']=dj_database_url.config(default=...,conn_max_age=600)`, read `DATABASE_URL`.** **No SQLite prod on Render (ephemeral FS, not persistent).** |
| **SQLite** | local dev only; `db.sqlite3` not committed; `*.sqlite3` ignored. | **not prod.** |
| **DEBUG** | `os.environ.get('DEBUG','True')...` **default `True`!** | **prod `DEBUG=false`.** (Render `RENDER` env exists; currently not used.) |
| **SECRET_KEY** | `os.environ.get('SECRET_KEY','django-insecure-dev-only-change-me')`. **insecure fallback; `check --deploy` W009.** | **`SECRET_KEY=os.environ['SECRET_KEY']`, long random, NOT committed, NOT reused.** |
| **ALLOWED_HOSTS** | env-or `['localhost','127.0.0.1','[::1]']`. | **add prod hostname + `RENDER_EXTERNAL_HOSTNAME` + custom domain.** |
| **CSRF_TRUSTED_ORIGINS** | env-or dev `localhost:5173/3000...`. `CSRF_COOKIE_SAMESITE='Lax'`. | **prod frontend origin + backend; `CSRF_COOKIE_SECURE`.** **Cross-origin caveat.** |
| **CORS** | `CORS_ALLOWED_ORIGINS` **hardcoded localhost** (NOT env); `CORS_ALLOW_CREDENTIALS=True`. | **prod frontend origin; no wildcard+credentials.** |
| **Cookie security** | **`CSRF_COOKIE_SECURE`/`SESSION_COOKIE_SECURE` NOT set.** `SESSION_COOKIE_SAMESITE='Lax'`. | **secure; HTTPS; `SameSite` review for cross-site.** |
| **HTTPS proxy** | **`SECURE_PROXY_SSL_HEADER` NOT set; `SECURE_SSL_REDIRECT` NOT set; no HSTS.** `SecurityMiddleware`. | **`SECURE_PROXY_SSL_HEADER=('HTTP_X_FORWARDED_PROTO','https')`, `SECURE_SSL_REDIRECT`, `SECURE_HSTS_*`, trust Render proxy.** |
| **Static files** | `STATIC_URL='static/'`. **`STATIC_ROOT` NOT set; `collectstatic` not run; no WhiteNoise.** | **`STATIC_ROOT`, `STORAGES['staticfiles']` WhiteNoise `CompressedManifestStaticFilesStorage`, `collectstatic --no-input`, `whitenoise[brotli]`.** (Django 6.1 uses `STORAGES`, not `STATICFILES_STORAGE`.) |
| **Media** | `Pillow` + `ImageField(course-thumbnails/)`. **`MEDIA_ROOT`/`MEDIA_URL` NOT set; no uploaded files currently; Render disk ephemeral.** | **external object storage** (`django-storages`, e.g. S3-compatible/Render Disks; media not executable; backed up). |
| **Logging/errors** | default; `EMAIL_BACKEND=console`. | **`LOGGING`, Sentry, `ADMINS`, real `EMAIL_BACKEND`, `DEFAULT_FROM_EMAIL`.** |
| **Health check** | **none.** | **add `GET /healthz`/`/api/health/` → `200` (+DB ping); set Render health check.** |
| **Middleware** | Security+CORS+Session+Common+CSRF+Auth+Messages+XFrame. | **+WhiteNoise; `SECURE_*`.** |
| **Celery** | `CELERY_TASK_ALWAYS_EAGER` **default `True`**; redis default `127.0.0.1:6379`. | **for real async, separate Render Worker + external Redis/RabbitMQ; NOT required for core LMS now.** `OutboxEvent` relay + `process_events`. |
| **Cache** | `LocMem`. | **external Redis if used; not required.** |
| **System packages** | `Pillow`; `psycopg2-binary` would add libpq; no special build otherwise. | verify Render build. |
| **`manage.py check --deploy`** | **5 warnings** (W004,W008,W009,W012,W016). | **fix; re-run in prod env.** |

**Original enrollment CSRF fix (8 files)** is on disk, **uncommitted**; built +
tested locally; **not verified on Render/PostgreSQL.**

## 3. Frontend deployment configuration (actual) — Task C

- **Build:** `npm run build` (`vite build`). **Node 18+; npm; `package-lock.json`.**
  **No `engines`/`packageManager`.** **`tsconfig` strict, noUnusedLocals/Parameters,
  noEmit.** 
- **Output directory: `frontend/dist`.** 
- **API base URL:** `const API_BASE=""`. **Same-origin** in dev via **Vite `server.proxy`
  `/api`→`127.0.0.1:8765`, `changeOrigin:false`** (`server.proxy` is **dev-only**,
  does NOT apply to production static). **No `import.meta.env`/`VITE_*`.** 
- **On Render separate static+backend (different origins), `API_BASE=""` breaks
  `/api`.** **Proposed:** `API_BASE = import.meta.env.VITE_API_URL ?? ""`, set
  **`VITE_API_URL=https://api...`** (build-time, non-secret). **NOT applied.**
- **Auth:** `credentials:"include"`. **CSRF:** read `csrftoken` cookie +
  `X-CSRFToken`, `GET /api/auth/csrf/`, `CSRF_TRUSTED_ORIGINS`, safe-method
  exemption. **Verified same-origin; NOT verified cross-origin.** 
- **Client routing:** React Router. **Need SPA rewrite.** 
- **Build errors:** `npm run build` **passes** (vite doesn't run `tsc`); **`npx
  tsc --noEmit` FAILS — 2 pre-existing `Learn.tsx` errors (E)**. 
- **Source maps / dev:** Vite default no prod sourcemap; `DEBUG=false`; no
  secrets in `VITE_*`. 

**Exact Render Static Site config:**
- **Root Directory:** `frontend`
- **Build Command:** `npm ci && npm run build` (or `npm install && npm run build`; `SKIP_INSTALL_DEPS`)
- **Publish Directory:** `dist`
- **SPA rewrite:** **Source `/*` → Destination `/index.html`, Rewrite.** (Render doesn't apply rule if resource exists; can't apply to domain root; `source` needs a path component; ordering.) 
- **Env:** `VITE_API_URL` (backend origin), `NODE_VERSION`, `SKIP_INSTALL_DEPS`. **No Django secrets.**
- **No region** for static (global CDN); `NODE_ENV=production`. 

## 4. Database & file storage assessment — Task D

**Current local DB (SQLite, NOT production):** `db.sqlite3`, not in git. ~372 KB.
Data counts (no secrets): `User=9`, `LearningProfile=9`, `Course=3`,
`Category=13`, `Module=6`, `Lesson=15`, `Enrollment=5`, `LessonProgress=25`,
`Certificate=0`, `Assessment=1`, `Question=3`, `AssessmentAttempt=0`,
`LearningEvent=6`, `OutboxEvent=6`, `Recommendation=0`, `AppNotification=0`.
**Do NOT copy/reset/migrate any of this in this phase.**

**Migrations:** 15; `makemigrations --check` → **No changes detected**; local
`showmigrations [X]`; **no `RunPython`/`RunSQL`; reversible schema migrations.**
Applied-vs-DB on prod **cannot be verified**. **PostgreSQL adoption needs code
change (`DATABASE_URL` + `psycopg2` + `dj_database_url`); NOT done.**

**Preserve existing data to PostgreSQL (proposed, not executed):**
1. **Backup + verify restore** of source SQLite (`db.sqlite3` copy; `sqlite3 .backup`). 
2. **Fresh Render PostgreSQL (correct region); NOT connected to Preview first.** 
3. `pip install dj-database-url psycopg2-binary`; `DATABASES=dj_database_url.config(...conn_max_age=600)`. 
4. `python manage.py migrate` on **empty** target (applies schema, not data). 
5. **Data export/import**: `python manage.py dumpdata` (exclude `contenttypes`,`auth.Permission`,`sessions`) → `loaddata`, OR `pgloader`/script; verify counts + FKs + `sequence reset`. **Don't carry `sessions`.** 
6. **Don't reset/drop.** Separate **Preview DB ≠ Production DB.**

**Files/media:** no current `media/`, no uploaded thumbnails; `ImageField
course-thumbnails/`; **Render FS ephemeral** → **external object storage**
(`django-storages`, S3-compatible/Render disk separate); media not executable;
backed up; **`MEDIA_ROOT`/`MEDIA_URL`.** No object storage now. 

## 5. Security assessment + outstanding QA blockers — Task E (re-verified on current code)

| QA issue | Status | Evidence |
|---|---|---|
| **Original enrollment CSRF bug** | **FIXED + verified** | 8-file fix; 27 tests; real Chrome CDP; `X-CSRFToken`; `CSRF_TRUSTED_ORIGINS`. **Not verified on Render.** |
| **D1: unauth access to course & lesson content** | **UNRESOLVED** | anon `GET /api/courses/<id>/`→200 (nested `modules.lessons`+`content`); `Course/Lesson` `AllowAny`; no `can_access_content`. **(my temp course had no lessons; real seeded course returns 5+content.)** |
| **Paid courses without verified payment** | **UNRESOLVED** | `access="paid"` NOT gated; only `private`/`published` checked; **no payment model/provider**; `payment_reference` unverified; anon paid content 200; **enroll paid→200 no payment.** 0 paid in DB but **not safe.** |
| **Global lesson list exposes lessons across courses (D2)** | **UNRESOLVED** | anon `GET /api/lessons/`→200 count=15, **not scoped.** |
| **Student can delete enrollments (B)** | **UNRESOLVED** | `EnrollmentViewSet(ModelViewSet)`, `destroy` inherited, own-only; **`student DELETE own→204`, removed.** status/user/course/payment read-only (that part fixed). |
| **LessonProgress completion not fully hardened** | **UNRESOLVED** | `LessonProgressSerializer.status` writable; `update` `perform_update` then `complete_lesson`; no check lesson actually accessed; can mark arbitrary own lesson `completed`→certificate. **Requirement STAGE 1.** |
| **Prerequisites (D3) not enforced** | **UNRESOLVED** | `Course.prerequisites` JSON slugs; not checked in `enroll`. (no capacity field.) |
| **TypeScript errors (E)** | **UNRESOLVED (pre-existing, not my 8-file diff)** | `Learn.tsx`: `FlatLesson extends Lesson` `module` mismatch; `startLesson` unused. `npm build` passes; **`tsc --noEmit` fails.** |
| **Incomplete automated browser testing** | **UNRESOLVED** | `npm test` stub; **no Playwright**; only temp zero-dep CDP; no CI. |
| **Production security configuration** | **UNRESOLVED** | `check --deploy` **5 warnings**; not configured; not verified. |

**No payment invented. Paid courses must remain inaccessible until genuine
payment verification.** (No paid courses currently, but unsafe.)

## 6. Render architecture proposal — Task F

**Intended + recommended:**
- **Render PostgreSQL** (managed; **same region as Django**; private network; separate **Preview ≠ Production**; `DATABASE_URL`). 
- **Django backend = Render Python Web Service** (`backend/`; `requirements.txt`; `ai_lms.settings`; **WSGI `ai_lms.wsgi:application`** or ASGI+uvicorn; **gunicorn**; `$PORT`; `RENDER_EXTERNAL_HOSTNAME`; `DEBUG=false`; secure `SECRET_KEY`; controlled `migrate` + `collectstatic`; **WhiteNoise**; external media storage; health check; `runserver` NOT used). 
- **React/Vite frontend = Render Static Site** (`frontend/`; `npm ci && npm run build`; publish `dist`; **SPA rewrite `/*`→`/index.html`**; `VITE_API_URL`; global CDN; no secrets). 
- **Separate env vars per service.** **HTTPS.** **CORS+CSRF cross-origin** (one public origin is simpler; if separate, `CORS_ALLOWED_ORIGINS`+`CSRF_TRUSTED_ORIGINS`+`SameSite=None;Secure`, **re-verify enrollment CSRF**). 
- **Custom subdomains** `app.…`/`api.…` when ready (+ `ALLOWED_HOSTS`+`CSRF_TRUSTED_ORIGINS`+`CORS`; DNS owner; not now). 
- **GitHub automatic deployments** (Render repo connect; `RENDER_GIT_*`; PR previews optional; `IS_PULL_REQUEST`; **PR preview NOT prod DB**). 
- **External persistent object storage** for media. 
- **Background:** optional Render **Worker + external Redis** for Celery; not required now; not continuous on web service. 
- **Region:** available **Oregon(US), Ohio(US), Virginia(US), Frankfurt, Singapore.** **Keep Django + DB same region.** **Static = global CDN.** **Can't change region of existing service.** Recommendation depends on user location (unknown → not asserting; owner picks; default-style Oregon/Virginia US or Frankfurt EU + matching DB region). 

**Render dashboard config (exact; values NOT invented):**
*Backend Web Service:* root `backend`; runtime Python; region; **`PYTHON_VERSION`** (Render-supported + Django6.1); build `./build.sh` OR `pip install -r requirements.txt && python manage.py collectstatic --no-input` (+ controlled `migrate` separately); start `gunicorn ai_lms.wsgi:application` (or ASGI+uvicorn); env (§7); `PORT` auto; health `/healthz`; GitHub repo `valeednaeem/ai-lms`. 
*Frontend Static Site:* root `frontend`; `npm ci && npm run build`; publish `dist`; rewrite `/*`→`/index.html`; `VITE_API_URL`; `NODE_VERSION`. 
*PostgreSQL:* `DATABASE_URL` (from DB); `SECRET_KEY` generate. 

**Deployment & migration strategy:** commit+push **approved** changes on a branch; **PR preview**; **Preview env + Preview DB**; verify; **backup+verified restore** prod; controlled `migrate` (not blindly in build); **`manage.py check` + `check --deploy` + `tsc` + tests + build**; deploy; smoke; rollback. 

**render.yaml:** not present; proposed (approval). 

## 7. Required environment variable names (NO values printed)

**Backend (Render Web Service):** `SECRET_KEY`, `DEBUG`, `ALLOWED_HOSTS`,
`CSRF_TRUSTED_ORIGINS`, `CORS_ALLOWED_ORIGINS`, `CSRF_COOKIE_SECURE`,
`SESSION_COOKIE_SECURE`, `CSRF_COOKIE_SAMESITE`, `SESSION_COOKIE_SAMESITE`,
`SECURE_PROXY_SSL_HEADER`, `SECURE_SSL_REDIRECT`, `SECURE_HSTS_SECONDS`,
`DATABASE_URL`, `CONN_MAX_AGE`, `PORT`, `WEB_CONCURRENCY`, `PYTHON_VERSION`,
`STATIC_ROOT`, `STATIC_URL`, `MEDIA_ROOT`, `MEDIA_URL`, `DEFAULT_AUTO_FIELD`,
`EMAIL_BACKEND`, `DEFAULT_FROM_EMAIL`, `SENTRY_DSN`, `LOGGING_*`, `ADMINS`,
`CELERY_TASK_ALWAYS_EAGER`, `CELERY_BROKER_URL`, `CELERY_RESULT_BACKEND`,
`REDIS_URL`, **media-storage keys** (provider-specific names TBD, e.g. `AWS_ACCESS_KEY_ID`/`AWS_SECRET_ACCESS_KEY`/`AWS_STORAGE_BUCKET_NAME`/`AWS_S3_ENDPOINT_URL`), `RENDER`, `RENDER_EXTERNAL_HOSTNAME`, `RENDER_EXTERNAL_URL`, `RENDER_GIT_*`. 
**Frontend (Static Site, build-time):** `VITE_API_URL`, `NODE_VERSION`, `SKIP_INSTALL_DEPS`. **No Django secrets; nothing `VITE_*` secret.** 
**Render-provided:** `RENDER`, `RENDER_EXTERNAL_HOSTNAME`, `RENDER_EXTERNAL_URL`, `PORT`, `WEB_CONCURRENCY`, `RENDER_WEB_CONCURRENCY`, `GUNICORN_CMD_ARGS`, `FORWARDED_ALLOW_IPS`, `RENDER_GIT_*`, `IS_PULL_REQUEST`, `NODE_ENV`. 

*(Existing `.env.example` documents `SECRET_KEY/DEBUG/ALLOWED_HOSTS/CELERY_*`.)*

## 8. Risks & mitigations

Security blockers (§5) → implement server-side access; production hardening;
`check --deploy`. **Paid** → no payment; block; separate approved provider.
**PostgreSQL** → backup+restore verify; controlled migrate; don't reset. 
**SQLite→PG** data move → verify counts/FKs/sequences; exclude sessions. 
**Render FS ephemeral** → WhiteNoise + object storage + DB persistence. 
**CSRF/CORS cross-origin** → re-verify enrollment on Render; `SameSite=None;Secure`+trusted origins; no wildcard+credentials. **`API_BASE=""`** → `VITE_API_URL`. 
**SPA routing** → `/*`→`/index.html`. **`STATICFILES_STORAGE`** → `STORAGES`. 
**Python/Django version** → pin `PYTHON_VERSION` supported + Django6.1. **gunicorn** → add. **Celery** → external worker+Redis if needed. **`DEFAULT_PERMISSION_CLASSES=AllowAny`** → explicit per-view; deny-by-default. **8 uncommitted** → commit on approved branch. **No backup/health/CI** → add. **Pre-existing `Learn.tsx` tsc** → fix. **npm test stub/no Playwright** → add. **`EMAIL_BACKEND=console`** → real. 

## 9. Recommended implementation sequence (NOT executed)

1. **Owner review this report.** 
2. **Security remediation** (D1,D2,paid,B,LessonProgress,D3) + **fix `Learn.tsx`** + `tsc` + **`check --deploy`**. 
3. **Production-ready config (approval):** `DATABASE_URL`+`dj_database_url`+`psycopg2`; **`SECRET_KEY` env; `DEBUG=false`; `ALLOWED_HOSTS`+`RENDER_EXTERNAL_HOSTNAME`; `CSRF_TRUSTED_ORIGINS`+`CSRF_COOKIE_SECURE`; `SESSION_COOKIE_SECURE`; `SECURE_PROXY_SSL_HEADER`; `SECURE_SSL_REDIRECT`+HSTS; `CORS_ALLOWED_ORIGINS` env; `STATIC_ROOT`+WhiteNoise+`STORAGES`; `MEDIA`+`django-storages`; `gunicorn`; `VITE_API_URL`; `PYTHON_VERSION`.** 
4. **Health endpoint.** 
5. **Playwright + CI; `npm test`.** 
6. **Render PostgreSQL + Web Service + Static Site (same region); Preview DB + `render.yaml`.** 
7. **Backup+restore verified; controlled `migrate`; `collectstatic`; preserve data.** 
8. **PR preview + browser QA; production + post-deploy smoke; rollback.** 
9. **Payment verification** separately before `access="paid"`. 

## 10. Changes needing approval (NONE applied)

- Security remediation (§5); `Learn.tsx` tsc fix; Playwright + `npm test`; CI. 
- **`requirements.txt`:** `gunicorn`, `uvicorn`(if ASGI), `dj-database-url`, `psycopg2-binary`, `whitenoise[brotli]`, `django-storages`. 
- **settings:** PostgreSQL `DATABASE_URL`, `SECRET_KEY` required, `DEBUG`, `ALLOWED_HOSTS`+`RENDER_EXTERNAL_HOSTNAME`, `CSRF_*`+`SECURE_*`+`SECURE_PROXY_SSL_HEADER`, `STATIC_ROOT`+`STORAGES`, `MEDIA_*`, `EMAIL`, `SENTRY`, `PYTHON_VERSION`, `ASGI_APPLICATION`(if ASGI), `DEFAULT_AUTO_FIELD`, `CORS_ALLOWED_ORIGINS` env. 
- **frontend:** `VITE_API_URL`, `API_BASE`, SPA rewrite; **`render.yaml`.** 
- **`build.sh`.** 
- **No DB changes/migration applied; no data touched; no Git/GitHub/Render/DNS changes; nothing pushed.**

---

## Official references (confirmed live; `websearch`→402, `webfetch`→200; some URLs 404 noted)

Render: `render.com/docs/deploy-django`, `/docs/static-sites`, `/docs/redirects-rewrites`, `/docs/regions`, `/docs/environment-variables`, `/docs/configure-environment-variables`, `/docs/postgresql`, `/docs/postgresql-creating-connecting`, `/docs/disks`, `/docs/web-services`, `/docs/service-types`, `/docs/python-version`, `/docs/node-version`, `/docs/infrastructure-as-code`, `/docs/private-network`, `/docs/service-previews`, `/docs/custom-domains`, `/docs/deploys`, `/docs/free`, `/docs/static-site-headers`. (`/docs/deploy-static-site` & `/docs/static-site-routing` → **404**; use `/docs/static-sites` + `/docs/redirects-rewrites`.) 
Django: `docs.djangoproject.com/en/stable/howto/deployment/checklist/` (`manage.py check --deploy`, `SECRET_KEY`, `DEBUG`, `ALLOWED_HOSTS`, `CSRF_COOKIE_SECURE`, `SESSION_COOKIE_SECURE`, `SECURE_SSL_REDIRECT`, `SECURE_HSTS_*`, `SECURE_PROXY_SSL_HEADER`, `STATIC_ROOT`, `MEDIA_*`, `DATABASES`+backups+`CONN_MAX_AGE`, `MAILERS`, `ADMINS`, `LOGGING`, **Sentry**, WSGI/ASGI not `runserver`, `SECRET_KEY_FALLBACKS`), `/docs/topics/static-files/deployment/`, `/docs/ref/settings/`. 
WhiteNoise; dj-database-url; psycopg; Django **`STORAGES`**; **django-storages**. 
*(Render official doc's `STATICFILES_STORAGE` is shown for older Django; this project is Django 6.1 → use `STORAGES`.)*

---

## Execution boundary compliance

**Inspection + planning only.** No app source / deps / DB / Git history / GitHub /
Render / DNS / production changes. **No migrations run.** **No secrets printed.**
**8 uncommitted local changes left as-is.** Temp audit scripts were in temp, not
repo. **Stopping here for owner review.**


---

## Phase 2 implementation

See `docs/deployment/phase-2-implementation-report.md`.

**Security remediation + Render readiness implemented + locally verified (not committed/pushed/deployed; no production migration).** Key: courses/access.py can_access_content; LessonPublicSerializer; LessonViewSet gated + scoped + writes restricted; Course/Module secured; Enrollment update/destroy restricted + paid + prerequisites; LessonProgress not-forgeable + complete_lesson only; Certificate server-only; paid blocked (has_verified_payment=False); Learn.tsx 	sc fixed; .python-version=3.14.10; DATABASE_URL/PostgreSQL + dj-database-url+psycopg2-binary; gunicorn; WhiteNoise + STORAGES + STATIC_ROOT; MEDIA_*; SECURE_*/CSRF/HSTS if not DEBUG; RENDER_EXTERNAL_HOSTNAME; CORS_ALLOWED_ORIGINS env; VITE_API_URL; /api/health/; 
pm test+lint; .github/workflows/ci.yml; check --deploy 5?1 (W009, satisfied in prod). manage.py check+	est OK; 	sc+
pm build+
pm test+lint pass; real-Chrome CDP enrollment re-verified. No migration; no payment invented; PostgreSQL/Playwright/Render not run.


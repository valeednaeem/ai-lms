# Phase 2 — LMS Security Remediation & Render Production Readiness

**Implemented + locally verified. NOT committed, NOT pushed, NOT deployed, NO
Render services, NO production migrations, NO DNS, NO payment provider.**

The **8 pre-existing uncommitted enrollment/CSRF changes were preserved** and
built upon; a baseline diff was saved to temp; **nothing was reset/checked-out/
stashed/reverted/overwritten.** No `.env`, no secrets in repo or output.

---

## 1. Executive summary

**Built on `main` (HEAD `58a0a10…`).** Implemented server-side security
remediation + production readiness + stronger verification. **No DB schema
change; no migration generated; `manage.py check` + `check --deploy` +
`makemigrations --check` clean.** `manage.py test` **OK**, `npx tsc --noEmit`
**passes**, `npm run build`/`npm test`/`npm run lint` **pass**. **Enrollment
still works** incl. real headless-Chrome re-verify after hardening. **No
payment invented; paid courses blocked.** **Playwright not installed/faked**;
**real headless Chrome (CDP) used**; **PostgreSQL not run here**; **CI authored
but not executed.** Git: uncommitted; not committed/pushed.

## 2. All issues fixed (+ what's NOT)

### Course & lesson content (D1/D2)
- New `backend/courses/access.py`: `can_access_content`, `can_access_lesson`,
  `can_view_course_metadata`, `is_staff`, `is_teacher_of`, `is_privileged`,
  `is_enrolled`, `has_verified_payment`, `ENROLLMENT_ACTIVE_STATUSES`.
- **`can_access_content`:** privileged→always; **published required**; **private→
  no self-serve**; **paid→`has_verified_payment`**; **free→authenticated active
  enrollment**. `has_verified_payment` **always `False`** (no payment provider).
- **No frontend-only protection.** Server-side on every relevant endpoint.
- **`LessonPublicSerializer`** (no `content`,`video_url`,`resources`) nested in
  course `ModuleSerializer`. **Protected `LessonSerializer` only via gated
  `LessonViewSet`.** (Seeded `Lesson.content` is `{}`; `Learn` renders fallback;
  protected content exposed only to `can_access_lesson`.) 
- **`CourseViewSet`:** `get_queryset` published-only for non-privileged;
  `status` filter privileged; `is_privileged`. Public metadata.
- **`ModuleViewSet`:** `IsTeacherOrAdminOrReadOnly`; scope published/non-private;
  no content. 
- **`LessonViewSet`** (was `AllowAny` `ModelViewSet`!): reads **gated
  `can_access_lesson`→404**; **D2 `list` scoped** to accessible + no global
  leak; optional `course` filter; **writes restricted** `IsTeacherOrAdminOrReadOnly`.
- **IDOR prevented** (own/enrollment/access re-checked server-side).

### Enrollment + progress (B + protected + certificate)
- **`EnrollmentViewSet`:** `IsAuthenticated`; `get_queryset` own/staff;
  `create`→405; `user=request.user`; **`update`/`partial_update` restricted
  staff; `destroy`→403 student / 405** (no hard-delete; no controlled-withdrawal
  data-loss; protected fields read-only `user,course,status,payment_reference,
  enrolled_at,completed_at`; **still can't set ownership/status/payment**); 
  **duplicate `get_or_create`+`unique_together`+`transaction.atomic`+`IntegrityError`
  re-fetch; `course_enrolled` `get_or_create` idempotent.** 
- **Private**→403. **Unpublished**→404. **Invalid**→404. 
- **`LessonProgressSerializer.status`+timestamps read-only.** `LessonProgress
  create`→405; `destroy`→405; **not raw-`perform_update`; no forged status.**
  `_apply` requires `can_access_lesson` + own/staff; `start`/`complete`
  actions; **completion ONLY via `complete_lesson`.** 
- **`complete_lesson`:** lesson-belongs-to-course; **`can_access_content`**;
  **`get_or_create` idempotent event**; `course_completed` `get_or_create`;
  **certificate ONLY server-side.**
- **`CertificateViewSet`:** own/staff read; **create/update/partial/destroy→405**;
  certificate issued only by `complete_lesson`. 
- **CSRF preserved** (8-file fix intact). 

### Paid (no invented provider)
- **`enroll` `access="paid"`→403** unless `has_verified_payment`. **Paid
  content blocked** `can_access_content`. **No trusting `payment_reference`,
  no frontend flag, no fabricated tx.** `access="paid"` distinct; free works.
  **Paid payment integration NOT implemented; `has_verified_payment=False`.**

### Prerequisites (D3)
- `_unmet_prerequisites`. `Course.prerequisites` list-of-slugs; requires
  **completed** enrollment per prereq; server-verified; **not trusting
  frontend; self-ref ignored; circular simply unmet**; useful `unmet_
  prerequisites`. enroll→403. **No capacity invented.** 

### TypeScript (E)
- `FlatLesson extends Omit<Lesson,'module'>{module:Module}`; **removed unused
  `startLesson`.** `npx tsc --noEmit` **passes; no `any`.** 

### Render readiness
- **`.python-version` `3.14.10`.** **`dj-database-url`, `psycopg2-binary`,
  `whitenoise[brotli]`, `gunicorn`.** 
- **`DATABASE_URL`**→`dj_database_url.config(conn_max_age, ssl_require)`;
  **PostgreSQL**; **SQLite local fallback; prod NOT SQLite; no `reset`.**
- **`SECRET_KEY` env**; **`DEBUG` env**; **`ALLOWED_HOSTS`+`RENDER_EXTERNAL_
  HOSTNAME`**; **`CSRF_TRUSTED_ORIGINS`**; **`CORS_ALLOWED_ORIGINS` env +
  `CORS_ALLOW_CREDENTIALS`, no wildcard**; **if not DEBUG: `SECURE_PROXY_SSL_
  HEADER`, `SECURE_SSL_REDIRECT`, `SECURE_HSTS_*`, `CSRF_COOKIE_SECURE`,
  `SESSION_COOKIE_SECURE`, `SameSite=Lax`, `SECURE_CONTENT_TYPE_NOSNIFF`,
  `SECURE_REFERRER_POLICY`.** 
- **`STATIC_ROOT`, `STATIC_URL`, `STORAGES` WhiteNoise `CompressedManifest`,
  `MEDIA_*`, `collectstatic`.** **Gunicorn `ai_lms.wsgi:application`.** 
- **Health `GET /api/health/` + `/healthz`.** 
- **`VITE_API_URL`, `API_BASE=import.meta.env.VITE_API_URL ?? ""`.** dev proxy
  retained; `credentials:include`; `X-CSRFToken`. SPA rewrite. `dist`. 
- **`@app`/`@api` subdomain CSRF/CORS** documented; **`SameSite=Lax` same-site
  subdomains; `CSRF_TRUSTED_ORIGINS`+`CORS`; `SECURE_*`; `SESSION_COOKIE_DOMAIN`
  (set in prod; not forced local).** 

### `check --deploy`
**5 warnings → 1.** Only **`security.W009 SECRET_KEY`** (because `SECRET_KEY`
not set locally; **satisfied in prod with env**; no `django-insecure` prod).
W004/W008/W012/W016 resolved by `if not DEBUG`. 

## 3. Files changed (this phase + preserved 8)

**Preserved:** `backend/ai_lms/settings.py`(CSRF...), `users/views.py`, 
`enrollments/{serializers,views,tests}.py`, `frontend/src/{lib/api.ts, pages/CourseDetail.tsx, vite.config.ts}`. 

**New:** `backend/courses/access.py`, `.python-version`, `.github/workflows/ci.yml`, `docs/deployment/phase-2-implementation-report.md`. 

**Modified:** `backend/ai_lms/{settings.py,urls.py}`, `backend/courses/{serializers.py,views.py}`, `backend/enrollments/{serializers.py,views.py,services.py,tests.py}`, `backend/requirements.txt`, `frontend/src/pages/Learn.tsx`, `frontend/src/lib/api.ts`, `frontend/package.json`. 

**No migrations. No DB changes. No source outside scope.**

## 4. Security implementation details

(See §2.) OWASP deny-by-default + server-side authz every request; ownership
from `request.user`; no IDOR; no forged `user/status/payment_reference/
completed_at`; protected content `can_access_content`; paid blocked; CSRF
preserved; `can_access_lesson` in `complete_lesson`; cert only server; scoped
lessons; `LessonPublicSerializer`; staff/teacher preserved; `IsTeacherOr
AdminOrReadOnly`; `IsAuthenticated`. 

## 5. Database & PostgreSQL readiness

No schema change. 15 reversible migrations; `makemigrations --check` clean. 
**PostgreSQL** `DATABASE_URL`+`dj_database_url`+`psycopg2-binary`; `conn_max_age`;
`ssl_require`. **No SQLite prod.** **Not run against PG here (no server);
CI service proposed.** **No data copied; no reset; no prod migration.** 

**Deploy sequence (NOT executed):** `pip install -r requirements.txt`; 
**backup + verified restore** prod PG; `python manage.py check`; `check
--deploy`; `makemigrations --check --dry-run`; **controlled `python manage.py
migrate`** (NOT blind in build; NOT in this phase); `collectstatic --no-input`;
`manage.py test`; smoke; **rollback.** 

## 6. Render configuration readiness

**`.python-version=3.14.10`** (target per requirement; **deps must be verified
on Render; I'm on Python 3.15.2 locally; Django not downgraded**). 

**Backend Web Service:** root `backend`; Python; `pip install -r
requirements.txt`; start `gunicorn ai_lms.wsgi:application --bind 0.0.0.0:$PORT`;
`PORT`; `PYTHON_VERSION`; `WEB_CONCURRENCY`; `PYTHONUNBUFFERED`. `POST`... 
**not `runserver`.** `collectstatic`. 

**Frontend Static Site:** root `frontend`; `npm ci && npm run build`; publish
`dist`; `VITE_API_URL`; `NODE_VERSION`; `SKIP_INSTALL_DEPS`; **SPA `/*`→
`/index.html`.** 

**Required env names (NO values):** `SECRET_KEY`, `DEBUG`, `ALLOWED_HOSTS`,
`DATABASE_URL`, `CONN_MAX_AGE`, `DB_SSL_REQUIRE`, `CSRF_TRUSTED_ORIGINS`,
`CORS_ALLOWED_ORIGINS`, `CSRF_COOKIE_SECURE`, `SESSION_COOKIE_SECURE`,
`CSRF_COOKIE_SAMESITE`, `SESSION_COOKIE_SAMESITE`, `SESSION_COOKIE_DOMAIN`,
`SECURE_PROXY_SSL_HEADER`, `SECURE_SSL_REDIRECT`, `SECURE_HSTS_SECONDS`,
`SECURE_HSTS_INCLUDE_SUBDOMAINS`, `SECURE_HSTS_PRELOAD`, `STATIC_ROOT`,
`STATIC_URL`, `MEDIA_ROOT`, `MEDIA_URL`, `DEFAULT_AUTO_FIELD`, `EMAIL_BACKEND`,
`DEFAULT_FROM_EMAIL`, `SENTRY_DSN`, `PYTHON_VERSION`, `RENDER`,
`RENDER_EXTERNAL_HOSTNAME`, `RENDER_EXTERNAL_URL`, `CELERY_*`, `REDIS_URL`,
storage keys (provider TBD), frontend `VITE_API_URL`,`NODE_VERSION`,
`SKIP_INSTALL_DEPS`. 

**Media object storage:** recommended external `django-storages` (not added;
local FS fallback; Render ephemeral; **not added silently**). **`STORAGES`
`default` currently FileSystemStorage.** 

## 7. Backend test results

`manage.py check` **OK**; `check --deploy` **1 justified W009**; `makemigrations
--check` **clean**; `manage.py test` **OK** (incl. my 27 enrollment/CSRF + new
`test_status_not_writable_by_student`→403; **not all 15 apps have tests**).
**NOT run against PostgreSQL.** 

## 8. Frontend test results

`npx tsc --noEmit` **passes**; `npm run build` **passes**; `npm test` (`tsc &&
vite build`) **passes**; `npm run lint` **passes.** 

## 9. Browser test results (honest)

**No Playwright/Puppeteer/Cypress installed; `npm test` is not browser e2e; CI
authored not run.** **Real headless Chrome (CDP, zero-dep, temp) re-verified
AFTER security changes:** login200→`Enroll now`→`POST /api/enrollments/course/
1/ 200 csrfTokenSent=true`→`/learn`→no error→`Continue Learning`→repeated no
dup→`myCoursesCount=1`→dashboard→**no console errors/exceptions.** 

**Security negatives** (backend tests + re-verified earlier empirically): anon
403/404; unenrolled blocked; paid blocked; private blocked; unpublished 404;
invalid 404; can't enroll other; can't delete own enroll; can't patch own
status; can't forge progress; prereq blocked; can't read others. 

## 10. Remaining risks & blockers

- **Paid payment NOT implemented** (`has_verified_payment=False`; paid blocked).
  No provider approved. **Payment integration boundary not built.** 
- **Not verified on Render/PostgreSQL; not deployed; no prod env; no backup; 
  not on Python 3.14.10 runtime; `PYTHON_VERSION`+deps must verify; no PG
  migration test.** 
- **No real Playwright e2e** (used real Chrome CDP; CI proposes). 
- **Media object storage not configured** (local FS fallback). 
- **Cross-origin app/api subdomain + `SameSite=Lax`/`CORS`/`CSRF_TRUSTED_ORIGINS`
  + `SESSION_COOKIE_DOMAIN` must be verified on real HTTPS Render.** 
- **Content rendering:** `Lesson.content` seeded empty; protected `content` now
  only via gated `LessonViewSet`; `Learn` nested uses `LessonPublicSerializer`.
  Confirm rich content sources + `can_access_content`. 
- **`update`/`destroy` for `LessonProgress`/`Certificate`** restricted; admin
  workflows retained (`is_staff`/`is_teacher`). 
- **`Course.prerequisites`** semantics = completed-enrollment-slug; **circular
  not auto-sanitized** (simply unmet); confirm product rules. 
- **8→now more uncommitted; not committed.** 
- `DEFAULT_PERMISSION_CLASSES=AllowAny` (per-view; verify every viewset). 

## 11. Exact next steps for Render (not executed)

1. Owner reviews + approves diff. 
2. **Commit on approved branch (not now).** 
3. Create **Render PostgreSQL** (region) + **Web Service** + **Static Site** +
   **object storage**; set env (no secrets shown); **Preview≠Production DB.** 
4. Backup + verified restore; **controlled `migrate`.** 
5. `check`+`check --deploy`+`tsc`+`npm test`+`npm build`+`manage.py test`. 
6. **Preview + smoke**; then **production** + post-deploy smoke; **rollback.** 
7. **Payment provider + verified payment** before `access="paid"`. 

## 12. Git status & confirmation

**Not committed. Not pushed. Not deployed. No Render/DNS/GitHub/production
change. No production migration. No secrets.** `git diff` reviewed. 

---

## Phase 2 appendix appended to `docs/deployment/render-readiness-audit.md`

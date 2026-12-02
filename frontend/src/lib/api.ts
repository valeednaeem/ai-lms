// API client — talks to the Django backend through the Vite dev proxy
// (same-origin `/api` → http://127.0.0.1:8765), so session cookies work
// without CORS complications. In production the same paths are served by the
// reverse proxy / same domain.

const API_BASE = import.meta.env.VITE_API_URL ?? "";

// ── CSRF (DRF SessionAuthentication enforces CSRF on unsafe methods) ──────────
// Django sets a `csrftoken` cookie; we echo it back as `X-CSRFToken`.
const SAFE_METHODS = new Set(["GET", "HEAD", "OPTIONS", "TRACE"]);

function readCsrfCookie(): string | null {
  if (typeof document === "undefined") return null;
  const match = document.cookie.match(/(?:^|;\s*)csrftoken=([^;]+)/);
  return match ? decodeURIComponent(match[1]) : null;
}

let cachedCsrfToken: string | null = null;

async function getCsrfToken(): Promise<string> {
  const fromCookie = readCsrfCookie();
  if (fromCookie) {
    cachedCsrfToken = fromCookie;
    return fromCookie;
  }
  if (cachedCsrfToken) return cachedCsrfToken;
  // Ensure the backend sets the cookie + return the token explicitly.
  try {
    const res = await fetch(`${API_BASE}/api/auth/csrf/`, { credentials: "include" });
    const data = (await res.json().catch(() => null)) as { csrfToken?: string } | null;
    const token = data?.csrfToken ?? readCsrfCookie() ?? "";
    cachedCsrfToken = token || null;
    return token;
  } catch {
    return readCsrfCookie() ?? "";
  }
}

async function request<T>(
  path: string,
  options: { method?: string; body?: unknown } = {},
): Promise<T> {
  const method = options.method ?? "GET";
  const headers: Record<string, string> = {};
  if (options.body !== undefined) headers["Content-Type"] = "application/json";

  // CSRF token required on all unsafe (non-GET) requests when session-authenticated.
  if (!SAFE_METHODS.has(method.toUpperCase())) {
    const token = await getCsrfToken();
    if (token) headers["X-CSRFToken"] = token;
  }

  const res = await fetch(`${API_BASE}${path}`, {
    method,
    headers: Object.keys(headers).length > 0 ? headers : undefined,
    body: options.body !== undefined ? JSON.stringify(options.body) : undefined,
    credentials: "include",
  });
  const data = await res.json().catch(() => null);
  if (!res.ok) {
    const message =
      (data && (data.detail as string)) || `Request failed (${res.status})`;
    throw new ApiError(message, res.status, data);
  }
  return data as T;
}

export class ApiError extends Error {
  status: number;
  data: unknown;
  constructor(message: string, status: number, data?: unknown) {
    super(message);
    this.status = status;
    this.data = data;
  }
}

export interface Paginated<T> {
  count: number;
  next: string | null;
  previous: string | null;
  results: T[];
}

export interface User {
  id: number;
  email: string;
  is_staff: boolean;
  is_superuser: boolean;
  date_joined: string;
}

export interface LearningProfile {
  id: number;
  user: number;
  educational_background: string;
  professional_background: string;
  skills: string[];
  interests: string[];
  preferred_difficulty: "Beginner" | "Intermediate" | "Advanced" | "All";
  preferred_formats: string[];
  career_interests: string[];
  learning_goals: string[];
  preferred_language: string;
  updated_at: string;
}

export interface DashboardStats {
  enrollments_active: number;
  enrollments_completed: number;
  certificates: number;
  recommendations: number;
  unread_notifications: number;
  recent_events: { event_type: string; entity_type: string; entity_id: string; created_at: string }[];
}

export interface MeResponse {
  user: User;
  learning_profile: LearningProfile | null;
  dashboard: DashboardStats;
}

export interface Category {
  id: number;
  name: string;
  slug: string;
  description: string;
  status: string;
}

export interface Lesson {
  id: number;
  module: number;
  title: string;
  slug: string;
  type: string;
  content: Record<string, unknown>;
  duration_minutes: number;
  order: number;
  video_url?: string | null;
  resources?: unknown[];
  is_published: boolean;
}

export interface Module {
  id: number;
  course: number;
  title: string;
  description: string;
  order: number;
  lessons?: Lesson[];
}

export interface Course {
  id: number;
  title: string;
  slug: string;
  category: number;
  category_name: string;
  teacher?: number | null;
  description: string;
  objectives: string[];
  skills: string[];
  prerequisites: string[];
  difficulty: "Beginner" | "Intermediate" | "Advanced";
  language: string;
  access: "free" | "paid" | "private";
  price?: number | null;
  status: "draft" | "published" | "archived";
  thumbnail?: string;
  modules?: Module[];
  created_at: string;
  updated_at: string;
}

export interface Enrollment {
  id: number;
  user: number;
  course: number;
  course_title: string;
  course_slug: string;
  course_description: string;
  course_difficulty: string;
  status: "active" | "completed" | "cancelled";
  enrolled_at: string;
  completed_at: string | null;
}

export interface LessonProgress {
  id: number;
  enrollment: number;
  lesson: number;
  lesson_title: string;
  lesson_type: string;
  status: "not_started" | "in_progress" | "completed";
  started_at: string | null;
  completed_at: string | null;
  last_accessed_at: string | null;
}

export interface Recommendation {
  id: number;
  user: number;
  course: number;
  course_title: string;
  course_slug: string;
  course_description: string;
  course_difficulty: string;
  course_access: string;
  course_category: string;
  course_thumbnail?: string;
  source: string;
  reason: { score: number; reasons: string[] };
  created_at: string;
}

export interface Certificate {
  id: number;
  certificate_id: string;
  user: number;
  user_email: string;
  course: number;
  course_title: string;
  enrollment: number;
  criteria: Record<string, unknown>;
  issued_at: string;
}

export interface AppNotification {
  id: number;
  user: number;
  type: string;
  title: string;
  body: string;
  payload: Record<string, unknown>;
  read: boolean;
  created_at: string;
}

export interface Assessment {
  id: number;
  course: number;
  title: string;
  description: string;
  assessment_type: string;
  instructions: string;
  passing_score: number;
  is_graded: boolean;
  time_limit_minutes: number | null;
  question_count: number;
  created_at: string;
}

export interface Question {
  id: number;
  assessment: number;
  prompt: string;
  question_type: "mcq" | "mcaq" | "tf" | "short" | "coding";
  options: string[];
  points: number;
  correct_answer?: { value: string };
  explanation?: string;
}

export interface AssessmentAttempt {
  id: number;
  user: number;
  assessment: number;
  assessment_title: string;
  status: "in_progress" | "submitted" | "graded" | "failed";
  score: number | null;
  passed: boolean;
  feedback: { score?: number; items?: { question: number; correct: boolean; expected: string; explanation: string }[] };
  answers: { question: number; answer: string }[];
  attempts_count: number;
  submitted_at: string | null;
  graded_at: string | null;
}

// ── Auth ──────────────────────────────────────────────────────────────────────

export function apiRegister(email: string, password: string) {
  return request<User>("/api/users/register/", { method: "POST", body: { email, password } });
}

export function apiLogin(email: string, password: string) {
  return request<User>("/api/auth/login/", { method: "POST", body: { email, password } });
}

export function apiLogout() {
  return request<{ detail: string }>("/api/auth/logout/", { method: "POST" });
}

export function apiMe() {
  return request<MeResponse>("/api/users/me/");
}

export function apiUpdateProfile(patch: Partial<LearningProfile>) {
  return request<LearningProfile>("/api/users/me/", { method: "PATCH", body: patch });
}

// ── Catalog ───────────────────────────────────────────────────────────────────

export function apiCategories() {
  return request<Paginated<Category>>("/api/categories/");
}

export function apiCourses(params: { status?: string; category?: string } = {}) {
  const qs = new URLSearchParams();
  if (params.status) qs.set("status", params.status);
  if (params.category) qs.set("category", params.category);
  const suffix = qs.toString() ? `?${qs}` : "";
  return request<Paginated<Course>>(`/api/courses/${suffix}`);
}

export function apiCourse(slugOrId: string | number) {
  return request<Course>(`/api/courses/${slugOrId}/`);
}

export async function apiCourseBySlug(slug: string): Promise<Course | null> {
  const res = await request<Paginated<Course>>(`/api/courses/?slug=${encodeURIComponent(slug)}`);
  return res.results[0] ?? null;
}

export function apiFeaturedCourses() {
  return request<Course[]>("/api/courses/featured/");
}

// ── Enrollments & progress ────────────────────────────────────────────────────

export function apiEnroll(courseId: number) {
  return request<{ enrollment: Enrollment }>(`/api/enrollments/course/${courseId}/`, { method: "POST" });
}

export function apiMyEnrollments() {
  return request<Paginated<Enrollment>>("/api/enrollments/");
}

export function apiLessonProgress(enrollmentId?: number) {
  const qs = enrollmentId ? `?enrollment=${enrollmentId}` : "";
  return request<Paginated<LessonProgress>>(`/api/lesson-progress/${qs}`);
}

export function apiUpdateLessonProgress(id: number, status: LessonProgress["status"]) {
  return request<LessonProgress>(`/api/lesson-progress/${id}/`, { method: "PATCH", body: { status } });
}

export function apiMyCertificates() {
  return request<Paginated<Certificate>>("/api/certificates/");
}

// ── Recommendations ───────────────────────────────────────────────────────────

export function apiRecommendations() {
  return request<Paginated<Recommendation>>("/api/recommendations/");
}

export function apiGenerateRecommendations() {
  return request<{ generated: number; count: number; results: Recommendation[] }>(
    "/api/recommendations/generate/",
    { method: "POST" },
  );
}

export function apiRecommendationFeedback(recommendationId: number, action: string, rating?: number) {
  return request(`/api/recommendation-feedback/`, {
    method: "POST",
    body: { recommendation: recommendationId, action, rating },
  });
}

// ── Events, notifications, assessments ────────────────────────────────────────

export function apiEvents(params: { event_type?: string } = {}) {
  const qs = params.event_type ? `?event_type=${params.event_type}` : "";
  return request<Paginated<{ id: number; event_type: string; entity_type: string; entity_id: string; payload: Record<string, unknown>; created_at: string }>>(
    `/api/events/${qs}`,
  );
}

export function apiNotifications() {
  return request<Paginated<AppNotification>>("/api/notifications/");
}

export function apiUnreadNotificationCount() {
  return request<{ unread: number }>("/api/notifications/unread-count/");
}

export function apiMarkNotificationRead(id: number) {
  return request<AppNotification>(`/api/notifications/${id}/read/`, { method: "POST" });
}

export function apiMarkAllNotificationsRead() {
  return request<{ updated: number }>("/api/notifications/read-all/", { method: "POST" });
}

export function apiAssessments(courseId: number) {
  return request<Paginated<Assessment>>(`/api/assessments/?course=${courseId}`);
}

export function apiQuestions(assessmentId: number) {
  return request<Paginated<Question>>(`/api/questions/?assessment=${assessmentId}`);
}

export function apiStartAttempt(assessmentId: number) {
  return request<AssessmentAttempt>("/api/attempts/start/", { method: "POST", body: { assessment: assessmentId } });
}

export function apiSubmitAttempt(attemptId: number, answers: { question: number; answer: string }[]) {
  return request<AssessmentAttempt>(`/api/attempts/${attemptId}/submit/`, { method: "POST", body: { answers } });
}

export function apiMyAttempts() {
  return request<Paginated<AssessmentAttempt>>("/api/attempts/");
}

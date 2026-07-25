/** LMS Integration API client (transport only). All endpoints are scoped to the authenticated
 *  user server-side. With the default Null provider these return empty → honest empty states. */
import { apiClient } from "@/services/apiClient";

export interface Course { id: string; code: string; title: string; description: string; instructor: string | null; schedule: string | null; modules: string[]; }
export interface Assignment { id: string; course_id: string; title: string; description: string; due_date: string | null; status: string; submission_status: string; }
export interface Announcement { id: string; course_id: string; title: string; body: string; posted_at: string | null; }
export interface Resource { id: string; course_id: string; title: string; kind: string; ref: string | null; }
export interface CalendarEvent { id: string; title: string; kind: string; start: string | null; course_id: string | null; }
export interface ProgressSummary { course_id: string; completed_modules: number; total_modules: number; course_progress_pct: number; assignment_completion_pct: number; learning_streak_days: number; }
export interface LmsAnswer { answer: string; answer_source: string; outcome: string; confidence: number; citations: number; lms_context_used: boolean; }

export const getCourses = () => apiClient.get<{ courses: Course[] }>(`/lms/courses`);
export const getAssignments = () => apiClient.get<{ assignments: Assignment[] }>(`/lms/assignments`);
export const getAnnouncements = () => apiClient.get<{ announcements: Announcement[] }>(`/lms/announcements`);
export const getResources = () => apiClient.get<{ resources: Resource[] }>(`/lms/resources`);
export const getCalendar = () => apiClient.get<{ events: CalendarEvent[] }>(`/lms/calendar`);
export const getProgress = () => apiClient.get<{ progress: ProgressSummary[] }>(`/lms/progress`);
export const lmsAsk = (body: { question: string; course_id?: string; assignment_id?: string }) =>
  apiClient.post<LmsAnswer>(`/lms/ask`, body);

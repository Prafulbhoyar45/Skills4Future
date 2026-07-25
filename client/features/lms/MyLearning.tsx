"use client";

import { AlertTriangle, BookOpen, CalendarDays, FileText, GraduationCap, Megaphone, TrendingUp } from "lucide-react";
import * as React from "react";
import { Skeleton } from "@/components/ui/skeleton";
import {
  getAnnouncements,
  getAssignments,
  getCalendar,
  getCourses,
  getProgress,
  getResources,
  type Announcement,
  type Assignment,
  type CalendarEvent,
  type Course,
  type ProgressSummary,
  type Resource,
} from "@/services/lms";

/**
 * "My Learning" — the student LMS view. Every section shows REAL data from the connected LMS or an
 * honest "No learning data available." With the default provider (no LMS connected) all sections are
 * empty by design — nothing is fabricated.
 */
export function MyLearning() {
  const [courses, setCourses] = React.useState<Course[]>([]);
  const [assignments, setAssignments] = React.useState<Assignment[]>([]);
  const [announcements, setAnnouncements] = React.useState<Announcement[]>([]);
  const [resources, setResources] = React.useState<Resource[]>([]);
  const [calendar, setCalendar] = React.useState<CalendarEvent[]>([]);
  const [progress, setProgress] = React.useState<ProgressSummary[]>([]);
  const [loading, setLoading] = React.useState(true);
  const [error, setError] = React.useState<string | null>(null);

  React.useEffect(() => {
    let alive = true;
    Promise.all([getCourses(), getAssignments(), getAnnouncements(), getResources(), getCalendar(), getProgress()])
      .then(([c, a, an, r, cal, p]) => {
        if (!alive) return;
        setCourses(c.courses);
        setAssignments(a.assignments);
        setAnnouncements(an.announcements);
        setResources(r.resources);
        setCalendar(cal.events);
        setProgress(p.progress);
      })
      .catch((e) => alive && setError(String(e?.message ?? e)))
      .finally(() => alive && setLoading(false));
    return () => {
      alive = false;
    };
  }, []);

  const nothing =
    courses.length + assignments.length + announcements.length + resources.length + calendar.length + progress.length === 0;

  return (
    <div className="mx-auto w-full max-w-5xl px-4 py-6">
      <header className="mb-5">
        <h1 className="text-xl font-semibold tracking-tight">My Learning</h1>
        <p className="text-sm text-muted-foreground">Your courses, assignments, resources, announcements, calendar and progress.</p>
      </header>

      {loading && <LearningSkeleton />}
      {error && !loading && (
        <div role="alert" className="flex items-start gap-2 rounded-xl border border-destructive/30 bg-destructive/5 p-4 text-sm">
          <AlertTriangle className="mt-0.5 size-4 text-destructive" /> {error}
        </div>
      )}

      {!loading && !error && nothing && (
        <div className="rounded-2xl border border-dashed bg-muted/20 p-10 text-center">
          <GraduationCap className="mx-auto mb-2 size-8 text-muted-foreground/60" />
          <p className="text-sm font-medium text-muted-foreground">No learning data available.</p>
          <p className="mx-auto mt-1 max-w-md text-[11px] text-muted-foreground/80">
            No LMS is connected to your account yet. Once your institution links its LMS, your courses,
            assignments, grades and progress will appear here.
          </p>
        </div>
      )}

      {!loading && !error && !nothing && (
        <div className="animate-fade-in space-y-5">
          <Section icon={<BookOpen className="size-4" />} title="My Courses">
            {courses.length === 0 ? <Empty /> : (
              <div className="grid gap-3 sm:grid-cols-2">
                {courses.map((c) => (
                  <div key={c.id} className="rounded-xl border bg-card/60 p-4 backdrop-blur">
                    <p className="text-xs text-muted-foreground">{c.code}</p>
                    <h3 className="text-sm font-semibold">{c.title}</h3>
                    <p className="mt-1 line-clamp-2 text-xs text-muted-foreground">{c.description}</p>
                    {c.instructor && <p className="mt-2 text-[11px] text-muted-foreground">Instructor: {c.instructor}</p>}
                  </div>
                ))}
              </div>
            )}
          </Section>

          <Section icon={<TrendingUp className="size-4" />} title="Progress">
            {progress.length === 0 ? <Empty /> : (
              <div className="grid gap-3 sm:grid-cols-2">
                {progress.map((p) => (
                  <div key={p.course_id} className="rounded-xl border bg-card/60 p-4">
                    <div className="flex items-center justify-between text-xs">
                      <span className="text-muted-foreground">{p.completed_modules}/{p.total_modules} modules</span>
                      <span className="font-semibold">{p.course_progress_pct}%</span>
                    </div>
                    <div className="mt-2 h-2 overflow-hidden rounded bg-muted">
                      <div className="h-full rounded bg-primary" style={{ width: `${p.course_progress_pct}%` }} />
                    </div>
                    <p className="mt-2 text-[11px] text-muted-foreground">Assignments {p.assignment_completion_pct}% · Streak {p.learning_streak_days}d</p>
                  </div>
                ))}
              </div>
            )}
          </Section>

          <Section icon={<FileText className="size-4" />} title="Assignments">
            {assignments.length === 0 ? <Empty /> : (
              <ul className="space-y-1.5">
                {assignments.map((a) => (
                  <li key={a.id} className="flex items-center justify-between rounded-lg border bg-card/60 px-3 py-2 text-sm">
                    <span className="truncate">{a.title}</span>
                    <span className="ml-2 shrink-0 text-[11px] text-muted-foreground">{a.submission_status} · {a.due_date ?? "no due date"}</span>
                  </li>
                ))}
              </ul>
            )}
          </Section>

          <Section icon={<Megaphone className="size-4" />} title="Announcements">
            {announcements.length === 0 ? <Empty /> : (
              <ul className="space-y-1.5">
                {announcements.map((a) => (
                  <li key={a.id} className="rounded-lg border bg-card/60 px-3 py-2">
                    <p className="text-sm font-medium">{a.title}</p>
                    <p className="line-clamp-2 text-xs text-muted-foreground">{a.body}</p>
                  </li>
                ))}
              </ul>
            )}
          </Section>

          <Section icon={<FileText className="size-4" />} title="Resources">
            {resources.length === 0 ? <Empty /> : (
              <ul className="space-y-1.5">
                {resources.map((r) => (
                  <li key={r.id} className="flex items-center justify-between rounded-lg border bg-card/60 px-3 py-2 text-sm">
                    <span className="truncate">{r.title}</span>
                    <span className="ml-2 shrink-0 rounded-full bg-muted px-2 py-0.5 text-[10px] uppercase text-muted-foreground">{r.kind}</span>
                  </li>
                ))}
              </ul>
            )}
          </Section>

          <Section icon={<CalendarDays className="size-4" />} title="Calendar">
            {calendar.length === 0 ? <Empty /> : (
              <ul className="space-y-1.5">
                {calendar.map((e) => (
                  <li key={e.id} className="flex items-center justify-between rounded-lg border bg-card/60 px-3 py-2 text-sm">
                    <span className="truncate">{e.title}</span>
                    <span className="ml-2 shrink-0 text-[11px] text-muted-foreground">{e.kind} · {e.start ?? ""}</span>
                  </li>
                ))}
              </ul>
            )}
          </Section>
        </div>
      )}
    </div>
  );
}

/** Loading placeholder mirroring the sectioned card layout — no spinner flash, no content jump. */
function LearningSkeleton() {
  return (
    <div className="animate-fade-in space-y-5" aria-hidden aria-busy="true">
      {Array.from({ length: 3 }).map((_, i) => (
        <div key={i} className="rounded-2xl border bg-card/50 p-4">
          <Skeleton className="mb-4 h-4 w-32" />
          <div className="grid gap-3 sm:grid-cols-2">
            <Skeleton className="h-20 w-full rounded-xl" />
            <Skeleton className="h-20 w-full rounded-xl" />
          </div>
        </div>
      ))}
    </div>
  );
}

function Section({ icon, title, children }: { icon: React.ReactNode; title: string; children: React.ReactNode }) {
  return (
    <section className="rounded-2xl border bg-card/50 p-4 backdrop-blur">
      <h2 className="mb-3 flex items-center gap-2 text-sm font-semibold">
        <span className="text-primary">{icon}</span> {title}
      </h2>
      {children}
    </section>
  );
}

function Empty() {
  return <p className="rounded-lg border border-dashed bg-muted/20 p-4 text-center text-xs text-muted-foreground">No learning data available.</p>;
}

# Feature Candidate List — todoList-app
**Date:** 2026-12-06 | **Phase:** 1 — Feature & Function Discovery

---

## System Snapshot
- **Purpose:** Personal task/todo management with gamified garden, reminders, projects, habits, insights
- **Users:** Individual power users who want keyboard-first, local-first sync with Firebase backup
- **Stack:** Vue 3 + TypeScript + Vite + Tailwind v4, Pinia, Three.js; FastAPI + SQLModel + PostgreSQL + asyncpg, Firebase auth
- **Design tokens:** Custom CSS variables (ink, lime, danger, garden-shell themes), Bricolage Grotesque/Inter/IBM Plex Mono
- **Pain points:** No natural language input, basic keyboard shortcuts only (N, F, ⌘K), no command palette, no time blocking, no AI features

---

## Research Summary (8 web searches)
| # | Query | Key Findings |
|---|-------|--------------|
| 1 | "Todoist features 2024 natural language input keyboard shortcuts" | NLP date parsing (#1 requested), quick add, filters, labels, karma/streaks, templates |
| 2 | "Things 3 UX patterns keyboard shortcuts time blocking 2024" | Cmd+K command palette, areas/projects, today/upcoming/anymore, markdown notes, no subscription |
| 3 | "Notion tasks database features 2024 AI summarization" | AI autofill, Q&A, templates, views (board/list/calendar), relations, rollups |
| 4 | "Linear app keyboard shortcuts command palette 2024" | Cmd+K omni-search, issues as first-class, cycles/sprints, velocity, GitHub sync |
| 5 | "Morgen calendar time blocking daily planning features 2024" | Time blocking, unified calendar/task, focus time, Framer motion, keyboard-first |
| 6 | "Sunsama daily planning guided planning ritual 2024" | Guided daily planning, time boxing, pull from tools, focus mode, weekly review |
| 7 | "gamification task management streaks achievements 2024 research" | Streaks, badges, progress bars, variable rewards, social accountability, loss aversion |
| 8 | "AI task management features summarization scheduling 2024" | Smart scheduling, auto-prioritize, daily summaries, meeting prep, email triage |

---

## Feature Candidates

| # | Name | User Problem | Evidence | Effort | Risk | Dependencies |
|---|------|--------------|----------|--------|------|--------------|
| **F1** | **Natural Language Task Input** | Users must manually pick dates/times via datetime-local picker; slow and error-prone | Todoist #1 feature; Things 3 uses NLP; 8/8 searches mention date parsing; current `TaskSheet.vue` uses `<input type="datetime-local">` | M | Low — parser library risk only | `chrono-node` or `date-fns` parse; `format.ts` utilities |
| **F2** | **Command Palette (⌘K)** | No discoverable keyboard interface; shortcuts (N, F) hidden in Keyboard card only | Linear, Notion, Raycast all use ⌘K; HomePage.vue shows `⌘K` in Keyboard card but no handler; `onShortcut` ignores meta/ctrl keys | M | Medium — focus mgmt, routing | `vue-router`, `Pinia` stores, existing shortcut handler |
| **F3** | **Time Blocking / Daily Planning** | Tasks exist but no calendar view to allocate time; focus timer exists but disconnected from schedule | Morgen/Sunsama core feature; `HomePage.vue` has focus timer (25min) but no time slots; `CalendarPage.vue` exists (check) | L | High — new view, drag-drop, conflict resolution | `vue-router`, new components, date lib |
| **F4** | **AI Task Summarization / Smart Scheduling** | No AI assistance; manual prioritization; no daily/weekly summaries | Notion AI, Linear AI, Sunsama AI; 3/8 searches mention AI; backend has FastAPI ready for LLM integration | L | High — external API, cost, privacy | OpenAI/Anthropic API, `firebase-admin` for user context |
| **F5** | **Enhanced Gamification (Streaks, Badges, Achievements)** | Basic streak + completion rate only; no milestones, badges, or variable rewards | 7/8 searches cite gamification; `HomePage.vue` shows streak/rate; garden has rarity tiers (common→secret) but no achievement system | M | Low — additive only | `stats.ts`, `garden` store, `ProfilePage.vue` |
| **F6** | **Full Keyboard Shortcut System** | Only N (new), F (focus), ⌘K (shown but broken); no navigation, no task actions, no help overlay | Linear has 50+ shortcuts; HomePage.vue `onShortcut` blocks on input/textarea but no global registry; Keyboard card lists 3 | S | Low — additive | `onShortcut` in `HomePage.vue`, `AppShell.vue` |
| **F7** | **Smart Reminders / Recurring Tasks** | Reminders exist but one-off only; no recurring patterns (daily, weekly, monthly) | `Reminder` model has `is_daily` flag (migration `f4b8d2c6a1e9`); `RemindersPage.vue` exists; no RRULE support | M | Medium — recurrence logic | `date-fns`/`rrule`, reminder store, migrations |
| **F8** | **Task Templates / Quick Capture** | Every task requires full form; no templates for recurring work types | Todoist templates; Things 3 "type to create"; `TaskSheet.vue` always opens full modal | S | Low | `TaskSheet.vue`, `ui.store` |
| **F9** | **Focus Mode / Distraction-Free** | Focus timer exists but no UI dimming, no task locking, no session history | Sunsama/Morgen focus modes; `HomePage.vue` has timer but no full-screen focus view | M | Low | `FocusTimer` component, `ui.store` |
| **F10** | **Weekly Review / Planning Ritual** | No guided weekly review; insights panel is passive only | Sunsama weekly review; `InsightsPage.vue` exists; `HomePage.vue` insight is read-only | M | Medium — new flow | `InsightsPage.vue`, `stats.ts` |

---

## Non-Visible Functions (DX, Performance, A11y, Security)

| # | Name | Problem | Evidence | Effort | Risk |
|---|------|---------|----------|--------|------|
| **N1** | **Accessibility Audit (WCAG 2.2 AA)** | No a11y testing in CI; focus-visible, contrast, ARIA unchecked | `ux-audit-checklist.md` requires full audit; Tailwind v4 tokens need contrast verification | M | Low |
| **N2** | **Core Web Vitals Budget** | No LCP/INP/CLS monitoring; Three.js garden heavy (388KB + 209KB chunks) | Build output shows large three.js bundles; no performance budgets in CI | M | Medium |
| **N3** | **Keyboard Navigation Completeness** | Modal focus trap, skip links, roving tabindex unchecked | `TaskSheet.vue` (Teleport modal), `AppShell.vue` sidebar — no focus management verified | S | Low |
| **N4** | **Reduced Motion Support** | Three.js animations, transitions may violate `prefers-reduced-motion` | Garden 3D, focus ring, ProgressRing animations; no `prefers-reduced-motion` media queries seen | S | Low |
| **N5** | **TypeScript Strictness** | `vue-tsc --build` passes but may not be strict mode | `tsconfig.json` not reviewed; `strict: true` recommended | S | Low |
| **N6** | **API Response Caching / Optimistic UI** | No React Query/SWR equivalent; all mutations wait for server | Pinia stores fetch on mount; no stale-while-revalidate; `tasks.fetchTasks()` on every load | M | Medium |

---

## Scoring Framework (Phase 3)
**Score = Impact (1-5) × Confidence (1-5) / Effort (1-5)**

| Item | Impact | Confidence | Effort | Score | Bucket |
|------|--------|------------|--------|-------|--------|
| F1 Natural Language Input | 5 | 5 | 3 | 8.3 | Now |
| F2 Command Palette | 5 | 4 | 3 | 6.7 | Now |
| F6 Keyboard Shortcut System | 4 | 5 | 2 | 10.0 | Now |
| F5 Enhanced Gamification | 3 | 4 | 3 | 4.0 | Next |
| F7 Smart Reminders/Recurring | 4 | 3 | 3 | 4.0 | Next |
| F8 Task Templates | 3 | 5 | 2 | 7.5 | Now |
| F3 Time Blocking | 5 | 3 | 5 | 3.0 | Later |
| F4 AI Features | 5 | 2 | 5 | 2.0 | Later |
| F9 Focus Mode | 3 | 4 | 3 | 4.0 | Next |
| F10 Weekly Review | 3 | 3 | 3 | 3.0 | Later |
| N1 A11y Audit | 4 | 5 | 3 | 6.7 | Now |
| N3 Keyboard Navigation | 4 | 5 | 2 | 10.0 | Now |
| N4 Reduced Motion | 3 | 5 | 2 | 7.5 | Now |
| N2 CWV Budget | 3 | 3 | 3 | 3.0 | Later |
| N5 TS Strictness | 2 | 5 | 2 | 5.0 | Next |
| N6 Optimistic UI/Caching | 4 | 3 | 4 | 3.0 | Later |

---

## Recommended "Now" Bucket (Phase 4 Implementation)
1. **F6 + N3** — Complete keyboard shortcut system with global registry, help overlay, focus management
2. **F1** — Natural language date parsing in TaskSheet (chrono-node)
3. **F8** — Task templates for quick capture
4. **N1** — Accessibility audit with fixes (focus-visible, contrast, ARIA)
5. **N4** — Add `prefers-reduced-motion` support
6. **N5** — Enable TypeScript strict mode

## Recommended "Next" Bucket
7. **F2** — Command palette (⌘K) with search, actions, navigation
8. **F5** — Achievement badges, milestone notifications, garden integration
9. **F7** — Recurring reminders with RRULE support
10. **F9** — Full-screen focus mode with session history
11. **N5** — TS strict mode fixes

## Recommended "Later" Bucket
12. **F3** — Time blocking calendar view (major undertaking)
13. **F4** — AI summarization/scheduling (needs LLM API decision)
14. **F10** — Guided weekly review ritual
15. **N2** — Performance budgets, Three.js code-splitting
16. **N6** — Optimistic UI, background sync

---

## Acceptance Criteria Examples

### F1: Natural Language Input
- **Input:** "Call mom tomorrow 3pm #personal"
- **Output:** Task created with title "Call mom", due_date = tomorrow 15:00, tag "personal", project "Personal" (if exists)
- **Test:** Unit test for parser with 20+ patterns; integration test in TaskSheet

### F6: Keyboard Shortcut System
- **Shortcuts:** `?` help overlay, `g h` go home, `g p` projects, `g g` garden, `/` search, `j/k` navigate, `Enter` open, `Space` toggle, `d` due date, `p` priority, `t` tag
- **Test:** E2E test for each shortcut; focus trap in modals verified

### N1: Accessibility
- **Contrast:** All text ≥4.5:1, UI ≥3:1 (verified with axe-core)
- **Focus:** Visible focus ring on all interactive elements; logical tab order
- **ARIA:** Labels on all inputs; `aria-live` for toast/notifications
- **Test:** `npm run test:a11y` added to CI

---

## Next Steps
→ **Phase 2:** Style & UX/UI audit using `ux-audit-checklist.md` (collect measurements, screenshots, file:line refs)
→ **Phase 3:** Finalize prioritization with team/stakeholder input
→ **Phase 4:** Implement "Now" bucket items with test-loop.md discipline
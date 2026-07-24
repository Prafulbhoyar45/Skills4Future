# Approval Workflow Guide (EDD §6, §10)

`app/knowledge/workflow/` + `app/knowledge/approval/`. An **explicit, audited** state
machine over the frozen `KnowledgeLifecycleState`.

## States & transitions (explicit table)
| From | Action | To |
|------|--------|----|
| DRAFT | `submit_for_review` | PENDING_APPROVAL |
| PENDING_APPROVAL | `approve` | APPROVED |
| PENDING_APPROVAL | `reject` | DRAFT |
| APPROVED | `supersede` | SUPERSEDED |
| APPROVED / DRAFT | `archive` | EXPIRED |

Only these pairs are legal — anything else raises `WorkflowTransitionError`. This
prevents illegal jumps (e.g. Draft→Approved without review). Requested "Review/Rejected/
Archived" map to PENDING_APPROVAL / audited-return-to-DRAFT / EXPIRED — **no new DB enum**.

## Engine & service
- `WorkflowEngine.transition(version, action, actor_id, reason)`: validates → mutates
  state (+ `approved_at` on approve) → writes an immutable `AuditLog` admin-action
  (**the approval record** — EDD §10) → dispatches the event (`DocumentApproved`/`DocumentArchived`).
- `ApprovalService`: façade with `submit_for_review` / `approve` / `reject` / `archive`.

## Audit & events
Every transition is captured as an `AuditLog` record (correlation-id tagged) and emits a
domain event. No UI (per phase scope). Runs within the caller's Unit of Work.

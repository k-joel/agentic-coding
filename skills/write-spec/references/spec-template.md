# [Project / Feature Name] — SPEC

> **Last updated:** YYYY-MM-DD

---

## PRD (What & Why)

### Problem & Context
Describe the pain point being solved, why it matters right now, and who experiences it. Keep it grounded in a concrete user scenario rather than abstract goals.

### Target User
Define the primary user (and any secondary roles, like admin vs. guest). Note their technical comfort level and the main environment they'll use the app in (mobile, desktop, CLI, etc.).

### Core Goals
List 2–5 measurable outcomes that define success for this version. Every feature later in the doc should trace back to at least one goal here.

### Non-Goals (Out of Scope)
Explicitly list features, platforms, or optimizations you are *not* building right now. This prevents unrequested scope creep and accidental over-engineering.

### Key User Flows
Outline the 3–5 primary end-to-end journeys step by step (e.g., "User signs in → creates item → sees confirmation"). Focus on what the user sees and does, not internal code details.

### Constraints & Assumptions
Record hard boundaries such as target platform, budget/hosting limits, privacy or compliance needs, offline requirements, or third-party dependencies you are assuming exist.

---

## Technical Spec (How & Exact Behavior)

### Architecture & Tech Stack
Summarize the chosen stack (frontend, backend, database, auth, hosting) and high-level component boundaries. Briefly note *why* each non-obvious choice was made so the agent doesn't swap it out.

### Data Model & Storage
Specify core tables/collections, key fields with types, relationships, indexes, and deletion/migration rules (hard delete vs. soft delete). Include any local storage or caching layers.

### API / Interfaces & Contracts
List endpoints, RPC methods, CLI commands, or module interfaces with their inputs, outputs, auth requirements, and error shapes. Include concrete request/response examples for tricky operations.

### UI States & Behavior
Detail every meaningful state for each screen or component: default, loading, empty, error, disabled, and permission-denied. Mention responsive behavior, keyboard navigation, and validation feedback.

### Edge Cases & Failure Modes
Document non-obvious scenarios and exact expected behavior: duplicate submissions, concurrent edits, network timeouts, rate limits, malformed input, and expired sessions.

### Security & Permissions
Define who can read, create, update, or delete each resource, plus how auth/session tokens, secrets, and user input sanitization are handled.

### Open Questions & Resolved Decisions
State `None` here unless an item is explicitly deferred. Alongside, keep a short log of key resolved decisions and the alternatives rejected so context isn't lost.

---

## Verification

### Acceptance Criteria
Write concrete, testable pass/fail statements mapped to the core goals and edge cases (e.g., "Submitting a duplicate email returns HTTP 409 and preserves form input"). Avoid vague phrases like "works smoothly."

### Test & Rollout Plan
Specify what needs unit, integration, or end-to-end tests, any manual verification steps, and how you'll run or deploy the finished build.

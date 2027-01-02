# Architecture v1
At inspection the repository was empty. The owner baseline is [§06](BUILD_BRIEF.txt). [Topology and workflow](architecture/views.md) show the target local slice. See [ADR 1](adr/001-local.md).
A1 strict TypeScript renders samples. A2 FastAPI scopes requests to an opaque browser workspace. A3 local decoders return untrusted text. A4 grammar proposes editable values, A5 Pydantic CES 1.0 and manifests enforce bounds. A6 claims durable jobs with expiring fences. A7 separate CPU worker invokes trusted pure plugins. A8 checks invariants and searches finite candidates. A9 returns evidence and comparisons through A2. A10 SQLite stores snapshots, jobs, events and results. A11 optional server-side NVIDIA gateway needs explicit consent. A12 development evidence reads reviewed files and Git only.
REST v1 submits immutable JSON, forks by parent ID, streams numbered events and reads owner-scoped results. Time is a tick or simulated second independent of UTC. Recompute from seed at a fork. Keep the prior trajectory until intervention. Never delegate numerical truth to language models.
Migration from empty storage starts with a single-host schema. Before horizontal scaling replace store with transactional PostgreSQL and external blobs, migrate snapshots with digest checks and enforce hosted authentication. Public service disabled until isolated compute, authentication and TLS verified.
## Revision 2 · A1 and A2
See ADR 002. Server serves independent documents at /, /review, /library, /settings and /studio/{id}. Browser navigation requests a new document. A3 stops media on pagehide. A10 remains the authoritative run store.
## Revision 3 · A5–A8 process boundary
See ADR 003. The scheduler owns the lease. Each plugin runs in a child with restricted environment, cancelled on loss of ownership. A2 validates the discriminated CES before import and dispatch.
## Identity revision · CHR-010
ADR 004 applies across A1 through A12. Trylabs is the user-facing name. Keep numerical and persistence contracts stable.
## Identity revision · CHR-011
ADR 005 confirms ADR 004 for the active product. Trylabs must appear in every page title and wordmark. No change to model assumptions or stored run schemas.

## Revision 4 · Trylabs
ADR 006 extends A1, A2, A4, A5, A7, A8 and A9. Preserve the five legacy CES variants and store schema. A graph adds bounded model IDs, positions, typed input values and explicit port bindings. Reject unsupported inputs and cycles before enqueueing. Worker revalidates before executing dependencies. Numeric outputs carry methods and units. Display changes cannot alter frozen results. Trust only registered functions, never text, documents or generated code.

```mermaid
flowchart LR
  Prompt --> Compiler --> Canvas
  Catalog --> Canvas
  Canvas --> Validation --> SQLite --> Worker
  Worker --> Graph --> Checks --> Results --> Studio
  Studio --> Canvas
```
Rollback to the previous runtime requires a compatible backup. It cannot interpret new graph snapshots.

A1 local attachments use web/media.ts and worksheet.ts. OCR and text extraction stay in the browser until the user builds a specification. The API accepts bounded text, not PDF code. The worker reports short model validation messages without stack traces. Observation rows drive native SVG scenes, reports and CSV. The scaffold command emits development files outside the import path. Provider access is optional. Reuse of dependent calculations is limited to the same sweep. New runs rebuild observations to avoid stale cross-run cache entries.

## Revision 5 · isolated planning
A1 serves owner-supplied local WOFF2 fonts. A5 keeps the limits of 16 registered nodes, 40 typed wires and an acyclic graph. A7 may invoke a fixed local planner once per graph run to determine execution batches. A8 retains numerical authority. A9 reports which planner actually supplied the schedule. No changes to CES 1.0, saved digests, SQLite migrations, user permissions or remote providers. See ADR 007.

## Revision 6 · Distribution
[ADR 008](adr/008-trylabs.md) sets the current identity for A1 and A12. A10 storage, the public GitHub URL and all simulation contracts are unchanged. Historical provenance remains available in the source events.
Revision 7 adds A1 Team, A2 private command transport, A7 native Blood decisions and A10 additive journals. See ADR 009 and [the five team diagrams](architecture/team-review.md).
Revision 8 separates the Home entry and Workspace builder in A1 and A2 per [ADR 010](adr/010-home.md). No persistence, formulation or worker changes.
Revision 9 adds optional A11 routing via A2 and a read-only A1 graph of Team and run records per [ADR 011](adr/011-connections.md). Secrets and counters live in one API process.

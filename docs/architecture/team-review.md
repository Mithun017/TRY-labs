# Team integration review · CHR-022

Baseline c7e5b9c with local UI and planner changes already committed. In Edge the ramp prompt with half gravity entered the Review page at 4.905 m/s², proceeded to the saved studio and fork comparison. web/main.ts sends the question to FastAPI, registry.py constructs Incline, store.enqueue freezes the CES under the cookie-derived workspace and worker.py claims the durable job. compute.py runs the registered physics implementation. Publication is fenced by attempt. Studio reads snapshots and events. The graph planner only orders typed model nodes. No existing member directory, scientific reporting lines, persistent agent conversations or native scientific team exists. The existing API, browser media extraction, graph catalog and SQLite owner boundary are reusable.

Add an independent Blood process under try_labs/agents. The host authenticates, serializes bounded local requests, persists command receipts and projects stored events. Blood owns acceptance, membership, dependencies, grants, science and review. Preserve the existing worker and exact snapshot format. Use additive team tables under a separate schema marker. A process crash loses no committed history. Never reissue unconfirmed external work. Keep the old version-1 run schema readable. Back up SQLite before upgrade. Roll back by restoring the earlier image with team routes absent. Preserve team tables for forward recovery.

## Reporting
```mermaid
flowchart TD
Director --> Intake & Science & Engineering & Decisions & Experiments & Review & Communication
Science --> Chemistry & Mathematics & Physics
```
## Dependencies
```mermaid
flowchart LR
Facts --> Pressure & Crossing
Pressure --> Force
Force & Crossing --> Review --> Report
```
## Dispatch
```mermaid
sequenceDiagram
Browser->>API: command + expected revision
API->>Blood: authenticated state
Blood-->>API: events and intent
API->>SQLite: atomic commit
SQLite-->>API: pending work
API->>Blood: fenced claim and progress
API-->>Browser: committed sequence
```
## Owner review
```mermaid
flowchart LR
Proposal --> Pending
Pending --> Rejected & Expired & Approved
Approved --> Revalidate --> Applied
```
## Deployment
```mermaid
flowchart LR
Edge --> FastAPI --> SQLite
FastAPI --> NativeBlood
Worker --> ExistingModels
```

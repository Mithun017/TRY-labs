## Context
```mermaid
flowchart LR
Judge --> Browser --> LocalService --> Worker
```

## Deployment
```mermaid
flowchart LR
Pages --> LoopbackAPI
LoopbackAPI --> SQLite
Worker --> SQLite
Worker --> CPUChild
```

## Dependencies
```mermaid
flowchart LR
Studio --> API --> Compiler --> Contracts
Scheduler --> CPUChild --> Registry --> Plugins
Plugins --> Contracts
```

## Sequence
```mermaid
flowchart LR
Submit --> Validate --> Freeze --> Claim --> Simulate --> Check --> Persist --> Replay
```

## Lifecycle
```mermaid
flowchart LR
Draft --> Ready --> Queued --> Running --> Validating --> Succeeded
Running --> Failed
Running --> Cancelled
Draft --> NeedsInput
```

## Data
```mermaid
flowchart LR
Workspace --> Runs
Runs --> Events
Runs --> Snapshot
Runs --> Result
Runs --> ChildRuns
```

## Trust
```mermaid
flowchart LR
UntrustedInput --> BoundedParser --> StrictSchema --> AllowedEngine
StrictSchema --> ExplicitConsent --> OptionalNIM
```

## Evidence
```mermaid
flowchart LR
PrivateCapture --> HumanReview --> Events --> Index --> ZIP
Git --> ZIP
```

Arrows describe calls or data ownership. The worker polls local storage. Optional NIM is outside the trust boundary. Developer evidence has no path to runtime records.

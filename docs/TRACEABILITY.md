# Architecture v1 · acceptance matrix
Requirement | Task | Boundary | Depends | Acceptance / tests | Rollback
---|---|---|---|---|---
REQ-BASE §§01–04,06 | CHR-001 | A1–A12 architecture | none | read diagrams, check isolation | docs revert
REQ-PROOF §05 | CHR-002 | A12 event v1 CLI | 001 | invalid input, duplicate, clean export | regenerate from events
REQ-PHYS §§07–09,11,12 | CHR-003 | A1 A2 A4 A5 A6 A7 A8 A9 A10 CES and fork v1 | 002 | analytic oracle, worker, browser replay | previous checkout, retain database
REQ-HW §§09,10 | CHR-004 | A1 A3 A4 A5 A7 A8 A11 media and device rules | 003 | four images, correction, speech fallback | disable adapter
REQ-CLOUD §§07–09 | CHR-005 | A1 A5 A7 A8 queue | 003 | seeded conservation and mitigation | disable plugin
REQ-MAP §09 | CHR-006 | A1 A5 A7 A8 graph | 005 | closure and disconnect | disable plugin
REQ-QA §§11–14 | CHR-007 | A1–A12 browser and resilience | 003–006 | visual review, recovery, benchmark | restore backup
REQ-UI amendment | CHR-009 | A1 A2 page contract v2 | 003 | refresh, themes, deep links | previous static build
REQ-SHIP §§15–17 | CHR-008 | A12 CI and package | 007 | clean smoke, tag, receipt | prior immutable release
REQ-NAME owner update | CHR-010 | A1–A12 identity | 007 | public slug, titles, package smoke | preserve history and prior artifacts
REQ-BRAND owner correction | CHR-011 | A1–A12 | 010 | browser titles, headers, clean package and Git | preserve snapshots
REQ-LAUNCH owner update | CHR-012 | A1 A2 Compose startup | 008 | start stopped service, reuse healthy service, open Edge | manual Compose quickstart
REQ-BASE2 | CHR-013 | A1–A12 | 012 | audit and brand regression | previous release
REQ-CANVAS | CHR-014 | A1–A10 | 013 | gas graph and visual connections | native CES
REQ-LABS | CHR-015 | A4–A9 | 014 | catalog oracles | disable new model
REQ-EXPLORE | CHR-016 | A1–A12 | 015 | browser, import, replay and release | prior tag
REQ-PUBLIC2 | CHR-017 | A10–A12 | 016 | published tag, hashes, Compose restart | previous release
REQ-OWNERUI | CHR-018 | A1 A2 | 017 | local fonts, transitions and browser replays | v0.2.0
REQ-PLANNER | CHR-019 | A5 A7 A8 A9 | 018 | native planner, malformed results, solver parity | Python fallback
REQ-IDENTITY | CHR-020 | A1 A10 A12 | 019 | Trylabs titles, archive names, draft continuity and current task links | v0.2.0
REQ-RECEIPT | CHR-021 | A12 | 020 | public package digest and tag run | previous receipt
TEAM-1 | CHR-022 | A2 A7 | 020 | native round trip and audit | no schema change
TEAM-2 | CHR-023 | A1 A7 A10 | 022 | tree cycles, policy, state fencing, leases, precision, replay and approvals | additive journal
TEAM-3 | CHR-024 | A1 A12 | 023 | browser demo, benchmark, fresh build | earlier image
TEAM-4 | CHR-025 | A12 | 024 | clean archive, public hashes and CI receipts | previous preview

Evidence for each row lives under evidence-pack/tasks/{Task}.md with event and commit links in the index. See PLAN for sequencing.

## Scope at the 0.2.0 checkpoint
Read [LAB_MATRIX](LAB_MATRIX.md) for the tested boundaries of each registered calculation. The subject label is a discovery aid. It does not establish a general-purpose solver for the whole discipline.

Area | Working behavior | Remaining scope
---|---|---
Question and evidence | English templates, named input values, reviewed image text, PDF text, sampled frames, sensor CSV, optional dictation | General diagram interpretation, multilingual prompts, robust conflict detection beyond supported fields, original-media archive
Composition | Directed graph, declared conversions, seeded runs, reuse inside a sweep, two axes and discrete target search | Coupled feedback, arbitrary formulas, continuous optimization, uncertainty propagation, dependency caching across separate runs
Science | Bounded math, chemistry and physics exercises, element symbols and Z, five molecular projections, sampled motion, original incline | General computer algebra, unrestricted molecules, adaptive numerical tolerances, research-grade simulation
Other subjects | Reference and contrasting cases in every catalog subject, local SQLite measurements, synthetic topologies and workloads | More models within each discipline, traffic microsimulation, geographic datasets, hardware benchmarks, calibrated external forecasts
Teaching and inspection | Prediction, browser-local notes, input values, methods, assumptions, tables, plots, metric inspection, JSON replay | Adaptive lessons, fully general per-value derivations, portable notes, full accessibility audit
Operations | Local workspace cookies, bounded worker, SQLite persistence, synthetic backups and clean-install verification | Hosted identity, distributed scheduling, public upload isolation, paid provider verification, account telemetry and challenge eligibility

# Initial alignment · CHR-001
Read all 17 sections, owner diagram sources and proposed CES. Brief SHA256 90fa3a1d0fde8b78c48da5710a4db18a3079b0964dea45568861af342ad5c151. No prior contracts, nested instructions, packages, history or infrastructure. Reviewed Architecture v1, ADR 001 and eight views. No legacy migration.
Trace for §§06–09 and 12, proposed before implementation. A1 sends a one-second friction fork through A2. A4/A5 retain validated parent inputs, A6 stores a new job, A7 advances prior motion to the tick, A8 checks the prefix, A9/A10 preserve both results. A1 compares equal ticks. Mutating parent inputs destroys reproducibility, resetting speed violates continuity, and ignoring ownership leaks experiments. Test all three. Risks include queue races, weak OCR and CPU saturation. A12 remains separate.
## CHR-009 · v2 alignment
Owner amendment reviewed against ADR 002, A1 and A2. Full page requests replace in-memory view transitions. Keep workspace authorization on every run, recover drafts on refresh and stop tracks on navigation.
## CHR-007 · v3
ADR 003 reconciles §12 worker isolation and CES import. Preserve old normalized snapshots and verify child cancellation, owner boundaries and prior schema rejection. See REVIEW.md.
## CHR-010
Read ADR 004 against the v3 process boundary and page contract. Rebuild API, package inventory, generated client and screenshots. Verify remote identity and commit reachability. Keep historical records unchanged.
## CHR-011
Reviewed ADR 005 with A1, A2 and A12. Browser checks must assert the new identity on all routes. Preserve cookie and data volume for saved results.
## CHR-012 · Windows launcher
Architecture v3 and ADR 005 still apply. Start the existing Compose service, require its worker readiness check and use the published loopback port for Edge. Preserve the named volume and existing project identity. No schema, page, API or runtime changes. Keep errors visible when a dependency or port is unavailable.

## CHR-013 · audit of 7bf2ddf
Checked AGENTS, brief and owner extension, progress, README, changelog, ADRs, diagrams, contracts, evidence, pytest, TS, Compose, scripts/e2e.py and CI. web/layout.html loads web/main.ts. The home labels array and capabilities order hardcode five examples, with a ramp as placeholder. web/media.ts feeds sources to try_labs/registry.py where any attachment selects hardware. No general math or chemistry plugin. No hidden physics-only flag. Edge exercised all five. Bare pytest collected extracted releases in test-results, causing 18 import errors. Explicit tests passed 22.
A ramp prompt calls experiments/compile, builds Incline, persists a browser draft and submits via try_labs/api.py. store.py queues an immutable SQLite snapshot under the workspace cookie. worker.py leases it and compute.py invokes plugins/physics.py. Constant acceleration is integrated per tick with static friction and end stops. Validation precedes publication. SSE triggers playback in main.ts. Retain all legacy routes, strict contracts and worker isolation. Add subject discovery, a bounded graph executor, controls and alternate-run lineage. See ADR 006 and LAB_DESIGN.md.

## CHR-018–019 · owner interface and agent review
At bd0469f the owner changed ten web files and supplied twelve WOFF2 assets. Preserve the local theme, fonts, scene, motion and keyboard controls. The tracked-file checker assumes UTF-8 outside PNG. Check WOFF2 signatures, declared length, directory and licenses before packaging. No storage or network change is needed for the presentation.

Graph.layers currently performs deterministic dependency planning. Laboratory.run repeats this for each candidate. Separate this work behind a trusted native process that consumes only bounded dependencies. Keep the Python validator, fallback and scientific models. Risk areas are pre-alpha compiler behavior, packaging, timeouts, permission failures, invalid schedules and user edits during integration. See ADR 007.

## CHR-020 · Identity review
At 7eef9d1, the title and navigation already read Trylabs. Older task links use a retired GitHub URL, several summaries show earlier names, and the archive filename differs from the product name. A1 needs browser identity and draft continuity tests. A10 keeps the database and volume. A12 needs canonical task links, versioned archives and consistent reports without editing the event ledger. See ADR 008.
CHR-026 at 019517d. The root document formerly loaded the complete builder. Home now precedes it. Internal returns and settings resets need /workspace. A failed prompt must remain editable and duplicate navigation must not run or overwrite a draft.

# Verification map for 0.1.0
The release pipeline starts at .github/workflows/verify.yml. Python dependencies are in uv.lock and browser dependencies in package-lock.json. Full release revisions appear in manifest.json. Historical implementation anchors follow.

Task | Source | Proof
---|---|---
CHR-001 | [architecture](https://github.com/Mithun017/TRY-labs/commit/81ae4c129ae85f1fb49d02145cab5aaa2e09ec99) | ARCHITECTURE_REVIEW.md
CHR-002 | [evidence](https://github.com/Mithun017/TRY-labs/commit/f340863d9b5b62c3be72e06c7de20c915e658db8) | tests/test_evidence.py
CHR-003 | [incline](https://github.com/Mithun017/TRY-labs/commit/78bcac83aa99f2aa2678cbd2ca6138f2f6eb6b08) | tests/test_physics.py and tests/test_api.py
CHR-004 | [memory](https://github.com/Mithun017/TRY-labs/commit/ecb3b98ae7211ce2eb7eb5b7309aab3dc0bab4ca) | tests/test_hardware.py, tests/test_media.py and scripts/e2e.py
CHR-005 | [capacity](https://github.com/Mithun017/TRY-labs/commit/4d0d155e3e603f3c8cc6b53e827680ee789aeca2) | tests/test_cloud.py
CHR-006 | [links and roads](https://github.com/Mithun017/TRY-labs/commit/f57abf529148250756d521428aa6729a3582a35a) | tests/test_routes.py
CHR-007 | [recovery](https://github.com/Mithun017/TRY-labs/commit/97f4befdc52316b8ab98bcaf5c461488fcda862c) | tests/test_recovery.py and tests/test_guards.py
CHR-008 | [CI correction](https://github.com/Mithun017/TRY-labs/commit/de85c45b6c1663be650773d54257e1f0ccbcdae0) | [Linux check](https://github.com/Mithun017/TRY-labs/actions/runs/52977279948)
CHR-009 | [page routes](https://github.com/Mithun017/TRY-labs/commit/27bab9e7f85dbf11151c98747dd2b615535c4a28) | scripts/e2e.py
CHR-010 | [owner rename](https://github.com/Mithun017/TRY-labs/commit/da8e9f46465841401593f97c914bb050634c7c77) | OpenAPI and page titles
CHR-011 | [branding tests](https://github.com/Mithun017/TRY-labs/commit/2684514713460ffcdc068280f077467cf2a91c17) | [Linux check](https://github.com/Mithun017/TRY-labs/actions/runs/52978082047)

The benchmark measures localhost only. A sample of the Docker container after restart showed 63.63 MiB in use under a 1 GiB limit. This is an idle observation, not peak demand. Edge on Windows and Chromium on Linux were exercised. macOS is unverified. Additional acceptance gaps are listed in SUBMISSION.md.

## CHR-008 · Public release receipt
On 31 December 2026 UTC, [main](https://github.com/Mithun017/TRY-labs/actions/runs/53021953077) passed for [ab24e9e](https://github.com/Mithun017/TRY-labs/commit/ab24e9e8411f89ea2d70ae4e5036d3782e5724d8). The annotated v0.1.0 tag resolves to the same commit. The [tag job](https://github.com/Mithun017/TRY-labs/actions/runs/53022248851) rechecked the archive and published [six assets](https://github.com/Mithun017/TRY-labs/releases/tag/v0.1.0).

Anonymous downloads passed all five entries in SHA256SUMS. The manifest matched the local revision and dependency inventory. All 168 files inside the source ZIP matched the rehearsed Git archive byte for byte. The first comparison of the two evidence ZIPs found different line endings in README.md, tasks/CHR-001.md and tasks/CHR-008.md and the corresponding internal checksum differences. Both internal checksum lists verified independently. Every published evidence file drawn from the repository matched the corresponding tagged source bytes. The release checksums apply to the GitHub downloads.

On Windows, the extracted public ZIP started with Docker Compose on a separate loopback port using TRY_LABS_PORT=8721. The smoke command exercised incline, memory, queue, links and roads. After restarting the studio service, the resume check matched the digests and successful status of all five runs. The default preview remains on port 8719. No public application server was deployed.

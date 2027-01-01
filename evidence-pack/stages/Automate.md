# Automate

- [CHR-008](../events/8dfa43ab98144f15807a5de7b780b34d.json) Configured pinned GitHub Actions for checks, scheduled regression, archive rehearsal and verified tag publication. Switched to loopback port 8719 after preflight detected 8765 was occupied.
- [CHR-008](../events/aa8ac843cea346308eaeb93af18e017d.json) First GitHub run stopped with nine test collection errors. Standalone pytest could not resolve project imports. Added the repository root to pytest configuration and reproduced the CI invocation locally.
- [CHR-008](../events/37b373d2876c435abdf06395b3b9f36e.json) Confirmed the original collection failure is resolved. GitHub passed the full Linux job, browser journeys, packaging and clean release installation.
- [CHR-017](../events/72b0e461bc304485a766bfc8c75d7066.json) The clean Windows archive passed all 80 tests and all 50 Edge replays. GitHub Linux validation, browser journeys and archive installation also passed for fa4de4e.

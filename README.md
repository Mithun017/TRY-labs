# TRY labs

[Public repository](https://github.com/Mithun017/TRY-labs) · [Verified v0.1.0 preview](https://github.com/Mithun017/TRY-labs/releases/tag/v0.1.0) · [Download source ZIP](https://github.com/Mithun017/TRY-labs/releases/download/v0.1.0/TRY-labs-0.1.0.zip) · [Evidence Pack](evidence-pack/CODEX_EVIDENCE_PACK.md)

TRY labs is the new name for this simulation studio. The original brief, development evidence and earlier screenshots retain the working name CHRONOS.
Explore possibilities before they become reality. A local, CPU-first counterfactual simulation studio by Mithun017 with OpenAI Codex.

## Windows quickstart
In the current checkout, double-click `run.bat`. It starts Docker Desktop if needed, waits for TRY labs to become healthy, then opens Microsoft Edge. The first build needs internet access. Repeat launches reuse the existing image and saved runs. After updating source code, run `docker compose up -d --build --wait` to refresh the image. Stop the service with `docker compose stop`.

The original v0.1.0 ZIP predates the launcher. Use the [current checkout](https://github.com/Mithun017/TRY-labs/archive/refs/heads/main.zip) for double-click startup.

## Docker quickstart
From the extracted source or a checkout, run `docker compose up --build` and open [TRY labs](http://127.0.0.1:8719). Stop with `docker compose down`. This is a local preview. See [submission notes](docs/SUBMISSION.md) for scope, reproducibility and limitations.

![TRY labs workspace](evidence-pack/artifacts/studio-final.png)

## Native quickstart
Install Python 3.12, uv and Node 24 with npm. From the checkout run these commands in PowerShell or a POSIX shell. Use npm.cmd on Windows if script execution is restricted.

```sh
uv sync --locked
npm ci --ignore-scripts
npm run build
uv run --locked python -m scripts.dev
```

Open http://127.0.0.1:8719 and choose Inclined plane → Run simulation. Select one second, Remove friction, Fork run. Compare the synchronized traces. Stop with Ctrl+C. The first install needs the network. Local calculations use no API keys. Keep the workspace cookie to reopen saved runs. The database is data/local.sqlite. This edition is loopback only.

## Checks
Run npm run lint, uv run pytest, uv run ruff check try_labs scripts tests and uv run python -m scripts.e2e. Edge on Windows or Playwright Chromium on Linux (uv run playwright install chromium). Evidence uses python -m scripts.evidence verify.
[Architecture](docs/ARCHITECTURE.md) · [Build brief](docs/BUILD_BRIEF.txt) · [Evidence](evidence-pack/CODEX_EVIDENCE_PACK.md) · [Model](docs/CONTRACT.md)
## Multi-page UI
Use the theme switch in the header. Workspace, Review, Studio, Library and Settings each load a separate document. Bookmark a studio URL in the same workspace.
[OCR, speech, optional NVIDIA and memory models](docs/MEDIA.md)
## Distribution
See [release and Compose instructions](docs/RELEASE.md), [walkthrough](docs/DEMO.md), [plugin and API guide](docs/PLUGINS.md), [cloud model](docs/CLOUD.md), [routing](docs/ROUTES.md), [operations](docs/OPERATIONS.md) and [performance](docs/PERFORMANCE.md).

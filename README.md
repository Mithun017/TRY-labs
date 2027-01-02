# Trylabs

[Public repository](https://github.com/Mithun017/TRY-labs) · [v0.3.1 preview](https://github.com/Mithun017/TRY-labs/releases/tag/v0.3.1) · [Download source ZIP](https://github.com/Mithun017/TRY-labs/releases/download/v0.3.1/Trylabs-0.3.1.zip) · [Evidence Pack](evidence-pack/CODEX_EVIDENCE_PACK.md)

Trylabs is a local simulation studio by Mithun017 with OpenAI Codex. Write a question, connect model outputs to inputs, run the experiment and compare a change with the original. [Browse 50 models in 26 subjects](docs/LAB_MATRIX.md). The five original specialist editors are still available.

## Start with a question

Open [Home](http://127.0.0.1:8719/) and type a question or choose **Heat a gas**. Press Enter or select **Open in Workspace**. Shift+Enter adds a line. The question travels once within this tab and stays out of the URL. Inspect the suggested models, then choose **Edit canvas**, **Review inputs** or **Run experiment** as available. Editing the question or attaching a file clears the proposed outline. Select **Build canvas** to check the new inputs. You can also go straight to [Workspace](http://127.0.0.1:8719/workspace) for files, voice, examples or a saved draft.

[![Home with a sample question and pressure comparison](evidence-pack/artifacts/entry-home.png)](evidence-pack/artifacts/entry-home.png)

## Connections and knowledge graph

[Settings](http://127.0.0.1:8719/settings) supports optional NVIDIA, Grok, Gemini, OpenAI, Groq and DeepSeek text assistance. Add keys in priority order and use **Refine with AI** in Workspace. Keys and usage counters clear on server restart. See the [fallback and usage guide](docs/CONNECTIONS.md).

Open [Graph](http://127.0.0.1:8719/knowledge) to trace agents, work orders, references and saved simulations. Pick a node to inspect the results.

## Scientific team

Select **Team** to open the [Experiment desk](http://127.0.0.1:8719/team). Try **Gas and locked piston** to inspect the pressure passed to Physics, fork an input, check references and replay a saved revision. The Blood engine runs locally with Docker. [Three-minute walkthrough and setup](docs/team/README.md) · [Measurements](docs/team/benchmarks.md) · [Protocol](docs/team/protocol.md).

## Try the canvas
1. Ask “Heat one mole of ideal gas in 10 L from 300 K to 450 K” or choose **Open canvas** under Gas & locked piston.
2. Follow the two wires. Disconnect the pressure input, then drag pressure back to the piston. You can also select the two ports in sequence. Drag blocks to arrange them or move a focused header with the arrow keys.
3. Select **Run experiment**. Inspect the pressure reading and select **Double volume & repeat**. Compare both curves and the target interval. Export JSON to replay from Attach.
4. Try “workload and battery” or “queue and network”. Use sliders to change assumptions. **Precise values** and **Sweep & find target** are optional.

The local compiler uses bounded English templates. Review defaults and extracted text before running. A model request downloads a proposal for a developer to review. Only registered calculations run. See [input formats](docs/MEDIA.md) and [scope](docs/SUBMISSION.md).

## Windows quickstart
In the current checkout, double-click `run.bat`. It starts Docker Desktop if needed, waits for Trylabs to become healthy, then opens Microsoft Edge. The first build needs internet access. Repeat launches reuse the existing image and saved runs. After updating source code, run `docker compose up -d --build --wait` to refresh the image. Stop the service with `docker compose stop`.

The 0.3.1 source ZIP includes the Windows launcher. If upgrading an earlier installation, rebuild once with the command above. [Release verification](docs/VERIFICATION.md) · [Evidence PDF](https://github.com/Mithun017/TRY-labs/releases/download/v0.3.1/CODEX_EVIDENCE_PACK.pdf)

## Docker quickstart
From the extracted source or a checkout, run `docker compose up --build` and open [Trylabs](http://127.0.0.1:8719). Stop with `docker compose down`. This is a local preview. See [submission notes](docs/SUBMISSION.md) for scope, reproducibility and limitations.

![Trylabs workspace](evidence-pack/artifacts/owner-home-1440.png)

[Canvas](evidence-pack/artifacts/owner-canvas-1440.png) · [Light theme on mobile](evidence-pack/artifacts/owner-home-390.png) · [Results](evidence-pack/artifacts/owner-result-768.png)

The screenshots show the owner’s updated interface. The 12 local font files use [DM Sans](web/assets/fonts/dmsans-OFL.txt), [Newsreader](web/assets/fonts/newsreader-OFL.txt) and [IBM Plex Mono](web/assets/fonts/ibmplexmono-OFL.txt).

## Planner
Docker includes the [Blood execution planner](docs/PLANNER.md). The saved result shows which planner ran and how many rounds were needed. Native installations can use Python alone.

## Native quickstart
Install Python 3.12, uv and Node 24 with npm. From the checkout run these commands in PowerShell or a POSIX shell. Use npm.cmd on Windows if script execution is restricted.

```sh
uv sync --locked
npm ci --ignore-scripts
npm run build
uv run --locked python -m scripts.dev
```

Open http://127.0.0.1:8719/workspace and choose Inclined plane → Run simulation. Select one second, Remove friction, Fork run. Compare the synchronized traces. Stop with Ctrl+C. The first install needs the network. Local calculations use no API keys. Keep the workspace cookie to reopen saved runs. The database is data/local.sqlite. This edition is loopback only.

## Checks
Run npm run lint, uv run pytest, uv run ruff check try_labs scripts tests and uv run python -m scripts.e2e. Check the entry flow with `uv run python -m scripts.home_browser`. Edge on Windows or Playwright Chromium on Linux (uv run playwright install chromium). Evidence uses python -m scripts.evidence verify.
[Architecture](docs/ARCHITECTURE.md) · [Build brief](docs/BUILD_BRIEF.txt) · [Evidence](evidence-pack/CODEX_EVIDENCE_PACK.md) · [Model](docs/CONTRACT.md)
## Multi-page UI
Use the theme switch in the header. Home, Workspace, Canvas, Team, Graph, Review, Studio, Library and Settings each load a separate document. Bookmark a studio URL in the same workspace.
[OCR, speech, optional NVIDIA and memory models](docs/MEDIA.md)
## Distribution
See [release and Compose instructions](docs/RELEASE.md), [walkthrough](docs/DEMO.md), [plugin and API guide](docs/PLUGINS.md), [cloud model](docs/CLOUD.md), [routing](docs/ROUTES.md), [operations](docs/OPERATIONS.md) and [performance](docs/PERFORMANCE.md).

# Trylabs · Execution planner

The [Blood module](../try_labs/agents/planner/main.blood) decides which canvas blocks can run together. Python still interprets prompts, checks units and runs the models. For the gas example, the first round computes pressure and slope. The second runs the piston and inverse-temperature models together. Open the saved result and check the planner beside **Run again**.

![Trylabs showing a verified two-round plan](../evidence-pack/artifacts/blood-verified.png)

## Run it

Docker builds the planner with [Blood 0.0.30](https://github.com/anomalyco/blood/releases/tag/v0.0.30) in a separate stage with Clang 16. The script verifies the compiler download against the recorded SHA-256 for Linux x86-64 or arm64. Only the resulting planner executable is copied from that stage. From the project directory run

```sh
docker compose up -d --build --wait
docker compose exec -T studio /app/try_labs/agents/bin/planner 0 1 1
```

Expect two lines, 1 then 6. The first bit selects the gas model. The next two bits select the independent measurements. The [protocol tests](../tests/test_planner.py) compare 32 schedules with Python's graphlib, check invalid inputs and compare a complete parameter sweep.

## Native development

On Windows install Blood 0.0.30 in %USERPROFILE%\.blood, Visual Studio C++ x64 tools, a Windows SDK and LLVM. Use the **x64 Native Tools Command Prompt for VS 2022** so Clang can find the linker. From the checkout run

```bat
.venv\Scripts\python.exe -m scripts.build_agent
try_labs\agents\bin\planner.exe 0 1 1
.venv\Scripts\python.exe -m pytest tests/test_planner.py
```

On Linux with Clang installed use `uv run --locked python -m scripts.build_agent --fetch`. Both paths type-check, lint, run native tests and smoke-test the executable before installation. Restart the worker after installing. Use the native Python quickstart without this step to run on unsupported hosts. If a compiler download is unavailable, the Dockerfile's `runtime` build target also supports Python planning.

## Trust boundary

The worker passes only 1–16 predecessor masks derived from the validated graph. It never forwards prompts, attachments or credentials. Each output line selects one batch of nodes. The worker verifies membership, uniqueness, completeness and the earliest legal round of every node. An error, timeout or invalid response uses the existing Python schedule and shows **Python fallback**. A missing binary shows **Python**. A sweep reuses one schedule, while each new run recomputes it. Saved results keep the planner used at execution. Earlier snapshots can omit this field.

This is deterministic dependency planning. It does not call an LLM. Starting a native process has a cost and no performance improvement has been established.

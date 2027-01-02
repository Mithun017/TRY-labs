# Scientific team measurements

Local Windows 11, Intel Core i7-13650HX, 20 logical processors, x64 Blood 0.0.30, Python 3.12.5 and Edge 159.0.4402.78. Each row has 30 observations. Values are milliseconds. The median averages the two central observations and p95 is the nearest-rank 29th observation. [Raw samples](measurements.json).

Operation | Median | p95
---|---:|---:
Restart, spawn and discover | 18.2873 | 31.3652
Existing in-process graph execution | 0.4547 | 0.5753
Warm discovery including IPC | 0.2574 | 0.3113
Reproject 8 members | 0.2570 | 0.3107
Reproject 16 members | 0.2777 | 0.3732
Reproject 34 members | 0.3389 | 0.4881
Route and create work orders | 0.3478 | 0.3978
Compute pressure command | 0.2971 | 0.3191
Full native protocol sequence | 7.7676 | 10.0229
Edge click through visible results | 943.7630 | 1531.9300

The graph and team use the same gas, piston and target inputs. The existing graph measures the in-process execution function alone. The native sequence includes serialization, dispatch, acceptance and review across multiple requests, without SQLite. Discovery estimates a small exchange including the roster. Routing and pressure timings also include IPC. No attempt was made to subtract overhead or infer a kernel-only speedup. Browser timings include automation polling, the SQLite worker, DOM updates and earlier experiments in the same temporary workspace. They were collected before the later laptop routing correction. No provider requests were made.

A separate batch of 500 sequential 34-member reprojections achieved 3826.71 round trips per second. Windows reported a cumulative process peak working set of 4,132,864 bytes and a 15.625 ms increase in native child CPU time during that batch. CPU counters are coarse. The browser and Python host are excluded from those two counters. These measurements are local observations, not capacity guarantees.

After building the two executables and web assets, run the following from the project directory. The browser pass uses isolated synthetic data.

```sh
python -c "from scripts.team_browser import journey; journey(30)"
python -m scripts.team_benchmark
```

Results are written to test-results/team-benchmark.json. Repeat on the target hardware before budgeting latency.

# Adding a trusted engine
Use try_labs/plugins/routes.py as the worked pair. Urban and Network extend MapSpec. Roads implements run and validate_result. Links reuses graph validation and adds a finite packet queue. The Plugin base supplies validation, cost estimate, world copy, collection, manifest and export. Each specification declares unique Literal domain and engine IDs and finite input bounds. Keep domain code independent of HTTP, storage and external calls.
To add a similar plugin, include its model in the discriminated CES union and its instance in PLUGINS in try_labs/registry.py. The scheduler does not change. Add a typed review form, descriptive label and honest capability limitations in web/main.ts. Regenerate with `uv run python -m scripts.contracts` and `npx --no-install openapi-typescript contracts/openapi.json -o web/api.d.ts`. Extend tests/test_routes.py conformance and scripts/e2e.py. Add a version migration before incompatible snapshot changes.
## API example
Fetch GET /api/v1/capabilities and retain the workspace cookie. Pick a defaults object. With X-Try-Labs set to 1 and JSON content type, POST /api/v1/runs with this minimal payload.
```json
{"key":"example-001","name":"Smooth incline","spec":{"domain":"physics.incline","baseline":{"mu_static":0,"mu_kinetic":0}}}
```
Read GET /api/v1/runs/{id}/events with Last-Event-ID to reconnect, then GET /api/v1/runs/{id}. Send an unchanged request key for delivery retries. The returned spec can be imported in Workspace. See contracts/openapi.json and contracts/ces.json for the full shapes.

## Add a trusted canvas model
Run `uv run python -m scripts.scaffold sample_trip` and `uv run pytest test-results/scaffolds/sample_trip`. The local directory contains a distance example, field schema, JSON fixture and independent tests. The running app cannot import from that folder. A downloaded model request is inert planning data.

Replace the example with a bounded calculation and record a primary source, valid range, failure behavior, units and independent checks. Register reviewed code in try_labs/lab and import its module in graph.py. Use field and choice to define the inspector. Return ordered outputs, samples and notes. Keep execution independent of storage and HTTP. A new input type requires checking units, conversions, intent, version compatibility and downstream invalidation. Never silently change the meaning of a published key. Add reference and contrasting cases to tests/test_labs.py, then regenerate the matrix with `uv run python -m scripts.lab_matrix`. Check the prompt, graph, inspector, printed output and export round trip using scripts.e2e. The scheduler runs only statically imported models. Dedicated visualizations live in web/scenes.ts.

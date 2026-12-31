# Adding a trusted engine
Use try_labs/plugins/routes.py as the worked pair. Urban and Network extend MapSpec. Roads implements run and validate_result. Links reuses graph validation and adds a finite packet queue. The Plugin base supplies validation, cost estimate, world copy, collection, manifest and export. Each specification declares unique Literal domain and engine IDs and finite input bounds. Keep domain code independent of HTTP, storage and external calls.
To add a similar plugin, include its model in the discriminated CES union and its instance in PLUGINS in try_labs/registry.py. The scheduler does not change. Add a typed review form, descriptive label and honest capability limitations in web/main.ts. Regenerate with `uv run python -m scripts.contracts` and `npx --no-install openapi-typescript contracts/openapi.json -o web/api.d.ts`. Extend tests/test_routes.py conformance and scripts/e2e.py. Add a version migration before incompatible snapshot changes.
## API example
Fetch GET /api/v1/capabilities and retain the workspace cookie. Pick a defaults object. With X-Try-Labs set to 1 and JSON content type, POST /api/v1/runs with this minimal payload.
```json
{"key":"example-001","name":"Smooth incline","spec":{"domain":"physics.incline","baseline":{"mu_static":0,"mu_kinetic":0}}}
```
Read GET /api/v1/runs/{id}/events with Last-Event-ID to reconnect, then GET /api/v1/runs/{id}. Send an unchanged request key for delivery retries. The returned spec can be imported in Workspace. See contracts/openapi.json and contracts/ces.json for the full shapes.

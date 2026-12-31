# Local v1
POST /api/v1/runs accepts name, unique key and CES 1.0. GET /api/v1/runs/{id} returns snapshot, hash, event history and validated result or state. Fork adds a tick-aligned change to immutable physics inputs. SSE IDs increase per run. Result columns inherit source snapshot, engine, status and assumption context from the run. A workspace cookie is the local ownership boundary.
Physics uses independent point masses, common downslope speed and a hard stop. [OpenStax §6.2](https://openstax.org/books/university-physics-volume-1/pages/6-2-friction), checked 2026-12-31 for Coulomb friction. Integrate constant acceleration exactly within each tick, splitting at zero speed. Ignore impacts, rotation and drag. Test absolute error below 1e-8 in SI for the 2 s reference. Mass cancels. All lanes share the same trace.
GET page contract v2 per ADR 002. JSON and event protocol stay v1.
API 1.1 requires domain in CES. POST /api/v1/validate returns a normalized snapshot. The storage format is unchanged.
Use X-Try-Labs for same-origin writes in the new preview. Saved snapshots remain compatible.

CES graph version 1 uses domain lab.graph and engine graph.v1. Nodes hold a stable model key, settings and coordinates. Wires bind one output to one input. Old CES snapshots require no conversion. A separate lab catalog exposes typed ports and parameter limits.

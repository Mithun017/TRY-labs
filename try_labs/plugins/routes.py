from heapq import heappop, heappush
from statistics import mean
from typing import Annotated, Literal

from pydantic import Field, model_validator

from try_labs.contracts import Metric, Plugin, Result, Spec, Strict

Node = Annotated[str, Field(pattern="^[A-Za-z0-9]{1,18}$")]


class Edge(Strict):
    a: Node
    b: Node
    cost: float = Field(gt=0, le=10000)
    mbps: float = Field(default=10, ge=0.01, le=10000)


def sample():
    return [
        Edge(a=a, b=b, cost=w)
        for a, b, w in [("A", "B", 2), ("B", "D", 3), ("A", "C", 4), ("C", "D", 6), ("B", "C", 3)]
    ]


class MapSpec(Spec):
    start: Node = "A"
    destination: Node = "D"
    edges: list[Edge] = Field(default_factory=sample, min_length=1, max_length=64)
    closed: list[str] = Field(default_factory=lambda: ["B-D"], max_length=64)

    @model_validator(mode="after")
    def valid_graph(self):
        nodes = {node for e in self.edges for node in (e.a, e.b)}
        if self.start not in nodes or self.destination not in nodes or self.start == self.destination:
            raise ValueError("Choose two distinct nodes in this graph")
        keys = {e.a + "-" + e.b for e in self.edges}
        if len({tuple(sorted((e.a, e.b))) for e in self.edges}) != len(self.edges) or any(
            e.a == e.b for e in self.edges
        ):
            raise ValueError("Duplicate edge or loop")
        if not set(self.closed) <= keys:
            raise ValueError("Choose closures from the edge list, using the listed orientation")
        return self


class Network(MapSpec):
    domain: Literal["network.links"] = "network.links"
    engine: Literal["links.v1"] = "links.v1"
    packets: int = Field(default=100, ge=1, le=10000)
    packet_bytes: int = Field(default=1500, ge=1, le=65535)
    spacing_ms: float = Field(default=0.5, ge=0, le=10000)
    buffer_packets: int = Field(default=16, ge=0, le=1000)


class Urban(MapSpec):
    domain: Literal["urban.roads"] = "urban.roads"
    engine: Literal["roads.v1"] = "roads.v1"


def shortest(s, blocked):
    graph = {}
    for e in s.edges:
        if e.a + "-" + e.b in blocked:
            continue
        for a, b in ((e.a, e.b), (e.b, e.a)):
            graph.setdefault(a, []).append((b, e))
    queue = [(0.0, [s.start], [])]
    done = set()
    while queue:
        cost, path, edges = heappop(queue)
        node = path[-1]
        if node in done:
            continue
        done.add(node)
        if node == s.destination:
            return cost, " → ".join(path), edges
        for other, e in graph.get(node, []):
            if other not in done:
                heappush(queue, (cost + e.cost, path + [other], edges + [e]))
    return None, "Disconnected", []


def transmit(s, edges):
    free = [0.0] * len(edges)
    delays = []
    if edges:
        for i in range(s.packets):
            origin = t = i * s.spacing_ms
            for j, e in enumerate(edges):
                service = s.packet_bytes * 0.008 / e.mbps
                if free[j] - t > s.buffer_packets * service + 1e-9:
                    break
                free[j] = max(t, free[j]) + service
                t = free[j] + e.cost
            else:
                delays.append(t - origin)
    return {
        "delivered": len(delays),
        "dropped": s.packets - len(delays),
        "mean ms": mean(delays) if delays else "—",
    }


class Roads(Plugin):
    model = Urban
    fixture = "try_labs/plugins/routes.py · sample v1"
    calibration = "TRY labs synthetic four-node graph v1, CC0"
    metrics = ("Travel minutes", "Detour minutes")
    assumptions = (
        "Undirected static travel minutes, no traffic dynamics.",
        "Rainfall closures are hypothetical. No flood inference or dispatch guidance.",
    )

    def run(self, s):
        rows = []
        for name, blocked in (("Open", []), ("Closure", s.closed), ("Reopened", [])):
            cost, path, edges = shortest(s, blocked)
            row = {
                "scenario": name,
                "path": path,
                "minutes" if isinstance(s, Urban) else "propagation ms": cost
                if cost is not None
                else "—",
            }
            if isinstance(s, Network):
                row.update(transmit(s, edges))
            rows.append(row)
        if isinstance(s, Network):
            metrics = [
                Metric(
                    name=k,
                    value=rows[1][k],
                    unit="packets",
                    method="Finite FIFO links with serialization and tail drop during closure",
                )
                for k in ("delivered", "dropped")
            ]
        else:
            a, b = rows[0]["minutes"], rows[1]["minutes"]
            delta = b - a if isinstance(a, float) and isinstance(b, float) else "—"
            metrics = [
                Metric(
                    name="Detour",
                    unit="min",
                    value=delta,
                    method="Dijkstra shortest path cost after closure minus open cost",
                    category="calculated" if delta != "—" else "unavailable",
                )
            ]
        return Result(
            rows=rows,
            metrics=metrics,
            notes=["Closed · " + (", ".join(s.closed) or "none")],
            checks=["Positive costs", "Reopening restores route"]
            + (["Packet accounting"] if isinstance(s, Network) else []),
        )

    def validate_result(self, s, r):
        super().validate_result(s, r)
        if r.rows[0]["path"] != r.rows[2]["path"]:
            raise ValueError("Route restoration failed")
        if isinstance(s, Network) and any(
            row["delivered"] + row["dropped"] != s.packets for row in r.rows
        ):
            raise ValueError("Packet imbalance")


class Links(Roads):
    model = Network
    assumptions = (
        "Undirected links, shortest propagation time in ms. Finite FIFO buffers, capacity in Mbps.",
        "Batch drains between configurations. A closed route drops packets. No external traffic.",
    )
    metrics = ("delivered", "dropped", "mean ms")

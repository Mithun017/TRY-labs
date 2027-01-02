import { $, api, esc, getRun, on, render, error, type Run } from "./main.js";
import type { Data } from "./team.js";
import { enter } from "./visual.js";
type Node = {
  name: string;
  kind: string;
  status: string;
  parents: number[];
  detail: string;
};
const json = (v: unknown) => `<pre>${esc(JSON.stringify(v, null, 2))}</pre>`;
const opt = (v: string, name: string) =>
  `<option value="${esc(v)}">${esc(name)}</option>`;

function teamMap(d: Data, roster: boolean): Node[] {
  const sn = d.snapshot,
    s = sn.state;
  const nodes: Node[] = [];
  const ids = new Map<number, number>();
  s.team.forEach((m, i) => {
    if (!m.active || (!roster && !s.orders.some((a) => a.who === i + 1)))
      return;
    ids.set(i + 1, nodes.length);
    nodes.push({
      name: m.name,
      kind: "Agent",
      status: m.enabled ? "Enabled" : "Disabled",
      parents: [],
      detail:
        `<p>${esc(m.kind)} · ${esc(s.team[m.parent - 1]?.name || "Team lead")}</p>` +
        s.orders
          .filter((a) => a.who === i + 1)
          .map((a) => `<p>${esc(a.job)} · ${esc(a.state)}</p>`)
          .join(""),
    });
  });
  if (roster) {
    ids.forEach((index, id) => {
      const p = ids.get(s.team[id - 1].parent);
      if (p !== undefined) nodes[index].parents = [p];
    });
    return nodes;
  }
  const base = nodes.length;
  s.orders.forEach((a, i) => {
    const parents = s.orders.flatMap((_, j) =>
      a.deps & (1 << j) ? [base + j] : [],
    );
    const who = ids.get(a.who);
    if (who !== undefined) parents.unshift(who);
    const evidence = sn.artifacts[sn.spec?.nodes[a.node]?.id];
    nodes.push({
      kind: "Work order " + (i + 1),
      name: a.job,
      status: a.state,
      parents,
      detail:
        `<p>${esc(s.team[a.who - 1]?.name)} · ${esc(a.unit || "No unit")}</p><p>Attempt ${a.attempt} · ${a.calls} calls${a.origin ? " · reused from run " + a.origin : ""}</p>` +
        (evidence ? json(evidence) : ""),
    });
  });
  if (s.orders.length)
    nodes.push({
      name: "Run " + s.run,
      kind: "Review",
      status: s.verified ? "Verified" : s.status,
      parents: s.orders.flatMap((_, i) =>
        s.orders.some((a) => a.deps & (1 << i)) ? [] : [base + i],
      ),
      detail:
        `<p>${esc(sn.question)}</p><p>${esc(s.reason)}</p>` +
        (s.gas && s.verified
          ? s.values
              .map(
                (v, i) =>
                  `<div class="kg-metric"><small>${["Initial pressure", "Final pressure", "Target temperature", "Initial force", "Final force", "Pressure change"][i]}</small><b>${esc(Number(v.toPrecision(10)))} ${["Pa", "Pa", "K", "N", "N", "%"][i]}</b><small>Reference ${esc(Number(s.check[i]?.toPrecision(10)))}</small></div>`,
              )
              .join("")
          : ""),
    });
  return nodes;
}
function labMap(r: Run): Node[] {
  const nodes: Node[] = [];
  const spec = r.spec;
  if (spec.domain === "lab.graph") {
    spec.nodes.forEach((n) => {
      const links = spec.wires.filter((w) => w.target === n.id);
      const observation = r.result?.observations?.find((o) => o.node === n.id);
      nodes.push({
        name: n.model,
        kind: "Model",
        status: n.id,
        parents: links.map((w) =>
          spec.nodes.findIndex((n) => n.id === w.source),
        ),
        detail: json({
          inputs: n.values,
          wires: links,
          outputs: observation?.outputs,
          reference: observation?.reference,
        }),
      });
    });
  } else
    nodes.push({
      name: r.domain,
      kind: "Engine",
      status: r.state,
      parents: [],
      detail: json(r.result?.metrics ?? r.events),
    });
  const ends = nodes.flatMap((_, i) =>
    nodes.some((n) => n.parents.includes(i)) ? [] : [i],
  );
  nodes.push({
    kind: "Experiment",
    name: r.name,
    status: r.state,
    parents: ends,
    detail:
      `<a href="/studio/${esc(r.id)}">Open experiment →</a>` +
      json({ checks: r.result?.checks, events: r.events }),
  });
  return nodes;
}

function diagram(nodes: Node[]) {
  $("kg-zoom").hidden = !nodes.length;
  if (!nodes.length) {
    $("map-scroll").innerHTML =
      '<p class="map-empty">No recorded work yet. <a href="/team">Run a Team experiment</a> or choose a saved simulation above.</p>';
    $("inspect-node").innerHTML =
      "<h3>Evidence</h3><p>Inspect agents, linked work and outcomes here.</p>";
    return;
  }
  const levels = new Map<number, number>();
  function rank(i: number): number {
    if (levels.has(i)) return levels.get(i)!;
    levels.set(i, 0);
    const r = Math.max(0, ...nodes[i].parents.map((p) => rank(p) + 1));
    levels.set(i, r);
    return r;
  }
  const ranks = nodes.map((_, i) => rank(i));
  const counts = ranks.map((r) => ranks.filter((x) => x === r).length);
  const max = Math.max(...counts);
  const pos = ranks.map((r, i) => ({
    x: 22 + 218 * r,
    y:
      22 +
      107 *
        ((max - counts[i]) / 2 +
          ranks.slice(0, i).filter((x) => x === r).length),
  }));
  const width = 218 * (Math.max(...ranks) + 1),
    height = max * 107 + 24;
  let paths = "";
  nodes.forEach((n, i) =>
    n.parents.forEach((p) => {
      const x = pos[p].x + 170,
        y = pos[p].y + 40,
        u = pos[i].x,
        v = pos[i].y + 40;
      paths += `<path data-p="${p}" data-c="${i}" d="M${x},${y} C${x + 32},${y} ${u - 32},${v} ${u},${v}" marker-end="url(#head)"/>`;
    }),
  );
  const box = $("map-scroll");
  box.innerHTML = `<div id="kg" style="width:${width}px;height:${height}px"><svg aria-hidden="true" width="${width}" height="${height}"><defs><marker id="head" markerWidth="6" markerHeight="6" refX="5" refY="3" orient="auto"><path fill="var(--accent)" d="M0 0L6 3L0 6Z"/></marker></defs>${paths}</svg>${nodes.map((n, i) => `<button data-index="${i}" style="left:${pos[i].x}px;top:${pos[i].y}px"><small>${esc(n.kind)}</small><b>${esc(n.name)}</b><span>${esc(n.status)}</span></button>`).join("")}</div>`;
  let selected = 0,
    zoom = 1;
  function adjust(value: number) {
    zoom = Math.min(1.5, Math.max(0.38, value));
    $("kg").style.zoom = String(zoom);
    $("kg-fit").textContent = "Fit · " + Math.round(zoom * 100) + "%";
    pick(selected);
  }
  on("kg-fit", () =>
    adjust(
      Math.min(
        1,
        (box.clientWidth - 20) / width,
        (innerHeight * 0.55) / height,
      ),
    ),
  );
  on("kg-more", () => adjust(zoom + 0.15));
  on("kg-less", () => adjust(zoom - 0.15));
  function pick(i: number, scroll = true) {
    selected = i;
    const n = nodes[i];
    const links = (label: string, ids: number[]) =>
      ids.length
        ? `<h4>${label}</h4>${ids.map((j) => `<button data-index="${j}">${esc(nodes[j].name)} →</button>`).join("")}`
        : "";
    $("inspect-node").innerHTML =
      `<small>${esc(n.kind)} · ${esc(n.status)}</small><h2>${esc(n.name)}</h2>${n.detail}${links("From", n.parents)}${links(
        "To",
        nodes.flatMap((m, j) => (m.parents.includes(i) ? [j] : [])),
      )}`;
    box
      .querySelectorAll("button")
      .forEach((b, j) => b.setAttribute("aria-pressed", String(i === j)));
    box
      .querySelectorAll("path[data-p]")
      .forEach((e) =>
        e.classList.toggle(
          "lit",
          [e.getAttribute("data-p"), e.getAttribute("data-c")].includes(
            String(i),
          ),
        ),
      );
    if (scroll) {
      box.scrollLeft = (pos[i].x + 85) * zoom - box.clientWidth / 2;
      box.scrollTop = (pos[i].y + 40) * zoom - box.clientHeight / 2;
    }
  }
  box.onclick = $("inspect-node").onclick = (e) => {
    const b = (e.target as Element).closest<HTMLButtonElement>(
      "button[data-index]",
    );
    if (b) pick(Number(b.dataset.index));
  };
  $("find-node").oninput = () => {
    const term = $<HTMLInputElement>("find-node").value.toLowerCase();
    const index = nodes.findIndex((n) =>
      (n.kind + " " + n.name + " " + n.status).toLowerCase().includes(term),
    );
    $("find-status").textContent = index < 0 ? "No match" : "";
    if (index >= 0) pick(index);
  };
  adjust(Math.max(0.78, Math.min(1, (box.clientWidth - 20) / width)));
}

export async function knowledge() {
  render(
    `<section class="wrap knowledge"><div class="toolbar"><h1>Knowledge graph</h1><a href="/team">Experiment desk →</a></div><p>Follow assignments and calculations to their results. Select a node to inspect the evidence.</p><div class="stats" id="stats"></div>
  <div class="row kg-tools"><select id="map-source" aria-label="Graph source"></select><input id="find-node" type="search" placeholder="Find an agent or model" aria-label="Find an agent or model"><span role="status" id="find-status"></span><button id="refresh-map">Refresh</button><div id="kg-zoom" class="row"><button id="kg-less" aria-label="Zoom out">−</button><button id="kg-fit">Fit</button><button id="kg-more" aria-label="Zoom in">+</button></div></div><p id="map-status" role="status"></p>
  <div class="kg-grid"><div id="map-scroll" tabindex="0" role="region" aria-label="Connected nodes"></div><aside id="inspect-node" class="box"></aside></div></section>`,
    "knowledge",
  );
  const select = $<HTMLSelectElement>("map-source");
  let team: Data,
    runs: Run[] = [],
    ticket = 0;
  async function show() {
    const v = select.value,
      t = ++ticket;
    let nodes: Node[],
      status = "";
    if (v.startsWith("run-")) {
      const r = await getRun(v.slice(4));
      nodes = labMap(r);
      status = r.name + " · " + r.state;
    } else {
      const d = v.startsWith("rev-")
        ? await api<Data>("team?at=" + v.slice(4))
        : team;
      const s = d.snapshot.state;
      nodes = teamMap(d, v === "roster");
      status = `Team ${d.health} · revision ${s.rev || 0} · ${s.status || "Awaiting work"}${s.verified ? " · verified" : ""}`;
    }
    if (t !== ticket) return;
    $("map-status").textContent = status;
    $<HTMLInputElement>("find-node").value = "";
    $("find-status").textContent = "";
    $("find-node").oninput = null;
    diagram(nodes);
  }
  async function reload() {
    const previous = select.value;
    [team, runs] = await Promise.all([api<Data>("team"), api<Run[]>("runs")]);
    runs = runs.filter((r) => !r.archived);
    const s = team.snapshot.state;
    const revisions = new Map<number, number>();
    team.events.forEach((e) => {
      if (e.run) revisions.set(e.run, e.seq);
    });
    $("stats").innerHTML = [
      ["Team members", s.team.filter((m) => m.active).length],
      ["Team runs", revisions.size],
      ["Saved simulations", runs.length],
      ["Failed simulations", runs.filter((r) => r.state === "failed").length],
    ]
      .map(([k, v]) => `<div><small>${k}</small><strong>${v}</strong></div>`)
      .join("");
    select.innerHTML =
      opt("latest", "Latest Team work") +
      opt("roster", "Agent hierarchy") +
      [...revisions]
        .reverse()
        .map(([r, n]) => opt("rev-" + n, "Team run " + r + " · revision " + n))
        .join("") +
      runs.map((r) => opt("run-" + r.id, r.state + " · " + r.name)).join("");
    select.value =
      previous ||
      (s.orders.length
        ? "latest"
        : runs.length
          ? "run-" + runs[0].id
          : "roster");
    if (!select.value) select.value = "latest";
    await show();
  }
  select.onchange = () => show().catch(error);
  on("refresh-map", reload);
  await reload();
  enter(".knowledge .stats > div");
}

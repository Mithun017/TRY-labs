import { $, api, esc, getRun, on, render, error, type Run } from "./main.js";
import type { Data } from "./team.js";
import { enter, onLeave, glyph, kind } from "./visual.js";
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

  // Tile center anchor: 64x64 icon tile inside 148x114 wrapper (tile spans [-32,+32] around (pos.x, pos.y))
  const HALF = 32,
    WRAP_W = 148,
    WRAP_H = 114;
  const pos: { x: number; y: number }[] = nodes.map(() => ({ x: 0, y: 0 }));
  const edges: { p: number; c: number; d: string; px: number; py: number }[] = [];
  let width = 0,
    height = 0;

  const isTree = nodes.every((n) => n.parents.length <= 1);
  const children: number[][] = nodes.map(() => []);
  const roots: number[] = [];
  nodes.forEach((n, i) => {
    if (!n.parents.length) roots.push(i);
    n.parents.forEach((p) => {
      if (children[p]) children[p].push(i);
    });
  });

  function pushBezier(
    p: number,
    c: number,
    x1: number,
    y1: number,
    x2: number,
    y2: number,
  ) {
    const span = Math.max(48, Math.abs(x2 - x1) * 0.46);
    edges.push({
      p,
      c,
      d: `M${x1},${y1} C${x1 + span},${y1} ${x2 - span},${y2} ${x2},${y2}`,
      px: x1,
      py: y1,
    });
  }

  if (isTree && roots.length === 1 && children[roots[0]].length >= 4) {
    // Spacious left-to-right workflow tree (icon tiles + clean aisle bezier routing)
    const rootIdx = roots[0];
    const leads = children[rootIdx];
    const X0 = 96;
    const X1 = 316;
    const X2 = 550;
    const COL_GAP = 168;
    const ROW_GAP = 148;

    const big = leads.filter((id) => children[id].length >= 4);
    const mid = leads.filter((id) => children[id].length < 4);
    const ordered: number[] =
      big.length >= 2 ? [big[0], ...mid, ...big.slice(1)] : [...leads];

    let cursorY = 64;
    ordered.forEach((leadId) => {
      const ch = children[leadId];
      if (ch.length <= 1) {
        pos[leadId] = { x: X1, y: cursorY };
        ch.forEach((cId) => {
          pos[cId] = { x: X2, y: cursorY };
          pushBezier(leadId, cId, X1 + HALF, cursorY, X2 - HALF, cursorY);
        });
        cursorY += 126;
      } else if (ch.length <= 3) {
        const bandH = (ch.length - 1) * 128;
        const leadY = cursorY + bandH / 2;
        pos[leadId] = { x: X1, y: leadY };
        ch.forEach((cId, idx) => {
          const cy = cursorY + idx * 128;
          pos[cId] = { x: X2, y: cy };
          pushBezier(leadId, cId, X1 + HALF, leadY, X2 - HALF, cy);
        });
        cursorY += bandH + 128;
      } else {
        const perRow = Math.min(5, Math.ceil(ch.length / Math.ceil(ch.length / 5)));
        const rows = Math.ceil(ch.length / perRow);
        const startY = cursorY + 42;
        const leadY = startY + ((rows - 1) * ROW_GAP) / 2;
        pos[leadId] = { x: X1, y: leadY };
        ch.forEach((cId, idx) => {
          const r = Math.floor(idx / perRow);
          const col = idx % perRow;
          const cx = X2 + col * COL_GAP;
          const cy = startY + r * ROW_GAP;
          pos[cId] = { x: cx, y: cy };
          if (col === 0) {
            pushBezier(leadId, cId, X1 + HALF, leadY, cx - HALF, cy);
          } else {
            const sx = X1 + HALF;
            const sy = leadY;
            const aisleY = cy - 48;
            const busX = sx + 46;
            const dropY = cy - HALF;
            edges.push({
              p: leadId,
              c: cId,
              d: `M${sx},${sy} C${busX},${sy} ${busX},${aisleY} ${busX + 34},${aisleY} L${cx - 18},${aisleY} Q${cx},${aisleY} ${cx},${dropY}`,
              px: sx,
              py: sy,
            });
          }
        });
        cursorY = startY + (rows - 1) * ROW_GAP + 132;
      }
    });

    const leadYs = ordered.map((id) => pos[id].y);
    const rootY = (Math.min(...leadYs) + Math.max(...leadYs)) / 2;
    pos[rootIdx] = { x: X0, y: rootY };
    ordered.forEach((leadId) => {
      pushBezier(
        rootIdx,
        leadId,
        X0 + HALF,
        rootY,
        pos[leadId].x - HALF,
        pos[leadId].y,
      );
    });
    width = Math.max(...pos.map((p) => p.x)) + WRAP_W / 2 + 44;
    height = Math.max(...pos.map((p) => p.y)) + WRAP_H - HALF + 40;
  } else {
    // Left-to-right airy workflow layout
    const levels = new Map<number, number>();
    const visiting = new Set<number>();
    const rank = (i: number): number => {
      if (levels.has(i)) return levels.get(i)!;
      if (visiting.has(i)) return 0;
      visiting.add(i);
      const r = Math.max(0, ...nodes[i].parents.map((p) => rank(p) + 1));
      visiting.delete(i);
      levels.set(i, r);
      return r;
    };
    const ranks = nodes.map((_, i) => rank(i));
    const maxR = Math.max(...ranks);
    const byRank = Array.from({ length: maxR + 1 }, (_, r) =>
      ranks.flatMap((x, i) => (x === r ? [i] : [])),
    );
    const maxRows = Math.max(...byRank.map((row) => row.length));
    const colStep = 224;
    const rowStep = 144;
    width = Math.max(380, maxR * colStep + WRAP_W + 96);
    height = Math.max(280, (maxRows - 1) * rowStep + WRAP_H + 88);

    byRank.forEach((row, r) => {
      const spanH = (row.length - 1) * rowStep;
      const startY = (height - spanH) / 2 - 8;
      row.forEach((id, rowIdx) => {
        pos[id] = { x: 88 + r * colStep, y: startY + rowIdx * rowStep };
      });
    });
    nodes.forEach((n, i) =>
      n.parents.forEach((p) => {
        pushBezier(
          p,
          i,
          pos[p].x + HALF,
          pos[p].y,
          pos[i].x - HALF,
          pos[i].y,
        );
      }),
    );
  }

  const tone = (n: Node, idx: number) =>
    n.status === "Verified" || n.kind === "Review"
      ? "done"
      : n.kind.startsWith("Work")
        ? "work"
        : children[idx].length
          ? "lead"
          : n.kind === "Model" || n.kind === "Engine"
            ? "model"
            : "agent";

  const tileGlyph = (n: Node, idx: number) => {
    const s = kind(n.name);
    if (s !== "canvas") return s;
    if (n.kind === "Review" || n.kind === "Experiment") return "spark";
    if (n.kind.startsWith("Work")) return "canvas";
    if (children[idx].length) return "team";
    return "knowledge";
  };

  const paths = edges
    .map(
      (e) =>
        `<path data-p="${e.p}" data-c="${e.c}" d="${e.d}" marker-end="url(#head)"/><circle class="kg-pin" data-p="${e.p}" data-c="${e.c}" cx="${e.px}" cy="${e.py}" r="3.2"/>`,
    )
    .join("");
  const box = $("map-scroll");
  box.innerHTML = `<div class="kg-canvas"><div id="kg" style="width:${width}px;height:${height}px"><svg aria-hidden="true" width="${width}" height="${height}"><defs><marker id="head" markerWidth="6" markerHeight="6" refX="5" refY="3" orient="auto"><path fill="context-stroke" d="M0 0L6 3L0 6Z"/></marker></defs>${paths}</svg>${nodes
    .map(
      (n, i) =>
        `<button class="kg-node" data-index="${i}" data-tone="${tone(n, i)}" style="left:${pos[i].x - WRAP_W / 2}px;top:${pos[i].y - HALF}px"><span class="kg-tile">${glyph(tileGlyph(n, i))}<i class="kg-dot" aria-hidden="true"></i></span><span class="kg-meta"><b>${esc(n.name)}</b><small>${esc(n.kind)} · ${esc(n.status)}</small></span></button>`,
    )
    .join("")}</div></div>`;
  let selected = 0,
    zoom = 1;
  function fitScale() {
    return Math.max(
      0.42,
      Math.min(
        1,
        (box.clientWidth - 36) / Math.max(1, width),
        (box.clientHeight - 36) / Math.max(1, height),
      ),
    );
  }
  function adjust(value: number, recenter = true) {
    zoom = Math.min(1.5, Math.max(0.38, value));
    $("kg").style.zoom = String(zoom);
    $("kg-fit").textContent = "Fit · " + Math.round(zoom * 100) + "%";
    pick(selected, recenter);
  }
  on("kg-fit", () => {
    adjust(fitScale(), false);
    box.scrollTo({ left: 0, top: 0 });
  });
  on("kg-100", () => adjust(1, true));
  on("kg-more", () => adjust(zoom + 0.15));
  on("kg-less", () => adjust(zoom - 0.15));
  box.addEventListener(
    "wheel",
    (e) => {
      if (e.ctrlKey || e.metaKey) {
        e.preventDefault();
        adjust(zoom + (e.deltaY < 0 ? 0.12 : -0.12), false);
      }
    },
    { passive: false },
  );
  function pick(i: number, scroll = true) {
    selected = i;
    const n = nodes[i];
    const links = (label: string, ids: number[]) =>
      ids.length
        ? `<h3>${label}</h3>${ids.map((j) => `<button data-index="${j}">${esc(nodes[j].name)} →</button>`).join("")}`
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
      .querySelectorAll("path[data-p], circle[data-p]")
      .forEach((e) =>
        e.classList.toggle(
          "lit",
          [e.getAttribute("data-p"), e.getAttribute("data-c")].includes(
            String(i),
          ),
        ),
      );
    if (scroll) {
      const targetLeft = pos[i].x * zoom - box.clientWidth / 2;
      const targetTop = pos[i].y * zoom - box.clientHeight / 2;
      if (box.scrollWidth > box.clientWidth) box.scrollLeft = targetLeft;
      if (box.scrollHeight > box.clientHeight) box.scrollTop = targetTop;
    }
  }
  let dragStart: { x: number; y: number; left: number; top: number } | null =
    null;
  box.onpointerdown = (e) => {
    if ((e.target as Element).closest("button")) return;
    dragStart = {
      x: e.clientX,
      y: e.clientY,
      left: box.scrollLeft,
      top: box.scrollTop,
    };
    box.classList.add("panning");
  };
  box.onpointermove = (e) => {
    if (!dragStart) return;
    box.scrollLeft = dragStart.left - (e.clientX - dragStart.x);
    box.scrollTop = dragStart.top - (e.clientY - dragStart.y);
  };
  box.onpointerup = box.onpointercancel = () => {
    dragStart = null;
    box.classList.remove("panning");
  };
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
  adjust(Math.max(0.88, fitScale()), true);
}

export async function knowledge() {
  render(
    `<section class="wrap knowledge"><div class="toolbar kg-head"><div class="row"><h1>Knowledge graph</h1><a href="/team" class="textlink">Experiment desk →</a></div><div class="stats" id="stats"></div></div>
  <div class="row kg-tools"><select id="map-source" aria-label="Graph source"></select><input id="find-node" type="search" placeholder="Find an agent or model" aria-label="Find an agent or model"><span role="status" id="find-status"></span><button id="refresh-map">Refresh</button><span id="map-status" role="status"></span></div>
  <div class="kg-grid"><div class="kg-stage"><div id="map-scroll" tabindex="0" role="region" aria-label="Connected nodes"></div><div id="kg-zoom" class="row kg-zoom-dock" role="toolbar" aria-label="Graph zoom controls"><button id="kg-less" type="button" title="Zoom out" aria-label="Zoom out">−</button><button id="kg-fit" type="button" title="Fit whole graph in view">Fit</button><button id="kg-100" type="button" title="Reset zoom to 100%" aria-label="Reset zoom to 100%">100%</button><button id="kg-more" type="button" title="Zoom in" aria-label="Zoom in">+</button></div></div><aside id="inspect-node" class="box"></aside></div></section>`,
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
  onLeave(() => {
    ticket++;
  });
  await reload();
  enter(".knowledge .stats > div");
}

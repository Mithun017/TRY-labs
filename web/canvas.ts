import {
  $,
  esc,
  api,
  fmt,
  title,
  submit,
  modal,
  on,
  render,
  navigate,
  download,
  table,
  saveDraft,
  draft,
  historyHTML,
  error,
  value,
  type Run,
} from "./main.js";
import { scene, playback, sweepMap } from "./scenes.js";
import { glyph, kind, enter, confirmToast, onLeave } from "./visual.js";
import type { components } from "./api";
type Params = Record<string, number | string>;
type Block = Required<components["schemas"]["Node"]>;
type Wire = components["schemas"]["Wire"];
export type Graph = Omit<components["schemas"]["Graph"], "nodes" | "wires"> & {
  nodes: Block[];
  wires: Wire[];
};
type Field = {
  value: string | number;
  unit: string;
  low: number;
  high: number;
  step: number;
  options?: string[];
};
export type Model = {
  id: string;
  name: string;
  subject: string;
  question: string;
  inputs: Record<string, Field>;
  outputs: Record<string, string>;
  limits: string;
  formula: string;
  reference: string;
  view: string;
};
export type Observation = {
  node: string;
  model: string;
  inputs: Params;
  outputs: Params;
  samples: Params[];
  notes: string[];
  reference: string;
  assumptions: string;
  method: string;
};
const node = (m: Model, x: number, y: number): Block => ({
  id: "n" + crypto.randomUUID().slice(0, 8),
  version: "1.0",
  model: m.id,
  x,
  y,
  values: Object.fromEntries(
    Object.entries(m.inputs).map(([k, f]) => [k, f.value]),
  ),
});
export function makeGraph(m: Model): Graph {
  return {
    domain: "lab.graph",
    engine: "graph.v1",
    schema_version: "1.0",
    seed: 42,
    goal: 0,
    hypothesis: "",
    objective: "",
    nodes: [node(m, 150, 140)],
    wires: [],
    question: m.question,
  };
}
const symbol = (m: Model) =>
  `<span class="symbol ${kind(m.subject)}">${glyph(kind(m.subject))}</span>`;
const modelName = (m: Model) =>
  `${symbol(m)}<span><small>${esc(m.subject)}</small><strong>${esc(m.name)}</strong></span>`;
const curve = (x: number, y: number, u: number, v: number) => {
  const gap = Math.max(65, Math.abs(x - u) * 0.5);
  return `M${x} ${y} C${x + gap} ${y},${u - gap} ${v},${u} ${v}`;
};
export async function loadCanvas(models: Model[]) {
  const lookup = (k: string) => models.find((m) => m.id === k)!;
  const parent = new URLSearchParams(location.search).get("parent");
  const raw = JSON.parse(localStorage.getItem(draft) || "null");
  let graph: Graph = await api(
    "validate",
    raw?.domain === "lab.graph" ? raw : { domain: "lab.graph" },
  );
  let selected = graph.nodes[0].id,
    scale = 1,
    dx = 0,
    dy = 0;
  const original = structuredClone(graph),
    undo: Graph[] = [];
  let pending: { source: string; output: string } | null = null;
  const name =
    graph.nodes.length === 1
      ? lookup(graph.nodes[0].model).name
      : graph.nodes.map((n) => n.model).join(",") === "gas,piston,inverse"
        ? "Gas & locked piston"
        : "Connected experiment";
  render(
    `<section class="workbench"><div class="tools"><input id="name" aria-label="Experiment name" value="${esc(name)}" maxlength="80">
 <div class="row"><button id="undo" title="Undo" aria-label="Undo">${glyph("undo")}</button><button id="resetGraph">Reset</button><button id="save">Save</button><button id="run" class="primary">${glyph("run")} Run experiment</button></div></div>
 <div class="board"><aside class="palette"><h2>Model library</h2><input id="filterModels" type="search" placeholder="Find a model…" aria-label="Search models"><div id="blocks"></div></aside>
 <section id="viewport" aria-label="Experiment canvas" tabindex="0"><div id="plane"><svg id="wires"></svg><div id="cards"></div></div>
 <div id="guide" role="status"></div>
 <div class="zoom"><button id="out" aria-label="Zoom out">−</button><span id="percent"></span><button id="in" aria-label="Zoom in">+</button><button id="fit" aria-label="Fit graph">${glyph("fit")}</button></div></section>
 <aside class="inspector"><div id="controls"></div><details><summary>Experiment notes</summary><textarea id="hypothesis" maxlength="1000" placeholder="What do you expect to happen?">${esc(graph.hypothesis || "")}</textarea><p>${esc(graph.question)}</p><pre>${esc(JSON.stringify(graph.sources || [], null, 2))}</pre></details>
 <details id="sweep"><summary>Sweep &amp; find target</summary><div id="axes"></div></details></aside></div></section>`,
    "canvas",
  );
  const viewport = $("viewport"),
    plane = $("plane");
  const block = (id: string) => graph.nodes.find((n) => n.id === id)!;
  function record() {
    undo.push(structuredClone(graph));
    if (undo.length > 60) undo.shift();
  }
  function persist() {
    saveDraft(graph);
    ($("undo") as HTMLButtonElement).disabled = !undo.length;
  }
  function message(text: string) {
    $("guide").textContent = text;
  }
  function transform() {
    plane.style.transform = `translate(${dx}px,${dy}px) scale(${scale})`;
    $("percent").textContent = Math.round(scale * 100) + "%";
    viewport.style.backgroundPosition = dx + "px " + dy + "px";
    viewport.style.backgroundSize = 22 * scale + "px " + 22 * scale + "px";
  }
  function fit() {
    if (!document.body.contains(viewport)) return;
    const nodes = graph.nodes.filter((n) => $("node-" + n.id));
    if (!nodes.length) return;
    const l = Math.min(...nodes.map((n) => n.x)),
      r = Math.max(...nodes.map((n) => n.x + 244)),
      t = Math.min(...nodes.map((n) => n.y)),
      b = Math.max(
        ...nodes.map((n) => n.y + $("node-" + n.id).offsetHeight),
      );
    scale = Math.max(
      0.25,
      Math.min(
        1.08,
        (viewport.clientWidth - 46) / (r - l),
        (viewport.clientHeight - 128) / (b - t),
      ),
    );
    dx = (viewport.clientWidth - (l + r) * scale) / 2;
    dy = (viewport.clientHeight - (t + b) * scale) / 2 - 8;
    transform();
  }
  function zoom(n: number) {
    const s = Math.max(0.25, Math.min(1.8, n));
    dx += (viewport.clientWidth / 2 - dx) * (1 - s / scale);
    dy += (viewport.clientHeight / 2 - dy) * (1 - s / scale);
    scale = s;
    transform();
  }
  on("fit", fit);
  on("in", () => zoom(scale + 0.1));
  on("out", () => zoom(scale - 0.1));
  viewport.onwheel = (e) => {
    if (e.ctrlKey || e.metaKey) {
      e.preventDefault();
      zoom(scale - e.deltaY * 0.002);
    }
  };
  function point(el: HTMLElement) {
    const p = el.getBoundingClientRect(),
      o = plane.getBoundingClientRect();
    return [
      (p.x + (el.id.startsWith("o-") ? p.width : 0) - o.x) / scale,
      (p.y + p.height / 2 - o.y) / scale,
    ];
  }
  function draw(extra = "") {
    $("wires").innerHTML =
      graph.wires
        .map((w, i) => {
          const [x, y] = point($("o-" + w.source + "-" + w.output)),
            [u, v] = point($("i-" + w.target + "-" + w.port));
          return `<path d="${curve(x, y, u, v)}" class="line"/><path d="${curve(x, y, u, v)}" class="hit" data-wire="${i}"><title>Disconnect ${esc(w.output)} → ${esc(w.port)}</title></path>`;
        })
        .join("") + extra;
  }
  function remove(i: number) {
    record();
    graph.wires.splice(i, 1);
    rebuild();
  }
  $("wires").onclick = (e) => {
    const i = (e.target as SVGElement).dataset.wire;
    if (i !== undefined) remove(+i);
  };
  let revision = 0;
  async function link(id: string, key: string) {
    if (!pending) {
      message("Choose an output on the right of a model first.");
      return;
    }
    const next = structuredClone(graph),
      v = revision;
    next.wires.push({ ...pending, target: id, port: key });
    pending = null;
    try {
      const validated = await api<Graph>("validate", next);
      if (revision !== v) return;
      record();
      graph = validated;
      selected = id;
      rebuild();
      message("Connected · the wire now supplies this input.");
    } catch (e) {
      rebuild();
      error(e);
    }
  }
  function startWire(id: string, key: string) {
    pending = { source: id, output: key };
    message("Select an input for " + key + " · Esc to cancel");
    document
      .querySelectorAll(".port")
      .forEach((el) =>
        el.classList.toggle("armed", el.id === "o-" + id + "-" + key),
      );
  }
  function drag(
    e: PointerEvent,
    move: (x: number, y: number) => void,
    up?: (e: PointerEvent) => void,
  ) {
    const el = e.currentTarget as HTMLElement;
    el.setPointerCapture(e.pointerId);
    el.onpointermove = (p) =>
      move(p.clientX - e.clientX, p.clientY - e.clientY);
    el.onpointerup = el.onpointercancel = (p) => {
      el.onpointermove = null;
      el.onpointerup = null;
      el.onpointercancel = null;
      up?.(p);
    };
  }
  viewport.onpointerdown = (e) => {
    if ((e.target as HTMLElement).closest("button,.block,.zoom,.hit")) return;
    const a = dx,
      b = dy;
    drag(e, (x, y) => {
      dx = a + x;
      dy = b + y;
      transform();
    });
  };
  function move(n: Block, x: number, y: number) {
    n.x = Math.min(5000, Math.max(-5000, Math.round(x)));
    n.y = Math.min(5000, Math.max(-5000, Math.round(y)));
    const el = $("node-" + n.id);
    el.style.left = n.x + "px";
    el.style.top = n.y + "px";
    draw();
  }
  function select(n: Block) {
    selected = n.id;
    document
      .querySelectorAll(".block")
      .forEach((b) =>
        b.classList.toggle("chosen", b.id === "node-" + selected),
      );
    inspect(n);
  }
  function rebuild() {
    revision++;
    pending = null;
    if (!block(selected)) selected = graph.nodes[0].id;
    message("Drag models here · Connect an output to an input");
    $("cards").innerHTML = graph.nodes
      .map((n) => {
        const m = lookup(n.model);
        const ports = (output: boolean) =>
          Object.entries(output ? m.outputs : m.inputs)
            .map(([k, f]) => {
              const unit = typeof f === "string" ? f : f.unit;
              const connected = graph.wires.some((w) =>
                output
                  ? w.source === n.id && w.output === k
                  : w.target === n.id && w.port === k,
              );
              return `<button class="port ${connected ? "bound" : ""}" id="${output ? "o" : "i"}-${n.id}-${k}" title="${output ? "Output" : "Input"} · ${esc(k + " " + unit)}" aria-label="${output ? "Output" : "Input"} ${esc(k)} · ${esc(m.name)}"><span>${title(k)}</span><small>${esc(unit === "text" ? "" : unit)}</small></button>`;
            })
            .join("");
        return `<div class="block" id="node-${n.id}" style="left:${n.x}px;top:${n.y}px"><button class="handle" title="Drag or move with arrow keys">${modelName(m)}</button><div class="ports"><div>${ports(false)}</div><div>${ports(true)}</div></div></div>`;
      })
      .join("");
    graph.nodes.forEach((n) => {
      const m = lookup(n.model),
        card = $("node-" + n.id),
        handle = card.querySelector("button")!;
      handle.onclick = () => select(n);
      handle.onpointerdown = (e) => {
        select(n);
        const a = n.x,
          b = n.y;
        let moved = false;
        drag(
          e,
          (x, y) => {
            if (!moved) {
              record();
              moved = true;
            }
            move(n, a + x / scale, b + y / scale);
          },
          persist,
        );
      };
      handle.onkeydown = (e) => {
        const a = ["ArrowLeft", "ArrowRight", "ArrowUp", "ArrowDown"].indexOf(
          e.key,
        );
        if (a < 0) return;
        e.preventDefault();
        record();
        move(n, n.x + [-12, 12, 0, 0][a], n.y + [0, 0, -12, 12][a]);
        persist();
      };
      for (const k of Object.keys(m.inputs))
        on("i-" + n.id + "-" + k, () => link(n.id, k));
      for (const k of Object.keys(m.outputs)) {
        const el = $("o-" + n.id + "-" + k);
        el.onclick = () => startWire(n.id, k);
        el.onpointerdown = (e) => {
          startWire(n.id, k);
          const [x, y] = point(el);
          drag(
            e,
            (a, b) =>
              draw(
                '<path class="line preview" d="' +
                  curve(x, y, x + a / scale, y + b / scale) +
                  '"/>',
              ),
            (p) => {
              draw();
              const target = document
                .elementFromPoint(p.clientX, p.clientY)
                ?.closest<HTMLButtonElement>(".port");
              if (target?.id.startsWith("i-")) {
                const [, id, key] = target.id.split("-");
                void link(id, key);
              }
            },
          );
        };
      }
    });
    select(block(selected));
    persist();
    draw();
    sweep();
  }
  function add(m: Model, x?: number, y?: number) {
    if (graph.nodes.length >= 16) {
      message("Limit 16 models");
      return;
    }
    record();
    const n = node(
      m,
      x ?? Math.max(...graph.nodes.map((b) => b.x)) + 330,
      y ?? block(selected).y,
    );
    n.x = Math.max(-5000, Math.min(5000, n.x));
    n.y = Math.max(-5000, Math.min(5000, n.y));
    graph.nodes.push(n);
    selected = n.id;
    rebuild();
    if (x === undefined) fit();
  }
  function palette() {
    const q = value("filterModels").value.toLowerCase();
    const matches = models.filter((m) =>
      (m.name + " " + m.subject).toLowerCase().includes(q),
    );
    $("blocks").innerHTML =
      matches
        .map(
          (m) =>
            `<button draggable="true" id="add-${m.id}">${modelName(m)}${glyph("add")}</button>`,
        )
        .join("") || "<p>No matching models</p>";
    matches.forEach((m) => {
      const b = $("add-" + m.id);
      b.ondragstart = (e) =>
        e.dataTransfer?.setData("application/x-trylabs", m.id);
      b.onclick = () => add(m);
    });
  }
  viewport.ondragover = (e) => e.preventDefault();
  viewport.ondrop = (e) => {
    e.preventDefault();
    const m = lookup(e.dataTransfer?.getData("application/x-trylabs") || "");
    if (m) {
      const r = plane.getBoundingClientRect();
      add(m, (e.clientX - r.x) / scale - 122, (e.clientY - r.y) / scale - 25);
    }
  };
  $("filterModels").oninput = palette;
  palette();
  function inspect(n: Block) {
    const m = lookup(n.model);
    const fields = Object.entries(m.inputs)
      .map(([k, f]) => {
        const w = graph.wires.find((w) => w.target === n.id && w.port === k);
        const val = n.values[k],
          label =
            title(k) +
            (f.unit && f.unit !== "text" ? " · " + esc(f.unit) : "");
        if (w)
          return `<div class="field-box"><span class="field-label">${label}</span><button class="disconnect" id="unlink-${k}">${glyph("canvas")}${title(w.output)} ×</button></div>`;
        if (m.id === "fit")
          return `<label class="field-box"><span class="field-label">CSV · last row held out</span><textarea rows="6" id="p-data">${esc(val)}</textarea></label>`;
        if (f.options)
          return `<label class="field-box"><span class="field-label">${label}</span>${f.options.length ? `<select id="p-${k}">${f.options.map((o) => `<option ${o === val ? "selected" : ""}>${esc(o)}</option>`).join("")}</select>` : `<input id="p-${k}" value="${esc(val)}">`}</label>`;
        const range = Math.max(Math.abs(+val) * 2, f.step * 20);
        return `<label class="slide"><span class="slide-head"><span>${label}</span><output id="v-${k}">${fmt(val)}</output></span><input aria-label="${label}" id="p-${k}" type="range" min="${Math.max(f.low, -range)}" max="${Math.min(f.high, range)}" step="${f.step}" value="${esc(val)}"></label>`;
      })
      .join("");
    const precise = Object.entries(m.inputs)
      .filter(
        ([k, f]) =>
          !f.options &&
          !graph.wires.some((w) => w.target === n.id && w.port === k),
      )
      .map(
        ([k, f]) =>
          `<label>${title(k)} · ${esc(f.unit)}<input type="number" step="any" id="exact-${k}" value="${esc(n.values[k])}"></label>`,
      )
      .join("");
    $("controls").innerHTML =
      `<div class="inspect-head"><div class="nodeTitle">${modelName(m)}</div><p class="formula">${esc(m.formula)}</p></div>` +
      `<div class="inspect-section"><div class="inspect-label"><span>Parameters</span><small>Defaults fill gaps</small></div><div class="inspect-fields">${fields}</div></div>` +
      `<details class="inspect-precise"><summary>Precise values</summary>${precise}</details>` +
      `<div class="inspect-meta"><p>${esc(m.limits)}</p><small>${esc(m.reference)}</small></div>` +
      `<div class="inspect-actions"><button id="copyNode">Duplicate</button><button id="removeNode" ${graph.nodes.length === 1 ? "disabled" : ""}>Remove</button></div>`;
    for (const [k, f] of Object.entries(m.inputs)) {
      if ($("unlink-" + k)) {
        on("unlink-" + k, () =>
          remove(
            graph.wires.findIndex((w) => w.target === n.id && w.port === k),
          ),
        );
        continue;
      }
      const inp = value("p-" + k),
        exact = value("exact-" + k);
      inp.onfocus = () => record();
      inp.oninput = () => {
        n.values[k] = f.options ? inp.value : +inp.value;
        if (exact) {
          exact.value = inp.value;
          $("v-" + k).textContent = inp.value;
        }
        persist();
      };
      if (exact)
        exact.onchange = () => {
          record();
          if (!Number.isFinite(exact.valueAsNumber)) {
            exact.value = String(n.values[k]);
            return;
          }
          n.values[k] = exact.valueAsNumber;
          persist();
          inspect(n);
        };
    }
    if (m.id === "elements") {
      const picker = value("p-element");
      picker.insertAdjacentHTML("afterend", '<div id="elements"></div>');
      const table = $("elements");
      for (const [j, symbol] of m.inputs.element.options!.entries()) {
        const z = j + 1,
          period = [2, 10, 18, 36, 54, 86, 118].findIndex((v) => z <= v) + 1;
        const start = [0, 2, 10, 18, 36, 54, 86][period - 1],
          rank = z - start;
        const f = period >= 6 && rank >= 3 && rank <= 17;
        const col = f
          ? rank
          : rank <= 2
            ? z === 2
              ? 18
              : rank
            : rank + (period < 4 ? 10 : period >= 6 ? -14 : 0);
        const b = document.createElement("button");
        b.textContent = symbol;
        b.title = symbol + " · Z = " + z;
        b.setAttribute("aria-label", b.title);
        b.style.gridArea = (f ? period + 2 : period) + " / " + col;
        b.setAttribute("aria-pressed", String(symbol === picker.value));
        b.onclick = () => {
          record();
          picker.value = symbol;
          picker.dispatchEvent(new Event("input"));
          table
            .querySelector("[aria-pressed=true]")
            ?.setAttribute("aria-pressed", "false");
          b.setAttribute("aria-pressed", "true");
        };
        table.append(b);
      }
      picker.onchange = () => inspect(n);
    }
    on("copyNode", () => {
      add(m);
      if (block(selected) !== n) {
        block(selected).values = { ...n.values };
        rebuild();
      }
      confirmToast("Model duplicated", $("copyNode"));
    });
    on("removeNode", () => {
      record();
      graph.nodes = graph.nodes.filter((v) => v !== n);
      graph.wires = graph.wires.filter(
        (w) => w.target !== n.id && w.source !== n.id,
      );
      graph.axes = [];
      graph.objective = "";
      rebuild();
      fit();
      confirmToast("Model removed");
    });
  }
  function sweep() {
    const opts = graph.nodes.flatMap((n) =>
      Object.entries(lookup(n.model).inputs)
        .filter(
          ([k, f]) =>
            !f.options &&
            !graph.wires.some((w) => w.target === n.id && w.port === k),
        )
        .map(([k]) => [n.id + "." + k, lookup(n.model).name + " · " + k]),
    );
    const select = (items: string[][], cur: string) =>
      '<option value="">None</option>' +
      items
        .map(
          ([k, v]) =>
            `<option value="${k}" ${cur === k ? "selected" : ""}>${esc(v)}</option>`,
        )
        .join("");
    $("axes").innerHTML =
      [0, 1]
        .map((i) => {
          const a = graph.axes?.[i];
          return `<label>Input ${i + 1}<select id="axis${i}">${select(opts, a ? a.node + "." + a.port : "")}</select></label><div class="pair"><input aria-label="From" type="number" id="lo${i}" value="${a?.start ?? 1}"><input aria-label="To" type="number" id="hi${i}" value="${a?.end ?? 9}"></div>`;
        })
        .join("") +
      `<label>Target output<select id="objective">${select(
        graph.nodes.flatMap((n) =>
          Object.keys(lookup(n.model).outputs).map((k) => [
            n.id + "." + k,
            lookup(n.model).name + " · " + k,
          ]),
        ),
        graph.objective || "",
      )}</select></label><label>Desired value<input id="goal" type="number" value="${graph.goal || 0}"></label><small>Nine samples per axis. Up to 256 model evaluations.</small>`;
    $("axes").onchange = () => {
      record();
      graph.axes = [0, 1].flatMap((i) => {
        const [node, port] = value("axis" + i).value.split(".");
        return node
          ? [
              {
                node,
                port,
                start: +value("lo" + i).value,
                end: +value("hi" + i).value,
                count: 9,
              },
            ]
          : [];
      });
      graph.objective = value("objective").value;
      graph.goal = +value("goal").value;
      persist();
    };
  }
  on("undo", () => {
    graph = undo.pop() || graph;
    rebuild();
    fit();
  });
  on("resetGraph", () => {
    record();
    graph = structuredClone(original);
    rebuild();
    fit();
    confirmToast("Canvas reset", $("resetGraph"));
  });
  on("save", async () => {
    const clean = await api<Graph>("validate", graph);
    download("Trylabs-canvas.json", JSON.stringify(clean, null, 2));
    message("Template saved as JSON");
    confirmToast("Template saved", $("save"));
  });
  $("hypothesis").oninput = () => {
    graph.hypothesis = value("hypothesis").value;
    persist();
  };
  on("run", async () => {
    persist();
    await submit(
      "runs",
      { spec: graph, name: value("name").value, parent },
      "run",
    );
  });
  const onKey = (e: KeyboardEvent) => {
    if (e.key === "Escape") {
      pending = null;
      rebuild();
    }
  };
  document.addEventListener("keydown", onKey);
  onLeave(() => document.removeEventListener("keydown", onKey));
  rebuild();
  fit();
  const ro = new ResizeObserver(fit);
  ro.observe(viewport);
  onLeave(() => ro.disconnect());
  enter(".palette,.inspector");
}

function plot(rows: Params[], previous: Params[] = [], index = 0) {
  if (rows.length < 2) return "";
  const keys = Object.keys(rows[0]).filter((k) =>
    rows.every((r) => typeof r[k] === "number"),
  );
  if (keys.length < 2) return "";
  const [x, y] = keys;
  const fit = y === "observed" && keys.includes("predicted");
  const all = rows.concat(
    fit ? rows.map((r) => ({ ...r, [y]: r.predicted })) : [],
    previous.filter(
      (r) => typeof r[x] === "number" && typeof r[y] === "number",
    ),
  );
  const xs = all.map((r) => +r[x]),
    ys = all.map((r) => +r[y]),
    xmin = Math.min(...xs),
    xmax = Math.max(...xs),
    ymin = Math.min(...ys),
    ymax = Math.max(...ys);
  const X = (v: number) => 74 + (430 * (v - xmin)) / (xmax - xmin || 1),
    Y = (v: number) => 180 - (155 * (v - ymin)) / (ymax - ymin || 1);
  const points = (data: Params[]) =>
    data.map((r) => X(+r[x]) + "," + Y(+r[y])).join(" ");
  const area =
    !fit && rows.length > 1
      ? `<polygon fill="url(#plotArea${index})" points="${X(+rows[0][x])},180 ${points(rows)} ${X(+rows[rows.length - 1][x])},180"/>`
      : "";
  return `<figure><figcaption>${title(y)} by ${title(x)}${fit ? " · line = prediction, dots = readings" : ""}${previous.length ? " · dashed baseline" : ""}</figcaption><svg viewBox="0 0 535 220" class="plot" role="img" aria-label="${esc(y)} by ${esc(x)}. Data table below"><defs><linearGradient id="plotArea${index}" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stop-color="var(--blue)" stop-opacity="0.22"/><stop offset="100%" stop-color="var(--blue)" stop-opacity="0"/></linearGradient></defs>
 ${[0, 0.25, 0.5, 0.75, 1].map((f) => `<path stroke="var(--line)"${f ? ' stroke-dasharray="3 4"' : ""} d="M74 ${180 - 155 * f}h430"/><text x="69" y="${184 - 155 * f}" text-anchor="end">${fmt(+(ymin + (ymax - ymin) * f).toPrecision(4))}</text><text x="${74 + 430 * f}" y="203" text-anchor="middle">${fmt(+(xmin + (xmax - xmin) * f).toPrecision(4))}</text>`).join("")}
 ${area}
 ${previous.length && previous.every((r) => typeof r[x] === "number" && typeof r[y] === "number") ? `<polyline points="${points(previous)}" fill="none" stroke="var(--gold)" stroke-dasharray="5 4" stroke-linecap="round" stroke-linejoin="round" stroke-width="2.4"/>` : ""}
 <polyline fill="none" stroke="var(--blue)" stroke-width="2.7" stroke-linecap="round" stroke-linejoin="round" points="${points(fit ? rows.map((r) => ({ ...r, [y]: r.predicted })).sort((a: Params, b: Params) => +a[x] - +b[x]) : rows)}"/>${rows.map((r, i) => `<circle class="dot" data-i="${i}" r="2.4" cx="${X(+r[x])}" cy="${Y(+r[y])}"><title>${esc(x)} ${fmt(r[x])} · ${esc(y)} ${fmt(r[y])}</title></circle>`).join("")}</svg>
 <input class="scrub" aria-label="Inspect sample" id="scrub${index}" type="range" min="0" max="${rows.length - 1}" value="${rows.length - 1}"><output id="read${index}"></output></figure>`;
}
export function results(
  r: Run & { spec: Graph },
  parent: Run | null,
  models: Model[],
) {
  const s = r.spec,
    obs = r.result.observations!,
    gas = s.nodes.find((n) => n.model === "gas");
  const before = (o: Observation) =>
    parent?.result.observations?.find(
      (a) => a.node === o.node && a.model === o.model,
    );
  const cards = obs
    .map((o, i) => {
      const m = models.find((a) => a.id === o.model)!,
        old = before(o);
      return `<section class="report"><div class="nodeTitle">${modelName(m)}</div>
 ${o.notes.map((t) => `<p class="note">${esc(t)}</p>`).join("")}
 <div class="readings">${Object.entries(o.outputs)
   .map(
     ([k, v], j) =>
       `<button id="readout${i}-${j}" class="metric"><small>${title(k)}</small><strong>${fmt(v)} ${esc(["number", "status"].includes(m.outputs[k]) ? "" : m.outputs[k])}</strong>${old ? `<small>${old.outputs[k] === v ? "Unchanged" : "Was " + fmt(old.outputs[k])}</small>` : ""}</button>`,
   )
   .join("")}</div>
 ${scene(o, i)}
 ${["moles", "database", "latency", "roads", "memory", "collision", "balance", "vote", "matrix"].includes(o.model) ? "" : plot(o.samples, old?.samples, i)}
 <p class="formula">${esc(o.method)}</p>
 <details><summary>Inputs &amp; evidence</summary>${table([o.inputs])}<p>${esc(o.assumptions)}</p><small>${esc(o.reference)}</small></details>
 ${o.samples.length ? `<details ${o.samples.length < 10 ? "open" : ""}><summary>Data table · ${o.samples.length} samples</summary>${table(o.samples)}</details>` : ""}</section>`;
    })
    .join("");
  const planner = r.result.checks.find((c) => c.startsWith("Planner · "));
  const comparison = parent
    ? table(
        obs.flatMap((o) =>
          Object.entries(o.outputs).map(([k, v]) => ({
            model: o.model,
            output: k,
            baseline: before(o)?.outputs[k] ?? "—",
            current: v,
            change: before(o)?.outputs[k] === v ? "Unchanged" : "Changed",
          })),
        ),
      )
    : "";
  render(
    `<div class="wrap findings"><div class="toolbar"><div><div class="meta-line">Saved experiment · ${obs.length} model${obs.length === 1 ? "" : "s"}</div><h1>${esc(r.name)}</h1></div><div class="row"><button id="edit">${glyph("canvas")} Edit canvas</button>${gas ? '<button class="primary" id="double">Double volume &amp; repeat</button>' : ""}</div></div>
 <div class="row section"><button id="json">Export JSON</button><button id="csv">CSV</button><button id="print">Print</button><button id="again">Run again</button>${planner ? `<small id="planner">${esc(planner)}</small>` : ""}</div>
 ${s.hypothesis ? `<p>Prediction · ${esc(s.hypothesis)}</p>` : ""}${s.wires.length ? `<div class="connections">${s.wires.map((w) => `<span>${esc(s.nodes.find((n) => n.id === w.source)?.model)} · ${title(w.output)} → ${esc(s.nodes.find((n) => n.id === w.target)?.model)} · ${title(w.port)}</span>`).join("")}</div>` : ""}
 ${parent ? "<h2>Compared with " + esc(parent.name) + "</h2>" + comparison : ""}
 ${r.result.rows.length ? `<h2>Sweep results</h2>${s.objective ? sweepMap(r.result.rows, s.objective, s.axes?.at(-1)?.count ?? 9) : ""}<p>${esc(r.result.notes.join(" "))}</p>${table(r.result.rows)}` : ""}
 <div class="reports">${cards}</div>
 <details><summary>Run history &amp; source evidence</summary>${historyHTML(r)}<pre>${esc(JSON.stringify(s, null, 2))}</pre></details>
 <label>Observations and conclusions · stored in this browser<textarea id="notes" maxlength="4096"></textarea></label></div>`,
    "canvas",
  );
  document.querySelectorAll<HTMLButtonElement>(".heat button").forEach(
    (b) =>
      (b.onclick = () => {
        $("cell").textContent = b.title;
      }),
  );
  const key = "trylabs.note." + r.id;
  value("notes").value = localStorage.getItem(key) || "";
  $("notes").oninput = () => localStorage.setItem(key, value("notes").value);
  on("edit", () => {
    saveDraft(s);
    void navigate("/canvas?parent=" + r.id);
  });
  on("again", () =>
    submit("runs", { spec: s, name: r.name, parent: r.id }, "again"),
  );
  if (gas)
    on("double", async () => {
      const alt = structuredClone(s);
      const n = alt.nodes.find((n) => n.id === gas.id)!;
      if (s.wires.some((w) => w.target === gas.id && w.port === "volume"))
        throw Error("Change the connected volume source on the canvas");
      n.values.volume = 2 * Number(n.values.volume);
      alt.question = "Double only the volume and repeat.";
      await submit(
        "runs",
        {
          spec: alt,
          name: "Double volume · " + n.values.volume + " L",
          parent: r.id,
        },
        "double",
      );
    });
  on("json", () => {
    download("Trylabs-experiment.json", JSON.stringify(s, null, 2));
    confirmToast("Exported JSON", $("json"));
  });
  on("print", () => window.print());
  on("csv", () => {
    const rows = r.result.rows.length
      ? r.result.rows
      : obs.flatMap((o) =>
          (o.samples.length ? o.samples : [o.outputs]).map(
            (v) => ({ node: o.node, model: o.model, ...v }) as Params,
          ),
        );
    const keys = Array.from(new Set(rows.flatMap((a) => Object.keys(a))));
    download(
      "Trylabs-data.csv",
      [keys, ...rows.map((row) => keys.map((k) => row[k] ?? ""))]
        .map((row) =>
          row
            .map(
              (v) =>
                '"' +
                (typeof v === "string" && /^\s*[=+@-]/.test(v) ? "'" : "") +
                String(v).replaceAll('"', '""') +
                '"',
            )
            .join(","),
        )
        .join("\r\n"),
    );
    confirmToast("Exported CSV", $("csv"));
  });
  obs.forEach((o, i) => {
    const slider = value("scrub" + i);
    if (slider) {
      const update = () => {
        const idx = +slider.value;
        $("read" + i).innerHTML = Object.entries(o.samples[idx])
          .map(([k, v]) => title(k) + " " + fmt(v))
          .join(" · ");
        slider
          .closest("figure")!
          .querySelectorAll(".dot")
          .forEach((el, j) => el.classList.toggle("current", j === idx));
      };
      slider.oninput = update;
      playback(o, i);
      update();
    }
    Object.entries(o.outputs).forEach(([k, v], j) =>
      on("readout" + i + "-" + j, () =>
        modal(
          `<h2>${title(k)} · ${fmt(v)} ${esc(models.find((m) => m.id === o.model)!.outputs[k])}</h2><p>${esc(o.method)}</p>${table([o.inputs])}<p>${esc(o.assumptions)}</p><p>${esc(o.reference)} · model ${esc(o.model)} v1.0</p><p>${esc(r.result.checks.join(" · "))}. Numerical uncertainty was not measured.</p>`,
        ),
      ),
    );
  });
  enter(".findings .toolbar, .findings .connections, .report");
}

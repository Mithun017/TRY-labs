import type { Observation } from "./canvas.js";
import { $, esc, fmt, value } from "./main.js";
import { onLeave } from "./visual.js";
type Data = Record<string, number | string>;
const svg = (label: string, content: string) =>
  `<svg class="schematic" viewBox="0 0 360 152" role="img" aria-label="${esc(label)}"><title>${esc(label)}</title><g stroke-width="2" fill="none" stroke="var(--blue)" stroke-linejoin="round">${content}</g></svg>`;
const label = (x: number, y: number, s: string) =>
  `<text x="${x}" y="${y}" text-anchor="middle" stroke="none" fill="currentColor">${s}</text>`;
export function scene(o: Observation, i: number) {
  const d = o.inputs;
  if (o.model === "circle") {
    const t = +o.outputs.radians;
    return svg(
      "Radius vector in the plane",
      `<circle cx="180" cy="76" r="61"/><path stroke-dasharray="4 4" d="M95 76H265M180 8V144"/><path stroke="var(--gold)" stroke-width="3" d="M180 76l${61 * Math.cos(t)} ${-61 * Math.sin(t)}"/>${label(298, 80, fmt(d.angle) + "°")}`,
    );
  }
  if (o.model === "moles") {
    const atoms: Record<string, [string, number, number][]> = {
      H2O: [
        ["O", 180, 44],
        ["H", 115, 95],
        ["H", 245, 95],
      ],
      N2: [
        ["N", 138, 72],
        ["N", 222, 72],
      ],
      O2: [
        ["O", 138, 72],
        ["O", 222, 72],
      ],
      CO2: [
        ["C", 180, 72],
        ["O", 100, 72],
        ["O", 260, 72],
      ],
      CH4: [
        ["C", 180, 66],
        ["H", 122, 28],
        ["H", 238, 28],
        ["H", 148, 108],
        ["H", 212, 108],
      ],
    };
    const points = atoms[d.molecule];
    return svg(
      "Schematic " + d.molecule,
      points
        .slice(1)
        .map(
          ([, x, y]) =>
            `<path d="M${points[0][1]} ${points[0][2]}L${x} ${y}"/>`,
        )
        .join("") +
        points
          .map(
            ([a, x, y]) =>
              `<circle cx="${x}" cy="${y}" r="18" fill="var(--panel)"/>${label(x, y + 4, a)}`,
          )
          .join("") +
        label(180, 145, esc(o.outputs.shape) + " · schematic projection"),
    );
  }
  if (o.model === "dc") {
    const r = (x: number, y: number, v: number | string) =>
      `<path d="M${x} ${y}h8l5 -8 10 16 10 -16 10 16 5 -8h8"/>${label(x + 28, y - 16, fmt(v) + " Ω")}`;
    const parallel = d.mode === "Parallel",
      series = d.mode === "Series";
    return svg(
      "DC circuit · " + d.mode,
      `<path d="M50 77V42H120M50 87V130H312V42H256M33 77H67M40 87H60"/>${label(84, 101, fmt(d.voltage) + " V")}${d.mode === "Open" ? '<path d="M120 42l26 -18M152 42h8"/>' : `<path d="M120 42H${series ? 132 : 160}"/>`}${series ? r(132, 42, d.resistance) + r(200, 42, d.second) + '<path d="M188 42h12M120 42h12"/>' : r(160, 42, d.resistance) + '<path d="M216 42H256"/>'}${parallel ? '<path d="M140 42V100H160M216 100H236V42"/>' + r(160, 100, d.second) : ""}`,
    );
  }
  if (o.model === "piston")
    return svg(
      "Locked piston, zero displacement",
      `<rect x="26" y="27" width="173" height="98" fill="var(--soft)"/><path d="M199 27h14v98h-14M213 76H325M325 35v82M90 76h90l-10 -8m10 8l-10 8"/>${label(113, 58, fmt(o.outputs.force) + " N")}${label(268, 57, "Locked")}${label(268, 102, "Δx = 0 m")}`,
    );
  if (o.model === "triangle" || o.model === "map") {
    const a = +(d.base ?? d.east),
      b = +(d.height ?? d.north),
      f = 100 / Math.max(Math.abs(a), Math.abs(b), 1e-10);
    const x = 180 - (a * f) / 2,
      y = 76 + (b * f) / 2;
    return svg(
      "Right triangle to scale",
      `<path d="M${x} ${y}h${a * f}v${-b * f}Z"/>${label(180, y + 17, fmt(a))}${label(x + a * f + 32, 76, fmt(b))}`,
    );
  }
  if (o.model === "pendulum" || o.model === "spring")
    return `<div id="mechanism${i}"></div>`;
  return "";
}
export function playback(o: Observation, i: number) {
  const samples = o.samples,
    slider = value("scrub" + i),
    last = samples.length - 1;
  if (
    !slider ||
    !samples.every((s) => typeof s["time s"] === "number") ||
    !(+samples[last]["time s"] > 0)
  )
    return;
  const end = +samples[last]["time s"],
    start = +samples[0]["time s"];
  const wrap = document.createElement("div");
  wrap.className = "row";
  wrap.innerHTML =
    '<button>Play path</button><select aria-label="Playback speed"><option value="0.5">0.5×</option><option value="1" selected>1×</option><option value="2">2×</option></select><small>Playback · ' +
    fmt(end - start) +
    " s in " +
    fmt(Math.max(2, Math.min(end - start, 12))) +
    " s at 1×</small>";
  slider.before(wrap);
  const btn = wrap.querySelector("button")!,
    speed = wrap.querySelector("select")!;
  const duration = Math.max(2, Math.min(end - start, 12));
  let running = 0,
    clock = 0,
    elapsed = 0;
  function paint() {
    const m = $("mechanism" + i);
    if (!m) return;
    const s = samples[+slider.value];
    if (o.model === "pendulum") {
      const a = (+s["angle °"] * Math.PI) / 180;
      m.innerHTML = svg(
        "Pendulum · " + s["angle °"] + " degrees",
        `<path stroke-dasharray="3 5" d="M180 14v120"/><path d="M142 14h76M180 14l${115 * Math.sin(a)} ${115 * Math.cos(a)}"/><circle fill="var(--blue)" r="9" cx="${180 + 115 * Math.sin(a)}" cy="${14 + 115 * Math.cos(a)}"/>`,
      );
    } else {
      const width = 140 + (100 * +s["position m"]) / (+o.inputs.amplitude || 1);
      m.innerHTML = svg(
        "Spring displacement · " + s["position m"] + " m",
        `<path d="M32 43v66M32 76${Array.from({ length: 24 }, (_, j) => " L" + (32 + (width * (j + 1)) / 24) + " " + (j === 23 ? 76 : j % 2 ? 88 : 64)).join("")}"/><rect x="${32 + width}" y="54" width="44" height="44" rx="4" fill="var(--panel)" stroke="var(--blue)"/>`,
      );
    }
  }
  function pause() {
    cancelAnimationFrame(running);
    running = 0;
    btn.textContent = "Play path";
  }
  function tick(t: number) {
    elapsed += (Math.max(0, t - clock) * +speed.value) / 1000;
    clock = t;
    const pos = start + (end - start) * Math.min(1, elapsed / duration);
    let j = samples.findIndex((s) => +s["time s"] >= pos);
    slider.value = String(j < 0 ? last : j);
    slider.dispatchEvent(new Event("input"));
    if (elapsed >= duration) pause();
    else running = requestAnimationFrame(tick);
  }
  btn.onclick = () => {
    if (running) {
      pause();
      return;
    }
    clock = performance.now();
    elapsed =
      +slider.value === last
        ? 0
        : (duration * (+samples[+slider.value]["time s"] - start)) /
          (end - start);
    btn.textContent = "Pause";
    running = requestAnimationFrame(tick);
  };
  slider.addEventListener("input", (e) => {
    if (e.isTrusted) pause();
    paint();
  });
  paint();
  const onVis = () => {
    if (document.hidden) pause();
  };
  document.addEventListener("visibilitychange", onVis);
  onLeave(() => {
    pause();
    document.removeEventListener("visibilitychange", onVis);
  });
}
export function sweepMap(rows: Data[], key: string, cols: number) {
  const numbers = rows
    .map((r) => r[key])
    .filter((v): v is number => typeof v === "number");
  if (!numbers.length) return "";
  const min = Math.min(...numbers),
    max = Math.max(...numbers);
  return `<figure><figcaption>${esc(key)} · ${fmt(min)} to ${fmt(max)} · × invalid</figcaption><div class="heat" style="grid-template-columns:repeat(${cols},minmax(10px,1fr))">${rows
    .map((r, j) => {
      const info =
        "Row " +
        (j + 1) +
        " · " +
        Object.entries(r)
          .filter(([k]) => k.endsWith(" input") || k === key || k === "status")
          .map(([k, v]) => esc(k) + " " + fmt(v))
          .join(" · ");
      const v = r[key];
      return `<button title="${info}" aria-label="${info}" style="background:color-mix(in srgb,var(--blue) ${typeof v === "number" ? 20 + (70 * (v - min)) / (max - min || 1) : 0}%,transparent)">${typeof v === "number" ? "" : "×"}</button>`;
    })
    .join(
      "",
    )}</div><output id="cell">Select a cell for details</output></figure>`;
}

export function topology(
  edges: { a: string; b: string; cost: number }[],
  unit: string,
) {
  const nodes = Array.from(new Set(edges.flatMap((e) => [e.a, e.b])));
  const pos = nodes.map((_, i) => ({
    x: 180 + 130 * Math.cos(Math.PI + (2 * Math.PI * i) / nodes.length),
    y: 118 + 88 * Math.sin(Math.PI + (2 * Math.PI * i) / nodes.length),
  }));
  const box = $("topology");
  box.innerHTML = `<svg viewBox="0 0 360 236" class="network" aria-label="Simulated topology">${edges.map((e, i) => `<g id="link${i}"><line stroke-width="3"/><line stroke="transparent" stroke-width="18"/><text fill="currentColor" text-anchor="middle">${fmt(e.cost)} ${unit}</text></g>`).join("")}${nodes.map((n, i) => `<g tabindex="0" aria-label="${esc(n)} · use arrow keys to move" id="pin${i}"><circle r="18" fill="var(--panel)" stroke="var(--blue)" stroke-width="2"/><text text-anchor="middle" y="5" fill="currentColor">${esc(n)}</text></g>`).join("")}</svg><small>Drag stops to rearrange. Select links to close or restore them. Only link settings affect travel.</small>`;
  const surface = box.querySelector("svg")!;
  function paint() {
    nodes.forEach((_, i) =>
      $("pin" + i).setAttribute(
        "transform",
        `translate(${pos[i].x},${pos[i].y})`,
      ),
    );
    edges.forEach((e, i) => {
      const a = pos[nodes.indexOf(e.a)],
        b = pos[nodes.indexOf(e.b)],
        g = $("link" + i);
      g.classList.toggle("closed", value("edge" + i).checked);
      g.querySelectorAll("line").forEach((l) => {
        for (const [key, v] of Object.entries({
          x1: a.x,
          x2: b.x,
          y1: a.y,
          y2: b.y,
        }))
          l.setAttribute(key, String(v));
      });
      const text = g.querySelector("text")!;
      text.setAttribute("x", String((a.x + b.x) / 2));
      text.setAttribute("y", String((a.y + b.y) / 2 - 7));
    });
  }
  edges.forEach((_, i) => {
    $("link" + i).onclick = () => value("edge" + i).click();
    value("edge" + i).addEventListener("change", paint);
  });
  nodes.forEach((_, i) => {
    const el = $("pin" + i);
    const move = (x: number, y: number) => {
      pos[i] = {
        x: Math.max(22, Math.min(338, x)),
        y: Math.max(22, Math.min(214, y)),
      };
      paint();
    };
    el.onpointerdown = (e) => {
      el.setPointerCapture(e.pointerId);
      el.onpointermove = (p) => {
        const point = new DOMPoint(p.clientX, p.clientY).matrixTransform(
          surface.getScreenCTM()!.inverse(),
        );
        move(point.x, point.y);
      };
      el.onpointerup = el.onpointercancel = () => {
        el.onpointermove = null;
      };
    };
    el.onkeydown = (e) => {
      if (!e.key.startsWith("Arrow")) return;
      e.preventDefault();
      move(
        pos[i].x +
          (e.key === "ArrowLeft" ? -4 : e.key === "ArrowRight" ? 4 : 0),
        pos[i].y + (e.key === "ArrowUp" ? -4 : e.key === "ArrowDown" ? 4 : 0),
      );
    };
  });
  paint();
}

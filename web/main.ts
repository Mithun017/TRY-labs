import { topology } from "./scenes.js";
import { connect } from "./media.js";
import { arrow, repeats, icon } from "./art.js";
import {
  glyph,
  kind,
  enter,
  waves,
  specimen,
  confirmToast,
  flushLeave,
} from "./visual.js";
import {
  makeGraph,
  loadCanvas,
  results,
  type Model,
  type Graph,
  type Observation,
} from "./canvas.js";
let catalog: Model[] = [];
import type { components } from "./api";
type Physics = components["schemas"]["Incline"];
type Forces = components["schemas"]["Forces"];
type Source = components["schemas"]["Source"];
type Hardware = components["schemas"]["Hardware"];
type Cloud = components["schemas"]["Cloud"];
type Spec =
  | Graph
  | Physics
  | Hardware
  | Cloud
  | components["schemas"]["Network"]
  | components["schemas"]["Urban"];
type RecordRow = Record<string, string | number>;
type Metric = {
  name: string;
  value: number | string;
  unit: string;
  method: string;
  category: string;
};
type Output = {
  observations?: Observation[];
  metrics: Metric[];
  rows: RecordRow[];
  notes: string[];
  checks: string[];
};
type Entry = {
  name: string;
  state: string;
  id: string;
  created: string;
  parent: string | null;
  archived: number;
  version: number;
  domain: string;
};
type Run = Entry & {
  spec: Spec;
  result: Output;
  digest: string;
  events: { created: string; state: string; detail: string }[];
};
type Manifest = {
  domain: string;
  defaults: Spec;
  assumptions: string[];
  metrics: string[];
  estimate: string;
  calibration: string;
};
let engines: Manifest[] = [],
  entries: Entry[] = [],
  sources: Source[] = [],
  generation = 0,
  stop = () => {};
const labels = [
  ["Inclined plane", "Physics", "Change gravity or remove friction mid-slide."],
  [
    "Memory compatibility",
    "Hardware",
    "Check four laptops against a RAM target.",
  ],
  ["Replica loss", "Cloud", "Test failover at minute five and rank spares."],
  ["Link failure", "Network", "Measure delay, rerouting and packet loss."],
  ["Road closure", "Mobility", "Compare detours on a local street graph."],
];
const $ = <T extends HTMLElement = HTMLElement>(id: string) =>
  document.getElementById(id) as T;
const main = $("main"),
  dialog = document.querySelector("dialog")!,
  article = document.querySelector("article")!;
const esc = (v: unknown) =>
  String(v)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
const pretty = (v: unknown) => esc(JSON.stringify(v, null, 2));
const fmt = (x: unknown) =>
  typeof x === "number"
    ? x !== 0 && (Math.abs(x) < 0.0001 || Math.abs(x) >= 1e8)
      ? x.toExponential(3)
      : Number(x.toFixed(4)).toLocaleString("en-US", {
          maximumFractionDigits: 4,
        })
    : esc(x);
const title = (s: string) => esc(s.replaceAll("_", " "));
const button = (id: string, text: string, cls = "") =>
  '<button id="' + id + '" class="' + cls + '">' + text + "</button>";
const error = (e: unknown) => {
  const a = $("alert");
  a.hidden = false;
  a.textContent = e instanceof Error ? e.message : String(e);
  a.onclick = () => (a.hidden = true);
};
function on(id: string, f: () => unknown) {
  $(id).onclick = () => {
    $("alert").hidden = true;
    Promise.resolve().then(f).catch(error);
  };
}
function modal(html: string) {
  article.innerHTML = html;
  dialog.showModal();
}
let animateIncoming = false;

function syncNavGlide(active: string, animateFromPrev = false) {
  const nav = document.querySelector<HTMLElement>("header nav");
  const glide = document.getElementById("nav-glide");
  if (!nav || !glide) return;
  const target = active ? document.getElementById(active) : null;
  if (!target || !nav.contains(target)) {
    glide.style.opacity = "0";
    return;
  }
  const navRect = nav.getBoundingClientRect();
  const rect = target.getBoundingClientRect();
  if (!rect.width) return;
  const x = rect.left - navRect.left;
  const y = rect.top - navRect.top;
  if (animateFromPrev) {
    try {
      const rawPrev = sessionStorage.getItem("trylabs.navPrev");
      sessionStorage.removeItem("trylabs.navPrev");
      if (rawPrev) {
        const p = JSON.parse(rawPrev) as {
          x: number;
          y: number;
          w: number;
          h: number;
          ts: number;
        };
        if (Date.now() - p.ts < 3000 && p.w > 0) {
          glide.style.transition = "none";
          glide.style.opacity = "1";
          glide.style.width = p.w + "px";
          glide.style.height = p.h + "px";
          glide.style.transform = `translate3d(${p.x}px, ${p.y}px, 0)`;
          void glide.offsetWidth;
          glide.style.transition = "";
        }
      }
    } catch {}
  }
  glide.style.opacity = "1";
  glide.style.width = rect.width + "px";
  glide.style.height = rect.height + "px";
  glide.style.transform = `translate3d(${x}px, ${y}px, 0)`;
}

function render(html: string, active = "") {
  stop();
  stop = () => {};
  flushLeave();
  generation++;
  dialog.close();
  main.getAnimations().forEach((a) => a.cancel());
  if (active) document.body.dataset.page = active;
  main.innerHTML = html;
  main.focus({ preventScroll: true });
  window.scrollTo(0, 0);
  for (const k of [
    "library",
    "home",
    "workspace",
    "knowledge",
    "settings",
    "canvas",
    "team",
  ])
    $(k).classList.toggle("active", k === active);
  syncNavGlide(active, false);
  const reduced = matchMedia("(prefers-reduced-motion: reduce)").matches;
  main.style.opacity = "";
  if (animateIncoming && !reduced) {
    main
      .animate(
        [
          { opacity: 0, transform: "translateY(5px)" },
          { opacity: 1, transform: "none" },
        ],
        { duration: 240, easing: "cubic-bezier(0.16, 1, 0.3, 1)" },
      )
      .finished.catch(() => {});
  }
}
async function api<T>(
  path: string,
  body?: unknown,
  method = body ? "POST" : "GET",
): Promise<T> {
  const res = await fetch("/api/v1/" + path, {
    method,
    headers: { "Content-Type": "application/json", "X-Try-Labs": "1" },
    body: body ? JSON.stringify(body) : undefined,
  });
  if (!res.ok) {
    const p = await res.json();
    throw Error([p.field, p.message ?? p.detail].filter(Boolean).join(" · "));
  }
  return res.json();
}
const getRun = (id: string) => api<Run>("runs/" + id);
const engine = (s: Spec) => engines.find((m) => m.domain === s.domain)!;
const draft = "try_labs.draft";
const previousDraft = "chronos.draft";
const savedDraft = localStorage.getItem(previousDraft);
if (savedDraft && !localStorage.getItem(draft))
  localStorage.setItem(draft, savedDraft);
function saveDraft(s: Spec) {
  localStorage.setItem(draft, JSON.stringify(s));
}
async function refresh() {
  entries = await api<Entry[]>("runs");
}
async function workspace() {
  sources = [];
  await Promise.all([
    refresh(),
    api<{ keys: { state: string }[] }>("connections")
      .then(({ keys }) => {
        connectionCount = keys.length;
        $("provider-count").textContent = keys.length
          ? "Local + " +
            keys.filter((k) => k.state === "Available").length +
            " API keys"
          : "Local engine";
      })
      .catch(() => {}),
  ]);
  const labCards = [
    ["Mathematics", "math", "Explore functions and roots", "quadratic"],
    ["Chemistry", "chem", "Mix solutions and gases", "dilution"],
    ["Physics", "phys", "Test forces and motion", "projectile"],
  ];
  render(
    `<section class="intro"><canvas id="waves" aria-hidden="true"></canvas>
 <div class="welcome"><h1>Experiment <em>workspace</em></h1>
 <p>Describe an experiment, connect models and run a simulation.</p></div>
 <div class="prompt"><textarea id="question" aria-label="Experiment question" rows="2" maxlength="2000" placeholder="Ask a question or describe what you want to test…"></textarea>
 <div class="row" id="chips"></div><div class="toolbar"><div class="row">
 <button title="Attach image, PDF, short clip, audio, CSV, TXT or JSON" id="attach">${glyph("attach")}<span>Attach</span></button>
 <button title="Record a question" id="voice">${glyph("voice")}<span>Voice</span></button>
 <button id="capture" aria-label="Camera photo" title="Camera photo"><svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7"><path d="M3 6h4l2-3h6l2 3h4v15H3z"/><circle cx="12" cy="13" r="4"/></svg></button> <button id="symbols" title="Equation keyboard" aria-label="Equation keyboard">ƒx</button></div>
 <button class="primary" id="compile">Build canvas ${glyph("arrow")}</button></div><div class="row" id="keys" hidden></div>
 <input type="file" hidden id="photo" accept="image/jpeg,image/png" capture="environment"> <input id="files" type="file" hidden multiple accept=".png,.jpg,.jpeg,.pdf,.json,.txt,.csv,audio/*,video/mp4,video/webm"></div>
 </section>
 <div id="handoff" aria-live="polite" hidden></div>
 <div class="landing"><div class="toolbar heading"><h2>Explore labs</h2><button class="plain" id="browse">Browse all ${new Set(catalog.map((m) => m.subject)).size} labs ${glyph("arrow")}</button></div>
 <div class="disciplines">${labCards.map(([name, k, desc, id]) => `<button id="lab-${id}" class="discipline ${k}">${specimen(k)}<span class="symbol">${glyph(k)}</span><strong>${name}</strong><small>${desc}</small>${glyph("go")}</button>`).join("")}</div>
 <div class="toolbar heading"><h2>Connected experiment</h2><a href="/canvas" class="textlink">${glyph("canvas")} Connect labs</a></div>
 <section class="feature"><div class="mini">${["chem", "phys", "math"].map((k) => `<span class="symbol ${k}">${glyph(k)}</span>`).join("")}</div>
 <div class="about"><h2>Gas &amp; locked piston</h2><small>Heat a sealed gas from 300 K to 450 K. Compare pressure and force.</small></div>
 <button id="outline">Open canvas</button><button id="demo" class="primary">${glyph("run")} Run experiment</button></section>
 <div class="toolbar heading"><h2>Lab catalog</h2><input id="find" type="search" aria-label="Search labs" placeholder="Search labs and models"></div>
 <div class="models" id="matches"></div><div class="row"><button class="plain" id="more">Show all models ↓</button><button class="plain" id="request">Request a model</button></div>
 <div class="toolbar heading"><h2>Recent runs</h2><div class="row">${localStorage.getItem(draft) ? button("resume", "Resume draft") : ""}${button("all", "View library →", "plain")}</div></div><section id="list"></section></div>`,
    "workspace",
  );
  waves();
  enter(".welcome,.prompt,.discipline,.feature");
  const gas = () =>
    structuredClone(engines.find((m) => m.domain === "lab.graph")!.defaults);
  on("outline", () => review(gas()));
  on("demo", () =>
    submit("runs", { name: "Gas & locked piston", spec: gas() }, "demo"),
  );
  let more = false;
  const display = () => {
    const query = value("find").value.trim().toLowerCase();
    const rows = [
      ...labels.map(([name, subject, question], i) => ({
        name,
        subject,
        question,
        id: "example" + i,
        open: () => review(structuredClone(engines[i].defaults)),
      })),
      ...catalog.map((m) => ({
        ...m,
        id: "use-" + m.id,
        open: () => review(makeGraph(m)),
      })),
    ];
    const filtered = rows.filter((m) =>
      (m.subject + " " + m.name + " " + m.question)
        .toLowerCase()
        .includes(query),
    );
    $("matches").innerHTML =
      filtered
        .slice(0, query || more ? undefined : 8)
        .map(
          (m) =>
            `<button id="${m.id}"><span class="symbol ${kind(m.subject)}">${glyph(kind(m.subject))}</span><span><small>${esc(m.subject)}</small><strong>${esc(m.name)}</strong></span></button>`,
        )
        .join("") || "<p>No matching model. Try a subject name.</p>";
    for (const m of filtered) if ($(m.id)) on(m.id, m.open);
    $("more").hidden = !!query || more || rows.length <= 8;
  };
  display();
  $("find").oninput = display;
  on("more", () => {
    more = true;
    display();
  });
  on("browse", () => {
    more = true;
    value("find").value = "";
    display();
    $("find").focus();
    $("find").scrollIntoView({ block: "center" });
  });
  for (const [, , , id] of labCards)
    on("lab-" + id, () =>
      id === "incline"
        ? review(structuredClone(engines[0].defaults))
        : review(makeGraph(catalog.find((m) => m.id === id)!)),
    );
  const q = $<HTMLTextAreaElement>("question");
  const incoming = sessionStorage.getItem("trylabs.explore");
  sessionStorage.removeItem("trylabs.explore");
  q.value = incoming ?? localStorage.getItem("question") ?? "";
  const panel = $("handoff");
  let changed = false;
  function invalidatePlan() {
    changed = true;
    panel.hidden = true;
  }
  q.oninput = () => {
    invalidatePlan();
    localStorage.setItem("question", q.value);
  };
  q.onkeydown = (e) => {
    if (e.key === "Enter" && !e.shiftKey && !e.isComposing) {
      e.preventDefault();
      $("compile").click();
    }
  };
  on("symbols", () => {
    $("keys").hidden = !$("keys").hidden;
  });
  for (const key of ["x", "²", "−", "+", "=", "(", ")", "°"]) {
    const b = document.createElement("button");
    b.textContent = key;
    b.onclick = () => {
      q.setRangeText(key, q.selectionStart, q.selectionEnd, "end");
      q.focus();
      q.dispatchEvent(new Event("input"));
    };
    $("keys").append(b);
  }
  function request() {
    modal(
      `<h2>Request a model</h2><p>Save a local design brief. No data will be sent.</p><label>Question<textarea id="brief">${esc(q.value)}</textarea></label><label>Variables and units<textarea id="variables"></textarea></label><label>Proposed method and evidence<textarea id="method"></textarea></label><label>Reference cases to verify<textarea id="checks"></textarea></label><button class="primary" id="exportBrief">Download brief</button>`,
    );
    on("exportBrief", () => {
      download(
        "Trylabs-model-request.json",
        JSON.stringify(
          Object.fromEntries(
            ["brief", "variables", "method", "checks"].map((k) => [
              k,
              value(k).value,
            ]),
          ),
          null,
          2,
        ),
      );
      confirmToast("Model brief downloaded", $("exportBrief"));
    });
  }
  on("request", request);
  on("compile", async () => {
    if (!q.value.trim() && !sources.length) {
      await navigate("/canvas");
      return;
    }
    if (
      !sources.length &&
      /^double (only )?the volume( and repeat)?[.!?]*$/i.test(q.value.trim())
    ) {
      for (const entry of entries
        .filter(
          (e) =>
            !e.archived && e.domain === "lab.graph" && e.state === "succeeded",
        )
        .slice(0, 20)) {
        const { spec } = await getRun(entry.id);
        if (spec.domain !== "lab.graph") continue;
        const n = spec.nodes.find((n) => n.model === "gas");
        if (!n) continue;
        if (spec.wires.some((w) => w.target === n.id && w.port === "volume"))
          throw Error("Change the connected volume source on the canvas");
        n.values.volume = 2 * Number(n.values.volume);
        spec.question = q.value;
        saveDraft(await api<Graph>("validate", spec));
        await navigate("/canvas?parent=" + entry.id);
        return;
      }
      throw Error("Run a gas experiment before doubling its volume.");
    }
    try {
      const s = await api<Spec>("experiments/compile", {
        question: q.value,
        sources,
      });
      await review(s);
    } catch (e) {
      if (String(e).includes("Unsupported question")) return request();
      throw e;
    }
  });
  on("attach", () => $("files").click());
  if (connectionCount) (await import("./connections.js")).assistant(q);
  api<{ nim: boolean }>("providers")
    .then((status) => {
      if (status.nim) {
        $("voice").insertAdjacentHTML("afterend", button("nim", "NVIDIA"));
        on("nim", async () => {
          const original = q.value;
          if (
            confirm("Send only this text to NVIDIA for rewriting?\n" + original)
          ) {
            const r = await api<{ text: string }>("suggest", {
              question: original,
            });
            if (
              q.value === original &&
              confirm("Use this suggestion?\n" + r.text)
            ) {
              q.value = r.text;
              q.dispatchEvent(new Event("input"));
            }
          }
        });
      }
    })
    .catch(error);
  connect(
    sources,
    (data) => review(data as Spec).catch(error),
    error,
    invalidatePlan,
  );
  if ($("resume"))
    on("resume", () => review(JSON.parse(localStorage.getItem(draft)!)));
  on("all", () => navigate("/library"));
  list(entries.filter((e) => !e.archived).slice(0, 3), false);
  if (incoming) {
    panel.hidden = false;
    panel.textContent = "Checking your question against available models…";
    q.focus({ preventScroll: true });
    if (
      /^double (only )?the volume( and repeat)?[.!?]*$/i.test(incoming.trim())
    ) {
      panel.textContent =
        "Choose Build canvas to double the volume of your last gas experiment.";
      return;
    }
    try {
      const spec = await api<Spec>("experiments/compile", {
        question: incoming,
        sources: [],
      });
      if (changed || q.value !== incoming) return;
      const names =
        spec.domain === "lab.graph"
          ? spec.nodes.map(
              (n) => catalog.find((m) => m.id === n.model)?.name ?? n.model,
            )
          : [
              labels[engines.findIndex((e) => e.domain === spec.domain)]?.[0] ??
                spec.domain,
            ];
      panel.innerHTML = `<div><small>Experiment outline</small><strong>${names.map(esc).join(" · ")}</strong></div><div class="row"><button id="view-plan">${spec.domain === "lab.graph" ? "Edit canvas" : "Review inputs"}</button><button id="run-plan" class="primary">${glyph("run")} Run experiment</button></div>`;
      on("view-plan", () => review(spec));
      on("run-plan", () =>
        submit(
          "runs",
          { name: incoming.trim().slice(0, 60), spec },
          "run-plan",
        ),
      );
      enter("#handoff > div");
    } catch (e) {
      if (!changed)
        panel.textContent =
          e instanceof Error
            ? e.message
            : "Edit your question or choose a model below.";
    }
  }
}
function list(rows: Entry[], full: boolean) {
  $("list").innerHTML =
    rows
      .map(
        (r, i) =>
          '<div class="item">' +
          button("open" + i, esc(r.name), "plain") +
          '<span class="pill ' +
          (r.state === "succeeded"
            ? "ok"
            : ["failed", "cancelled"].includes(r.state)
              ? "fail"
              : "active") +
          '">' +
          esc(r.state) +
          "</span><small>" +
          esc(r.domain) +
          " · " +
          new Date(r.created).toLocaleString() +
          "</small>" +
          (full
            ? button("rename" + i, "Rename") +
              button("copy" + i, "Duplicate") +
              button("arc" + i, r.archived ? "Restore" : "Archive") +
              button("del" + i, "Delete")
            : "") +
          "</div>",
      )
      .join("") || "<p>No runs here yet.</p>";
  rows.forEach((r, i) => {
    on("open" + i, () => watch(r.id));
    if (!full) return;
    const path = "runs/" + r.id;
    async function edit(name: string, archived: boolean, note: string) {
      await api(path, { name, version: r.version, archived }, "PATCH");
      await library();
      confirmToast(note);
    }
    on("rename" + i, () => {
      const name = prompt("Experiment name", r.name);
      if (name) return edit(name, !!r.archived, "Experiment renamed");
    });
    on("copy" + i, async () => review((await getRun(r.id)).spec));
    on("arc" + i, () =>
      edit(
        r.name,
        !r.archived,
        r.archived ? "Restored to active" : "Archived experiment",
      ),
    );
    on("del" + i, async () => {
      if (
        confirm(
          "Delete this run and its evidence? Child snapshots will remain.",
        )
      ) {
        await api(path, undefined, "DELETE");
        await library();
        confirmToast("Experiment deleted");
      }
    });
  });
}
async function library() {
  await refresh();
  render(
    '<div class="wrap"><h1>Experiment library</h1><div class="row section"><input id="search" aria-label="Search" placeholder="Search by name or domain"><select id="filter" aria-label="Filter"><option>Active</option><option>Archived</option></select></div><section id="list"></section></div>',
    "library",
  );
  const draw = () =>
    list(
      entries.filter(
        (e) =>
          e.archived === $<HTMLSelectElement>("filter").selectedIndex &&
          (e.name + " " + e.domain)
            .toLowerCase()
            .includes($<HTMLInputElement>("search").value.toLowerCase()),
      ),
      true,
    );
  $("search").oninput = draw;
  $("filter").onchange = draw;
  draw();
  enter("#list .item");
}
const field = (key: string, label: string, value: unknown, type = "number") =>
  "<label>" +
  esc(label) +
  '<input id="' +
  key +
  '" type="' +
  type +
  '" step="any" value="' +
  esc(value) +
  '"></label>';
const value = (key: string) => $(key) as HTMLInputElement;
const forces = (f: Forces) =>
  field("gravity_m_s2", "Gravity · m/s²", f.gravity_m_s2) +
  field("angle_deg", "Angle · °", f.angle_deg) +
  field("mu_static", "Static friction · μs", f.mu_static) +
  field("mu_kinetic", "Kinetic friction · μk", f.mu_kinetic);
function readForces(): Forces {
  return {
    gravity_m_s2: +value("gravity_m_s2").value,
    angle_deg: +value("angle_deg").value,
    mu_static: +value("mu_static").value,
    mu_kinetic: +value("mu_kinetic").value,
  };
}
async function review(s: Spec) {
  if (!engine(s) || s.schema_version !== "1.0") throw Error("Unsupported CES");
  const clean = await api<Spec>("validate", s);
  saveDraft(clean);
  await navigate(s.domain === "lab.graph" ? "/canvas" : "/review");
}
function renderReview(s: Spec) {
  const m = engine(s);
  let fields = "",
    read = () => {};
  if (s.domain === "urban.roads" || s.domain === "network.links") {
    fields =
      '<div id="topology" style="grid-column:1/-1"></div>' +
      field("start", "Origin", s.start, "text") +
      field("destination", "Destination", s.destination, "text") +
      '<div class="device"><h3>Closed links</h3><p>Toggle edges. Change the graph in advanced edit.</p>' +
      s
        .edges!.map(
          (e, i) =>
            '<label class="edge"><input type="checkbox" id="edge' +
            i +
            '" ' +
            (s.closed!.includes(e.a + "-" + e.b) ? "checked" : "") +
            ">" +
            esc(e.a + "–" + e.b) +
            " · " +
            fmt(e.cost) +
            (s.domain === "urban.roads"
              ? " min"
              : " ms · " + fmt(e.mbps) + " Mbps") +
            "</label>",
        )
        .join("") +
      "</div>";
    const keys = [
      "packets",
      "packet_bytes",
      "spacing_ms",
      "buffer_packets",
    ] as const;
    if (s.domain === "network.links")
      for (const k of keys) fields += field(k, title(k), s[k]);
    read = () => {
      s.start = value("start").value;
      s.destination = value("destination").value;
      s.closed = s.edges!.flatMap((e, i) =>
        value("edge" + i).checked ? [e.a + "-" + e.b] : [],
      );
      if (s.domain === "network.links")
        for (const k of keys) s[k] = Number(value(k).value);
    };
  }
  if (s.domain === "cloud.queue") {
    const keys = [
      "rpm",
      "replicas",
      "loss",
      "fail_s",
      "recover_s",
      "horizon_s",
      "service_ms",
      "db_rps",
      "timeout_ms",
      "retries",
      "queue_limit",
      "max_extra",
      "seed",
    ] as const;
    fields =
      keys
        .map((k) =>
          field(k, k === "rpm" ? "Requests per minute" : title(k), s[k]),
        )
        .join("") + '<p id="cost"></p>';
    read = () => {
      keys.forEach((k) => (s[k] = Number(value(k).value)));
      $("cost").textContent =
        (
          Math.floor((s.rpm * s.horizon_s) / 60) *
          (5 + 2 * s.max_extra)
        ).toLocaleString() + " logical requests · cap 6.5 million";
    };
  }
  if (s.domain === "hardware.memory") {
    const keys = [
      "target_gb",
      "parameters_b",
      "bits",
      "layers",
      "kv_heads",
      "head_dim",
      "context",
      "batch",
      "os_gib",
      "runtime_gib",
    ] as const;
    fields = keys.map((k) => field(k, title(k), s[k])).join("");
    const deviceKeys = [
      "model",
      "cpu",
      "gpu",
      "installed_gb",
      "vram_gib",
      "soldered_gb",
      "slots",
      "ddr",
      "controller_gb",
      "firmware_gb",
      "module_gb",
      "approved",
      "target_gb",
    ] as const;
    const numeric = (k: string) =>
      k.endsWith("gb") || k.endsWith("gib") || k === "slots";
    fields += s
      .devices!.map(
        (d, i) =>
          '<details class="device"><summary>' +
          esc(d.model) +
          " · " +
          esc(d.source) +
          '</summary><p>Check every extracted value. Leave unknown numbers blank. Layout uses module sizes such as 8+32. Per-device targets override the shared value.</p><div class="fields">' +
          deviceKeys
            .map((k) =>
              field(
                i + "-" + k,
                title(k),
                d[k] ?? "",
                numeric(k) ? "number" : "text",
              ),
            )
            .join("") +
          "</div></details>",
      )
      .join("");
    read = () => {
      keys.forEach((k) => (s[k] = Number(value(k).value)));
      s.devices!.forEach((d, i) =>
        deviceKeys.forEach((k) => {
          const v = value(i + "-" + k).value;
          Object.assign(d, { [k]: numeric(k) ? (v ? Number(v) : null) : v });
        }),
      );
    };
  }
  if (s.domain === "physics.incline") {
    fields =
      forces(s.baseline!) +
      field("mass", "Block masses · kg, comma separated", s.masses_kg, "text") +
      field("length", "Ramp length · m", s.length_m) +
      field("speed", "Initial speed · m/s", s.initial_speed_m_s) +
      field("duration", "Duration · s", s.duration_s) +
      field("step", "Time step · s", s.step_s);
    read = () => {
      s.baseline = readForces();
      s.length_m = +value("length").value;
      s.masses_kg = value("mass").value.split(",").map(Number);
      s.initial_speed_m_s = +value("speed").value;
      s.duration_s = +value("duration").value;
      s.step_s = +value("step").value;
    };
  }
  render(
    '<div class="wrap"><div class="meta-line">' +
      esc(s.engine) +
      " · local parser</div><h1>Review experiment</h1><p>" +
      esc(s.question || "Editable synthetic example") +
      '</p><div class="grid"><section class="box">' +
      field("name", "Experiment name", labels[engines.indexOf(m)][0], "text") +
      '<h2 class="section">Conditions</h2><div id="quick"></div><div class="fields" id="fields">' +
      fields +
      '</div></section><section><div class="box"><h2>Model assumptions</h2>' +
      m.assumptions.map((v) => "<p>" + esc(v) + "</p>").join("") +
      "<p>" +
      esc(m.estimate) +
      " (default)</p>" +
      button("run", "Run simulation " + arrow, "primary") +
      "</div><details open><summary>Sources & changes</summary><pre>" +
      pretty({
        sources: s.sources,
        interventions: "interventions" in s ? s.interventions : [],
      }) +
      '</pre></details><details><summary>CES 1.0 · advanced edit</summary><label>JSON<textarea rows="10" id="raw">' +
      pretty(s) +
      "</textarea></label>" +
      button("apply", "Apply JSON") +
      "</details></section></div></div>",
  );
  saveDraft(s);
  if (s.domain === "network.links" || s.domain === "urban.roads")
    topology(s.edges!, s.domain === "network.links" ? "ms" : "min");
  const ranges: [string, string, number, number, number][] = [
    ["gravity_m_s2", "Gravity · m/s²", 0, 100, 0.001],
    ["angle_deg", "Ramp angle · °", 0, 90, 0.1],
    ["duration", "Duration · s", 0.1, 30, 0.1],
    ["rpm", "Requests per minute", 0, 100000, 1],
    ["replicas", "Replicas", 1, 32, 1],
    ["loss", "Replicas lost", 0, 32, 1],
    ["target_gb", "Memory target · GB", 1, 256, 1],
  ];
  const advanced = document.createElement("details");
  advanced.innerHTML =
    "<summary>Precise values &amp; advanced settings</summary>";
  const grid = document.createElement("div");
  grid.className = "fields";
  advanced.append(grid);
  for (const el of Array.from($("fields").children)) {
    if (
      el.tagName === "LABEL" &&
      !el.classList.contains("edge") &&
      el.querySelector('input[type="number"]')
    )
      grid.append(el);
  }
  if (grid.childElementCount) $("fields").append(advanced);
  for (const [key, label, min, max, step] of ranges) {
    const orig = value(key);
    if (!orig) continue;
    $("quick").insertAdjacentHTML(
      "beforeend",
      `<label class="slide">${label}<output id="tag-${key}"></output><input type="range" min="${min}" max="${max}" step="${step}" id="slide-${key}"></label>`,
    );
    const range = value("slide-" + key);
    const sync = () => {
      range.value = orig.value;
      $("tag-" + key).textContent = orig.value;
    };
    orig.addEventListener("input", sync);
    sync();
    range.oninput = () => {
      orig.value = range.value;
      orig.dispatchEvent(new Event("input", { bubbles: true }));
    };
  }
  $("fields").oninput = () => {
    read();
    saveDraft(s);
    value("raw").value = JSON.stringify(s, null, 2);
  };
  on("apply", () => {
    review(JSON.parse(value("raw").value));
    confirmToast("Parameters applied");
  });
  on("run", async () => {
    if (
      [...main.querySelectorAll<HTMLInputElement>("input")].some(
        (e) => !e.closest(".device") && !e.value.trim(),
      )
    )
      throw Error("Fill all fields");
    read();
    saveDraft(s);
    await submit("runs", { spec: s, name: value("name").value }, "run");
  });
  enter(".wrap > .toolbar, .wrap > .grid > *");
}
async function submit(path: string, data: object, id: string) {
  const el = $<HTMLButtonElement>(id);
  el.disabled = true;
  const g = generation;
  try {
    const r = await api<{ id: string }>(path, {
      ...data,
      key: crypto.randomUUID(),
    });
    if (g === generation) await watch(r.id);
  } finally {
    el.disabled = false;
  }
}
function watch(id: string) {
  return navigate("/studio/" + encodeURIComponent(id));
}
async function loadStudio(id: string) {
  render(
    '<section class="busy"><div class="busy-head"><span class="busy-dot" aria-hidden="true"></span><div class="meta-line">Local CPU · run history</div></div><h1 id="status">Opening run…</h1><div class="busy-track" aria-hidden="true"></div><div aria-live="polite" id="events"></div><div class="row">' +
      button("cancel", "Cancel run") +
      button("retry", "Reconnect") +
      "</div></section>",
  );
  const g = generation;
  const r = await getRun(id);
  if (g !== generation) return;
  if (r.state === "succeeded") {
    await refresh();
    const parent = r.parent ? await getRun(r.parent) : null;
    if (g === generation) studio(r, parent);
    return;
  }
  $("status").textContent = r.state;
  $("events").innerHTML = historyHTML(r);
  on("retry", () => watch(id));
  if (["failed", "cancelled"].includes(r.state)) {
    $("cancel").textContent = "Review & retry";
    on("cancel", () => review(r.spec));
    return;
  }
  on("cancel", async () => {
    await api("runs/" + id + "/cancel", {});
    await watch(id);
  });
  const stream = new EventSource("/api/v1/runs/" + id + "/events");
  stop = () => stream.close();
  stream.onmessage = (e) => {
    if (g !== generation) return;
    const x = JSON.parse(e.data);
    $("status").textContent = x.state;
    if (["succeeded", "failed", "cancelled"].includes(x.state)) {
      stream.close();
      loadStudio(id).catch(error);
    }
  };
  stream.onerror = () => {
    if (g === generation) $("status").textContent = "Disconnected · retrying";
  };
}
const historyHTML = (r: Run) =>
  r.events
    .map(
      (e) =>
        "<p><b>" +
        esc(e.state) +
        "</b> · " +
        esc(e.detail) +
        "<br><time>" +
        esc(e.created.slice(0, 19).replace("T", " ") + " UTC") +
        "</time></p>",
    )
    .join("");
function download(name: string, data: string) {
  const a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob([data], { type: "text/plain" }));
  a.download = name;
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 1000);
}
function table(rows: RecordRow[]) {
  if (!rows.length) return "";
  const keys = Object.keys(rows[0]);
  return (
    '<div class="scroll" tabindex="0"><table><thead><tr>' +
    keys.map((k) => "<th>" + title(k) + "</th>").join("") +
    "</tr></thead><tbody>" +
    rows
      .map(
        (row) =>
          "<tr>" +
          keys.map((k) => "<td>" + fmt(row[k]) + "</td>").join("") +
          "</tr>",
      )
      .join("") +
    "</tbody></table></div>"
  );
}
function studio(r: Run, parent: Run | null) {
  if (r.spec.domain === "lab.graph") {
    results(r as Run & { spec: Graph }, parent, catalog);
    return;
  }
  const s = r.spec,
    m = engine(s),
    out = r.result;
  render(
    '<div class="studio"><div class="toolbar"><div><div class="meta-line">Saved · ' +
      esc(s.engine) +
      " · " +
      esc(r.state) +
      "</div><h1>" +
      esc(r.name) +
      '</h1></div><div class="row">' +
      button("edit", "Edit a copy") +
      button("json", "Export CES") +
      button("csv", "CSV") +
      button("print", "Print") +
      '</div></div><div class="panels"><details open id="inputs"><summary>Inputs</summary><div id="branch"></div><pre>' +
      pretty(s) +
      '</pre></details><section class="center"><div id="view"></div><div id="metrics" class="metrics"></div><div id="extra"></div></section><details open><summary>Evidence</summary><p>' +
      out.checks.map(esc).join(" · ") +
      "</p><h3>Assumptions</h3>" +
      m.assumptions.map((a) => "<p>" + esc(a) + "</p>").join("") +
      "<h3>Agent observatory</h3>" +
      historyHTML(r) +
      "<small>Input SHA-256 " +
      esc(r.digest) +
      '</small></details></div><details><summary>Reality explorer · saved scenarios</summary><div id="tree"></div></details><details><summary>Table · ' +
      out.rows.length +
      ' observations</summary><div id="table"></div></details></div>',
  );
  on("edit", () => review(structuredClone(s)));
  on("print", () => window.print());
  on("json", () => {
    download("experiment.json", JSON.stringify(s, null, 2));
    confirmToast("Exported CES", $("json"));
  });
  const csvCell = (v: unknown) =>
    '"' +
    (typeof v === "string" && /^\s*[=+\-@]/.test(v) ? "'" : "") +
    String(v).replaceAll('"', '""') +
    '"';
  on("csv", () => {
    const rows = out.rows.length ? out.rows : out.metrics;
    download(
      "observations.csv",
      [Object.keys(rows[0]), ...rows.map((x) => Object.values(x))]
        .map((a) => a.map(csvCell).join(","))
        .join("\r\n"),
    );
    confirmToast("Exported CSV", $("csv"));
  });
  $("table").parentElement!.ontoggle = () => {
    $("table").innerHTML = table(out.rows);
  };
  const tree = entries.filter((e) => e.domain === s.domain);
  $("tree").innerHTML = tree
    .map((e, i) =>
      button(
        "tree" + i,
        (e.parent ? "↳ " : "") +
          esc(e.name) +
          " · " +
          esc(e.state) +
          " · " +
          new Date(e.created).toLocaleString(),
      ),
    )
    .join("");
  tree.forEach((e, i) => on("tree" + i, () => watch(e.id)));
  $("metrics").innerHTML = out.metrics
    .map((v, i) =>
      button(
        "metric" + i,
        "<small>" +
          title(v.name) +
          "</small><span>" +
          fmt(v.value) +
          " " +
          esc(v.unit) +
          "</span>",
        "metric",
      ),
    )
    .join("");
  out.metrics.forEach((v, i) =>
    on("metric" + i, () => {
      modal(
        "<h2>" +
          title(v.name) +
          "</h2><p>" +
          esc(v.category) +
          " · " +
          esc(v.unit) +
          " · " +
          esc(s.engine) +
          "</p><p>" +
          esc(v.method) +
          "</p><p>" +
          esc(m.calibration) +
          "</p><p>" +
          esc(out.checks.join(" · ")) +
          "</p><pre>" +
          pretty(s) +
          "</pre>" +
          button("again", "Replay snapshot"),
      );
      on("again", () => {
        dialog.close();
        watch(r.id);
      });
    }),
  );
  $("extra").innerHTML = out.notes.map((v) => "<p>" + esc(v) + "</p>").join("");
  if (s.domain === "physics.incline") playback(r, parent, s);
  else {
    const rows = out.rows;
    let top = "";
    if (s.domain === "hardware.memory") {
      top =
        '<h2>Memory layout checks</h2><div class="outcomes">' +
        s
          .devices!.map((d, i) => {
            const st = String(rows[i].status);
            const cls =
              st === "feasible"
                ? "status-ok"
                : st === "rejected"
                  ? "status-fail"
                  : "status-warn";
            return button(
              "source" + i,
              "<small>" +
                esc(d.model) +
                '</small><span class="' +
                cls +
                '">' +
                esc(st) +
                "</span>",
              "metric",
            );
          })
          .join("") +
        "</div>";
    }
    if (s.domain === "cloud.queue") {
      const scale = Math.max(0.001, ...rows.map((x) => Number(x["error %"])));
      top =
        "<h2>Request errors by scenario</h2><p>First paired seed · lower is better</p>" +
        rows
          .filter((x) => x.seed === s.seed)
          .map(
            (x) =>
              '<div class="bar"><span>' +
              esc(x.scenario) +
              '</span><meter aria-label="Error rate" min="0" max="' +
              scale +
              '" value="' +
              Number(x["error %"]) +
              '"></meter><b>' +
              fmt(x["error %"]) +
              "%</b></div>",
          )
          .join("");
    }
    $("view").innerHTML =
      '<div class="box">' +
      top +
      "<h2>Results</h2><small>Scroll horizontally for all fields</small>" +
      table(rows) +
      "</div>";
    if (s.domain === "hardware.memory")
      s.devices!.forEach((d, i) =>
        on("source" + i, () =>
          modal(
            "<h2>" +
              esc(d.model) +
              "</h2><p>" +
              esc(rows[i].reason) +
              "</p><h3>Submitted specification</h3><pre>" +
              pretty(d) +
              "</pre><h3>Original source</h3><pre>" +
              esc(
                s.sources?.find((x) => x.name === d.source)?.text || d.source,
              ) +
              "</pre>",
          ),
        ),
      );
  }
}
function playback(r: Run, parent: Run | null, s: Physics) {
  const rows = r.result.rows,
    other = parent?.result.rows,
    last = rows.length - 1;
  const change = s.interventions?.at(-1);
  let index = Math.min(last, Math.round(2 / s.step_s)),
    playing = false,
    frame = 0,
    zoom = 1;
  const tint = other ? "var(--gold)" : "var(--blue)";
  $("branch").innerHTML =
    '<h3>Fork at playback time</h3><p>Replay from start. Replace changes at and after this tick.</p><div class="fields">' +
    forces(change?.forces || s.baseline!) +
    '</div><div class="row section">' +
    button("smooth", "Remove friction") +
    button("fork", "Fork run", "primary") +
    "</div>";
  on("smooth", () => {
    value("mu_static").value = "0";
    value("mu_kinetic").value = "0";
    confirmToast("Friction set to zero", $("smooth"));
  });
  on("fork", () =>
    submit(
      "runs/" + r.id + "/fork",
      { change: { at_s: rows[index].t, forces: readForces() } },
      "fork",
    ),
  );
  $("view").innerHTML =
    '<div class="scene box"><div class="toolbar"><span class="meta-line">Independent lanes</span><div>' +
    button("zoom", "Zoom") +
    button("reset", "Reset view", "plain") +
    '</div></div><div id="lanes"></div><div class="row"><span class="blue">━ Baseline</span>' +
    (other ? '<span class="gold">┄ Fork · ' + change?.at_s + " s</span>" : "") +
    '</div></div><div class="dock">' +
    button("play", "Play", "primary") +
    button("rewind", "↶ 1 s") +
    '<input aria-label="Playback tick" type="range" min="0" max="' +
    last +
    '" id="tick"><output id="time"></output><select aria-label="Playback speed" id="rate"><option>0.5</option><option selected>1</option><option>2</option></select></div><div id="delta"></div><div class="box"><div class="toolbar"><h2>Motion over time</h2><select id="axis" aria-label="Chart metric"><option value="position_m">Distance · m</option><option value="speed_m_s">Speed · m/s</option></select></div><div id="graph"></div></div>';
  const max = (k: string) =>
    Math.max(
      0.01,
      ...rows.map((x) => +x[k]),
      ...(other || []).map((x) => +x[k]),
    );
  function graph() {
    const k = value("axis").value,
      peak = max(k);
    const pts = (data: RecordRow[]) =>
      data
        .map(
          (x, i) =>
            52 + (520 * i) / last + "," + (140 - (120 * Number(x[k])) / peak),
        )
        .join(" ");
    const line = (data: RecordRow[], color: string, dash = "") =>
      '<polyline fill="none" stroke="' +
      color +
      '" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round" stroke-dasharray="' +
      dash +
      '" points="' +
      pts(data) +
      '"/>';
    const areaColor = other ? "var(--blue)" : tint;
    const areaData = other || rows;
    $("graph").innerHTML =
      '<svg class="chart" role="img" aria-label="Synchronized trajectories. Values available in table." viewBox="0 0 600 172"><defs><linearGradient id="graphArea" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stop-color="' +
      areaColor +
      '" stop-opacity="0.22"/><stop offset="100%" stop-color="' +
      areaColor +
      '" stop-opacity="0"/></linearGradient></defs><path d="M52 12V140H572" stroke="var(--line)" fill="none"/><path d="M52 80H572M52 20H572" stroke="var(--line)" stroke-dasharray="3 4" fill="none"/><g fill="var(--sub)" font-size="12.5" font-family="var(--font-mono)"><text x="0" y="23">' +
      Number(peak.toPrecision(3)) +
      '</text><text x="45" y="162">0</text><text x="537" y="162">' +
      s.duration_s +
      " s</text></g>" +
      '<polygon fill="url(#graphArea)" points="52,140 ' +
      pts(areaData) +
      ' 572,140"/>' +
      (other ? line(other, "var(--blue)") : "") +
      line(rows, tint, other ? "6 4" : "") +
      '<path id="pointer" d="M0 14V140" stroke="var(--text)" stroke-dasharray="2 3"/></svg>';
    draw();
  }
  function syncFork() {
    const f =
      s.interventions?.filter((c) => c.at_s <= Number(rows[index].t)).at(-1)
        ?.forces || s.baseline!;
    for (const [k, v] of Object.entries(f)) value(k).value = String(v);
  }
  function draw() {
    const x = rows[index],
      a = (Number(x.angle_deg) * Math.PI) / 180;
    const scale = Math.min(
      530 / Math.max(0.01, Math.cos(a)),
      235 / Math.max(0.01, Math.sin(a)),
    );
    const length = s.length_m / zoom;
    const lanes = s.masses_kg!;
    function blocks(pos: number, color: string, outline: boolean) {
      return lanes
        .map(
          (mass, i) =>
            '<g transform="translate(' +
            scale * Math.min(pos / length, 1) +
            " " +
            i * 29 +
            ')"><rect x="-13" y="-23" width="32" height="22" rx="4" fill="' +
            (outline ? "var(--panel)" : color) +
            '" stroke="' +
            color +
            '"/><text x="3" y="-8" text-anchor="middle" font-size="12" fill="' +
            (outline ? color : "var(--on-blue)") +
            '">' +
            mass +
            "</text></g>",
        )
        .join("");
    }
    $("lanes").innerHTML =
      '<svg viewBox="0 0 680 ' +
      (305 + lanes.length * 29) +
      '" role="img" aria-label="Block positions in meters along ramp"><g transform="translate(' +
      (74 + lanes.length * 13) +
      " 45) rotate(" +
      x.angle_deg +
      ')">' +
      repeats(
        lanes.length,
        (i) =>
          '<path d="M0 ' +
          i * 29 +
          "h" +
          scale +
          '" stroke="var(--line-strong)" stroke-width="2"/>',
      ) +
      (other ? blocks(+other[index].position_m, "var(--blue)", true) : "") +
      blocks(+x.position_m, tint, false) +
      '</g><text x="15" y="' +
      (292 + lanes.length * 29) +
      '" fill="var(--sub)" font-size="14" font-family="var(--font-mono)">' +
      x.angle_deg +
      "° · " +
      fmt(length) +
      " m visible · masses in kg</text></svg>";
    $("time").textContent = Number(x.t).toFixed(2) + " s";
    value("tick").value = String(index);
    $("pointer").setAttribute(
      "transform",
      "translate(" + (52 + (520 * index) / last) + " 0)",
    );
    r.result.metrics.forEach(
      (v, i) =>
        ($("metric" + i).querySelector("span")!.textContent =
          fmt(x[v.name]) + " " + v.unit),
    );
    if (other) {
      const y = +other[index].position_m,
        d = +x.position_m - y;
      $("delta").innerHTML =
        "<p>Parent " +
        fmt(y) +
        " m · Fork " +
        fmt(x.position_m) +
        " m · Δ " +
        fmt(d) +
        " m (" +
        (y ? fmt((100 * d) / y) + "%" : "zero baseline") +
        ")</p>";
    }
  }
  function pause() {
    cancelAnimationFrame(frame);
    playing = false;
    $("play").textContent = "Play";
  }
  on("zoom", () => {
    zoom = 2;
    draw();
  });
  on("reset", () => {
    zoom = 1;
    draw();
  });
  on("play", () => {
    if (playing) {
      pause();
      return;
    }
    if (index === last) index = 0;
    playing = true;
    $("play").textContent = "Pause";
    let t = index * s.step_s,
      b = performance.now();
    function step(now: number) {
      if (document.hidden) {
        pause();
        return;
      }
      t += ((now - b) / 1000) * Number(value("rate").value);
      b = now;
      index = Math.min(last, Math.floor(t / s.step_s));
      draw();
      if (index === last) pause();
      else frame = requestAnimationFrame(step);
    }
    frame = requestAnimationFrame(step);
  });
  $("axis").onchange = graph;
  $("tick").oninput = () => {
    pause();
    index = +value("tick").value;
    syncFork();
    draw();
  };
  on("rewind", () => {
    pause();
    index = Math.min(last, Math.round(1 / s.step_s));
    syncFork();
    draw();
  });
  stop = pause;
  syncFork();
  graph();
  enter(".studio .toolbar, .studio .panels > *, .studio .metric");
}
async function settings() {
  const status = await api<{ speech: boolean; nim: boolean }>("providers");
  render(
    '<div class="wrap"><div class="toolbar"><h1>Settings</h1><a href="/knowledge">Knowledge graph →</a></div><section id="connections"></section><div class="grid"><section class="box"><h2>Local workspace</h2><p>Loopback only. The database retains your saved runs on this computer. Use Library to delete them. Clearing the draft removes browser inputs.</p>' +
      button("clear", "Clear draft") +
      '<h2 class="section">Appearance</h2>' +
      button("opaque", "Toggle transparency") +
      '</section><div class="box"><h2>Local speech · ' +
      (status.speech ? "installed" : "optional") +
      "</h2><p>Run uv sync --extra speech and uv run --extra speech python -m scripts.speech_setup, then start with --extra speech.</p><p>NVIDIA text assistant · " +
      (status.nim ? "configured" : "disabled") +
      "</p><h2>Installed engines</h2>" +
      engines
        .map((e) => "<p>" + esc(e.domain) + " · " + esc(e.calibration) + "</p>")
        .join("") +
      "</div></div></div>",
    "settings",
  );
  await (await import("./connections.js")).settingsPanel();
  on("clear", () => {
    localStorage.removeItem(draft);
    localStorage.removeItem(previousDraft);
    localStorage.removeItem("question");
    sources = [];
    void navigate("/workspace");
  });
  enter("#connections, .wrap > .grid > *");
  on("opaque", () => {
    const solid = document.body.classList.toggle("opaque");
    localStorage.setItem("opaque", String(solid));
    confirmToast(
      solid ? "Solid panels enabled" : "Glass panels enabled",
      $("opaque"),
    );
  });
}
function themeLabel() {
  $("theme").innerHTML = glyph(
    document.documentElement.dataset.theme === "light" ? "moon" : "sun",
  );
  $("theme").title =
    document.documentElement.dataset.theme === "light"
      ? "Dark mode"
      : "Light mode";
}
for (const k of [
  "home",
  "workspace",
  "canvas",
  "team",
  "knowledge",
  "library",
  "settings",
])
  $(k).insertAdjacentHTML("afterbegin", glyph(k));
const navEl = document.querySelector<HTMLElement>("header nav");
if (navEl) {
  const initialPage = document.body.dataset.page || "";
  if (
    [
      "home",
      "workspace",
      "canvas",
      "team",
      "knowledge",
      "library",
    ].includes(initialPage)
  ) {
    $(initialPage).classList.add("active");
    syncNavGlide(initialPage, true);
  }
  new ResizeObserver(() => {
    const active = navEl.querySelector<HTMLElement>("a.active");
    if (active) syncNavGlide(active.id, false);
  }).observe(navEl);
}
themeLabel();
document.body.classList.toggle(
  "opaque",
  localStorage.getItem("opaque") === "true",
);
function applyTheme() {
  const root = document.documentElement;
  root.dataset.theme = root.dataset.theme === "light" ? "dark" : "light";
  localStorage.setItem("theme", root.dataset.theme);
  document
    .querySelector('meta[name="theme-color"]')
    ?.setAttribute(
      "content",
      root.dataset.theme === "light" ? "#EAECF0" : "#090B0E",
    );
  themeLabel();
}
on("theme", () => {
  const doc = document as Document & {
    startViewTransition?: (cb: () => void) => {
      ready: Promise<void>;
      finished: Promise<void>;
    };
  };
  const reduced = matchMedia("(prefers-reduced-motion: reduce)").matches;
  if (!doc.startViewTransition || reduced) {
    applyTheme();
    return;
  }
  const rect = $("theme").getBoundingClientRect();
  const x = rect.left + rect.width / 2;
  const y = rect.top + rect.height / 2;
  const endRadius = Math.hypot(
    Math.max(x, innerWidth - x),
    Math.max(y, innerHeight - y),
  );
  const root = document.documentElement;
  root.classList.add("theme-ripple");
  const transition = doc.startViewTransition(applyTheme);
  transition.ready
    .then(() => {
      root.animate(
        {
          clipPath: [
            `circle(0px at ${x}px ${y}px)`,
            `circle(${endRadius}px at ${x}px ${y}px)`,
          ],
        },
        {
          duration: 520,
          easing: "cubic-bezier(0.22, 1, 0.36, 1)",
          pseudoElement: "::view-transition-new(root)",
        },
      );
    })
    .catch(() => {});
  transition.finished
    .finally(() => root.classList.remove("theme-ripple"))
    .catch(() => {});
});
window.addEventListener("pagehide", () => {
  stop();
  flushLeave();
});
let connectionCount = 0;
let bootReady: Promise<void> | undefined;

function routeInfo(pathname: string): [string, string] {
  if (pathname === "/") return ["home", "Experiment workspace"];
  if (pathname === "/workspace") return ["workspace", "Experiment workspace"];
  if (pathname === "/canvas") return ["canvas", "Experiment canvas"];
  if (pathname === "/team") return ["team", "Experiment desk"];
  if (pathname === "/knowledge") return ["knowledge", "Knowledge graph"];
  if (pathname === "/library") return ["library", "Experiment library"];
  if (pathname === "/settings") return ["settings", "Settings"];
  if (pathname === "/review") return ["review", "Review experiment"];
  if (pathname.startsWith("/studio/")) return ["studio", "Simulation studio"];
  return ["", "Trylabs"];
}

function initBoot() {
  if (!bootReady) {
    bootReady = (async () => {
      const status = api<{ keys: { state: string }[] }>("connections")
        .then(({ keys }) => {
          connectionCount = keys.length;
          if (keys.length)
            $("provider-count").textContent =
              "Local + " +
              keys.filter((k) => k.state === "Available").length +
              " API keys";
        })
        .catch(() => {});
      [engines, catalog] = await Promise.all([
        api<Manifest[]>("capabilities"),
        api<Model[]>("labs"),
      ]);
      await status;
    })();
  }
  return bootReady;
}

async function navigate(url: string) {
  const dest=new URL(url,location.origin);
  if(dest.origin!==location.origin) return;
  const previous=navEl?.querySelector("a.active");
  if (previous && navEl) {
    const a=previous.getBoundingClientRect(), b=navEl.getBoundingClientRect();
    try{sessionStorage.setItem("trylabs.navPrev",JSON.stringify({x:a.left-b.left,y:a.top-b.top,w:a.width,h:a.height,ts:Date.now()}))}catch{}
  }
  if (!matchMedia("(prefers-reduced-motion: reduce)").matches) {
    await main.animate([{opacity:1,transform:"none"},{opacity:0.15,transform:"translateY(-4px)"}],
      {duration:150,easing:"cubic-bezier(0.22, 1, 0.36, 1)",fill:"forwards"}).finished.catch(()=>{});
  }
  location.assign(dest.href);
}
window.addEventListener("pageshow",e=>{if(e.persisted)location.reload()});
async function boot(){
  const page=document.body.dataset.page;
  animateIncoming=performance.getEntriesByType("navigation").length>0 && !!document.referrer;
  await initBoot();
    switch (page) {
      case "knowledge":
        await (await import("./knowledge.js")).knowledge();
        break;
      case "team":
        await (await import("./team.js")).desk(catalog);
        break;
      case "canvas":
        await loadCanvas(catalog);
        break;
      case "home":
        await (await import("./home.js")).home();
        break;
      case "workspace":
        await workspace();
        break;
      case "library":
        await library();
        break;
      case "settings":
        await settings();
        break;
      case "review": {
        const v = localStorage.getItem(draft);
        if (!v) {
          render(
            '<section class="wrap"><h1>No draft</h1><a href="/workspace">Create an experiment</a></section>',
            "",
          );
          break;
        }
        const current = JSON.parse(v);
        if (current.domain === "lab.graph") {
          await navigate("/canvas");
          return;
        }
        renderReview(current);
        break;
      }
      case "studio":
        await loadStudio(location.pathname.split("/").at(-1)!);
        break;
    }
}

document.addEventListener("click", (e) => {
  if (
    e.defaultPrevented ||
    e.button !== 0 ||
    e.metaKey ||
    e.ctrlKey ||
    e.shiftKey ||
    e.altKey
  )
    return;
  const link = (e.target as Element | null)?.closest<HTMLAnchorElement>(
    "a[href]",
  );
  if (
    !link ||
    link.target ||
    link.hasAttribute("download") ||
    link.origin !== location.origin
  )
    return;
  if (
    link.pathname.startsWith("/api/") ||
    link.pathname.startsWith("/build/") ||
    link.pathname.startsWith("/static/")
  )
    return;
  if (link.hash || !routeInfo(link.pathname)[0]) return;
  e.preventDefault();
  if (link.pathname + link.search === location.pathname + location.search)
    return;
  void navigate(link.pathname + link.search);
});

boot().catch(error);

export {
  $,
  esc,
  api,
  button,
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
  getRun,
  review,
  value,
  type Run,
  type Spec,
};

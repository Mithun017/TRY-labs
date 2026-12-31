import { connect } from "./media.js";
import { arrow, cover, orbit, repeats, icon } from "./art.js";
import type { components } from "./api";
type Physics = components["schemas"]["Incline"];
type Forces = components["schemas"]["Forces"];
type Source = components["schemas"]["Source"];
type Hardware = components["schemas"]["Hardware"];
type Cloud = components["schemas"]["Cloud"];
type Spec =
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
    ? Number(x.toFixed(4)).toLocaleString("en-US", { maximumFractionDigits: 4 })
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
function render(html: string, active = "") {
  stop();
  stop = () => {};
  generation++;
  dialog.close();
  main.innerHTML = html;
  main.focus();
  window.scrollTo(0, 0);
  for (const k of ["library", "home", "settings"])
    $(k).classList.toggle("active", k === active);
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
    throw Error([p.field, p.message].filter(Boolean).join(" · "));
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
async function home() {
  const g = generation;
  await refresh();
  if (g !== generation) return;
  render(
    '<div class="wrap"><div class="hero">' +
      orbit +
      '<div class="kicker">Counterfactual simulation studio</div><h1>Experiment workspace</h1><p>Describe a change, verify the inputs and compare outcomes.</p></div><section class="glass composer"><textarea id="question" aria-label="Experiment question" placeholder="What if I halve gravity on a ramp with three blocks?"></textarea><div class="row" id="chips"></div><div class="toolbar"><div class="row">' +
      button(
        "attach",
        icon(
          "M20 12 11 21a6 6 0 0 1-8-8L14 2a4 4 0 0 1 6 6L9 19a2 2 0 0 1-3-3L16 6",
        ) + " Attach",
      ) +
      button(
        "voice",
        icon(
          "M9 5a3 3 0 0 1 6 0v7a3 3 0 0 1-6 0zM5 11a7 7 0 0 0 14 0M12 18v4M8 22h8",
        ) + " Voice",
      ) +
      "</div>" +
      button("compile", "Review experiment " + arrow, "primary") +
      '</div><input id="files" type="file" hidden multiple accept=".png,.json,.txt,.csv,audio/*"></section><div class="toolbar section"><h2>Reference experiments</h2>' +
      (localStorage.getItem(draft)
        ? button("resume", "Resume draft")
        : "<small>Editable examples</small>") +
      '</div><div class="examples">' +
      engines
        .map(
          (m, i) =>
            '<button class="example" id="example' +
            i +
            '">' +
            cover(i) +
            '<div><span class="kicker">' +
            labels[i][1] +
            "</span><strong>" +
            labels[i][0] +
            ' <span class="right">↗</span></strong><small>' +
            labels[i][2] +
            "</small></div></button>",
        )
        .join("") +
      '</div><div class="toolbar section"><h2>Recent runs</h2>' +
      button("all", "View library →", "plain") +
      '</div><section id="list"></section></div>',
    "home",
  );
  const q = $<HTMLTextAreaElement>("question");
  q.value = localStorage.getItem("question") || "";
  q.oninput = () => localStorage.setItem("question", q.value);
  on("compile", async () => {
    const n = generation;
    const s = await api<Spec>("experiments/compile", {
      question: q.value,
      sources,
    });
    if (n === generation) review(s);
  });
  on("attach", () => $("files").click());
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
            )
              q.value = r.text;
          }
        });
      }
    })
    .catch(error);
  connect(sources, (data) => review(data as Spec).catch(error), error);
  if ($("resume"))
    on("resume", () => review(JSON.parse(localStorage.getItem(draft)!)));
  on("all", () => location.assign("/library"));
  engines.forEach((m, i) =>
    on("example" + i, () => review(structuredClone(m.defaults))),
  );
  list(entries.filter((e) => !e.archived).slice(0, 3), false);
}
function list(rows: Entry[], full: boolean) {
  $("list").innerHTML =
    rows
      .map(
        (r, i) =>
          '<div class="item">' +
          button("open" + i, esc(r.name), "plain") +
          "<small>" +
          esc(r.domain) +
          " · " +
          esc(r.state) +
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
    async function edit(name: string, archived: boolean) {
      await api(path, { name, version: r.version, archived }, "PATCH");
      await library();
    }
    on("rename" + i, () => {
      const name = prompt("Experiment name", r.name);
      if (name) return edit(name, !!r.archived);
    });
    on("copy" + i, async () => review((await getRun(r.id)).spec));
    on("arc" + i, () => edit(r.name, !r.archived));
    on("del" + i, async () => {
      if (
        confirm(
          "Delete this run and its evidence? Child snapshots will remain.",
        )
      ) {
        await api(path, undefined, "DELETE");
        await library();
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
  location.assign("/review");
}
function renderReview(s: Spec) {
  const m = engine(s);
  let fields = "",
    read = () => {};
  if (s.domain === "urban.roads" || s.domain === "network.links") {
    fields =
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
    '<div class="wrap"><div class="kicker">' +
      esc(s.engine) +
      " · local parser</div><h1>Review experiment</h1><p>" +
      esc(s.question || "Editable synthetic example") +
      '</p><div class="grid"><section class="box">' +
      field("name", "Experiment name", labels[engines.indexOf(m)][0], "text") +
      '<h2 class="section">Conditions</h2><div class="fields" id="fields">' +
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
  $("fields").oninput = () => {
    read();
    saveDraft(s);
    value("raw").value = JSON.stringify(s, null, 2);
  };
  on("apply", () => review(JSON.parse(value("raw").value)));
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
  location.assign("/studio/" + encodeURIComponent(id));
}
async function loadStudio(id: string) {
  render(
    '<section class="busy"><div class="kicker">Local CPU · run history</div><h1 id="status">Opening run…</h1><div aria-live="polite" id="events"></div>' +
      button("cancel", "Cancel run") +
      button("retry", "Reconnect") +
      "</section>",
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
        esc(e.created) +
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
  const s = r.spec,
    m = engine(s),
    out = r.result;
  render(
    '<div class="studio"><div class="toolbar"><div><div class="kicker">Saved · ' +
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
  on("json", () => download("experiment.json", JSON.stringify(s, null, 2)));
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
          .devices!.map((d, i) =>
            button(
              "source" + i,
              "<small>" + esc(d.model) + "</small>" + esc(rows[i].status),
              "metric",
            ),
          )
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
  const tint = other ? "#ffbd74" : "#72e5fa";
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
  });
  on("fork", () =>
    submit(
      "runs/" + r.id + "/fork",
      { change: { at_s: rows[index].t, forces: readForces() } },
      "fork",
    ),
  );
  $("view").innerHTML =
    '<div class="scene box"><div class="toolbar"><span class="kicker">Independent lanes</span><div>' +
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
    const line = (data: RecordRow[], color: string, dash = "") =>
      '<polyline fill="none" stroke="' +
      color +
      '" stroke-width="2.6" stroke-dasharray="' +
      dash +
      '" points="' +
      data
        .map(
          (x, i) =>
            52 + (520 * i) / last + "," + (140 - (120 * Number(x[k])) / peak),
        )
        .join(" ") +
      '"/>';
    $("graph").innerHTML =
      '<svg class="chart" role="img" aria-label="Synchronized trajectories. Values available in table." viewBox="0 0 600 172"><path d="M52 12V140H572M52 80H572M52 20H572" stroke="#35485c" fill="none"/><g fill="#bbcddd" font-size="13"><text x="0" y="23">' +
      Number(peak.toPrecision(3)) +
      '</text><text x="45" y="162">0</text><text x="537" y="162">' +
      s.duration_s +
      " s</text></g>" +
      (other ? line(other, "#72e5fa") : "") +
      line(rows, tint, other ? "6 4" : "") +
      '<path id="pointer" d="M0 14V140" stroke="#ffffff"/></svg>';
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
            (outline ? "#0b1521" : color) +
            '" stroke="' +
            color +
            '"/><text x="3" y="-8" text-anchor="middle" font-size="12" fill="' +
            (outline ? color : "#081321") +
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
          '" stroke="#607c91" stroke-width="2"/>',
      ) +
      (other ? blocks(+other[index].position_m, "#72e5fa", true) : "") +
      blocks(+x.position_m, tint, false) +
      '</g><text x="15" y="' +
      (292 + lanes.length * 29) +
      '" fill="#acbfd3" font-size="15">' +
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
}
async function settings() {
  const status = await api<{ speech: boolean; nim: boolean }>("providers");
  render(
    '<div class="wrap"><h1>Settings</h1><div class="grid"><section class="box"><h2>Local workspace</h2><p>Loopback only. The database retains your saved runs on this computer. Use Library to delete them. Clearing the draft removes browser inputs.</p>' +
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
  on("clear", () => {
    localStorage.removeItem(draft);
    localStorage.removeItem(previousDraft);
    localStorage.removeItem("question");
    sources = [];
    location.assign("/");
  });
  on("opaque", () =>
    localStorage.setItem(
      "opaque",
      String(document.body.classList.toggle("opaque")),
    ),
  );
}
function themeLabel() {
  $("theme").textContent =
    document.documentElement.dataset.theme === "light"
      ? "Dark mode"
      : "Light mode";
}
themeLabel();
document.body.classList.toggle(
  "opaque",
  localStorage.getItem("opaque") === "true",
);
on("theme", () => {
  const root = document.documentElement;
  root.dataset.theme = root.dataset.theme === "light" ? "dark" : "light";
  localStorage.setItem("theme", root.dataset.theme);
  themeLabel();
});
window.addEventListener("pagehide", () => stop());
async function boot() {
  engines = await api<Manifest[]>("capabilities");
  switch (document.body.dataset.page) {
    case "workspace":
      return home();
    case "library":
      return library();
    case "settings":
      return settings();
    case "review": {
      const v = localStorage.getItem(draft);
      if (!v) {
        render(
          '<section class="wrap"><h1>No draft</h1><a href="/">Create an experiment</a></section>',
        );
        return;
      }
      return renderReview(JSON.parse(v));
    }
    case "studio":
      return loadStudio(location.pathname.split("/").at(-1)!);
  }
}
boot().catch(error);

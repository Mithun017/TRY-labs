import {
  $,
  api,
  render,
  esc,
  fmt,
  on,
  error,
  download,
  draft,
  modal,
} from "./main.js";
import { connect } from "./media.js";
import { glyph, enter, confirmToast, onLeave } from "./visual.js";
import { type Graph, type Model, makeGraph } from "./canvas.js";
import type { components } from "./api";
type Member = {
  name: string;
  parent: number;
  enabled: boolean;
  kind: string;
  x: number;
  y: number;
  active: boolean;
  folded: boolean;
};
type Order = {
  node: number;
  who: number;
  job: string;
  state: string;
  unit: string;
  deps: number;
  attempt: number;
  calls: number;
  started: number;
  ended: number;
  origin: number;
  x: number;
  y: number;
};
type State = {
  rev: number;
  team: Member[];
  orders: Order[];
  current: number;
  run: number;
  parent: number;
  intent: string;
  status: string;
  gas: boolean;
  verified: boolean;
  reason: string;
  decision: string;
  digest: string;
  proposal: string;
  note: string;
  expires: number;
  facts: number[];
  values: number[];
  check: number[];
  series: number[];
  limit: number;
  hierarchy: number;
};
type Snapshot = {
  state: State;
  spec: Graph;
  question: string;
  artifacts: Record<string, unknown>;
};
type Entry = {
  seq: number;
  stamp: number;
  elapsed: number;
  run: number;
  active: number;
  action: string;
  status: string;
  question: string;
  reason: string;
};
export type Data = { health: string; snapshot: Snapshot; events: Entry[] };
const unit = ["Pa", "Pa", "K", "N", "N", "%"];
const measurement = [
  "Initial pressure",
  "Final pressure",
  "Target temperature",
  "Initial force",
  "Gas-side force",
  "Pressure change",
];
const demo =
  "Heat one mole of ideal gas in 10 L from 300 K to 450 K. Find force on a locked piston of 0.01 m² and the 300 kPa crossing.";
const val = (id: string) => ($(id) as HTMLInputElement).value;
const raw = (obj: unknown) => `<pre>${esc(JSON.stringify(obj, null, 2))}</pre>`;
const time = (n: number) => new Date(n).toLocaleTimeString();

export async function desk(models: Model[]) {
  let data = await api<Data>("team"),
    sn = data.snapshot,
    s = sn.state,
    events = data.events;
  let at = 0,
    view = s.orders.length ? "work" : "tree",
    chosen = 0,
    focus = 1,
    side = "thread",
    filter = "",
    ticket = 0;
  let undo: { member: number; boss: number } | null = null,
    compare: Snapshot | null = null;
  const sources: components["schemas"]["Source"][] = [];
  render(
    `<section id="labdesk">
 <div class="toolbar td-banner"><div class="row"><h1>Experiment desk</h1><a href="/knowledge" class="textlink">Knowledge graph →</a></div><div class="row" id="live"></div></div>
 <div class="deskbody">
 <div class="td-left">
 <div class="toolbar td-tools"><div class="row" id="td-views"></div><input type="search" id="td-find" placeholder="Find a specialist" aria-label="Find a specialist"></div>
 <div class="td-stage" tabindex="0" aria-label="Team map" id="td-stage"></div>
 <div id="td-time"></div>
 </div>
 <aside>
 <div class="row" id="td-tabs"></div>
 <div id="td-info"></div>
 <div id="td-input">
 <textarea id="question" maxlength="1800" rows="2" aria-label="Investigation" placeholder="Ask your team a question or type / for commands"></textarea>
 <div id="chips" class="row"></div><div class="toolbar"><div class="row"><button id="attach">${glyph("attach")} Attach</button><button id="voice" title="Dictate">${glyph("voice")} Voice</button><button id="capture" title="Take photo" aria-label="Camera">Camera</button><button id="use-draft">Canvas draft</button></div><button id="compile" class="primary" data-idle="Run team">Run team</button></div>
 <input id="files" type="file" hidden multiple accept=".png,.jpg,.jpeg,.pdf,.json,.txt,.csv,audio/*,video/mp4,video/webm"><input id="photo" type="file" hidden capture="environment" accept="image/*"></div>
 </aside>
 </div></section>`,
    "team",
  );
  const question = $("question") as HTMLTextAreaElement;
  const stage = $("td-stage");
  const btn = (action: string, label: string, active = false) =>
    `<button data-act="${esc(action)}" class="${active ? "selected" : ""}">${esc(label)}</button>`;
  const title = (id: number) => s.team[id - 1]?.name || "Unknown";
  const jump = (id: number) => load(id);
  let fit = false;
  function tabs() {
    $("td-views").innerHTML = [
      ["work", "Live work"],
      ["tree", "Hierarchy"],
      ["directory", "Directory"],
    ]
      .map(([k, v]) => btn("view:" + k, v, view === k))
      .join("");
    if (view !== "directory")
      $("td-views").insertAdjacentHTML(
        "beforeend",
        btn("fit", fit ? "100%" : "Fit", fit),
      );
    $("td-tabs").innerHTML = ["thread", "details", "results", "notebook"]
      .map((k) => btn("side:" + k, k[0].toUpperCase() + k.slice(1), side === k))
      .join("");
  }
  function graph() {
    const work = view === "work";
    if (!s.team.length) {
      stage.innerHTML =
        "<p>Team engine offline. Rebuild the local image, then reconnect.</p>";
      return;
    }
    if (view === "directory") {
      stage.innerHTML = `<table><thead><tr><th>Specialist</th><th>Reports to</th><th>Local access</th><th>Assignment</th></tr></thead><tbody>${s.team
        .map((m, i) =>
          m.active && m.name.toLowerCase().includes(filter)
            ? `<tr><td>${btn("member:" + (i + 1), m.name)}</td><td>${esc(m.parent ? title(m.parent) : "Workspace owner")}</td><td>${m.enabled ? esc(m.kind) : "Revoked"}</td><td>${esc(
                s.orders
                  .filter((a) => a.who === i + 1)
                  .map((a) => a.job + " · " + a.state)
                  .join(", ") || "Idle",
              )}</td></tr>`
            : "",
        )
        .join("")}</tbody></table>`;
      return;
    }
    if (work && !s.orders.length) {
      stage.innerHTML = `<div class="td-empty"><h2>Start with a question</h2>${btn("example", "Try the locked piston")}</div>`;
      return;
    }
    let nodes = "",
      lines = "",
      w = 0,
      h = 0;
    const path = (
      a: { x: number; y: number },
      b: { x: number; y: number },
      i: number,
      j: number,
    ) => {
      const x = a.x + 188,
        y = a.y + 29,
        t = b.x,
        u = b.y + 29,
        c = (x + t) / 2;
      const bypass = work && t - x > 80;
      const lane = y === u ? y - 58 : y;
      const route = bypass
        ? `M ${x} ${y} Q ${x + 18} ${y} ${x + 18} ${lane} H ${t - 20} Q ${t - 18} ${u} ${t} ${u}`
        : `M ${x} ${y} C ${c} ${y} ${c} ${u} ${t} ${u}`;
      lines += `<path d="${route}" ${work ? 'marker-end="url(#arrowhead)"' : ""}/>`;
      if (work)
        nodes += `<button class="td-edge" style="left:${c - 16}px;top:${(bypass ? lane : (y + u) / 2) - 11}px" data-act="edge:${i}:${j}" title="Inspect handoff">${esc(s.orders[i].unit.slice(0, 5) || "↗")}</button>`;
    };
    const node = (
      x: number,
      y: number,
      id: string,
      name: string,
      sub: string,
      selected: boolean,
    ) => {
      w = Math.max(w, x + 193);
      h = Math.max(h, y + 70);
      nodes += `<button class="td-node ${selected ? "picked" : ""} ${filter && !name.toLowerCase().includes(filter) ? "dim" : ""}" style="left:${x}px;top:${y}px" data-act="${id}"><b>${esc(name)}</b><small>${esc(sub)}</small></button>`;
    };
    if (work)
      s.orders.forEach((a, i) => {
        s.orders.forEach((b, j) => {
          if (a.deps & (1 << j)) path(b, a, j, i);
        });
        node(
          a.x,
          a.y,
          "order:" + i,
          title(a.who),
          a.job + " · " + a.state,
          i === chosen,
        );
      });
    else
      s.team.forEach((m, i) => {
        if (!m.active) return;
        let p = m.parent;
        while (p) {
          const a = s.team[p - 1];
          if (a.folded && !filter) return;
          p = a.parent;
        }
        if (m.parent) path(s.team[m.parent - 1], m, i, m.parent - 1);
        const children = s.team.filter(
          (a) => a.active && a.parent === i + 1,
        ).length;
        node(
          m.x,
          m.y,
          "member:" + (i + 1),
          m.name,
          !m.enabled
            ? "Revoked"
            : children
              ? (m.folded ? "Expand " : "Collapse ") + children + " reports"
              : m.kind,
          i + 1 === focus,
        );
      });
    stage.innerHTML = `<div class="td-legend">${work ? "Dashed arrows carry results · select a unit to inspect" : "Solid lines show reporting · select a lead to expand"}</div><div id="td-map" class="${work ? "work" : ""}" style="width:${w}px;height:${h}px"><svg width="${w}" height="${h}" aria-hidden="true"><defs><marker id="arrowhead" markerWidth="7" markerHeight="7" refX="6" refY="3" orient="auto"><polygon points="0 0,6 3,0 6" fill="var(--accent)"/></marker></defs>${lines}</svg>${nodes}</div>`;
    if (fit)
      $("td-map").style.setProperty(
        "zoom",
        String(
          Math.min(
            1,
            (stage.clientWidth - 42) / w,
            (stage.clientHeight - 110) / h,
          ),
        ),
      );
  }
  function results() {
    if (!s.orders.length)
      return "<p>Run an investigation to compare measurements.</p>";
    if (!s.gas)
      return `<h2>Model outputs</h2><p>Local models · independent checks unavailable</p>${raw(sn.artifacts)}`;
    if (!s.verified) return `<p>${esc(s.status)} · ${esc(s.reason)}</p>`;
    const lo = Math.min(...s.series),
      hi = Math.max(...s.series);
    return `<h2>${fmt(s.values[1] / 1000)} kPa</h2><p>Absolute pressure at ${fmt(s.facts[3])} K</p>
  <svg class="td-plot" viewBox="0 0 300 94" role="img" aria-label="Absolute pressure by temperature"><path d="M5 4V88H295" stroke="var(--line-strong)" fill="none"/><polyline points="${s.series.map((v, i) => `${5 + (290 * i) / 30},${84 - (78 * (v - lo)) / (hi - lo || 1)}`).join(" ")}" stroke="var(--accent)" stroke-width="2" fill="none"/></svg>
  <p>${esc(s.reason)}. The piston is locked. The forces below act on the gas side.</p>
  <div class="td-readings">${s.values.map((v, i) => `<div><small>${measurement[i]}</small><strong>${fmt(v)} ${unit[i]}</strong>${compare ? `<small>Change ${fmt(v - compare.state.values[i])} ${unit[i]}</small>` : ""}</div>`).join("")}</div>
  <details><summary>Formulas and independent checks</summary><p>P = nRT/V · F = PA · T = PV/(nR)</p><p>Ideal gas at fixed volume. R = 8.314462618 J/(mol K). Absolute tolerance 10⁻⁶ plus relative tolerance 10⁻⁸.</p>${s.check.map((v, i) => `<p>${measurement[i]} · ${v} ${unit[i]}<br>Absolute error ${Math.abs(s.values[i] - v)} · passed</p>`).join("")}</details>
  <label>Compare with<select id="td-compare"><option value="0">No comparison</option>${finished()
    .map(
      (e) =>
        `<option value="${e.seq}" ${compare?.state.rev === e.seq ? "selected" : ""}>Run ${e.run} · ${time(e.stamp)}</option>`,
    )
    .join("")}</select></label>
  <div class="row">${!at ? btn("area", "Double only area") + btn("volume", "Double volume") + btn("review", "Ask another specialist") : ""}</div>`;
  }
  function finished() {
    return events.filter(
      (e) => e.action === "dispatch" && e.status === "completed",
    );
  }
  function exchange(i: number) {
    if (!s.gas) return sn.artifacts[sn.spec.nodes[s.orders[i].node]?.id];
    const [volumeL, moles, startK, endK, areaM2, targetKPa] = s.facts;
    const [p1, p2, k, f1, f2] = s.values;
    const constants = { volumeL, moles, startK, endK };
    return [
      { inputs: constants, pressurePa: s.series },
      { inputs: { volumeL, moles, targetKPa }, temperatureK: k },
      { inputs: { pressurePa: [p1, p2], areaM2 }, gasSideForceN: [f1, f2] },
      { reference: s.check, observed: s.values, units: unit },
      {
        verified: s.verified,
        measurements: s.verified ? s.values : [],
        units: unit,
      },
    ][i];
  }
  function panel() {
    const m = s.team[focus - 1],
      a = s.orders[chosen];
    let html = "";
    if (side === "results") html = results();
    if (side === "details" && m) {
      const caps = models.filter((x) => x.subject === m.name);
      html = `<h2>${esc(m.name)}</h2><p>${esc(m.kind)} · ${m.enabled ? "Local access" : "Access revoked"}</p>
   ${view === "work" && a ? `<h3>${esc(a.job)}</h3><p>${esc(a.state)} · attempt ${a.attempt} · ${a.calls} calls</p><p>${a.origin ? "Reused from run " + a.origin : a.ended ? "Elapsed " + (a.ended - a.started) + " ms" : "Awaiting completion"}</p><p>${esc(s.reason)}</p>${raw(exchange(chosen) ?? "Waiting for inputs")}` : ""}
   ${caps.map((x) => btn("model:" + x.id, x.name)).join(" ")}
   ${
     at
       ? ""
       : `<h3>Reports to</h3><select id="td-parent" aria-label="Manager">${s.team.map((v, i) => (v.active && i + 1 !== focus ? `<option value="${i + 1}" ${m.parent === i + 1 ? "selected" : ""}>${esc(v.name)}</option>` : "")).join("")}</select>
   <div class="row">${m.parent ? btn("move", "Reassign") : ""}${undo ? btn("undo", "Undo") : ""}${s.team.some((x) => x.parent === focus) ? btn("fold", m.folded ? "Show reports" : "Collapse") : ""}${btn("grant", m.enabled ? "Revoke access" : "Allow access") + (focus <= 8 && m.parent ? btn("transfer", "Make director") : "")}</div>`
   }
   <p>Moving a specialist does not change tool access or past results.</p>`;
    }
    if (side === "thread") {
      html = `<h2>${sn.question ? esc(sn.question) : "What will you test?"}</h2>${!s.run ? `<p>Describe an experiment or bring a connected canvas. Only the specialists your question needs will receive work.</p>${btn("example", "Gas and locked piston")}${btn("queue", "Cloud queue and network") + btn("laptops", "Four laptops and AI memory")}<p>Use /agents to find a model or @Physics to request a specialist.</p>` : `<p>${esc(s.reason)}</p>${s.orders.map((a, i) => `<button class="td-msg" data-act="order:${i}"><b>${esc(title(a.who))}</b><span>${esc(a.job)} · ${esc(a.state)}</span><small>${esc(a.unit)} ${a.origin ? "from run " + a.origin : ""}</small></button>`).join("")}${btn("side:results", "Inspect results")}`}
    ${!at ? `<details><summary>Run budget · ${s.limit} orders</summary><input id="td-budget" aria-label="Order limit" type="range" min="1" max="16" value="${s.limit}">${btn("budget", "Apply limit")}</details>` : ""}
    <h3>Investigations</h3>${finished()
      .slice()
      .reverse()
      .map((e) => btn("jump:" + e.seq, "Run " + e.run + " · " + time(e.stamp)))
      .join("")}`;
    }
    if (side === "notebook")
      html = `<h2>Lab notebook</h2><p>${esc(s.note || "No approved note yet.")}</p>${!at && s.run ? `<textarea id="td-note" maxlength="1000" placeholder="Propose an observation" aria-label="Proposed note">${esc(s.note)}</textarea>${btn("propose", "Propose change")}` : ""}
  ${s.decision ? `<h3>${esc(s.decision)}</h3><p>Owner to run ${s.run} notebook</p><del>${esc(s.note)}</del><p>${esc(s.proposal)}</p><small>${esc(s.digest)} · expires ${time(s.expires)}</small>${s.decision === "pending" && !at ? btn("approve", "Approve") + btn("reject", "Reject") : ""}` : ""}
  <h3>Inputs and sources</h3><input id="td-search" type="search" placeholder="Find a fact or source" aria-label="Search notebook"><pre id="td-source"></pre>`;
    $("td-info").innerHTML =
      html +
      `<div class="row td-foot">${s.run ? btn("export", "Export report") + btn("rerun", "Rerun") + (at && s.verified ? btn("forkArea", "Fork area") + btn("forkVolume", "Fork volume") : "") : ""}</div>`;
    if ($("td-search")) {
      const rows = JSON.stringify(
        { note: s.note, spec: sn.spec, observations: sn.artifacts },
        null,
        2,
      ).split("\n");
      const search = () => {
        $("td-source").textContent =
          rows
            .filter((r) =>
              r.toLowerCase().includes(val("td-search").toLowerCase()),
            )
            .join("\n") || "No matches";
      };
      $("td-search").oninput = search;
      search();
    }
    if ($("td-compare"))
      $("td-compare").onchange = async () => {
        const n = +val("td-compare");
        compare = n ? (await api<Data>("team?at=" + n)).snapshot : null;
        if (!compare?.state.verified) compare = null;
        panel();
      };
  }

  function draw() {
    $("live").innerHTML =
      `<small>${at ? "Replay · " + at : data.health === "ready" ? "Blood · " + (s.status || "ready") : "Offline · history only"}</small>${at ? btn("back", "Back to live") : btn("refresh", "Refresh")}${!at && (s.intent || s.status === "needs_input") ? btn("cancel", "Cancel") + (s.status === "needs_input" ? btn("clarify", "Confirm inputs") : ["accept", "progress", "finish", "adapter"].includes(s.intent) ? btn("pause", "Pause") : "") : ""}${!at && ["expired", "failed", "partial"].includes(s.status) ? btn("retry", "Retry") : ""}`;
    $("td-input").hidden = !!at;
    tabs();
    graph();
    panel();
    $("td-time").innerHTML = events.length
      ? `<div class="toolbar"><label for="td-scrub">Timeline · ${at || s.rev} / ${events.length}</label><small>${esc(events[(at || s.rev) - 1]?.action)}</small></div><input type="range" id="td-scrub" min="1" max="${events.length}" value="${at || s.rev}"><div class="td-steps">${events
          .filter((e) => e.run === s.run)
          .map((e) =>
            btn("jump:" + e.seq, e.seq + " " + e.action, at === e.seq),
          )
          .join("")}</div>`
      : "";
    if (at) {
      const entry = events[at - 1];
      if (entry)
        $("td-time").insertAdjacentHTML(
          "afterbegin",
          `<p>Recorded ${time(entry.stamp)} · ${esc(entry.action)} · ${esc(s.orders[entry.active]?.job ?? "Workspace")} · ${fmt(entry.elapsed)} ms</p>`,
        );
    }
    const steps = $("td-time").querySelector<HTMLElement>(".td-steps");
    if (steps)
      steps.scrollLeft = at
        ? (steps.querySelector<HTMLElement>(".selected")?.offsetLeft || 0) -
          steps.offsetLeft
        : steps.scrollWidth;
    if ($("td-scrub"))
      $("td-scrub").onchange = () => jump(+val("td-scrub")).catch(error);
  }
  async function load(n = 0) {
    const key = ++ticket;
    const next = await api<Data>("team" + (n ? "?at=" + n : ""));
    if (key !== ticket) return;
    data = next;
    at = n;
    sn = data.snapshot;
    s = sn.state;
    if (!n) events = data.events;
    if (
      s.orders.length &&
      s.status === "completed" &&
      side === "thread" &&
      view === "work" &&
      !n
    )
      side = "results";
    draw();
    if (!at && s.intent && data.health === "ready")
      setTimeout(() => {
        if (ticket === key) load().catch(error);
      }, 150);
  }
  async function send(type: string, args: Record<string, unknown> = {}) {
    if (at) throw Error("Return to live before making changes.");
    if (data.health !== "ready")
      throw Error("Team offline. Reconnect or open Canvas.");
    ++ticket;
    try {
      await api("team", {
        type,
        command_id: crypto.randomUUID(),
        expected_revision: s.rev,
        ...args,
      });
    } catch (e) {
      await load();
      throw e;
    }
    if (["submit", "area", "volume", "retry"].includes(type)) {
      view = "work";
      side = "thread";
      chosen = 0;
      compare = null;
      filter = "";
      ($("td-find") as HTMLInputElement).value = "";
    }
    await load();
  }
  async function submit(spec?: Graph): Promise<void> {
    let body = question.value.trim();
    if (body.startsWith("/ask ")) body = body.slice(5);
    if (!spec && body.startsWith("/")) {
      const cmd = body.slice(1).split(" ")[0];
      if (cmd === "agents") return act("view:directory");
      if (cmd === "status") return act("side:thread");
      if (cmd === "review") return act("review");
      if (cmd === "compare") return act("side:results");
      if (cmd === "replay" && s.rev) return jump(s.rev);
      return modal(
        "<h2>Team commands</h2><p>/agents · /status · /ask question · /review · /compare · /replay</p>",
      );
    }
    if (
      !spec &&
      s.verified &&
      /^double (only )?(the )?(area|volume)[.!]?$/i.test(body)
    )
      return act(body.toLowerCase().includes("area") ? "area" : "volume");
    if (!spec && sources.length)
      spec = await api<Graph>("experiments/compile", {
        question: body,
        sources,
      });
    if (spec && spec.domain !== "lab.graph")
      throw Error("Open this specialist study in Workspace.");
    await send("submit", { body: spec ? spec.question : body, spec });
    question.value = "";
    sources.length = 0;
    $("chips").replaceChildren();
  }
  async function act(action: string): Promise<void> {
    const [op, v, t] = action.split(":"),
      i = +v;
    const m = s.team[focus - 1];
    if (op === "back" || op === "refresh") return load();
    if (op === "jump") return jump(i);
    if (op === "fit") fit = !fit;
    if (op === "view") {
      view = v;
      stage.scrollTo(0, 0);
    }
    if (op === "side") {
      side = v;
      $("td-info").scrollTop = 0;
    }
    if (op === "example" || op === "queue") {
      question.value = op === "queue" ? "Queue and network" : demo;
      question.focus();
      return;
    }
    if (op === "laptops") {
      question.value = "Four laptops and AI memory";
      question.focus();
      return;
    }
    if (op === "pause") return send("pause");
    if (op === "clarify") return send("clarify", { body: "confirmed" });
    if (op === "budget") {
      await send("budget", { index: +val("td-budget") });
      confirmToast("Order limit updated");
      return;
    }
    if (op === "transfer") {
      await send("transfer", { member: focus });
      confirmToast("Director updated");
      return;
    }
    if (op === "member") {
      focus = i;
      side = "details";
      if (!at && view === "tree" && s.team.some((x) => x.parent === i))
        return send("fold", { member: i });
    }
    if (op === "order") {
      chosen = i;
      focus = s.orders[i].who;
      view = "work";
      side = "details";
    }
    if (op === "edge") {
      const a = s.orders[i],
        b = s.orders[+t];
      return modal(
        `<h2>${esc(title(a.who))} → ${esc(title(b.who))}</h2><p>${esc(a.job)} · ${esc(a.unit)} · revision ${a.origin || s.run}</p><p>${esc(b.state)} · ${b.started ? "Accepted " + time(b.started) : "Awaiting acceptance"}</p>${raw(exchange(i) ?? "Waiting for inputs")}`,
      );
    }
    if (op === "model") {
      const x = models.find((k) => k.id === v)!;
      return submit(makeGraph(x));
    }
    if (op === "move") {
      const old = { member: focus, boss: m.parent };
      await send("reparent", { member: focus, boss: +val("td-parent") });
      undo = old;
      confirmToast("Reporting updated");
    }
    if (op === "undo" && undo) {
      await send("reparent", undo);
      undo = null;
      confirmToast("Change undone");
    }
    if (op === "fold" || op === "grant") return send(op, { member: focus });
    if (op === "propose") {
      await send(op, { body: val("td-note") });
      confirmToast("Observation proposed");
      return;
    }
    if (op === "approve" || op === "reject") {
      await send(op, { digest: s.digest });
      confirmToast(op === "approve" ? "Observation approved" : "Proposal rejected");
      return;
    }
    if (op === "area" || op === "volume")
      return send(op, { source_revision: s.rev });
    if (["cancel", "retry", "review"].includes(op)) return send(op);
    if (op === "export") {
      download(
        "Trylabs-run-" + s.run + ".json",
        JSON.stringify(
          {
            snapshot: sn,
            events: events.filter((e) => e.run === s.run && e.seq <= s.rev),
          },
          null,
          2,
        ),
      );
      confirmToast("Team report exported");
      return;
    }
    if (op === "forkArea" || op === "forkVolume") {
      const source_revision = at;
      await load();
      return send(op === "forkArea" ? "area" : "volume", { source_revision });
    }
    if (op === "rerun") {
      const spec = sn.spec;
      if (at) await load();
      return submit(spec);
    }
    draw();
    if (op === "order" || op === "member")
      stage
        .querySelector(".picked")
        ?.scrollIntoView({ block: "nearest", inline: "nearest" });
  }
  $("labdesk").addEventListener("click", (e) => {
    const a = (e.target as HTMLElement).closest<HTMLButtonElement>("[data-act]")
      ?.dataset.act;
    if (a) {
      $("alert").hidden = true;
      act(a).catch(error);
    }
  });
  $("td-find").oninput = () => {
    filter = val("td-find").toLowerCase();
    graph();
  };
  on("attach", () => $("files").click());
  on("compile", () => submit());
  on("use-draft", () => {
    const spec = JSON.parse(localStorage.getItem(draft) || "null");
    if (!spec) throw Error("Save a graph in Canvas first.");
    return submit(spec);
  });
  question.onkeydown = (e) => {
    if (e.key === "Enter" && (e.ctrlKey || e.metaKey)) $("compile").click();
  };
  connect(
    sources,
    (obj) => {
      modal(
        "<h2>Imported experiment</h2><p>Run this graph with your local team?</p>" +
          '<button id="run-import">Run team</button>',
      );
      on("run-import", () => {
        document.querySelector("dialog")!.close();
        return submit(obj as Graph);
      });
    },
    error,
  );
  if (s.status === "completed") side = "results";
  onLeave(() => {
    ticket++;
  });
  draw();
  enter("#labdesk .deskbody > *");
  if (s.intent) await load();
}

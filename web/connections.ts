import { $, api, esc, error, on } from "./main.js";
import { enter } from "./visual.js";

type Connection = {
  id: string;
  model: string;
  provider: string;
  cap: number | null;
  state: string;
  attempts: number;
  successes: number;
  tokens: number;
  metered: number;
  last: string;
  retry_at: number;
  window: Record<string, string | number>;
};
type Dashboard = {
  providers: { id: string; name: string; console: string }[];
  keys: Connection[];
};
type Reply = {
  text: string | null;
  trail: { provider: string; id: string; result: string }[];
};
const load = () => api<Dashboard>("connections");
const label = (d: Dashboard, k: Connection) =>
  d.providers.find((p) => p.id === k.provider)!.name;
const path = (d: Dashboard, r: Reply) =>
  r.trail
    .map(
      (t) =>
        `#${d.keys.findIndex((k) => k.id === t.id) + 1} ${t.provider} · ${t.result}`,
    )
    .join(" → ") || "No keys available. Check limits in Settings.";
const val = (id: string) => $(id) as HTMLInputElement;

export function assistant(q: HTMLTextAreaElement) {
  $("handoff").insertAdjacentHTML(
    "afterend",
    '<div class="assist row"><button id="assist">Refine with AI</button><small id="route-info" role="status">Optional · question text only</small></div>',
  );
  on("assist", async () => {
    const original = q.value;
    if (!original.trim()) throw Error("Type a question first.");
    const d = await load(),
      keys = d.keys.filter((k) => k.state !== "Paused");
    if (!keys.some((k) => k.state === "Available"))
      throw Error("No keys available. Review API connections in Settings.");
    if (
      !confirm(
        "Send this question for rewriting? Each fallback provider may receive the same text and charge your account.\n\n" +
          keys.map((k) => label(d, k) + " / " + k.model).join(" → ") +
          "\n\n" +
          original,
      )
    )
      return;
    val("assist").disabled = true;
    $("route-info").textContent = "Requesting a suggestion…";
    try {
      const r = await api<Reply>("connections/ask", {
        question: original,
        route: keys.map((k) => k.id),
      });
      $("route-info").textContent = path(d, r);
      if (
        r.text &&
        q.value === original &&
        confirm(path(d, r) + "\n\nUse this suggestion?\n" + r.text)
      ) {
        q.value = r.text;
        q.dispatchEvent(new Event("input"));
        q.focus();
      }
    } catch (e) {
      $("route-info").textContent = "Original question preserved.";
      throw e;
    } finally {
      val("assist").disabled = false;
    }
  });
}

function windowLabel(k: Connection) {
  const w = k.window;
  const parts = ["requests", "tokens"]
    .filter((x) => w["remaining_" + x] != null)
    .map((x) => {
      const limit = w["limit_" + x],
        reset = w["reset_" + x];
      return `${w["remaining_" + x]}${limit != null ? "/" + limit : ""} ${x} left${reset ? " · reset " + reset : ""}`;
    });
  return parts.length
    ? parts.join(" · ") + " as of " + new Date(+w.as_of * 1000).toLocaleString()
    : "Provider limit not reported";
}

export async function settingsPanel() {
  let data = await load();
  $("connections").innerHTML =
    `<div class="conn-top"><div><h2>API connections</h2><p>Local simulation stays on. Use connected models to refine a question in Workspace.</p></div><button id="refresh-keys">Refresh usage</button></div>
  <div id="stats" class="stats"></div>
  <div class="integrations"><div>
  <h3>Fallback order</h3><p>Trylabs tries the first available key. If a quota or service fails, it tries the next key with the same question. Each attempt may be billed.</p>
  <div id="key-list"></div><p id="key-notice" role="status"></p>
  <details><summary>How to read usage</summary><p>Attempts count requests sent here, including tests and retries. A local cap stops further attempts for that entry. Tokens are summed only when reported. Rate windows are snapshots and may be shared across keys. Check the provider console for account credit and billing.</p></details>
  </div><aside class="box"><h3>Add a connection</h3>
  <form id="add-key" autocomplete="off">
  <label>Provider<select id="service">${data.providers.map((p) => `<option value="${p.id}">${esc(p.name)}</option>`).join("")}</select></label>
  <a id="service-console" target="_blank" rel="noreferrer">Find model IDs and usage ↗</a>
  <label>Model ID<input required id="model-id" maxlength="120" placeholder="Exact chat model ID from your account" spellcheck="false"></label>
  <label>API key<input required type="password" id="credential" minlength="8" maxlength="1024" autocomplete="new-password" placeholder="Paste your key" spellcheck="false"></label>
  <label>Local request cap · optional<input type="number" min="1" max="1000000" id="cap" placeholder="No local cap"></label>
  <button class="primary" id="save-key" type="submit">Add to fallback order</button></form>
  <p>Keys and counts stay in local server memory for this workspace. Restarting the server clears them. Adding a key sends no provider request.</p>
  </aside></div>`;
  function draw(d: Dashboard) {
    data = d;
    const keys = d.keys;
    const n = keys.filter((k) => k.state === "Available").length;
    $("provider-count").textContent = keys.length
      ? `Local + ${n} API keys`
      : "Local engine";
    const total = (f: "attempts" | "tokens" | "successes") =>
      keys.reduce((s, k) => s + k[f], 0);
    $("stats").innerHTML = [
      ["Available keys", n + " / " + keys.length],
      ["Attempts", total("attempts")],
      ["Successful", total("successes")],
      ["Reported tokens", total("tokens")],
    ]
      .map(
        ([t, v]) =>
          `<div><small>${t}</small><strong>${v.toLocaleString()}</strong></div>`,
      )
      .join("");
    $("key-list").innerHTML =
      keys
        .map((k, i) => {
          const action = (a: string, l: string) =>
            `<button data-action="${a}" data-id="${k.id}">${l}</button>`;
          const paused = k.state === "Paused";
          return `<section class="key-row"><div class="toolbar"><strong>${i + 1} · ${esc(label(d, k))}</strong><small>${esc(k.state)}${k.state === "Cooling down" ? " until " + new Date(k.retry_at * 1000).toLocaleTimeString() : ""}</small></div>
      <p>${esc(k.model)} · ${esc(k.last)}</p>
      <div class="row"><span>${k.attempts} attempts</span><span>${k.successes} succeeded</span><span>${k.metered ? k.tokens.toLocaleString() + " tokens across " + k.metered + " replies" : "No metered replies"}</span></div>
      ${k.cap ? `<progress value="${k.attempts}" max="${k.cap}" aria-label="Local requests used"></progress><small>${k.cap - k.attempts} of ${k.cap} local attempts left</small>` : ""}
      <p>${esc(windowLabel(k))} · <a href="${d.providers.find((p) => p.id === k.provider)!.console}" target="_blank" rel="noreferrer">Billing ↗</a></p>
      <div class="row">${k.state === "Available" ? action("test", "Test key") : ""}${i ? action("first", "Make primary") : ""}${action(paused ? "resume" : "pause", paused ? "Resume" : "Pause")}${action("remove", "Remove")}</div></section>`;
        })
        .join("") ||
      `<div class="no-keys"><strong>Local engine only</strong><p>Add a key for optional text assistance. Add another to enable automatic fallback.</p>${d.providers.map((p) => `<a href="${p.console}" target="_blank" rel="noreferrer">${esc(p.name)} ↗</a>`).join("")}</div>`;
  }
  const provider = $<HTMLSelectElement>("service");
  function update() {
    $("service-console").setAttribute(
      "href",
      data.providers.find((p) => p.id === provider.value)!.console,
    );
    val("model-id").value = "";
    val("credential").value = "";
  }
  provider.onchange = update;
  update();
  draw(data);
  enter("#stats > div,.integrations");
  on("refresh-keys", async () => {
    draw(await load());
    $("key-notice").textContent = "Updated from this workspace.";
  });
  $("add-key").onsubmit = async (e) => {
    e.preventDefault();
    val("save-key").disabled = true;
    try {
      draw(
        await api<Dashboard>("connections", {
          provider: provider.value,
          model: val("model-id").value.trim(),
          key: val("credential").value.trim(),
          cap: val("cap").value ? Number(val("cap").value) : null,
        }),
      );
      $("key-notice").textContent = "Added. Use Test key to verify access.";
      $("key-list").lastElementChild?.scrollIntoView({ block: "nearest" });
    } catch (e) {
      error(e);
    } finally {
      val("save-key").disabled = false;
      val("credential").value = "";
    }
  };
  $("key-list").onclick = async (e) => {
    const b = (e.target as Element).closest("button");
    if (!b) return;
    const { id, action } = b.dataset;
    if (
      action === "remove" &&
      !confirm("Remove the key and its usage history?")
    )
      return;
    b.disabled = true;
    try {
      if (action === "test") {
        const question =
          "How does temperature affect gas pressure at fixed volume?";
        if (
          !confirm(
            "Send this test to " +
              label(
                data,
                data.keys.find((k) => k.id === id)!,
              ) +
              "? It may incur a charge.\n\n" +
              question,
          )
        )
          return;
        $("key-notice").textContent = "Testing…";
        const reply = await api<Reply>("connections/ask", {
          question,
          route: [id],
          test: true,
        });
        $("key-notice").textContent = path(data, reply);
        draw(await load());
      } else {
        draw(await api<Dashboard>("connections/change", { id, action }));
        $("key-notice").textContent = "Fallback order updated.";
      }
    } catch (e) {
      $("key-notice").textContent = "Refresh usage and retry.";
      error(e);
    } finally {
      b.disabled = false;
    }
  };
}

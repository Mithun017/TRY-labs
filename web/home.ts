import { $, on, render, esc } from "./main.js";
import { glyph, enter, waves } from "./visual.js";

const ideas = [
  [
    "Heat a gas",
    "Heat one mole of ideal gas in 10 L from 300 K to 450 K. Find the force on a locked piston of area 0.01 m².",
  ],
  ["Change gravity", "Three blocks on a ramp. Halve gravity."],
  ["Find the roots", "Solve x² - 5x + 6 = 0"],
];

export function home() {
  render(
    `<div class="front"><div class="front-content" tabindex="0" role="region" aria-label="About Trylabs">
    <section class="intro" aria-labelledby="explore-title">
      <canvas id="waves" aria-hidden="true"></canvas>
      <div class="welcome">
        <h1 id="explore-title">What will you <em>explore?</em></h1>
        <p>Trylabs is a virtual lab for science and engineering. Turn a question into a simulation, connect models and see what changes when you adjust an input.</p>
      </div>
    </section>
    <section class="inside" aria-labelledby="inside-title">
      <div>
        <h2 id="inside-title">One question, connected models</h2>
        <p>Heat a sealed gas and the pressure rises. Connect that pressure to a piston to find the force, then double the volume and compare both runs.</p>
        <button class="plain" id="start-gas">Explore this experiment ${glyph("arrow")}</button>
      </div>
      <figure aria-label="Example of absolute gas pressure as temperature rises for one mole at a fixed volume">
        <figcaption>Absolute pressure <span>kPa</span></figcaption>
        <svg viewBox="0 0 400 154" role="img" aria-label="Pressure rises from 249.43 to 374.15 kilopascals at 10 litres. At 20 litres both values halve.">
          <g stroke="var(--line-strong)" stroke-dasharray="2 5"><path d="M16 19H307M16 68H307M16 117H307M16 19V124M161 19V124M307 19V124"/></g>
          <g stroke="var(--accent)" fill="var(--accent)"><path class="curve" d="M16 68L307 19" stroke-width="2.3"/><circle cx="16" cy="68" r="3"/><circle cx="307" cy="19" r="3"/></g>
          <g stroke="var(--gold)" fill="var(--gold)"><path class="curve" d="M16 117L307 92.5" stroke-width="2.3" stroke-dasharray="6 4"/><circle cx="16" cy="117" r="3"/><circle cx="307" cy="92.5" r="3"/></g>
          <g fill="var(--text)"><text x="319" y="23">374.15</text><text x="319" y="97">187.08</text></g>
          <g fill="var(--sub)"><text x="12" y="145">300 K</text><text x="143" y="145">375 K</text><text x="282" y="145">450 K</text></g>
        </svg>
        <div class="row"><span>10 L</span><span>20 L</span><small>1 mol · ideal gas</small></div>
      </figure>
    </section>
    <nav class="paths" aria-label="Explore Trylabs">
      <a href="/canvas">${glyph("canvas")}<strong>Canvas</strong><span>Drag models into place and wire outputs to inputs.</span></a>
      <a href="/team">${glyph("team")}<strong>Team</strong><span>Inspect each calculation and how specialists share results.</span></a>
      <a href="/library">${glyph("library")}<strong>Library</strong><span>Revisit saved experiments and compare alternate runs.</span></a>
    </nav></div>
    <div class="composer">
      <form class="prompt" id="explore" action="/workspace">
        <textarea id="question" aria-label="Your question" rows="2" maxlength="2000" placeholder="Ask a question or describe what you want to test…" required></textarea>
        <div class="toolbar">
          <a class="textlink" id="workspace-files" href="/workspace">${glyph("attach")} Add files or voice in Workspace</a>
          <button id="explore-submit" class="primary" type="submit">Open in Workspace ${glyph("arrow")}</button>
        </div>
      </form>
      <div class="row ideas">${ideas.map(([label], i) => `<button id="idea-${i}">${esc(label)}</button>`).join("")}</div>
    </div>
  </div>`,
    "home",
  );
  waves();
  enter(".welcome,.inside,.paths,.front .prompt,.ideas");
  const form = $<HTMLFormElement>("explore"),
    q = $<HTMLTextAreaElement>("question"),
    go = $<HTMLButtonElement>("explore-submit");
  ideas.forEach(([, text], i) =>
    on("idea-" + i, () => {
      q.value = text;
      q.setCustomValidity("");
      q.focus();
    }),
  );
  on("start-gas", () => {
    q.value = ideas[0][1];
    q.setCustomValidity("");
    form.requestSubmit();
  });
  $("workspace-files").addEventListener("click", (event) => {
    if (q.value.trim()) {
      event.preventDefault();
      form.requestSubmit();
    }
  });
  q.oninput = () => q.setCustomValidity("");
  q.onkeydown = (e) => {
    if (e.key === "Enter" && !e.shiftKey && !e.isComposing) {
      e.preventDefault();
      form.requestSubmit();
    }
  };
  form.onsubmit = async (e) => {
    e.preventDefault();
    if (go.disabled) return;
    const text = q.value.trim();
    if (!text) {
      q.setCustomValidity("Enter a question or choose an example.");
      q.reportValidity();
      return;
    }
    try {
      sessionStorage.setItem("trylabs.explore", text);
    } catch {
      q.setCustomValidity(
        "Enable tab storage to transfer your question, or open Workspace directly.",
      );
      q.reportValidity();
      return;
    }
    go.disabled = true;
    if (!matchMedia("(prefers-reduced-motion: reduce)").matches) {
      const leave = $("main").animate(
        [
          { opacity: 1, transform: "none" },
          { opacity: 0.18, transform: "translateY(-12px) scale(.995)" },
        ],
        { duration: 190, easing: "ease-in", fill: "forwards" },
      );
      await leave.finished.catch(() => {});
    }
    location.assign("/workspace");
  };
  window.addEventListener("pageshow", () => {
    go.disabled = false;
    $("main")
      .getAnimations()
      .forEach((a) => a.cancel());
  });
}

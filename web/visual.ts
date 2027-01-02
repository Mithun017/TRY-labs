import { icon } from "./art.js";
declare const Motion: {
  animate: (el: Element, props: unknown, opts: unknown) => unknown;
};
const paths: Record<string, string> = {
  home: "M3 10 12 2l9 8v11h-6v-7H9v7H3z",
  workspace: "M3 3h7v7H3zM14 3h7v7h-7zM3 14h7v7H3zM14 14h7v7h-7z",
  knowledge:
    "M7 8 11 5M13 5l5 10M6 10l2 8M10 19l8-2M6 6a2 2 0 1 0 .01 0M12 1a2 2 0 1 0 .01 0M19 14a2 2 0 1 0 .01 0M8 17a2 2 0 1 0 .01 0",
  canvas: "M3 3h6v6H3zM15 15h6v6h-6zM9 6h5q4 0 4 4v5M9 6h2M6 9v5q0 4 4 4h5",
  team: "M12 8a3 3 0 1 0 0-6 3 3 0 1 0 0 6M12 8v5M5 17v-4h14v4M2 17h6v5H2zM16 17h6v5h-6z",
  library: "M4 4v16M9 4v16M14 5l5 15",
  settings:
    "M9 4l1-2h4l1 2 3 1 2 0 2 4-2 2v2l2 2-2 4-3 0-2 1-1 2h-4l-1-2-2-1H4l-2-4 2-2v-2L2 9l2-4h3z M16 12a4 4 0 1 1-8 0 4 4 0 1 1 8 0",
  sun: "M12 2v2M12 20v2M2 12h2M20 12h2M5 5l1 1M18 18l1 1M19 5l-1 1M6 18l-1 1M17 12a5 5 0 1 1-10 0 5 5 0 1 1 10 0",
  moon: "M20 14A9 9 0 0 1 10 3a9 9 0 1 0 10 11",
  arrow: "M5 12h14m-6-6 6 6-6 6",
  go: "M6 18 18 6M6 6h12v12",
  add: "M12 4v16M4 12h16",
  attach:
    "M20 12 11 21a6 6 0 0 1-8-8L14 2a4 4 0 0 1 6 6L9 19a2 2 0 0 1-3-3L16 6",
  voice:
    "M9 5a3 3 0 0 1 6 0v7a3 3 0 0 1-6 0zM5 11a7 7 0 0 0 14 0M12 18v4M8 22h8",
  run: "M6 4l13 8-13 8z",
  math: "M4 4h15v3M4 4l8 8-8 8h15v-3",
  chem: "M8 3h8M10 3v7L4 19q-1 2 2 2h12q3 0 2-2l-6-9V3M8 14h8",
  phys: "M12 12h.01M4 4C-3 11 16 25 20 20S8-1 4 4M4 20C-2 13 16-2 20 4S9 25 4 20",
  search: "M17 17l5 5M19 11a8 8 0 1 1-16 0 8 8 0 1 1 16 0",
  undo: "M8 4 3 9l5 5M3 9h12a5 5 0 1 1 0 10h-4",
  fit: "M3 9V3h6M15 3h6v6M3 15v6h6M21 15v6h-6",
  spark: "M11 3q1 8 9 9-8 1-9 9-1-8-9-9 8-1 9-9M19 1v6M16 4h6",
  grid: "M3 8h18M3 16h18M8 3v18M16 3v18",
};
export const glyph = (k: string) => icon(paths[k] || paths.canvas);
export const kind = (s: string) =>
  s === "Mathematics"
    ? "math"
    : s === "Chemistry"
      ? "chem"
      : s === "Physics"
        ? "phys"
        : "canvas";

export function enter(selector: string) {
  if (
    matchMedia("(prefers-reduced-motion: reduce)").matches ||
    typeof Motion === "undefined"
  )
    return;
  const targets = document.querySelectorAll(selector);
  targets.forEach((el, i) => {
    const gap = Math.max(0.02, 0.042 - i * 0.004);
    Motion.animate(
      el,
      { opacity: [0.01, 1], y: [10, 0] },
      {
        duration: 0.38,
        delay: Math.min(i, 6) * gap,
        ease: [0.16, 1, 0.3, 1],
      },
    );
  });
}

let leaveHooks: (() => void)[] = [];

export function onLeave(fn: () => void) {
  leaveHooks.push(fn);
}

export function flushLeave() {
  const list = leaveHooks;
  leaveHooks = [];
  for (const fn of list) {
    try {
      fn();
    } catch {}
  }
}

let toastTimer = 0;
const pulseTimers = new WeakMap<HTMLElement, number>();

export function confirmToast(text: string, button?: HTMLElement | null) {
  if (button) {
    clearTimeout(pulseTimers.get(button));
    button.dataset.confirmed = "true";
    pulseTimers.set(
      button,
      window.setTimeout(() => {
        delete button.dataset.confirmed;
        pulseTimers.delete(button);
      }, 1150),
    );
  }
  let toast = document.getElementById("toast");
  if (!toast) {
    toast = document.createElement("div");
    toast.id = "toast";
    toast.setAttribute("role", "status");
    toast.setAttribute("aria-live", "polite");
    toast.innerHTML =
      '<svg class="check-draw" viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2.3" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M5 12.5l4.5 4.5L19 7.5"/></svg><span></span>';
    document.body.append(toast);
  }
  toast.querySelector("span")!.textContent = text;
  clearTimeout(toastTimer);
  toast.hidden = false;
  toast.dataset.show = "false";
  void toast.offsetWidth;
  toast.dataset.show = "true";
  toastTimer = window.setTimeout(() => {
    if (!toast) return;
    toast.dataset.show = "false";
    toastTimer = window.setTimeout(() => {
      if (toast && toast.dataset.show === "false") toast.hidden = true;
    }, 240);
  }, 2200);
}

// Smooth liquid-caustic ribbon field behind the workspace hero. Decorative, never solver data.
export function waves() {
  const c = document.querySelector<HTMLCanvasElement>("#waves");
  if (!c) return;
  const ctx = c.getContext("2d");
  if (!ctx) return;

  const reduced = matchMedia("(prefers-reduced-motion: reduce)").matches;
  let w = 0,
    h = 0,
    raf = 0,
    phase = 0;

  function resize() {
    if (!c || !ctx) return;
    w = c.clientWidth;
    h = c.clientHeight;
    if (!w || !h) return;
    const d = Math.min(2, devicePixelRatio || 1);
    c.width = w * d;
    c.height = h * d;
    ctx.setTransform(d, 0, 0, d, 0, 0);
  }

  function frame(now: number) {
    if (!c || !ctx || !w || !h) return;
    phase = reduced ? 0.6 : now * 0.00038;
    ctx.clearRect(0, 0, w, h);

    const light = document.documentElement.dataset.theme === "light";

    // Soft watery caustic pools
    const glow1 = ctx.createRadialGradient(
      w * (0.28 + 0.05 * Math.sin(phase * 0.8)),
      h * 0.36,
      10,
      w * 0.28,
      h * 0.36,
      w * 0.45,
    );
    glow1.addColorStop(
      0,
      light ? "rgba(15, 118, 110, 0.11)" : "rgba(94, 234, 212, 0.10)",
    );
    glow1.addColorStop(1, "rgba(0,0,0,0)");
    ctx.fillStyle = glow1;
    ctx.fillRect(0, 0, w, h);

    const glow2 = ctx.createRadialGradient(
      w * (0.74 - 0.05 * Math.cos(phase * 0.7)),
      h * 0.48,
      10,
      w * 0.74,
      h * 0.48,
      w * 0.42,
    );
    glow2.addColorStop(
      0,
      light ? "rgba(194, 65, 12, 0.08)" : "rgba(245, 158, 11, 0.075)",
    );
    glow2.addColorStop(1, "rgba(0,0,0,0)");
    ctx.fillStyle = glow2;
    ctx.fillRect(0, 0, w, h);

    // Flowing translucent silk-water ribbons
    const layers = 6;
    for (let l = 0; l < layers; l++) {
      const ratio = l / (layers - 1);
      const baseY = h * (0.34 + ratio * 0.36);
      const amp = h * (0.09 + 0.04 * Math.sin(ratio * Math.PI));
      const freq = 2.2 + l * 0.35;
      const speed = phase * (1 + l * 0.18);

      ctx.beginPath();
      ctx.moveTo(0, h);
      for (let x = 0; x <= w; x += 12) {
        const nx = x / w;
        const y =
          baseY +
          Math.sin(nx * Math.PI * freq + speed) * amp * 0.65 +
          Math.cos(nx * Math.PI * (freq * 1.6) - speed * 0.8) * amp * 0.35;
        ctx.lineTo(x, y);
      }
      ctx.lineTo(w, h);
      ctx.closePath();

      const grad = ctx.createLinearGradient(0, baseY - amp, w, baseY + amp);
      const isWarm = l % 3 === 2;
      if (light) {
        grad.addColorStop(
          0,
          isWarm ? "rgba(194, 65, 12, 0.035)" : "rgba(15, 118, 110, 0.045)",
        );
        grad.addColorStop(0.5, "rgba(255, 255, 255, 0.18)");
        grad.addColorStop(
          1,
          isWarm ? "rgba(194, 65, 12, 0.01)" : "rgba(15, 118, 110, 0.02)",
        );
      } else {
        grad.addColorStop(
          0,
          isWarm ? "rgba(245, 158, 11, 0.045)" : "rgba(94, 234, 212, 0.055)",
        );
        grad.addColorStop(0.5, "rgba(255, 255, 255, 0.035)");
        grad.addColorStop(
          1,
          isWarm ? "rgba(245, 158, 11, 0.01)" : "rgba(147, 197, 253, 0.03)",
        );
      }
      ctx.fillStyle = grad;
      ctx.fill();

      // Delicate specular caustic crest line
      ctx.beginPath();
      for (let x = 0; x <= w; x += 12) {
        const nx = x / w;
        const y =
          baseY +
          Math.sin(nx * Math.PI * freq + speed) * amp * 0.65 +
          Math.cos(nx * Math.PI * (freq * 1.6) - speed * 0.8) * amp * 0.35;
        if (x === 0) ctx.moveTo(x, y);
        else ctx.lineTo(x, y);
      }
      ctx.strokeStyle = light
        ? isWarm
          ? "rgba(194, 65, 12, 0.12)"
          : "rgba(15, 118, 110, 0.16)"
        : isWarm
          ? "rgba(245, 158, 11, 0.14)"
          : "rgba(94, 234, 212, 0.16)";
      ctx.lineWidth = 1;
      ctx.stroke();
    }

    if (!reduced && !document.hidden && document.body.contains(c)) {
      raf = requestAnimationFrame(frame);
    }
  }

  resize();
  frame(performance.now());

  const ro = new ResizeObserver(() => {
    resize();
    if (reduced || document.hidden) frame(performance.now());
  });
  ro.observe(c);

  const mo = new MutationObserver(() => frame(performance.now()));
  mo.observe(document.documentElement, {
    attributes: true,
    attributeFilter: ["data-theme"],
  });

  const onVis = () => {
    if (!document.hidden && !reduced && !raf && document.body.contains(c))
      raf = requestAnimationFrame(frame);
    else if (document.hidden && raf) {
      cancelAnimationFrame(raf);
      raf = 0;
    }
  };
  document.addEventListener("visibilitychange", onVis);
  onLeave(() => {
    cancelAnimationFrame(raf);
    raf = 0;
    ro.disconnect();
    mo.disconnect();
    document.removeEventListener("visibilitychange", onVis);
  });
}

// Precision hairline schematic artwork (non-cartoon architectural glass etchings)
export function specimen(type: string) {
  let svg = "";
  const stroke =
    type === "math" ? "#c4b5fd" : type === "chem" ? "#5eead4" : "#93c5fd";

  if (type === "math") {
    for (let j = -10; j <= 10; j++) {
      let path = "";
      for (let i = -12; i <= 12; i++) {
        const u = i / 12,
          v = j / 10;
        const px = 98 + 40 * (u - v * 0.72);
        const py =
          68 + 18 * (u + v) - 24 * Math.sin(u * 2.3) * Math.cos(v * 2.1);
        path += (i === -12 ? "M" : "L") + px.toFixed(1) + "," + py.toFixed(1);
      }
      const alpha = (0.18 + 0.42 * (1 - Math.abs(j) / 11)).toFixed(2);
      svg += `<path fill="none" stroke="${stroke}" stroke-opacity="${alpha}" stroke-width="0.95" d="${path}"/>`;
    }
  } else if (type === "chem") {
    const pts: [number, number][] = [
      [98, 66],
      [48, 38],
      [144, 34],
      [152, 96],
      [56, 104],
    ];
    for (let i = 1; i < pts.length; i++) {
      svg += `<line x1="${pts[0][0]}" y1="${pts[0][1]}" x2="${pts[i][0]}" y2="${pts[i][1]}" stroke="${stroke}" stroke-opacity=".42" stroke-width="1.2"/>`;
    }
    svg += `<polygon points="48,38 144,34 152,96 56,104" fill="${stroke}" fill-opacity=".04" stroke="${stroke}" stroke-opacity=".22" stroke-width="0.9" stroke-dasharray="3 3"/>`;
    for (const [x, y] of pts) {
      svg += `<circle cx="${x}" cy="${y}" r="${x === 98 ? 11 : 6.5}" fill="var(--panel)" fill-opacity=".75" stroke="${stroke}" stroke-opacity=".78" stroke-width="1.2"/>`;
      svg += `<circle cx="${x}" cy="${y}" r="${x === 98 ? 3 : 1.8}" fill="${stroke}" fill-opacity=".85"/>`;
    }
  } else {
    for (let i = 0; i < 4; i++) {
      const ang = -32 + i * 24;
      svg += `<ellipse cx="98" cy="68" rx="${62 - i * 6}" ry="${22 + i * 3}" transform="rotate(${ang} 98 68)" stroke="${stroke}" stroke-opacity="${(0.58 - i * 0.1).toFixed(2)}" stroke-width="1" fill="none"/>`;
    }
    svg += `<circle cx="98" cy="68" r="18" stroke="${stroke}" stroke-opacity=".22" stroke-dasharray="2 3" fill="none"/>`;
    svg += `<circle cx="98" cy="68" r="4.5" fill="${stroke}" fill-opacity=".9"/>`;
    svg += `<circle cx="146" cy="48" r="3" fill="var(--gold)" fill-opacity=".9"/>`;
  }

  return `<svg viewBox="0 0 188 136" class="specimen" aria-hidden="true">${svg}</svg>`;
}

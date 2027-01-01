import { icon } from "./art.js";
declare const Motion: {
  animate: (el: Element, props: unknown, opts: unknown) => unknown;
};
const paths: Record<string, string> = {
  home: "M3 3h7v7H3zM14 3h7v7h-7zM3 14h7v7H3zM14 14h7v7h-7z",
  canvas: "M3 3h6v6H3zM15 15h6v6h-6zM9 6h5q4 0 4 4v5M9 6h2M6 9v5q0 4 4 4h5",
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
  document
    .querySelectorAll(selector)
    .forEach((el, i) =>
      Motion.animate(
        el,
        { opacity: [0, 1], y: [9, 0] },
        { duration: 0.36, delay: Math.min(i, 5) * 0.045, ease: "easeOut" },
      ),
    );
}
// A projected point field with two travelling ridges. Decorative, never solver data.
export function waves() {
  const c = document.querySelector<HTMLCanvasElement>("#waves")!,
    ctx = c.getContext("2d")!;
  function paint() {
    const w = c.clientWidth,
      h = c.clientHeight,
      d = Math.min(2, devicePixelRatio);
    c.width = w * d;
    c.height = h * d;
    ctx.scale(d, d);
    for (let j = 0; j < 46; j++) {
      const t = j / 45;
      for (let i = 0; i < w; i += 4) {
        const x = i / w,
          a = Math.pow(Math.abs(2 * x - 1), 1.45);
        const y =
          h *
          (0.49 +
            0.27 * Math.sin(7.9 * x - 1.8 + t * 1.4) +
            0.09 * Math.cos(18 * x + 1.5 + t * 3) +
            0.27 * (t - 0.5));
        ctx.fillStyle =
          "hsla(" +
          (258 - 27 * x + 14 * Math.sin(i / 160)) +
          ",100%,73%," +
          a * (0.15 + 0.65 * Math.pow(1 - t, 2)) +
          ")";
        ctx.beginPath();
        ctx.arc(i, y, 0.45 + 1.05 * (1 - t), 0, Math.PI * 2);
        ctx.fill();
      }
    }
  }
  paint();
  window.addEventListener("resize", paint);
}
export function specimen(type: string) {
  let svg = "";
  const sphere = (x: number, y: number, r: number, k = "a") =>
    '<circle cx="' +
    x +
    '" cy="' +
    y +
    '" r="' +
    r +
    '" fill="url(#' +
    type +
    k +
    ')"/>';
  const color =
    type === "math" ? "#a993ff" : type === "chem" ? "#50e6c5" : "#64baff";
  if (type === "math") {
    for (let j = -15; j <= 15; j++) {
      for (let k = 0; k < 2; k++) {
        let path = "";
        for (let i = -15; i <= 15; i++) {
          const u = (k ? j : i) / 15,
            v = (k ? i : j) / 15;
          path +=
            (i === -15 ? "M" : "L") +
            (94 + 42 * (u - v)) +
            "," +
            (68 + 19 * (u + v) - 32 * Math.sin(u * 2.45) * Math.cos(v * 2.35));
        }
        svg +=
          '<path fill="none" stroke="' +
          color +
          '" stroke-opacity=".69" stroke-width=".85" d="' +
          path +
          '"/>';
      }
    }
  } else if (type === "chem") {
    for (const [x, y, r] of [
      [42, 35, 13],
      [131, 23, 16],
      [155, 89, 11],
      [62, 111, 14],
    ]) {
      svg +=
        '<path stroke="' +
        color +
        '" stroke-opacity=".6" stroke-width="6" d="M99 67L' +
        x +
        " " +
        y +
        '"/>';
      svg += sphere(x, y, r);
    }
    svg += sphere(98, 66, 27);
  } else {
    for (const angle of [-35, 25, 85]) {
      svg +=
        '<g transform="rotate(' +
        angle +
        ' 97 68)"><ellipse cx="97" cy="68" rx="66" ry="25" stroke="' +
        color +
        '" stroke-width="1.4" fill="none"/>' +
        sphere(156, 54, 5) +
        "</g>";
    }
    svg += sphere(97, 68, 14);
  }
  return (
    '<svg viewBox="0 0 188 136" class="specimen" aria-hidden="true"><defs><radialGradient id="' +
    type +
    'a" cx=".34" cy=".25" r=".8"><stop stop-color="white"/><stop offset=".27" stop-color="' +
    color +
    '"/><stop offset=".78" stop-color="' +
    color +
    '" stop-opacity=".28"/><stop offset="1" stop-color="' +
    color +
    '"/></radialGradient></defs>' +
    svg +
    "</svg>"
  );
}

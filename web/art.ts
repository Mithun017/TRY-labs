export const icon = (d: string) =>
  '<svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="' +
  d +
  '"/></svg>';
export const arrow = icon("M4 12h16m-7-7 7 7-7 7");
export const repeats = (n: number, f: (i: number) => string) =>
  Array.from({ length: n }, (_, i) => f(i)).join("");
export const orbit =
  '<svg aria-hidden="true" viewBox="0 0 600 300" fill="none"><defs><linearGradient id="o"><stop stop-color="#45799d" stop-opacity="0"/><stop offset=".44" stop-color="#68eaff"/><stop offset=".72" stop-color="#91dfff"/><stop offset="1" stop-color="#728bbb" stop-opacity="0"/></linearGradient><radialGradient id="halo"><stop stop-color="#7dfdff"/><stop offset=".2" stop-color="#20ccff" stop-opacity=".32"/><stop offset="1" stop-color="#0e75e2" stop-opacity="0"/></radialGradient></defs><g transform="translate(322 142) rotate(-19)">' +
  repeats(
    32,
    (i) =>
      '<ellipse rx="' +
      (265 - i * 3.2) +
      '" ry="' +
      (32 + i * 2.3) +
      '" transform="rotate(' +
      (i * 0.93 - 15) +
      ')" stroke="url(#o)" opacity="' +
      (0.26 + i * 0.009) +
      '"/>',
  ) +
  '<circle r="123" stroke="#60849e" stroke-dasharray="1 6"/><circle r="82" stroke="#597180" opacity=".45"/><circle r="61" fill="url(#halo)"/><circle r="7" fill="#dcffff"/><circle cx="119" cy="-32" r="5" fill="#ffbf71"/><path d="M-290 0H260M0-130V130" stroke="#b2eaff" opacity=".35" stroke-dasharray="2 6"/></g></svg>';
export const cover = (index: number) => {
  const colors = ["#78e7fa", "#b8a1fe", "#ffc27b", "#8ae3bb", "#ffab95"];
  const c = colors[index];
  const cube = (x: number, y: number) =>
    '<g transform="translate(' +
    x +
    " " +
    y +
    ')"><path fill="' +
    c +
    '" fill-opacity=".34" d="M0 0l22 -10 22 10 -22 10z"/><path d="M0 0v24l22 10 22 -10V0M22 10v24" fill="' +
    c +
    '" fill-opacity=".16"/></g>';
  const scenes = [
    '<path d="M47 64l168 40 60 -28 -168 -39zM47 64v40h168M275 76v16l-60 12"/>' +
      cube(89, 34) +
      cube(149, 48) +
      cube(207, 61),
    repeats(
      4,
      (i) =>
        '<g transform="translate(' +
        (64 + i * 42) +
        " " +
        (22 + i * 8) +
        ') skewY(-13)"><rect width="75" height="50" rx="4" fill="#1a233b"/><path d="M0 50l-19 16h75l19 -16M10 15h28M10 23h45M10 31h20"/></g>',
    ),
    '<path d="M61 58L143 29 236 58 143 97zM61 58H236M143 29V97" stroke-dasharray="4 4"/>' +
      cube(40, 42) +
      cube(121, 12) +
      cube(121, 77) +
      cube(211, 42),
    '<path d="M46 64L120 20 183 89 245 42 46 64 183 89"/>' +
      [
        [46, 64],
        [120, 20],
        [183, 89],
        [245, 42],
      ]
        .map(
          ([x, y]) =>
            '<circle cx="' + x + '" cy="' + y + '" r="8" fill="#18374a"/>',
        )
        .join(""),
    '<path d="M30 76L128 22 248 56 158 112zM71 54L193 91M92 95L189 40"/>' +
      cube(100, 33) +
      cube(162, 50),
  ];
  return (
    '<svg aria-hidden="true" viewBox="0 0 300 130" fill="none" stroke="' +
    c +
    '" stroke-width="1.3" stroke-linejoin="round"><g opacity=".23">' +
    repeats(
      13,
      (i) =>
        '<path d="M' +
        (15 + i * 14) +
        " 108l99 -70M" +
        (20 + i * 15) +
        ' 38l99 70"/>',
    ) +
    "</g>" +
    scenes[index] +
    "</svg>"
  );
};

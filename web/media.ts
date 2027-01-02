import { worksheet, frame as videoFrame, validateImage } from "./worksheet.js";
import { confirmToast, glyph, onLeave } from "./visual.js";
import type { components } from "./api";
type Source = components["schemas"]["Source"];
type WorkerOCR = {
  recognize: (
    img: HTMLCanvasElement,
    options: object,
    output: object,
  ) => Promise<{
    data: {
      text: string;
      blocks: { bbox: { x0: number; y0: number; x1: number; y1: number } }[];
    };
  }>;
  terminate: () => Promise<void>;
};
declare const Tesseract: {
  createWorker: (
    lang: string,
    mode: number,
    options: object,
  ) => Promise<WorkerOCR>;
};
const root = location.origin + "/build/ocr";
let engine: Promise<WorkerOCR> | undefined;
const previews = new Map<string, string>();
async function ocr(f: File) {
  await validateImage(f);
  if (!engine) {
    engine = (async () => {
      if (typeof Tesseract === "undefined")
        await new Promise<void>((resolve, reject) => {
          const s = document.createElement("script");
          s.src = root + "/tesseract.min.js";
          s.onload = () => resolve();
          s.onerror = () => reject(Error("Local OCR bundle missing"));
          document.head.append(s);
        });
      return Tesseract.createWorker("eng", 1, {
        workerPath: root + "/worker.min.js",
        workerBlobURL: false,
        corePath: root,
        langPath: root,
        cacheMethod: "none",
      });
    })();
  }
  const image = await createImageBitmap(f);
  const canvas = document.createElement("canvas");
  canvas.width = image.width;
  canvas.height = image.height;
  const ctx = canvas.getContext("2d")!;
  ctx.drawImage(image, 0, 0);
  image.close();
  const { data } = await (
    await engine
  ).recognize(canvas, {}, { blocks: true, text: true });
  ctx.strokeStyle = "#04748d";
  ctx.lineWidth = 3;
  for (const { bbox: b } of data.blocks || [])
    ctx.strokeRect(b.x0, b.y0, b.x1 - b.x0, b.y1 - b.y0);
  previews.set(f.name, canvas.toDataURL());
  return data.text.trim();
}
async function decode(blob: Blob) {
  const audio = new AudioContext({ sampleRate: 16000 });
  try {
    const b = await audio.decodeAudioData(await blob.arrayBuffer());
    if (b.duration > 30) throw Error("Use audio under 30 seconds");
    const samples = Int16Array.from(
      b.getChannelData(0),
      (x) => Math.max(-1, Math.min(1, x)) * 32767,
    );
    const r = await fetch("/api/v1/transcribe", {
      method: "POST",
      headers: {
        "X-Try-Labs": "1",
        "Content-Type": "application/octet-stream",
      },
      body: samples,
    });
    const data = await r.json();
    if (!r.ok) throw Error(data.message);
    return data.text as string;
  } finally {
    await audio.close();
  }
}
export function connect(
  sources: Source[],
  load: (data: unknown) => void,
  notify: (e: unknown) => void,
  onChange?: () => void,
) {
  const el = (id: string) => document.getElementById(id)!;
  const q = el("question") as HTMLTextAreaElement,
    files = el("files") as HTMLInputElement,
    box = el("chips");
  const use = (text: string) => {
    q.value = text;
    q.dispatchEvent(new Event("input"));
  };
  const redraw = () => {
    box.replaceChildren();
    sources.forEach((s, i) => {
      const details = document.createElement("details"),
        label = document.createElement("summary"),
        textarea = document.createElement("textarea"),
        remove = document.createElement("button");
      label.textContent = s.name + " · " + s.method;
      details.append(label);
      if (previews.has(s.name)) {
        const img = document.createElement("img");
        img.src = previews.get(s.name)!;
        img.alt = "Extracted regions";
        details.append(img);
      }
      textarea.value = s.text;
      textarea.rows = 10;
      textarea.setAttribute("aria-label", "Verify " + s.name);
      textarea.oninput = () => {
        s.text = textarea.value;
        s.verified = true;
      };
      remove.textContent = "Remove";
      remove.onclick = () => {
        sources.splice(i, 1);
        previews.delete(s.name);
        redraw();
      };
      details.append(textarea, remove);
      box.append(details);
    });
  };
  const composer = box.parentElement!;
  let dropDeck = composer.querySelector<HTMLElement>(".drop-deck");
  if (!dropDeck) {
    dropDeck = document.createElement("div");
    dropDeck.className = "drop-deck";
    dropDeck.setAttribute("aria-hidden", "true");
    dropDeck.innerHTML =
      '<div><div class="drop-cards"><div class="drop-card"></div><div class="drop-card"></div><div class="drop-card">' +
      glyph("attach") +
      '</div></div><div class="drop-label">Drop files to stack</div></div>';
    composer.append(dropDeck);
  }
  const busy = (msg: string) => {
    const b = el("compile") as HTMLButtonElement;
    b.disabled = !!msg;
    b.textContent = msg || b.dataset.idle || "Build canvas →";
    composer.dataset.busy = msg ? "true" : "";
  };
  async function add(list: File[]) {
    if (!list.length) return;
    onChange?.();
    const before = sources.length;
    try {
      if (list.length + sources.length > 8) throw Error("Limit eight files");
      for (const f of list) {
        if (!f.size || f.size > 5000000)
          throw Error("Choose a file under 5 MB");
        if (f.type.startsWith("audio/")) {
          busy("Transcribing…");
          use(await decode(f));
          continue;
        }
        const video = f.type.startsWith("video/");
        if (f.type === "application/pdf" || /\.pdf$/i.test(f.name)) {
          busy("Reading worksheet…");
          const pages = await worksheet(f);
          if (pages.length + sources.length > 8)
            throw Error("Limit eight sources, including PDF pages");
          sources.push(...pages);
        } else if (video || f.type.startsWith("image/")) {
          busy("Reading " + f.name + "…");
          const sample = video ? await videoFrame(f) : null;
          const text = await ocr(sample?.image ?? f);
          if (text.length > 4096)
            throw Error("Image text exceeds 4096 characters");
          if (!text) throw Error("No text detected");
          sources.push({
            name: f.name,
            method: sample
              ? "Frame at " + sample.time.toFixed(2) + " s · OCR · verify"
              : "Local OCR · check values",
            text,
            verified: false,
          });
        } else {
          if (f.size > 95000) throw Error("Text limit 95 KB");
          const text = await f.text();
          if (f.name.endsWith(".json")) {
            load(JSON.parse(text));
            return;
          }
          if (f.name.endsWith(".txt") && !/^model[: ]/im.test(text)) {
            use(text);
            continue;
          }
          if (text.length > 4096)
            throw Error("Specification exceeds 4096 characters");
          sources.push({
            name: f.name,
            text,
            method: "Document",
            verified: false,
          });
        }
        redraw();
      }
      if (sources.length > before) {
        const added = sources.length - before;
        confirmToast(
          added === 1 ? sources.at(-1)!.name + " ready" : added + " files stacked",
        );
      }
    } catch (e) {
      notify(e);
    } finally {
      busy("");
      files.value = "";
    }
  }
  const camera = el("photo") as HTMLInputElement;
  camera.onchange = () => {
    add(Array.from(camera.files || []));
    camera.value = "";
  };
  el("capture").onclick = () => camera.click();
  files.onchange = () => add(Array.from(files.files || []));
  let dragDepth = 0;
  composer.ondragenter = (e) => {
    if (!e.dataTransfer?.types.includes("Files")) return;
    e.preventDefault();
    dragDepth++;
    composer.dataset.drag = "true";
  };
  composer.ondragover = (e) => {
    e.preventDefault();
    if (e.dataTransfer?.types.includes("Files")) {
      composer.dataset.drag = "true";
      const r = composer.getBoundingClientRect();
      const shift = Math.max(-0.5, Math.min(0.5, (e.clientX - r.left) / r.width - 0.5));
      composer.style.setProperty("--drag-shift", shift.toFixed(3));
    }
  };
  composer.ondragleave = () => {
    dragDepth = Math.max(0, dragDepth - 1);
    if (!dragDepth) {
      delete composer.dataset.drag;
      composer.style.removeProperty("--drag-shift");
    }
  };
  composer.ondrop = (e) => {
    e.preventDefault();
    dragDepth = 0;
    delete composer.dataset.drag;
    composer.style.removeProperty("--drag-shift");
    add(Array.from(e.dataTransfer?.files || []));
  };
  document.onpaste = (e) => {
    if (e.clipboardData?.files.length) {
      e.preventDefault();
      add(Array.from(e.clipboardData.files));
    }
  };
  const voice = el("voice") as HTMLButtonElement;
  const meter = document.createElement("meter"),
    cancel = document.createElement("button");
  meter.hidden = cancel.hidden = true;
  meter.setAttribute("aria-label", "Microphone level");
  cancel.textContent = "Cancel";
  voice.after(meter, cancel);
  let rec: MediaRecorder | undefined,
    stream: MediaStream | undefined,
    context: AudioContext | undefined,
    timer = 0,
    frame = 0,
    aborted = false;
  function stop(discard: boolean) {
    aborted = discard;
    clearTimeout(timer);
    cancelAnimationFrame(frame);
    if (rec?.state === "recording") rec.stop();
    stream?.getTracks().forEach((t) => t.stop());
    context?.close();
    context = undefined;
    rec = undefined;
    voice.textContent = "Voice";
    meter.hidden = cancel.hidden = true;
  }
  onLeave(() => {
    document.onpaste = null;
    stop(true);
  });
  cancel.onclick = () => stop(true);
  voice.onclick = async () => {
    if (rec) {
      stop(false);
      return;
    }
    voice.disabled = true;
    aborted = false;
    try {
      if (!(await (await fetch("/api/v1/providers")).json()).speech)
        throw Error(
          "Speech model unavailable. See Settings for setup, or type your question.",
        );
      stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      if (aborted || document.hidden) {
        stop(true);
        return;
      }
      context = new AudioContext();
      const analyser = context.createAnalyser();
      context.createMediaStreamSource(stream).connect(analyser);
      const data = new Uint8Array(analyser.frequencyBinCount);
      function level() {
        analyser.getByteFrequencyData(data);
        meter.value = Math.max(...data) / 255;
        frame = requestAnimationFrame(level);
      }
      level();
      meter.hidden = cancel.hidden = false;
      rec = new MediaRecorder(stream);
      rec.ondataavailable = async (e) => {
        if (aborted) return;
        try {
          busy("Transcribing…");
          use(await decode(e.data));
        } catch (err) {
          notify(err);
        } finally {
          busy("");
        }
      };
      rec.start();
      voice.textContent = "Stop";
      timer = window.setTimeout(() => stop(false), 29000);
    } catch (e) {
      stop(true);
      notify(e);
    } finally {
      voice.disabled = false;
    }
  };
}

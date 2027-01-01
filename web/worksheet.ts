import type { components } from "./api";
type Source = components["schemas"]["Source"];
type PDF = {
  GlobalWorkerOptions: { workerSrc: string };
  getDocument(options: object): {
    destroy(): Promise<void>;
    promise: Promise<{
      numPages: number;
      getPage(page: number): Promise<{
        getTextContent(): Promise<{
          items: { str?: string; hasEOL?: boolean }[];
        }>;
      }>;
    }>;
  };
};
export async function worksheet(f: File) {
  const path = "/build/pdf.min.mjs";
  const pdf: PDF = await import(path);
  pdf.GlobalWorkerOptions.workerSrc = "/build/pdf.worker.min.mjs";
  const job = pdf.getDocument({
    data: new Uint8Array(await f.arrayBuffer()),
    isEvalSupported: false,
    disableFontFace: true,
    useSystemFonts: false,
    stopAtErrors: true,
    maxImageSize: 6000000,
    verbosity: 0,
  });
  const pages: Source[] = [];
  try {
    const doc = await job.promise;
    if (doc.numPages > 5) throw Error("Choose up to five worksheet pages");
    for (let i = 1; i <= doc.numPages; i++) {
      const page = await doc.getPage(i);
      const text = (await page.getTextContent()).items
        .map((x) => (x.str || "") + (x.hasEOL ? "\n" : " "))
        .join("")
        .trim();
      if (!text)
        throw Error(
          "No selectable text on page " + i + ". Attach a screenshot for OCR.",
        );
      if (text.length > 4096)
        throw Error("Use fewer than 4096 characters per page");
      pages.push({
        name: f.name.slice(0, 89) + " · p" + i,
        method: "PDF text · verify",
        text,
        verified: false,
      });
    }
    return pages;
  } finally {
    await job.destroy();
  }
}

export async function frame(f: File) {
  const v = document.createElement("video");
  v.muted = true;
  v.playsInline = true;
  const url = URL.createObjectURL(f);
  try {
    await new Promise<void>((ok, fail) => {
      const timer = setTimeout(
        () => fail(Error("Video decoding timed out")),
        10000,
      );
      v.onloadeddata = () => {
        clearTimeout(timer);
        ok();
      };
      v.onerror = () => {
        clearTimeout(timer);
        fail(Error("Use a supported MP4 or WebM clip"));
      };
      v.src = url;
    });
    if (
      !Number.isFinite(v.duration) ||
      v.duration > 15 ||
      v.videoWidth * v.videoHeight > 6000000
    )
      throw Error("Choose a clip up to 15 seconds and six megapixels");
    await new Promise<void>((ok, fail) => {
      const timer = setTimeout(
        () => fail(Error("Unable to seek video sample")),
        5000,
      );
      v.onseeked = () => {
        clearTimeout(timer);
        ok();
      };
      v.onerror = () => {
        clearTimeout(timer);
        fail(Error("Use a seekable MP4 or WebM clip"));
      };
      v.currentTime = Math.min(0.5, v.duration / 2);
    });
    const c = document.createElement("canvas");
    c.width = v.videoWidth;
    c.height = v.videoHeight;
    c.getContext("2d")!.drawImage(v, 0, 0);
    const png = await new Promise<Blob>((ok, fail) =>
      c.toBlob((b) => (b ? ok(b) : fail(Error("No frame available")))),
    );
    return {
      image: new File([png], f.name, { type: "image/png" }),
      time: v.currentTime,
    };
  } finally {
    v.removeAttribute("src");
    v.load();
    URL.revokeObjectURL(url);
  }
}

export async function validateImage(f: File) {
  const d = new DataView(await f.arrayBuffer());
  if (
    d.byteLength >= 32 &&
    d.getUint32(0) === 0x89504e47 &&
    d.getUint32(4) === 0x0d0a1a0a &&
    d.getUint32(12) === 0x49484452 &&
    d.getUint32(16) * d.getUint32(20) <= 6000000
  )
    return;
  if (d.byteLength > 10 && d.getUint16(0) === 0xffd8) {
    for (let i = 2; i + 9 < d.byteLength && d.getUint8(i) === 255;) {
      const marker = d.getUint8(i + 1);
      if (
        [192, 193, 194].includes(marker) &&
        d.getUint16(i + 5) * d.getUint16(i + 7) <= 6000000
      )
        return;
      if (marker === 218) break;
      i += 2 + d.getUint16(i + 2);
    }
  }
  throw Error("Use a PNG or JPEG image up to six megapixels.");
}

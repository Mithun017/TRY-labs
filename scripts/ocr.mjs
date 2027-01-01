import { mkdir, copyFile, readdir } from "node:fs/promises";
await copyFile("node_modules/motion/dist/motion.js", "web/build/motion.js");
const dir = "web/build/ocr";
await mkdir(dir, { recursive: true });
for (const file of [
  "tesseract.min.js",
  "worker.min.js",
  "tesseract.min.js.LICENSE.txt",
  "worker.min.js.LICENSE.txt",
])
  await copyFile("node_modules/tesseract.js/dist/" + file, dir + "/" + file);
for (const file of await readdir("node_modules/tesseract.js-core"))
  if (file.endsWith("-lstm.wasm.js"))
    await copyFile("node_modules/tesseract.js-core/" + file, dir + "/" + file);
await copyFile(
  "node_modules/@tesseract.js-data/eng/4.0.0/eng.traineddata.gz",
  dir + "/eng.traineddata.gz",
);

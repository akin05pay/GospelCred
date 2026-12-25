import { build } from "esbuild";
import sharp from "sharp";
import { mkdir, copyFile, readFile, writeFile } from "node:fs/promises";
import { createHash } from "node:crypto";
await mkdir("dist", { recursive: true });
const files = [
  "index.html",
  "style.css",
  "portal.css",
  "portal.js",
  "onboarding.css",
  "onboarding.js",
  "manifest.webmanifest",
  "icon.svg",
  "cartao.svg",
  "oracao.webp",
];
for (const name of files) await copyFile("src/" + name, "dist/" + name);
for (const n of [192, 512]) {
  const pad = Math.floor(n * 0.16);
  await sharp("src/icon.svg", { density: 900 })
    .resize(n - 2 * pad)
    .extend({
      top: pad,
      left: pad,
      bottom: pad,
      right: pad,
      background: "#fffaf1",
    })
    .flatten({ background: "#fffaf1" })
    .png()
    .toFile("dist/" + n + ".png");
  files.push(n + ".png");
}
await build({
  entryPoints: ["src/app.js"],
  bundle: true,
  minify: true,
  outfile: "dist/app.js",
  target: "chrome85",
  legalComments: "inline",
  banner: { js: "/*!\n" + (await readFile("LICENCAS.txt", "utf8")) + "\n*/" },
});
files.push("app.js");
const hash = createHash("sha256");
hash.update(await readFile("src/sw.js"));
for (const f of files) hash.update(await readFile("dist/" + f));
await writeFile(
  "dist/sw.js",
  "const cacheName='gc-" +
    hash.digest("hex").slice(0, 14) +
    "',files=" +
    JSON.stringify(["./", ...files]) +
    ";\n" +
    (await readFile("src/sw.js", "utf8")),
);

import { readFile, writeFile, copyFile } from "node:fs/promises";
const file = (f) => readFile("dist/" + f, "utf8");
const data = async (f, mime) =>
  "data:" +
  mime +
  ";base64," +
  (await readFile("dist/" + f)).toString("base64");
const html = (await file("index.html"))
  .replace("<html ", "<html data-standalone ")
  .replace(/<link rel="(manifest|apple-touch-icon)"[^>]*>/g, "")
  .replace(
    'href="icon.svg"',
    'href="' + (await data("icon.svg", "image/svg+xml")) + '"',
  )
  .replace(
    'src="icon.svg"',
    'src="' + (await data("icon.svg", "image/svg+xml")) + '"',
  )
  .replace(
    '<link rel="stylesheet" href="style.css" />',
    "<style>" +
      (await file("style.css")).replace(
        "oracao.webp",
        await data("oracao.webp", "image/webp"),
      ) +
      "</style>",
  )
  .replace(
    'src="app.js"',
    'src="' + (await data("app.js", "text/javascript")) + '"',
  );
const bundled = (await file("app.js"))
  .replaceAll("cartao.svg", await data("cartao.svg", "image/svg+xml"))
  .replaceAll("oracao.webp", await data("oracao.webp", "image/webp"));
await writeFile(
  "build/Gospel-Cred.html",
  html.replace(
    await data("app.js", "text/javascript"),
    "data:text/javascript;base64," + Buffer.from(bundled).toString("base64"),
  ),
);
await copyFile("build/Gospel-Cred-Demo.apk", "dist/Gospel-Cred-Demo.apk");
await writeFile(
  "build/Gospel-Cred-Nanocredito.html",
  (await readFile("build/Gospel-Cred.html", "utf8")).replace(
    "<head>",
    '<head><script>if(!location.hash)location.replace("#nano")</script>',
  ),
);

import { defineConfig, type Plugin } from "vite";
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";

// The static figures (build/make_figures.py) are inlined where index.html has <!--fig:name-->, so they draw without script.
function figures(): Plugin {
  const dir = fileURLToPath(new URL("./src/figures/", import.meta.url));
  return {
    name: "inline-figures",
    transformIndexHtml(html) {
      const siteUrl = process.env.SITE_URL ?? "https://harsh-arena-lottery-splits.dhruv249983.chatgpt.site/";
      const site = siteUrl ? siteUrl.replace(/\/+$/, "") + "/" : "";
      return html
        .replace(/<!--fig:([a-z-]+)-->/g, (_, name: string) => readFileSync(`${dir}${name}.html`, "utf8"))
        .replaceAll("%SITE_URL%", site)
        .replace("%CANONICAL%", site ? `<link rel="canonical" href="${site}">` : "")
        .replace(/^[ \t]+/gm, ""); // indentation only; the page has no pre or textarea
    },
  };
}

// The body face is preloaded from the head, so it does not wait for the stylesheet that names it.
function preloadFont(): Plugin {
  return {
    name: "preload-font",
    transformIndexHtml: {
      order: "post",
      handler(html, ctx) {
        const font = Object.keys(ctx.bundle ?? {}).find((f) => /geist-latin-wght-normal-.*\.woff2$/.test(f));
        if (!font) return html;
        return html.replace("<link rel=\"stylesheet\"", `<link rel="preload" href="./${font}" as="font" type="font/woff2" crossorigin>\n<link rel="stylesheet"`);
      },
    },
  };
}

// SITE_BASE is the path prefix used by the hosting provider.
export default defineConfig({
  base: process.env.SITE_BASE ?? "./",
  plugins: [figures(), preloadFont()],
  build: { outDir: "dist", emptyOutDir: true, assetsDir: "static", assetsInlineLimit: 0, rollupOptions: { input: { main: "index.html", notfound: "404.html" } } },
  preview: { host: "127.0.0.1" },
  server: { host: "127.0.0.1" },
});

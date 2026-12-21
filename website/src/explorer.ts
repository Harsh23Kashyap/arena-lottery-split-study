// The explorer: loads the saved worlds, draws the chosen world and exports a checked record.
// The mono face comes with it: on the first screen nothing is set in mono.
import "@fontsource-variable/geist-mono";
import { loadData, type StudyData } from "./data";
import { downloadJson } from "./export";
import { Playback, reducedMotion } from "./playback";
import { readPrefs, writePrefs } from "./prefs";

interface RuleRecord { rho0: number[]; rho04: number[]; gemini: number[]; gain: number }
interface World { index: number; seed: number; s: RuleRecord; r: RuleRecord }
interface Bins { lo: number; width: number; counts: number[]; worlds?: number }
interface Explorer extends StudyData {
  languages: string[];
  worlds: World[];
  worlds_total: number;
  featured: { smallest: number; largest: number; median_of_sample: number };
  gain_bins: { s: Bins; r: Bins };
  gain_bins_by_count: { s: Bins[]; r: Bins[] };
  source: { file: string; sha256: string };
}
type Rule = "s" | "r";

const PREFS_KEY = "maxlot-explorer";
const LANG_NAMES: Record<string, string> = { en: "English", pl: "Polish", ru: "Russian", zh: "Chinese" };
const RULE_NAMES: Record<Rule, string> = { s: "Whole sessions held out", r: "The paper's split" };
const AXIS = { lo: -6, hi: 22 };
const nf1 = new Intl.NumberFormat("en", { minimumFractionDigits: 1, maximumFractionDigits: 1 });
const nf2 = new Intl.NumberFormat("en", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
const nfInt = new Intl.NumberFormat("en");

const status = document.querySelector<HTMLElement>("#status")!;
const errorBox = document.querySelector<HTMLElement>("#error")!;
const app = document.querySelector<HTMLElement>("#app")!;
const compareGroup = document.querySelector<HTMLElement>("#explorer-compare")!;
const cmpH = document.querySelector<HTMLElement>("#cmp-h")!;
const cmpStatus = document.querySelector<HTMLElement>("#cmp-status")!;

const el = <K extends keyof HTMLElementTagNameMap>(tag: K, attrs: Record<string, string> = {}, text?: string): HTMLElementTagNameMap[K] => {
  const node = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) node.setAttribute(k, v);
  if (text !== undefined) node.textContent = text;
  return node;
};
const pct = (v: number, lo = AXIS.lo, hi = AXIS.hi) => `${(100 * (v - lo)) / (hi - lo)}%`;
const worst = (values: number[]) => values.slice(0, 4).reduce((m, v, i, a) => (v < a[m] ? i : m), 0);

function isExplorer(data: StudyData): data is Explorer {
  const d = data as Partial<Explorer>;
  return Array.isArray(d.worlds) && d.worlds.length > 0 && Array.isArray(d.languages) && !!d.gain_bins && !!d.featured;
}

function render(data: Explorer): void {
  const byIndex = new Map(data.worlds.map((w) => [w.index, w]));
  const prefs = readPrefs(PREFS_KEY, { world: data.featured.median_of_sample, rule: "s" as Rule });
  let current = byIndex.get(Number(prefs.world)) ?? byIndex.get(data.featured.median_of_sample)!;
  let rule: Rule = prefs.rule === "r" ? "r" : "s";

  app.replaceChildren();
  compareGroup.replaceChildren();
  const grid = el("div", { class: "ex-grid" });

  const pick = el("div", { class: "ex-pick" });
  const selField = el("div", { class: "field" });
  selField.append(el("label", { for: "world" }, "Saved world"));
  const select = el("select", { id: "world" });
  const groups: [string, World[]][] = [
    ["Featured", [byIndex.get(data.featured.median_of_sample)!, byIndex.get(data.featured.smallest)!, byIndex.get(data.featured.largest)!]],
    ["Gain at or below 0 with sessions held out", data.worlds.filter((w) => w.s.gain <= 0)],
    ["First saved worlds in run order", data.worlds.filter((w) => w.s.gain > 0)],
  ];
  const featuredNames = new Map([[data.featured.median_of_sample, "near the sample median"], [data.featured.smallest, "smallest gain of all"], [data.featured.largest, "largest gain of all"]]);
  const seen = new Set<string>();
  for (const [label, list] of groups) {
    const og = el("optgroup", { label });
    for (const w of list) {
      const value = String(w.index);
      const opt = el("option", { value }, `World ${nfInt.format(w.index + 1)}${label === "Featured" ? `, ${featuredNames.get(w.index)}` : ""}`);
      if (seen.has(value) && label !== "Featured") continue;
      seen.add(value);
      og.append(opt);
    }
    select.append(og);
  }
  const selRow = el("div", { class: "find-row" });
  selRow.append(select);
  selField.append(selRow);
  const another = el("button", { class: "btn btn--secondary", type: "button", id: "another" }, "See another world");

  const findField = el("div", { class: "field" });
  findField.append(el("label", { for: "find" }, "Find a world by run position"));
  const findRow = el("div", { class: "find-row" });
  const find = el("input", { id: "find", type: "text", inputmode: "numeric", autocomplete: "off", "aria-describedby": "find-note" });
  const findBtn = el("button", { class: "btn btn--secondary", type: "button", id: "find-go" }, "Open this world");
  findRow.append(find, findBtn);
  const findNote = el("p", { class: "field__hint", id: "find-note" }, `Positions run from 1 to ${nfInt.format(data.worlds_total)}; the page carries ${nfInt.format(data.worlds.length)} of them in full.`);
  findField.append(findRow, findNote);

  const ruleField = el("fieldset", { class: "seg-control" });
  ruleField.append(el("legend", {}, "Histogram split rule"));
  const opts = el("div", { class: "seg-control__opts" });
  for (const r of ["s", "r"] as Rule[]) {
    const lab = el("label");
    const input = el("input", { type: "radio", name: "rule", value: r });
    if (r === rule) input.checked = true;
    lab.append(input, document.createTextNode(RULE_NAMES[r]));
    opts.append(lab);
  }
  ruleField.append(opts);

  const card = el("div", { class: "world-card", id: "world-card", "aria-live": "polite", "data-ui": "" });
  selRow.append(another);
  pick.append(selField, findField, ruleField, card);

  const hist = el("div", { class: "ex-hist hist", "data-ui": "" });
  const histH = el("h3", { id: "hist-h" });
  const plot = el("div", { class: "hist__plot", role: "img", id: "hist-plot" });
  const axis = el("div", { class: "hist__axis", "aria-hidden": "true" });
  for (const t of [-5, 0, 5, 10, 15, 20]) { const i = el("i", {}, String(t)); i.style.setProperty("--t", pct(t, data.gain_bins.s.lo, data.gain_bins.s.lo + data.gain_bins.s.counts.length * data.gain_bins.s.width)); axis.append(i); }
  const foot = el("div", { class: "hist__foot" });
  const playState = el("p", { id: "playstate", "aria-live": "polite" });
  const play = el("button", { class: "btn btn--secondary", type: "button", id: "play" }, "Play the worlds in run order");
  if (reducedMotion.matches) play.hidden = true;
  foot.append(playState, play);
  hist.append(histH, plot, axis, foot);
  grid.append(pick, hist);
  app.append(grid);

  const cmp = el("div", { class: "cmp", id: "cmp", "data-ui": "" });
  const exportRow = el("div", { class: "export-row" });
  const exportBtn = el("button", { class: "btn btn--secondary", type: "button", id: "export", disabled: "" }, "Download the world record");
  const exportNote = el("p", { id: "export-status", role: "status" }, "The record carries the data hash and claim ids; check it with python3 tools/check_export.py and the file name.");
  exportRow.append(exportBtn, exportNote);
  compareGroup.append(cmp, exportRow);

  const lo = data.gain_bins.s.lo;
  const hi = lo + data.gain_bins.s.counts.length * data.gain_bins.s.width;

  function drawHist(b: Bins, worldGain: number | null, shown: number): void {
    const max = Math.max(...data.gain_bins[rule].counts);
    plot.replaceChildren();
    const c = rule === "s" ? "var(--accent)" : "var(--ochre)";
    const wi = worldGain === null ? -1 : Math.min(Math.max(Math.floor((worldGain - b.lo) / b.width), 0), b.counts.length - 1);
    b.counts.forEach((n, i) => {
      const bar = el("span", { class: `hist__bar${i === wi ? " is-world" : ""}` });
      bar.style.setProperty("--h", String(n / max));
      bar.style.setProperty("--hist-c", c);
      plot.append(bar);
    });
    histH.textContent = `Worst-language gain in each world, ${RULE_NAMES[rule].toLowerCase()}`;
    plot.setAttribute("aria-label", `Histogram of the gain over ${nfInt.format(shown)} of ${nfInt.format(data.worlds_total)} worlds in one-point bins from ${lo} to ${hi}; the chosen world's bin is drawn solid.`);
  }

  function drawWorld(): void {
    const w = current;
    const gains = { s: w.s.gain, r: w.r.gain };
    card.replaceChildren(
      el("h3", {}, `World ${nfInt.format(w.index + 1)} of ${nfInt.format(data.worlds_total)}`),
      el("p", {}, `Gain with whole sessions held out: ${nf2.format(gains.s)} points. With the paper's split: ${nf2.format(gains.r)} points.`),
      el("p", { class: "mono" }, `seed ${w.seed}`),
    );
    drawHist(data.gain_bins[rule], gains[rule], data.worlds_total);
    playState.textContent = `All ${nfInt.format(data.worlds_total)} worlds shown`;
    cmpH.textContent = `World ${nfInt.format(w.index + 1)}: held-out win rate by language, rho 0 against rho 0.4`;
    cmp.replaceChildren(...(["s", "r"] as Rule[]).map((r) => panel(w, r)));
    exportBtn.removeAttribute("disabled");
    select.value = String(w.index);
    writePrefs(PREFS_KEY, { world: w.index, rule });
  }

  function panel(w: World, r: Rule): HTMLElement {
    const rec = w[r];
    const p = el("div", { class: `cmp__panel cmp__panel--${r}` });
    p.append(el("h3", {}, RULE_NAMES[r]));
    p.append(el("p", { class: "field__hint" }, "Both panels use the same 0–50 win-rate scale."));
    const w0 = worst(rec.rho0);
    const w4 = worst(rec.rho04);
    const c = r === "s" ? "var(--accent)" : "var(--ochre)";
    data.languages.forEach((code, i) => {
      const row = el("div", { class: `lang${i === w4 ? " is-worst" : ""}` });
      const track = el("span", { class: "lang__track", "aria-hidden": "true" });
      track.style.setProperty("--c", c);
      const a = el("i", { class: "r0" }); a.style.setProperty("--x", pct(rec.rho0[i], 0, 50));
      const b = el("i", { class: "r4" }); b.style.setProperty("--x", pct(rec.rho04[i], 0, 50));
      track.append(a, b);
      row.append(el("span", { class: "lang__name" }, LANG_NAMES[code]), track, el("span", { class: "lang__v" }, `${nf1.format(rec.rho0[i])} to ${nf1.format(rec.rho04[i])}`));
      p.append(row);
    });
    p.append(el("p", { class: "cmp__gain" }, `Worst language at rho 0: ${LANG_NAMES[data.languages[w0]]}, ${nf2.format(rec.rho0[w0])}. At rho 0.4: ${LANG_NAMES[data.languages[w4]]}, ${nf2.format(rec.rho04[w4])}. Gemini 2.5 Pro alone, overall: ${nf2.format(rec.gemini[4])}.`));
    const g = el("p", { class: "cmp__gain" });
    g.append(el("b", {}, `${nf2.format(rec.gain)} points`), document.createTextNode(" worst-language gain in this world"));
    p.append(g);
    return p;
  }

  let playing = false;
  const playback = new Playback(data.gain_bins_by_count[rule].length, 700, (i) => {
    const b = data.gain_bins_by_count[rule][i];
    drawHist(b, current[rule].gain, b.worlds ?? 0);
    playState.textContent = `${nfInt.format(b.worlds ?? 0)} of ${nfInt.format(data.worlds_total)} worlds counted`;
  }, (s) => {
    playing = s === "playing";
    if (s === "done") play.dataset.done = "1";
    play.textContent = s === "playing" ? "Pause" : s === "done" ? "Play again from the start" : "Resume the worlds";
    if (s === "paused") playState.textContent = `${(playState.textContent ?? "").replace(/, paused$/, "")}, paused`;
  });
  play.addEventListener("click", () => {
    if (playing) { playback.pause(); return; }
    if (play.dataset.done === "1" || !play.dataset.started) { play.dataset.started = "1"; play.dataset.done = ""; playback.jump(0); }
    playback.play();
  });

  select.addEventListener("change", () => { playback.pause(); const w = byIndex.get(Number(select.value)); if (w) { current = w; drawWorld(); } });
  another.addEventListener("click", () => {
    playback.pause();
    const pool = data.worlds.filter((w) => w.index !== current.index);
    current = pool[Math.floor(Math.random() * pool.length)];
    drawWorld();
  });
  const openFound = () => {
    playback.pause();
    const raw = find.value.replace(/[,\s]/g, "");
    const n = Number(raw);
    const old = findField.querySelector(".empty-note");
    old?.remove();
    if (!raw || !Number.isInteger(n) || n < 1 || n > data.worlds_total) {
      findField.append(el("p", { class: "empty-note", role: "alert" }, `Write a whole number from 1 to ${nfInt.format(data.worlds_total)}.`));
      return;
    }
    const w = byIndex.get(n - 1);
    if (!w) {
      findField.append(el("p", { class: "empty-note", role: "alert" }, `World ${nfInt.format(n)} is not among the saved worlds on this page. Pick one from the list, or see another world.`));
      return;
    }
    current = w;
    drawWorld();
  };
  findBtn.addEventListener("click", openFound);
  find.addEventListener("keydown", (e) => { if (e.key === "Enter") openFound(); });
  opts.addEventListener("change", (e) => {
    const v = (e.target as HTMLInputElement).value;
    rule = v === "r" ? "r" : "s";
    playback.reset();
    play.dataset.started = "";
    play.textContent = "Play the worlds in run order";
    drawWorld();
  });
  exportBtn.addEventListener("click", () => {
    const w = current;
    const ruleOut = (r: Rule) => {
      const rec = w[r];
      return { rho0: rec.rho0, rho04: rec.rho04, gemini: rec.gemini, worst_rho0: data.languages[worst(rec.rho0)], worst_rho04: data.languages[worst(rec.rho04)], gain: rec.gain };
    };
    const name = `world-record-${w.index + 1}.json`;
    try {
      downloadJson(name, {
        kind: "world-record", languages: data.languages, value_order: [...data.languages, "overall"],
        world: { index: w.index, position: w.index + 1, seed: w.seed },
        rules: { session: ruleOut("s"), rows: ruleOut("r") },
        contrast_session_minus_rows: Math.round((w.s.gain - w.r.gain) * 100) / 100,
        source: { file: data.source.file, sha256: data.source.sha256, line: w.index + 1 },
      }, data, ["C2", "C4", "C5"]);
      exportNote.textContent = `Saved ${name}. Check it with python3 tools/check_export.py ${name}.`;
    } catch {
      exportNote.textContent = "The download did not start. Try again, or allow downloads for this page.";
    }
  });

  drawWorld();
}

async function start(): Promise<void> {
  status.setAttribute("aria-busy", "true");
  status.textContent = "Loading the saved worlds";
  cmpStatus.textContent = "Loading the saved worlds";
  errorBox.hidden = true;
  try {
    const data = await loadData();
    if (!isExplorer(data)) throw new Error("unexpected data shape");
    render(data);
    app.hidden = false;
    app.setAttribute("data-ready", "");
    status.setAttribute("aria-busy", "false");
    status.textContent = "";
    cmpStatus.textContent = "";
  } catch {
    status.setAttribute("aria-busy", "false");
    status.textContent = "";
    app.hidden = true;
    compareGroup.replaceChildren();
    cmpStatus.textContent = "The saved worlds did not load, so there is no world to compare. Use Retry in the explorer above.";
    errorBox.hidden = false;
  }
}

export function startExplorer(): void {
  document.querySelector("#retry")!.addEventListener("click", () => void start());
  void start();
}

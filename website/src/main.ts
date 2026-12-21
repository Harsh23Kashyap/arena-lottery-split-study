import "@fontsource-variable/geist";
import "./site.css";

// The explorer code, the mono face and the saved worlds (about 135 KB) load once the hero has finished its entrance
// (or after 3 s at most), so they never compete with the first screen.
function whenHeroSettled(run: () => void): void {
  let started = false;
  const go = () => { if (!started) { started = true; observer.disconnect(); setTimeout(run, 150); } };
  const hero = document.querySelector(".hero");
  const observer = new MutationObserver(() => { if (hero?.classList.contains("is-entered")) go(); });
  if (!hero || hero.classList.contains("is-entered")) return go();
  observer.observe(hero, { attributes: true, attributeFilter: ["class"] });
  setTimeout(go, 3000);
}

function loadExplorer(): void {
  import("./explorer").then((m) => m.startExplorer()).catch(() => {
    const status = document.querySelector<HTMLElement>("#status")!;
    status.setAttribute("aria-busy", "false");
    status.textContent = "";
    document.querySelector<HTMLElement>("#error")!.hidden = false;
    document.querySelector("#retry")!.addEventListener("click", () => location.reload(), { once: true });
  });
}

whenHeroSettled(loadExplorer);

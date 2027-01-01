"use strict";
// Alle Inhalte werden als Text eingefügt (kein innerHTML): Modell- und Quelltexte können nichts ausführen.
const $ = (s) => document.querySelector(s);
let S = null, view = "neu", current = null, seen = "", picked = null;

function h(tag, attrs = {}, ...kids) {
  const el = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) {
    if (k === "on") for (const [ev, fn] of Object.entries(v)) el.addEventListener(ev, fn);
    else if (k === "style") el.style.cssText = v; // Style-Attribute sperrt die CSP
    else if (v !== null && v !== undefined && v !== false) el.setAttribute(k, v);
  }
  el.append(...kids.flat(Infinity).filter((x) => x !== null && x !== undefined && x !== false).map((x) => (x instanceof Node ? x : String(x))));
  return el;
}

function toast(msg) {
  const t = $("#toast");
  t.textContent = msg;
  t.className = "show";
  clearTimeout(t.timer);
  t.timer = setTimeout(() => (t.className = ""), 4000);
}

async function api(path, body) {
  const opt = body === undefined ? {} : { method: "POST", headers: { "Content-Type": "application/json", "X-ReelFactory": "1" }, body: JSON.stringify(body) };
  const r = await fetch(path, opt);
  const data = await r.json();
  if (!r.ok) throw new Error(data.error || r.status);
  return data;
}

async function act(path, body = {}, done = "Gespeichert") {
  try {
    await api(path, body);
    toast(done);
    await refresh(true);
  } catch (e) {
    toast(e.message);
  }
}

const btn = (label, fn, cls) => h("button", { class: cls, on: { click: (e) => { e.stopPropagation(); fn(); } } }, label);
const badge = (text, cls) => h("span", { class: "badge " + (cls || "") }, text);
const stat = (label, value) => h("div", { class: "card" }, h("small", {}, label), h("b", {}, value ?? "–"));
const when = (iso) => (iso ? new Date(iso).toLocaleString("de-CH", { dateStyle: "short", timeStyle: "short" }) : "–");

const PLATFORMS = { youtube: "YouTube Shorts", tiktok: "TikTok", instagram: "Instagram Reels" };
const STATES = {
  planned: "Geplant", uploading: "Wird gerade hochgeladen", processing: "Wird von der Plattform verarbeitet", draft: "Liegt als Entwurf in der App",
  published: "Veröffentlicht", manual: "Bitte selbst hochladen", failed: "Fehlgeschlagen", unclear: "Unklar: bitte auf der Plattform prüfen",
};

const KINDS = { idea_reel: "Eigenes Thema", claude_story: "Claude schreibt eine neue Folge", claude_check: "Claude prüft ein Video" };
const jobTitle = (j) => (j.kind === "produce" ? S.reels.find((r) => r.id === j.reel_id)?.title || "Video" : KINDS[j.kind] || "Ideensuche");

// Live-Ansicht: steht über jedem Reiter und wird unabhängig vom Rest aktualisiert
const STEPS = [["Stimme", 0.08], ["Szenen planen", 0.1], ["Bilder rendern", 0.855], ["Ton", 0.89], ["Schnitt", 0.95], ["Prüfen", 1.01]];

function remaining(j) {
  const m = /Frame (\d+)\/(\d+) \(([\d.]+)s\)/.exec(j.message || "");
  if (!m) return null;
  const min = Math.ceil(((m[2] - m[1]) * m[3] + 90) / 60);
  return { text: `Bild ${m[1]} von ${m[2]}`, left: `noch etwa ${min} ${min === 1 ? "Minute" : "Minuten"}` };
}

let frame = null; // bleibt erhalten, damit die Vorschau nicht flackert

function drawLive() {
  const box = $("#live");
  const jobs = S.jobs.filter((j) => j.state === "running" || j.state === "queued").reverse();
  const j = jobs.find((x) => x.state === "running") || jobs[0];
  const sending = S.publications.filter((p) => p.state === "uploading" || p.state === "processing");
  const uploads = sending.map((p) => h("div", { class: "card idle" }, h("strong", {}, `${PLATFORMS[p.platform]}: `), `«${p.title}» ${p.state === "uploading" ? "wird gerade hochgeladen" : "wird von der Plattform verarbeitet"}.`));
  if (!j) {
    frame = null;
    const log = S.log || S.errors;
    const last = log[0];
    const failed = S.jobs[0]?.state === "failed" ? S.jobs[0] : null;
    const fail = failed ? h("div", { class: "card fail", role: "alert" }, h("strong", {}, `Das hat nicht geklappt: ${jobTitle(failed)}`),
      h("div", {}, failed.message), h("div", { class: "dim" }, "Versuch es nochmals oder formuliere das Thema ausführlicher.")) : null;
    box.replaceChildren(...[fail, ...uploads].filter(Boolean), h("details", { class: "card idle", open: box.querySelector("details[open]") ? "" : null },
      h("summary", {}, sending.length ? "Was zuletzt passiert ist" : `Gerade läuft nichts.${last ? ` Zuletzt: ${last.message}` : ""}`),
      log.map((e) => h("div", { class: "dim" }, `${when(e.at)} – ${e.message}`))));
    return;
  }
  const video = j.kind === "produce";
  const rest = remaining(j);
  const now = STEPS.findIndex(([, end]) => j.progress < end);
  if (!frame || frame.dataset.job !== String(j.id)) {
    frame = h("div", { class: "phone", "data-job": j.id }, "Das erste Bild kommt gleich");
  }
  if (video && (rest || j.progress >= 0.85)) {
    const img = new Image();
    const target = frame;
    img.onload = () => target.replaceChildren(img);
    img.alt = "Das zuletzt berechnete Bild";
    img.src = `/live/${j.reel_id}?t=${Date.now()}`;
  }
  box.replaceChildren(...uploads, h("div", { class: "card stage" },
    frame,
    h("div", {},
      h("div", { class: "row" }, h("strong", { class: "grow" }, jobTitle(j)), btn("Abbrechen", () => act(`/api/jobs/${j.id}/cancel`, {}, "Abgebrochen"), "danger")),
      h("div", { class: "big" }, j.state === "queued" ? "Startet gleich" : rest ? `${rest.text}, ${rest.left}` : j.message || "Wird vorbereitet"),
      h("div", { class: "bar", role: "progressbar", "aria-valuenow": Math.round(j.progress * 100) }, h("i", { style: `width:${j.progress * 100}%` })),
      video ? h("ol", { class: "steps" }, STEPS.map(([name], i) => h("li", { class: i < now ? "done" : i === now && j.state === "running" ? "now" : "" }, name))) : null,
      jobs.length > 1 ? h("p", { class: "dim" }, `Danach in der Warteschlange: ${jobs.filter((x) => x !== j).map(jobTitle).join(", ")}`) : null)));
}
function publicationRow(p) {
  const detail = p.state === "planned" ? ` für ${when(p.planned_at)}` : p.published_at ? ` am ${when(p.published_at)}` : "";
  return h("div", { class: "item" },
    h("div", { class: "grow" }, h("strong", {}, PLATFORMS[p.platform]), h("span", { class: "dim" }, ` · ${STATES[p.state] || p.state}${detail}`),
      p.error && p.state !== "manual" ? h("div", { class: "dim" }, p.error) : null),
    ["planned", "failed", "manual"].includes(p.state) ? btn("Stornieren", () => act(`/api/publications/${p.id}/cancel`, {}, "Storniert"), "danger") : null);
}

function videoDetail(v) {
  const boxes = Object.keys(PLATFORMS).map((p) => [p, h("input", { type: "checkbox", disabled: S.accounts[p] ? null : "" })]);
  const rights = h("input", { type: "checkbox" });
  const send = () => {
    const chosen = boxes.filter(([, b]) => b.checked).map(([p]) => p);
    if (!chosen.length) return toast("Bitte zuerst eine Plattform anhaken");
    if (v.rights.length && !rights.checked) return toast("Bitte zuerst die Nutzungsrechte bestätigen");
    act(`/api/reels/${v.id}/upload`, { platforms: chosen, rights: rights.checked }, "Wird hochgeladen");
  };
  const copy = () => navigator.clipboard.writeText(v.caption).then(() => toast("Caption kopiert"), () => toast("Kopieren nicht möglich"));
  const pubs = S.publications.filter((p) => p.reel_id === v.id);
  const check = !S.claude ? h("p", { class: "dim" }, "Steht nach einem Neustart der App zur Verfügung.")
    : [v.claude ? [h("p", {}, badge(v.claude.ok ? "In Ordnung" : "Noch nicht gut", v.claude.ok ? "ok" : "bad"), " ", v.claude.fazit), h("ul", {}, v.claude.punkte.map((p) => h("li", {}, p)))] : null,
      btn(v.claude ? "Nochmals prüfen" : "Von Claude prüfen lassen", () => act(`/api/reels/${v.id}/claude`, {}, "Claude prüft das Video"))];
  return h("article", { class: "detail" },
    h("video", { src: `/media/${v.id}/final.mp4`, controls: "", preload: "metadata", playsinline: "" }),
    h("div", {},
      h("h2", {}, v.title),
      h("pre", {}, v.caption),
      h("div", { class: "row start" }, btn("Caption kopieren", copy), btn("Details", () => open(v.id))),
      h("h3", {}, "Hochladen"),
      boxes.map(([p, b]) => h("label", { class: "check" }, b, PLATFORMS[p], S.accounts[p] ? null : h("span", { class: "dim" }, "nicht verbunden"))),
      v.rights.length ? h("label", { class: "check" }, rights, `Ich verantworte die Nutzungsrechte selbst. Ungeklärt: ${v.rights.join(", ")}`) : null,
      v.blockers.length ? h("p", {}, badge("Gesperrt: " + v.blockers.join(", "), "bad")) : btn("Jetzt hochladen", send, "primary"),
      pubs.length ? h("div", { class: "list" }, pubs.map(publicationRow)) : null,
      h("h3", {}, "Schlusskontrolle"), check,
      h("div", { class: "row end" }, btn("Aus der Liste entfernen", () => act(`/api/reels/${v.id}/discard`, {}, "Entfernt"), "danger"))));
}

function videoItem(v, current) {
  const pubs = S.publications.filter((p) => p.reel_id === v.id);
  const draft = pubs.find((p) => p.state === "published") || pubs.find((p) => p.state === "draft");
  const state = v.blockers.length ? "Gesperrt" : draft ? `${PLATFORMS[draft.platform]}: ${draft.state === "draft" ? "Entwurf" : "veröffentlicht"}` : "Noch nicht hochgeladen";
  return h("button", { class: "item", "aria-current": String(current), on: { click: () => { picked = v.id; render(); } } },
    h("img", { src: `/media/${v.id}/cover.jpg`, alt: "" }), h("div", {}, h("strong", {}, v.title), h("span", { class: "sub" }, state)));
}
function accountCards() {
  const hints = {
    youtube: ["Client-ID", "Client-Secret", "Google Cloud Console: YouTube Data API v3, OAuth-Client Typ Desktop. Ungeprüfte Projekte laden nur privat hoch."],
    tiktok: ["Client-Key", "Client-Secret", "developers.tiktok.com, Reiter Sandbox. Das Video kommt als Entwurf in deine TikTok-App, die Caption fügst du dort ein."],
    instagram: ["Instagram-User-ID", "Access-Token", "Business- oder Creator-Konto nötig, App auf developers.facebook.com."],
  };
  return Object.entries(S.accounts).map(([p, ok]) => {
    const id = h("input", { placeholder: hints[p][0], autocomplete: "off" });
    const secret = h("input", { placeholder: hints[p][1], type: "password", autocomplete: "new-password" });
    const save = () => act("/api/connect", { platform: p, id: id.value, secret: secret.value },
      p === "instagram" ? "Gespeichert" : "Anmeldefenster öffnet sich").then(() => { id.value = ""; secret.value = ""; });
    return h("details", { class: "card" }, h("summary", {}, PLATFORMS[p] + " ", badge(ok ? "verbunden" : "nicht verbunden", ok ? "ok" : "bad")),
      h("div", { class: "dim" }, hints[p][2]), h("div", { class: "row" }, id, secret, btn("Verbinden", save)));
  });
}

const views = {
  neu() {
    const now = S.settings.voice_provider === "piper" ? "piper" : S.settings.edge_voice;
    const voice = h("select", { "aria-label": "Erzählerstimme", on: { change: () => act("/api/voice", { voice: voice.value }, "Stimme gewählt") } },
      Object.entries(S.voices).map(([k, v]) => h("option", { value: k, selected: k === now }, v)));
    const listen = async () => {
      try {
        toast("Hörprobe wird erzeugt");
        await api("/api/voice/sample", { voice: voice.value });
        new Audio(`/sample/${voice.value}?t=${Date.now()}`).play();
      } catch (e) {
        toast(e.message);
      }
    };
    const topic = h("input", { placeholder: "Thema", "aria-label": "Eigenes Thema", class: "grow" });
    const wish = h("textarea", { rows: 3, "aria-label": "Was soll passieren?", placeholder: "Was soll in der neuen Folge passieren?" });
    return [
      h("h2", {}, "Erstellen"),
      h("h3", {}, "Neue Folge schreiben"),
      S.claude ? [wish, h("div", { class: "row" }, h("span", { class: "dim grow" }, "Claude schreibt das Drehbuch. Das braucht etwas von deinem Claude-Kontingent."),
        btn("Drehbuch schreiben", () => act("/api/claude/story", { wish: wish.value }, "Claude schreibt"), "primary"))]
        : h("p", { class: "dim" }, "Das Schreiben mit Claude steht nach einem Neustart der App zur Verfügung."),
      h("h3", {}, "Drehbücher"),
      h("div", { class: "row start" }, h("span", {}, "Erzählerstimme"), voice, btn("Anhören", listen), now === "piper" ? null : badge("Lizenz ungeklärt")),
      h("p", {}),
      h("div", { class: "list" }, S.stories.map((s) => h("div", { class: "item" }, h("div", { class: "grow" }, h("strong", {}, s.title), h("span", { class: "sub" }, s.first)),
        btn("Video rendern", () => act("/api/stories/make", { file: s.file }, "Auftrag erstellt"))))),
      h("details", {}, h("summary", {}, "Eigenes Thema mit der lokalen KI"),
        h("p", { class: "dim" }, "Schreibt einfachere Drehbücher und Bilder als die Serie."),
        h("div", { class: "row" }, topic, btn("Erstellen", () => act("/api/topic", { title: topic.value }, "Auftrag erstellt")))),
    ];
  },
  videos() {
    const current = S.uploads.find((v) => v.id === picked) || S.uploads[0];
    return [
      h("div", { class: "row" }, h("h2", {}, "Videos"), btn("Ordner öffnen", () => act("/api/open", {}, "Ordner geöffnet"))),
      current ? h("div", { class: "library" }, h("div", { class: "list" }, S.uploads.map((v) => videoItem(v, v === current))), videoDetail(current))
        : h("p", { class: "dim" }, "Noch kein fertiges Video. Unter «Erstellen» startest du das erste."),
    ];
  },  settings() {
    const c = S.settings;
    const mode = h("select", {}, [["semi", "Vor dem Hochladen immer selbst freigeben"], ["auto", "Bestandene Videos automatisch hochladen"], ["manual", "Nur von Hand"]]
      .map(([v, t]) => h("option", { value: v, selected: v === c.mode }, t)));
    const fields = {};
    const add = (key, label) => {
      fields[key] = h("input", { value: Array.isArray(c[key]) ? c[key].join(", ") : c[key] });
      return h("label", {}, label, fields[key]);
    };
    const advanced = [
      add("publish_slots", "Upload-Zeiten (HH:MM, mit Komma)"), add("publish_per_week", "Videos pro Woche"), add("timezone", "Zeitzone"),
      add("llm_model", "KI-Modell"), add("render_scale", "Renderqualität (0.2–1.0)"), add("render_samples", "Samples"), add("fps", "Bilder pro Sekunde"),
      add("max_render_minutes", "Max. Renderzeit (min)"), add("min_quality_score", "Mindest-Score"),
    ];
    const save = () => {
      const out = { mode: mode.value };
      for (const [k, el] of Object.entries(fields)) {
        const v = el.value.trim();
        out[k] = Array.isArray(c[k]) ? v.split(",").map((x) => x.trim()).filter(Boolean) : typeof c[k] === "number" ? Number(v) : v;
      }
      act("/api/settings", out);
    };
    return [
      h("h2", {}, "Einstellungen"), h("h3", {}, "Hochladen"), h("label", {}, "Ablauf", mode),
      h("details", { class: "card" }, h("summary", {}, "Erweitert"), h("div", { class: "grid" }, advanced)),
      btn("Speichern", save, "primary"),
      h("h3", {}, "Konten"), accountCards(),
      h("h3", {}, "Letzte Meldungen"),
      S.errors.length ? S.errors.map((e) => h("div", { class: "dim" }, `${when(e.at)} – ${e.message}`)) : h("p", { class: "dim" }, "Keine."),
    ];
  },
  reel() {
    const r = current, media = (f) => `/media/${r.id}/${f}?v=${r.score}`;
    const time = h("input", { type: "datetime-local" });
    const plat = h("select", {}, ["youtube", "instagram", "tiktok"].map((p) => h("option", { value: p }, p)));
    const inputs = Object.fromEntries(["views", "avg_watch_s", "retention", "likes", "comments", "shares", "saves"].map((k) => [k, h("input", { type: "number", min: 0, step: "any" })]));
    const q = r.qc;
    return [
      btn("← zurück", () => show("videos")),
      h("h2", {}, r.title),
      h("div", { class: "split" },
        h("div", {}, r.files.includes("final.mp4") ? h("video", { src: media("final.mp4"), controls: "", playsinline: "", poster: r.files.includes("cover.jpg") ? media("cover.jpg") : null }) : h("div", { class: "card dim" }, "Noch kein Video."),
          h("p", { class: "dim" }, `${S.labels[r.status]} · ${r.duration ? r.duration.toFixed(1) + " s" : ""} · Render ${Math.round(r.render_seconds / 60)} min · CHF ${r.cost_chf.toFixed(3)}`)),
        h("div", {},
          h("h3", {}, "Freigabe"),
          r.blockers.length ? h("p", {}, badge("Gesperrt: " + r.blockers.join(", "), "bad")) : h("div", { class: "row" }, time, btn("Freigeben und planen", () => act(`/api/reels/${r.id}/schedule`, { when: time.value }, "Geplant"), "primary")),
          h("p", { class: "dim" }, "Ohne Zeitangabe wählt das System den Termin."),
          h("div", { class: "row" }, btn("Neu rendern", () => act(`/api/reels/${r.id}/rerender`, {}, "Auftrag erstellt")), btn("Verwerfen", () => act(`/api/reels/${r.id}/discard`, {}, "Verworfen"))),
          h("h3", {}, "Caption"), h("pre", {}, r.texts.instagram?.caption || ""),
          q ? [h("h3", {}, `Qualität: ${q.score}/100`), [...q.technical, ...q.content].map((c) => h("div", {}, badge(c.ok ? "ok" : "fehlt", c.ok ? "ok" : "bad"), ` ${c.name}: ${c.detail}`)),
            q.review.note ? h("p", { class: "dim" }, "KI-Kritik: " + q.review.note) : null, h("p", { class: "dim" }, "Nicht automatisch geprüft: " + q.not_checked.join(", "))] : null,
          r.files.includes("contact.jpg") ? [h("h3", {}, "Kontaktbogen"), h("img", { class: "sheet", src: media("contact.jpg"), alt: "Einzelbilder des Videos" })] : null,
          h("h3", {}, "Sprechertext und Untertitel"), h("pre", {}, (r.story?.scenes || []).map((s, i) => `${i + 1}. ${s.lines.join(" ")}`).join("\n")),
          h("h3", {}, "Quellen"), r.story?.sources?.length ? r.story.sources.map((s) => h("div", {}, h("a", { href: /^https?:/.test(s.url) ? s.url : null, target: "_blank", rel: "noreferrer" }, s.url), ` (${s.retrieved})`)) : h("p", { class: "dim" }, "Keine (erfundene Geschichte)."),
          h("h3", {}, "Rechte"), r.assets.map((a) => h("div", { class: "dim" }, `${a.name}: ${a.license}${a.cleared ? "" : " (NICHT geklärt)"}`)),
          h("h3", {}, "Messwerte und manueller Upload"), plat,
          h("div", { class: "grid" }, Object.entries(inputs).map(([k, el]) => h("label", {}, k, el))),
          h("div", { class: "row" }, btn("Messwerte speichern", () => act(`/api/reels/${r.id}/metrics`, { platform: plat.value, ...Object.fromEntries(Object.entries(inputs).map(([k, el]) => [k, el.value])) })),
            btn("Als veröffentlicht markieren", () => act(`/api/reels/${r.id}/published`, { platform: plat.value }))),
          r.metrics.map((m) => h("div", { class: "dim" }, `${when(m.measured_at)} ${m.platform}: ${m.views ?? "–"} Aufrufe, ${m.likes ?? "–"} Likes`)))),
    ];
  },
};

function render() {
  document.querySelectorAll("nav button").forEach((b) => b.classList.toggle("active", b.dataset.view === view));
  $("#main").replaceChildren(...views[view]().flat(3).filter(Boolean));
  $("#system").textContent = S.accounts.tiktok ? "TikTok verbunden" : "TikTok nicht verbunden";
}

async function refresh(force) {
  try {
    S = await api("/api/state");
    if (view === "reel" && current && force) current = await api(`/api/reels/${current.id}`);
    // Nur neu zeichnen, wenn sich etwas geändert hat: laufende Videos und Eingaben bleiben stehen
    const sig = JSON.stringify([S.jobs.map((j) => [j.id, j.state, j.progress]), S.publications.map((p) => [p.id, p.state]), S.uploads.map((u) => u.id)]);
    const typing = ["INPUT", "SELECT", "TEXTAREA"].includes(document.activeElement.tagName);
    const playing = [...document.querySelectorAll("video")].some((v) => !v.paused);
    if (force || (sig !== seen && !typing && !playing && (view === "neu" || view === "videos"))) {
      seen = sig;
      render();
    }
    drawLive();
  } catch (e) {
    toast("Server nicht erreichbar");
  }
}

function show(v) { view = v; render(); }
async function open(id) { current = await api(`/api/reels/${id}`); show("reel"); }

document.querySelectorAll("nav button").forEach((b) => b.addEventListener("click", () => show(b.dataset.view)));
refresh(true);
setInterval(() => refresh(false), 2500);

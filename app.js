"use strict";
/* Page side of the site. The 3D stage is Godot; the two talk through
   sagar.send(json) (page to stage) and sagar.on(json) (stage to page). */
const $ = s => document.querySelector(s);
const rupee = n => "₹" + n.toLocaleString("en-IN");
const esc = s => String(s).replace(/[&<>"']/g, c => "&#" + c.charCodeAt(0) + ";");

const COPY = {
  vayu:  { coach: "A/C seater", note: "12.4 m, two axles", layout: "2 + 2", layoutNote: "Reclining seats, 44 in all", arrive: "07:30", time: "11 h 15 min",
           tag: "The easy fare to the sea", desc: "Forty-four reclining seats, a big window on every row and a screen in front of each one. The lowest fare we run." },
  bijli: { coach: "Electric business class", note: "12.4 m, battery electric", layout: "2 + 1", layoutNote: "Leg rests, only 27 seats", arrive: "08:00", time: "11 h",
           tag: "No engine noise, all night", desc: "Our battery-electric coach. Wide quilted seats with leg rests, three to a row, and nothing rumbling underneath you." },
  neela: { coach: "Seater and sleeper", note: "14.6 m, three axles", layout: "2 + 1, two decks", layoutNote: "Seats below, berths above", arrive: "07:45", time: "10 h 15 min",
           tag: "Sit below or stretch out above", desc: "Seats on the lower deck and curtained berths over them, so friends on different budgets can share one bus." },
  agni:  { coach: "A/C sleeper", note: "14.6 m, three axles", layout: "2 + 1, two decks", layoutNote: "Flat berths on both decks", arrive: "07:50", time: "9 h 50 min",
           tag: "Lie flat, wake up in Goa", desc: "Full-length berths on both decks, each with a quilted mattress, blanket, reading light and its own screen." },
  raja:  { coach: "Private suites", note: "14.6 m, three axles", layout: "1 + 1, two decks", layoutNote: "Twenty suites, no neighbours", arrive: "08:15", time: "9 h 45 min",
           tag: "One suite a side, no neighbours", desc: "Extra-wide beds with a side table and a curtain you can shut. Every suite has its own window." },
};
const BOARDING = [["Majestic", 0], ["Yeshwanthpur", 25], ["Peenya", 40], ["Tumakuru Road toll", 60]];
const MAX = 6;

let fleet, buses, bus, mode = "loading", deck = "lower", view = "aisle", walk = .06, seatId = "", picks = [], date, riding = false, ready = false;
let hintTimer, taken = new Set(), entering = false;

/* ------------------------------------------------ helpers */
const say = o => window.sagar.send && window.sagar.send(JSON.stringify(o));
const store = { get: () => { try { return JSON.parse(localStorage.getItem("sagar-trips") || "[]"); } catch { return []; } },
                set: v => { try { localStorage.setItem("sagar-trips", JSON.stringify(v)); } catch {} } };
const seatOf = id => bus.seats.find(s => s.id === id);
const hasUpper = b => b.seats.some(s => s.deck === "upper");
const dayKey = d => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
const dayText = k => new Date(k + "T12:00").toLocaleDateString("en-IN", { weekday: "short", day: "numeric", month: "short" });
function rand(s) { let h = 2166136261; for (const c of s) h = Math.imul(h ^ c.charCodeAt(0), 16777619); h ^= h >>> 15; h = Math.imul(h, 2246822507); h ^= h >>> 13; return (h >>> 0) / 4294967296; }
function takenFor(b) {   // sample occupancy, the same every time for one bus and date
  const rate = .22 + .3 * rand(b.id + date), t = new Set(b.seats.filter(s => rand(b.id + date + s.id + "x") < rate).map(s => s.id));
  store.get().filter(x => x.bus === b.id && x.date === date).forEach(x => x.seats.forEach(i => t.add(i)));
  return t;
}
// seats this visitor has booked on this bus and date
const yours = () => new Set(store.get().filter(t => t.bus === bus.id && t.date === date).flatMap(t => t.seats));
function hint(t, ms = 3200) { const h = $("#hint"); h.textContent = t; h.classList.add("on"); clearTimeout(hintTimer); hintTimer = setTimeout(() => h.classList.remove("on"), ms); }
function what(s) {
  const side = s.window ? "Window" : "Aisle";
  return s.kind === "seat" ? `${side} seat` : bus.layout === "suite11" ? "Window suite" : `${side} berth`;
}
const addMinutes = (t, m) => { const [h, n] = t.split(":").map(Number), x = (h * 60 + n + m) % 1440; return String(Math.floor(x / 60)).padStart(2, "0") + ":" + String(x % 60).padStart(2, "0"); };

/* ------------------------------------------------ drawing */
function setMode(m) {
  mode = m; document.body.dataset.mode = m;
  if (m === "aisle" || m === "top") drawAisle();
  measure();
}
function measure() {
  const el = mode === "aisle" || mode === "top" ? $("#aisle") : $("#hero");
  say({ cmd: "panel", h: Math.min(.62, (el.offsetHeight + 20) / innerHeight) });
}
function paint() {
  const r = document.documentElement.style;
  r.setProperty("--paint", bus.ui); r.setProperty("--trim", bus.paint.trim);
}
function drawHero() {
  const c = COPY[bus.id], left = bus.seats.length - taken.size, from = Math.min(...bus.seats.map(s => s.price));
  $("#tag").textContent = c.tag; $("#desc").textContent = c.desc; $("#enter").textContent = `Step inside ${bus.name}`;
  $("#tabs").innerHTML = buses.map(b => `<button role="tab" aria-selected="${b === bus}" data-id="${b.id}" style="--a:${b.paint.base};--b:${b.paint.accent}"><i></i>${b.name}</button>`).join("");
  const f = (t, d, s = "", k = "") => `<div><dt>${t}</dt><dd class="${k}">${d}</dd>${s}</div>`;
  $("#facts").innerHTML =
    f("Coach", `${c.coach}<small>${c.note}</small>`) + f("Layout", `${c.layout}<small>${c.layoutNote}</small>`) +
    f("Leaves and arrives", `${bus.depart} to ${c.arrive}<sup>+1</sup><small>${fleet.route.boarding} to Panaji</small>`) +
    f("Journey", `${c.time}<small>${fleet.route.km} km</small>`) +
    f("Seats left", `${left} of ${bus.seats.length}`, `<div class="meter"><i style="width:${left / bus.seats.length * 100}%"></i></div>`, "big") +
    f("Fares from", rupee(from), "", "big");
}
function drawMap() {
  const [x0, x1] = bus.span, W = x1 - x0 + 2.1, H = 2.66;
  let s = `<svg viewBox="0 0 ${W.toFixed(2)} ${H}" role="group" aria-label="${deck === "upper" ? "Upper" : "Lower"} deck seat map, front of the bus on the right">
    <path class="hull" d="M.25 .03H${W - .75}Q${W - .05} .03 ${W - .04} ${H / 2}Q${W - .05} ${H - .03} ${W - .75} ${H - .03}H.25Q.03 ${H - .03} .03 ${H - .25}V.25Q.03 .03 .25 .03z"/>`;
  const own = yours();
  for (const q of bus.seats.filter(q => q.deck === deck)) {
    const st = picks.includes(q.id) || own.has(q.id) ? "mine" : taken.has(q.id) ? "taken" : "free", berth = q.kind !== "seat";
    const w = berth ? q.l - .12 : .58, h = Math.min(q.w - .05, .8), x = q.x - x0 + .1 - (berth ? .36 : .3), y = H / 2 - q.y - h / 2;
    s += `<g class="${st}${own.has(q.id) ? " own" : ""}" role="button" tabindex="0" data-id="${q.id}" aria-label="${what(q)} ${q.id}, ${st === "free" ? rupee(q.price) : own.has(q.id) ? "booked, yours" : st === "mine" ? "picked" : "booked"}"><rect class="s" x="${x.toFixed(3)}" y="${y.toFixed(3)}" width="${w.toFixed(3)}" height="${h.toFixed(3)}" rx=".1"/><text x="${(x + w / 2).toFixed(3)}" y="${(y + h / 2).toFixed(3)}">${q.id}</text></g>`;
  }
  s += `<circle class="you" id="you" r=".1" cy="${H / 2 + (bus.layout === "seat22" || bus.layout === "suite11" ? 0 : -.22)}"/></svg>`;
  const m = $("#map"), keep = m.scrollLeft, had = m.dataset.of === bus.id;
  m.innerHTML = s; m.dataset.of = bus.id; moveYou();
  if (had) m.scrollLeft = keep;   // on phones the map scrolls sideways
}
function moveYou() {
  const y = $("#you"), m = $("#map"); if (!y) return;
  y.setAttribute("cx", .65 + walk * (bus.span[1] - bus.span[0] - 1.15)); y.style.display = view === "top" ? "none" : "";
  if (m.scrollWidth > m.clientWidth) m.scrollLeft = walk * (m.scrollWidth - m.clientWidth);
}
function drawAisle() {
  drawMap();
  $("#deckSeg").hidden = !hasUpper(bus); $("#deckSeg").style.display = hasUpper(bus) ? "" : "none";
  document.querySelectorAll("#deckSeg button").forEach(b => b.setAttribute("aria-pressed", b.dataset.deck === deck));
  document.querySelectorAll("#viewSeg button").forEach(b => b.setAttribute("aria-pressed", b.dataset.view === view));
  const sum = picks.reduce((a, i) => a + seatOf(i).price, 0);
  $("#picked").innerHTML = picks.length ? picks.map(i => `<button class="unpick" data-un="${i}" aria-label="Remove ${i}">${i} ×</button>`).join("") : "Pick a green seat to sit in it and see the view.";
  $("#total").textContent = rupee(sum); $("#continue").disabled = !picks.length; $("#walk").value = walk;
}
function ticket(t) {
  const b = buses.find(x => x.id === t.bus), c = COPY[b.id], r = fleet.route;
  return `<div class="ticket" style="--tp:${b.ui}"><div class="strip"><b>${b.name}</b><span>${esc(t.kind)}</span></div>
    <div class="a"><div class="legs"><b>${r.from_code}</b><i></i><b>${r.to_code}</b></div><div class="towns"><span>${r.from} ${t.leaves}</span><span>${r.to} ${c.arrive}</span></div>
    <div class="meta"><div><span>Date</span>${dayText(t.date)}</div><div><span>Board at</span>${esc(t.board)}</div><div><span>Fare</span>${rupee(t.fare)}</div></div></div>
    <div class="b"><em class="${t.seats.length > 1 ? "many" : ""}">${t.seats.join(" ")}</em><div class="bars"></div></div></div>`;
}
function drawSeat() {
  const s = seatOf(seatId), n = buses[(buses.indexOf(bus) + 1) % buses.length], mine = picks.includes(seatId);
  $("#pass").innerHTML = ticket({ bus: bus.id, kind: what(s) + (hasUpper(bus) ? `, ${s.deck} deck` : ""), leaves: bus.depart, date, board: fleet.route.boarding, fare: s.price, seats: [seatId] }).replace(/^<div class="ticket"[^>]*>|<\/div>$/g, "");
  $("#book").textContent = `Book ${seatId} for ${rupee(s.price)}`;
  $("#add").textContent = mine ? "Remove this seat" : "Add and pick more"; $("#nextBus").textContent = `See ${n.name}`;
}
function drawWhere() { $("#where").innerHTML = `<b>${bus.name}</b><span>${COPY[bus.id].coach}</span>`; }

/* ------------------------------------------------ actions */
function pushSeats() { const map = {}; taken.forEach(i => map[i] = "taken"); yours().forEach(i => map[i] = "mine"); picks.forEach(i => map[i] = "mine"); say({ cmd: "seats", map }); }
function choose(id, tell = true) {
  if (!ready || entering) return;
  if (bus && id === bus.id && !tell) return;
  bus = buses.find(b => b.id === id); picks = []; taken = takenFor(bus); deck = "lower"; view = "aisle"; walk = .06;
  paint(); drawHero(); drawWhere(); if (tell) { say({ cmd: "select", id }); } pushSeats(); requestAnimationFrame(measure);
  try { history.replaceState(null, "", "#" + id); } catch {}
}
const step = d => choose(buses[(buses.indexOf(bus) + d + buses.length) % buses.length].id);
function enter() { if (entering || mode !== "hero") return; entering = true; walk = .06; view = "aisle"; deck = "lower"; pushSeats(); setMode("fly"); say({ cmd: "enter" }); }
function sit(id) {
  if (!seatOf(id)) return;
  if (yours().has(id)) return hint(`${id} is your seat. To change it, cancel the trip in My trips.`, 4200);
  if (taken.has(id)) return hint(`${id} is already booked. Green seats are free.`);
  seatId = id; deck = seatOf(id).deck; say({ cmd: "aisle", deck }); say({ cmd: "sit", id });
}
function toAisle() { view = "aisle"; say({ cmd: "aisle", go: true, deck, t: walk }); }
function setDeck(d) { deck = d; say({ cmd: "aisle", deck: d }); say(view === "top" ? { cmd: "top" } : { cmd: "aisle", go: true }); }
function setView(v) { view = v; say(v === "top" ? { cmd: "top" } : { cmd: "aisle", go: true, t: walk }); }
function outside() { say({ cmd: "exit" }); }
function toggle(id) {
  if (picks.includes(id)) picks = picks.filter(i => i !== id);
  else if (picks.length >= MAX) { hint(`You can book up to ${MAX} seats at a time.`); return false; }
  else picks.push(id);
  pushSeats(); return true;
}
function checkout() {
  const sum = picks.reduce((a, i) => a + seatOf(i).price, 0);
  $("#form").innerHTML = `<h2>Passenger names</h2><p>${bus.name}, ${dayText(date)}, ${fleet.route.from} to ${fleet.route.to}</p>
    ${picks.map((i, k) => `<label class="field">${what(seatOf(i))} ${i}<input name="p${k}" required minlength="2" maxlength="60" pattern=".*\\S.*\\S.*" autocomplete="${k ? "off" : "name"}" placeholder="Full name"><small>Enter the passenger's name.</small></label>`).join("")}
    <label class="field">Boarding point<select name="board">${BOARDING.map(([n, m]) => `<option value="${n}">${n}, ${addMinutes(bus.depart, m)}</option>`).join("")}</select></label>
    <div class="bill"><span>${picks.length} ${picks.length > 1 ? "seats" : "seat"}, taxes included</span><b>${rupee(sum)}</b></div>
    <p>This is a demo booking. No payment is taken and names stay in this browser.</p>
    <div class="acts" style="margin-top:16px"><button type="button" class="plain" data-close>Keep looking</button><button class="go" value="ok">Confirm booking</button></div>`;
  $("#checkout").showModal();
}
function confirmBooking(e) {
  e.preventDefault();
  const f = new FormData(e.target), board = f.get("board"), mins = BOARDING.find(x => x[0] === board)[1];
  const kinds = [...new Set(picks.map(i => what(seatOf(i))))];
  const t = { id: Date.now().toString(36), bus: bus.id, date, seats: [...picks], names: picks.map((_, k) => f.get("p" + k).trim()), board, leaves: addMinutes(bus.depart, mins),
              fare: picks.reduce((a, i) => a + seatOf(i).price, 0), kind: kinds.length > 1 ? "Mixed seats" : kinds[0] };
  store.set([t, ...store.get()]); picks = []; taken = takenFor(bus); pushSeats(); drawHero(); if (mode !== "hero") drawAisle();
  $("#form").innerHTML = `<h2>Booking confirmed</h2><p>Be at ${esc(board)} by ${addMinutes(t.leaves, 1425)}. The ticket is saved in My trips.</p>${ticket(t)}<p>${t.names.map(esc).join(", ")}</p><div class="acts"><button type="button" class="go" data-done>Done</button></div>`;
}
function trips() {
  const all = store.get();
  $("#tripList").innerHTML = `<h2>My trips</h2>` + (all.length ? all.map(t => `<div class="trip">${ticket(t)}<div class="acts" style="justify-content:space-between;align-items:center"><span>${t.names.map(esc).join(", ")}</span><button class="plain" data-cancel="${esc(t.id)}">Cancel trip</button></div></div>`).join("")
    : `<p>No trips yet. Step inside a bus and pick a seat to book your first one.</p>`) + `<p style="margin-top:14px">Questions? <a href="mailto:sagarganiger07@gmail.com">sagarganiger07@gmail.com</a></p><div class="acts" style="margin-top:14px"><button class="go" data-close>Close</button></div>`;
  if (!$("#mytrips").open) $("#mytrips").showModal();
}

/* ------------------------------------------------ sound: sea and road, made on the fly */
const audio = { ctx: null, on: false };
function sound() {
  if (!audio.ctx) {
    const C = audio.ctx = new (window.AudioContext || webkitAudioContext)(), n = C.sampleRate * 4, buf = C.createBuffer(1, n, C.sampleRate), d = buf.getChannelData(0);
    let b = 0; for (let i = 0; i < n; i++) { b = (b + .02 * (Math.random() * 2 - 1)) / 1.02; d[i] = b * 3.5; }
    const src = () => { const s = C.createBufferSource(); s.buffer = buf; s.loop = true; s.start(); return s; }, gain = v => { const g = C.createGain(); g.gain.value = v; return g; };
    audio.master = gain(0); audio.master.connect(C.destination);
    const sea = gain(.35), lfo = C.createOscillator(), depth = gain(.22), lp = C.createBiquadFilter(); lp.type = "lowpass"; lp.frequency.value = 900; lfo.frequency.value = .11; lfo.connect(depth).connect(sea.gain); lfo.start();
    src().connect(lp).connect(sea).connect(audio.master);
    audio.road = gain(0); const rf = C.createBiquadFilter(); rf.type = "lowpass"; rf.frequency.value = 210; src().connect(rf).connect(audio.road).connect(audio.master);
    const hum = C.createOscillator(), hg = gain(.05); hum.type = "triangle"; hum.frequency.value = 62; hum.connect(hg).connect(audio.road); hum.start();
  }
  audio.on = !audio.on; audio.ctx.resume(); mix();
  $("#sound").setAttribute("aria-pressed", audio.on); $("#sound").textContent = audio.on ? "Sound on" : "Sound off";
}
function mix() { if (!audio.ctx) return; const t = audio.ctx.currentTime; audio.master.gain.setTargetAtTime(audio.on ? .5 : 0, t, .3); audio.road.gain.setTargetAtTime(riding ? 1.5 : 0, t, 1.2); }
function ride() { riding = !riding; say({ cmd: "ride", on: riding }); $("#ride").setAttribute("aria-pressed", riding); $("#ride").textContent = riding ? "Stop driving" : "Start driving"; mix(); }

/* ------------------------------------------------ messages from the 3D stage */
function onStage(json) {
  const m = JSON.parse(json);
  switch (m.ev) {
    case "loading": progress(.8 + .2 * m.p); break;
    case "ready": ready = true; choose(m.id, false); bus = null; choose(m.id, false); setMode("hero"); $("#loader").classList.add("gone"); hint("Drag to look around the bus"); setTimeout(() => $("#loader").remove(), 900); break;
    case "dip": $("#dip").className = "on"; break;
    case "mode":
      if (m.mode === "aisle" || m.mode === "hero") { $("#dip").className = "off"; }
      if (m.mode === "aisle") { if (entering) hint(matchMedia("(pointer:coarse)").matches ? "Drag to look around. Tap a glowing seat to sit in it." : "Drag to look around. Click a glowing seat to sit in it.", 5200); entering = false; view = "aisle"; }
      if (m.mode === "seat") { drawSeat(); hint("Drag to look around. This is the view from " + m.id + "."); }
      if (m.mode === "hero") entering = false;
      setMode(m.mode); break;
    case "pick": sit(m.id); break;
    case "walk": walk = m.t; $("#walk").value = walk; moveYou(); break;
    case "hover": {
      document.querySelectorAll("#map .hot").forEach(g => g.classList.remove("hot"));
      if (!m.id) { $("#hint").classList.remove("on"); break; }
      $(`#map g[data-id="${m.id}"]`)?.classList.add("hot"); const s = seatOf(m.id);
      hint(yours().has(m.id) ? `${m.id} is your seat` : taken.has(m.id) ? `${m.id} is booked` : `${what(s)} ${m.id}, ${rupee(s.price)}`, 2500); break;
    }
  }
}
const coach = $("#coach"), still = matchMedia("(prefers-reduced-motion:reduce)").matches;
let shown = -1;
function progress(p) { if (p > shown) { shown = p; $("#bar").style.transform = `scaleX(${p.toFixed(3)})`; } }
function drive() {
  // The coach drives past again and again until the site is ready. It never waits for the download, and the browser runs
  // these two endless animations by itself, so they keep going while the page is busy starting the 3D engine.
  const wheels = [...coach.querySelectorAll(".wheel img")], w = coach.offsetWidth, r = wheels[0].parentNode.offsetWidth / 2 * .98;
  const turn = 2 * Math.PI / 7.8 * 1000, duration = (innerWidth + w) / (2 * Math.PI * r) * turn;    // wheels roll exactly as far as the coach moves
  const old = coach.getAnimations()[0], at = old ? old.effect.getComputedTiming().progress : .12;   // keep its place when the window changes size
  for (const a of coach.getAnimations({ subtree: true })) a.cancel();
  coach.animate([{ transform: "translateX(-100%)" }, { transform: "translateX(100vw)" }], { duration, iterations: Infinity }).currentTime = at * duration;
  for (const x of wheels) x.animate([{ transform: "none" }, { transform: "translateX(-100%)" }], { duration: turn, iterations: Infinity, easing: "steps(24)" });
}
Promise.allSettled([...coach.querySelectorAll("img")].map(i => i.decode())).then(() => {      // body and wheels appear together
  if (!still) { drive(); addEventListener("resize", () => coach.isConnected && drive()); }
  coach.classList.add("on");
});

/* ------------------------------------------------ start */
window.sagar = {
  on: onStage, send: null, first: location.hash.slice(1),
  async boot(config) {
    try {
      const missing = Engine.getMissingFeatures({ threads: false });
      if (missing.length) throw new Error("webgl");
      fleet = await (await fetch("fleet.json")).json(); buses = fleet.buses; setup();
      // Godot first compiles a catch-all version of every shader with lamp, spot and area lights. This scene
      // only has the sun, so leave that code out: it cuts the first load by more than half a minute on Windows.
      const P = WebGL2RenderingContext.prototype, src = P.shaderSource;
      P.shaderSource = function (sh, t) {
        // Versions this scene never draws with (instanced meshes, no sun or fog): give the compiler an empty shader instead.
        const scene = t.includes("#define BASE_PASS"), depth = t.includes("#define MODE_RENDER_DEPTH");
        if (scene && (/^#define USE_INSTANCING/m.test(t) || (!depth && !t.includes("#define DISABLE_LIGHT_OMNI"))))
          return src.call(this, sh, "#version 300 es\nprecision mediump float;\n" + (this.getShaderParameter(sh, this.SHADER_TYPE) === this.VERTEX_SHADER ? "void main(){gl_Position=vec4(0.0);}" : "out vec4 c;void main(){c=vec4(0.0);}"));
        if (t.includes("#define BASE_PASS") && !t.includes("#define DISABLE_LIGHT_OMNI"))
          t = t.replace(/^(#version[^\n]*\n)/, "$1#define DISABLE_LIGHTMAP\n#define DISABLE_LIGHT_OMNI\n#define DISABLE_LIGHT_SPOT\n#define DISABLE_LIGHT_AREA\n");
        return src.call(this, sh, t);
      };
      // Laptops with two graphics chips: ask for the faster one.
      const c = $("#canvas"), get = c.getContext.bind(c); c.getContext = (t, o) => get(t, { ...o, powerPreference: "high-performance" });
      // Chips built into laptops and phones start one picture-quality step lower.
      const g = document.createElement("canvas").getContext("webgl2", { powerPreference: "high-performance" }), x = g && g.getExtension("WEBGL_debug_renderer_info");
      const chip = g ? String(g.getParameter(x ? x.UNMASKED_RENDERER_WEBGL : g.RENDERER)) : "";
      window.sagar.light = /Intel|Mali|Adreno|PowerVR|SwiftShader|Basic Render/i.test(chip) && !/Arc/.test(chip) || matchMedia("(pointer:coarse)").matches;
      g?.getExtension("WEBGL_lose_context")?.loseContext();
      await new Engine(config).startGame({ onProgress: (a, b) => b > 0 && progress(.78 * a / b) });
    } catch (e) {
      console.error(e);
      coach.getAnimations({ subtree: true }).forEach(a => a.pause());
      $("#loadText").textContent = e.message === "webgl" ? "Your browser can't show 3D here. Turn on hardware acceleration or try the latest Chrome, Edge or Firefox." : "The buses didn't load. Check your connection and refresh the page.";
    }
  },
};
function setup() {
  $("#routeText").textContent = `${fleet.route.from} to ${fleet.route.to}`;
  const today = new Date();
  $("#date").innerHTML = Array.from({ length: 10 }, (_, i) => { const d = new Date(today); d.setDate(d.getDate() + i); const k = dayKey(d); return `<option value="${k}">${i ? dayText(k) : "Tonight, " + dayText(k)}</option>`; }).join("");
  date = $("#date").value;
  $("#date").onchange = e => { date = e.target.value; picks = []; taken = takenFor(bus); pushSeats(); drawHero(); };
  $("#tabs").onclick = e => { const b = e.target.closest("[data-id]"); if (b && b.dataset.id !== bus.id) choose(b.dataset.id); };
  $("#prev").onclick = () => step(-1); $("#next").onclick = () => step(1); $("#enter").onclick = enter; $("#leave").onclick = outside;
  $("#home").onclick = e => { e.preventDefault(); if (["aisle", "top", "seat"].includes(mode)) outside(); };
  $("#ride").onclick = ride; $("#sound").onclick = sound; $("#trips").onclick = trips;
  $("#deckSeg").onclick = e => e.target.dataset.deck && setDeck(e.target.dataset.deck);
  $("#viewSeg").onclick = e => e.target.dataset.view && setView(e.target.dataset.view);
  $("#walk").oninput = e => { walk = +e.target.value; say({ cmd: "aisle", t: walk }); moveYou(); };
  $("#map").onclick = e => { const g = e.target.closest("[data-id]"); if (g) sit(g.dataset.id); };
  $("#map").onkeydown = e => { const g = e.target.closest("[data-id]"); if (g && (e.key === "Enter" || e.key === " ")) { e.preventDefault(); sit(g.dataset.id); } };
  $("#picked").onclick = e => { const i = e.target.dataset.un; if (i) { toggle(i); drawAisle(); } };
  $("#continue").onclick = checkout;
  $("#book").onclick = () => { if (picks.includes(seatId) || toggle(seatId)) checkout(); };
  $("#add").onclick = () => { if (toggle(seatId)) toAisle(); };
  $("#toAisle").onclick = toAisle;
  $("#nextBus").onclick = () => { step(1); };
  $("#form").onsubmit = confirmBooking;
  document.addEventListener("click", e => {
    if (e.target.matches("[data-close]")) e.target.closest("dialog").close();
    if (e.target.matches("[data-done]")) { $("#checkout").close(); if (mode === "seat") toAisle(); }
    if (e.target.dataset?.cancel) { store.set(store.get().filter(t => t.id !== e.target.dataset.cancel)); taken = takenFor(bus); pushSeats(); drawHero(); if (mode === "aisle" || mode === "top") drawAisle(); trips(); }
  });
  addEventListener("resize", measure);
  addEventListener("keydown", e => {
    if (document.querySelector("dialog[open]") || /SELECT|INPUT/.test(e.target.tagName)) return;
    if (mode === "hero") { if (e.key === "ArrowRight") step(1); if (e.key === "ArrowLeft") step(-1); }
    else if (e.key === "Escape") mode === "seat" ? toAisle() : outside();
    else if (mode === "aisle" && /^(Arrow(Up|Down)|w|s)$/.test(e.key)) { walk = Math.min(1, Math.max(0, walk + (/Up|w/.test(e.key) ? .03 : -.03))); say({ cmd: "aisle", t: walk }); $("#walk").value = walk; moveYou(); }
  });
}

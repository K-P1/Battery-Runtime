"use strict";
const $ = (id) => document.getElementById(id),
  ids = [
    "voltage",
    "manual",
    "load",
    "dod",
    "eff",
    "chargeMethod",
    "amps",
    "batWatts",
    "sourceW",
    "srcV",
    "srcA",
    "pf",
    "house",
    "conversion",
    "limit",
    "chargeV",
    "target",
    "chargeEff",
    "taper",
    "health",
    "idle",
  ];
const defaults = Object.fromEntries(
  ids.map((id) => [
    id,
    $(id).type === "checkbox" ? $(id).checked : $(id).value,
  ]),
);
let tab = "run",
  socMode = "load",
  voltageByMode = { load: "48.24", rest: "49.74" },
  modes = {
    ac: {
      method: "amps",
      chargeV: "58.4",
      amps: "16",
      batWatts: "1100",
      sourceW: "1500",
      srcV: "230",
      srcA: "7",
      house: "500",
      pf: "95",
    },
    pv: {
      method: "source",
      chargeV: "54.4",
      amps: "12",
      batWatts: "600",
      sourceW: "915",
      srcV: "190",
      srcA: "4.8",
      house: "302",
      pf: "100",
    },
  };
const modeFields = [
  "amps",
  "batWatts",
  "sourceW",
  "srcV",
  "srcA",
  "house",
  "pf",
  "chargeV",
];
function modeSave() {
  if (tab === "run") return;
  let m = modes[tab];
  m.method = $("chargeMethod").value;
  for (const k of modeFields) m[k] = $(k).value;
}
function modeLoad() {
  if (tab === "run") return;
  let m = modes[tab];
  $("chargeMethod").value = m.method;
  for (const k of modeFields) $(k).value = m[k];
}
function store() {
  modeSave();
  try {
    localStorage.setItem(
      "battery-run-v1",
      JSON.stringify({
        tab,
        socMode,
        modes,
        voltageByMode,
        values: Object.fromEntries(
          ids.map((id) => [
            id,
            $(id).type === "checkbox" ? $(id).checked : $(id).value,
          ]),
        ),
      }),
    );
  } catch (e) {}
}
try {
  let a = JSON.parse(localStorage.getItem("battery-run-v1") || "null");
  if (a) {
    if (["run", "ac", "pv"].includes(a.tab)) tab = a.tab;
    if (["load", "rest", "manual"].includes(a.socMode)) socMode = a.socMode;
    for (const id of ids) {
      if (a.values && id in a.values) {
        if ($(id).type === "checkbox") $(id).checked = !!a.values[id];
        else if (id !== "voltage") $(id).value = a.values[id];
      }
    }
    if (a.voltageByMode) {
      for (const k of ["load", "rest"]) {
        const v = Number(a.voltageByMode[k]);
        if (
          a.voltageByMode[k] !== "" &&
          Number.isFinite(v) &&
          v >= 40 &&
          v <= 52
        )
          voltageByMode[k] = String(v);
      }
    } else if (
      socMode !== "manual" &&
      a.values &&
      a.values.voltage !== "" &&
      Number.isFinite(Number(a.values.voltage)) &&
      Number(a.values.voltage) >= 40 &&
      Number(a.values.voltage) <= 52
    ) {
      voltageByMode[socMode] = String(Number(a.values.voltage));
    }
    if (a.values && a.values.chargeV !== undefined) {
      for (const k of ["ac", "pv"]) modes[k].chargeV = a.values.chargeV;
    }
    if (a.modes) {
      for (const k of ["ac", "pv"])
        if (a.modes[k]) Object.assign(modes[k], a.modes[k]);
    }
  }
} catch (e) {}
$("voltage").value = voltageByMode[socMode === "rest" ? "rest" : "load"];
const n = (id) => {
    const el = $(id);
    if (el.value.trim() === "" || !el.validity.valid) return NaN;
    return Number(el.value);
  },
  clamp = (x, a, b) => Math.min(b, Math.max(a, x));
const loaded = [
    [42, 0],
    [44.16, 25],
    [46.32, 50],
    [48.24, 75],
    [50.4, 100],
  ],
  rested = [
    [45.43, 0],
    [46.03, 10],
    [46.63, 20],
    [47.26, 30],
    [47.83, 40],
    [48.41, 50],
    [48.96, 60],
    [49.49, 70],
    [49.99, 80],
    [50.47, 90],
    [50.93, 100],
  ];
function interp(v, curve) {
  if (!Number.isFinite(v)) return NaN;
  if (v <= curve[0][0]) return 0;
  for (let i = 1; i < curve.length; i++) {
    let [x, y] = curve[i],
      [a, b] = curve[i - 1];
    if (v <= x) return b + ((v - a) * (y - b)) / (x - a);
  }
  return 100;
}
function time(h) {
  if (!Number.isFinite(h)) return "Not available";
  if (h <= 0) return "0 min";
  if (h >= 1000) return "> 1,000 h";
  let m = Math.round(h * 60);
  return m < 1
    ? "< 1 min"
    : m < 60
      ? `${m} min`
      : `${Math.floor(m / 60)}h ${String(m % 60).padStart(2, "0")}m`;
}
const set = (id, v) => ($(id).textContent = v),
  show = (id, on) => ($(id).hidden = !on),
  fmt = (x, d = 1) => (Number.isFinite(x) ? x.toFixed(d) : "â€”");
function result(hero, sub, l1, v1, l2, v2, w = "") {
  set("hero", hero);
  set("resultSub", sub);
  set("m1Label", l1);
  set("m1", v1);
  set("m2Label", l2);
  set("m2", v2);
  set("resultWarning", w);
  show("resultWarning", !!w);
}
const loadOptions = [
  [100, "100 W", "Very light"],
  [300, "300 W", "Light"],
  [500, "500 W", "Overnight"],
  [800, "800 W", "Busy house"],
  [1500, "1.5 kW", "Heavy"],
  [2000, "2 kW", "Water pump"],
];
const presetOptions = {
  house: [[0, "0 W", "No load"], ...loadOptions],
  health: [
    [100, "100%", "Rated capacity"],
    [90, "90%", "Slight loss"],
    [80, "80%", "Reduced"],
    [60, "60%", "Degraded"],
    [40, "40%", "Severe loss"],
    [20, "20%", "Very low"],
  ],
  idle: [
    [0, "0 W", "Not added"],
    [25, "25 W", "Low"],
    [50, "50 W", "Medium"],
    [75, "75 W", "High"],
    [100, "100 W", "Very high"],
  ],
  amps: [
    [5, "5 A", "Slow"],
    [10, "10 A", "Light"],
    [15, "15 A", "Moderate"],
    [20, "20 A", "Bulk"],
    [22, "22 A", "Reference"],
    [25, "25 A", "Above guidance"],
  ],
  target: [
    [50, "50%", "Half"],
    [75, "75%", "High"],
    [80, "80%", "Bulk target"],
    [90, "90%", "Near full"],
    [100, "100%", "Full"],
  ],
  chargeEff: [
    [70, "70%", "Low"],
    [80, "80%", "Fair"],
    [90, "90%", "Default"],
    [95, "95%", "High"],
    [100, "100%", "Ideal"],
  ],
  conversion: [
    [70, "70%", "Low"],
    [80, "80%", "Fair"],
    [90, "90%", "Default"],
    [95, "95%", "High"],
    [99, "99%", "Near ideal"],
  ],
  pf: [
    [50, "50%", "Low"],
    [75, "75%", "Fair"],
    [90, "90%", "High"],
    [95, "95%", "Default"],
    [100, "100%", "Unity"],
  ],
};
function makePresets(id, options) {
  const grid = $(id + "Presets");
  grid.textContent = "";
  for (const [value, title, desc] of options) {
    const b = document.createElement("button");
    b.type = "button";
    b.dataset.preset = id;
    b.dataset.value = value;
    b.setAttribute("aria-pressed", "false");
    const strong = document.createElement("strong"),
      small = document.createElement("small");
    strong.textContent = title;
    small.textContent = desc;
    b.append(strong, small);
    grid.append(b);
  }
}
for (const [id, options] of Object.entries(presetOptions))
  makePresets(id, options);
function updatePresets() {
  document
    .querySelectorAll("[data-preset]")
    .forEach((b) =>
      b.setAttribute(
        "aria-pressed",
        String(n(b.dataset.preset) === Number(b.dataset.value)),
      ),
    );
}
function voltageGuidance(v, soc, valid) {
  const hint = $("voltageHint");
  let level = "",
    detail = "";
  if (!valid) {
    level = "Check voltage";
    detail = "Enter a valid pre-charge reading.";
  } else if (soc >= 95) {
    level = "Very high / near full";
    detail = "High estimated charge.";
  } else if (soc >= 75) {
    level = "High voltage";
    detail = "Plenty of charge estimated.";
  } else if (soc >= 50) {
    level = "Medium voltage";
    detail = "Approaching the usual daily reserve.";
  } else if (soc >= 25) {
    level = "Low voltage";
    detail = "Below the usual 50% reserve. Recharge soon.";
  } else {
    level = "Very low voltage";
    detail = "Recharge promptly; avoid deep discharge.";
  }
  hint.classList.toggle("low", !valid || soc < 50);
  hint.textContent = "";
  const strong = document.createElement("strong");
  strong.textContent = level;
  hint.append(strong, document.createTextNode(" Â· " + detail));
  set(
    "voltageGuide",
    socMode === "load"
      ? "Under load: high â‰¥48.24 V; medium 46.32â€“48.24 V; low below 46.32 V; very low below 44.16 V. Heavy loads pull voltage down."
      : "Resting: high â‰¥49.74 V; medium 48.41â€“49.74 V; low below 48.41 V; very low below about 46.95 V.",
  );
}
function render() {
  updatePresets();
  document
    .querySelectorAll("[data-tab]")
    .forEach((b) =>
      b.setAttribute("aria-selected", String(b.dataset.tab === tab)),
    );
  document
    .querySelectorAll("[data-soc]")
    .forEach((b) =>
      b.setAttribute("aria-pressed", String(b.dataset.soc === socMode)),
    );
  show("runPanel", tab === "run");
  show("chargePanel", tab !== "run");
  show("voltageField", socMode !== "manual");
  show("manualField", socMode === "manual");
  for (const id of [
    "dod",
    "eff",
    "health",
    "target",
    "chargeEff",
    "conversion",
    "pf",
  ])
    set(id + "Out", $(id).value + "%");
  set("voltageOut", fmt(n("voltage"), 2) + " V");
  set("manualOut", n("manual") + "%");
  show("rateField", tab === "run");
  let v = n("voltage"),
    soc =
      socMode === "manual"
        ? n("manual")
        : interp(v, socMode === "load" ? loaded : rested),
    validSoc = Number.isFinite(soc);
  // Voltage on charge is deliberately not interpreted as full.
  if (socMode !== "manual" && v > 52) {
    soc = NaN;
    validSoc = false;
  }
  set("soc", validSoc ? Math.round(soc) + "%" : "â€”");
  $("socFill").style.width = (validSoc ? soc : 0) + "%";
  $("reserveMarker").style.left = 100 - n("dod") + "%";
  $("reserveMarker").hidden = tab !== "run";
  let sn =
    socMode === "manual"
      ? "Manual SoC overrides the voltage estimate."
      : socMode === "rest"
        ? "Approximate SoC. Rest the battery for at least 6 hours, preferably 24, without charging or discharging."
        : "Approximate SoC. Heavy loads can make the battery voltage and estimated charge appear lower.";
  if (socMode !== "manual" && v > 52)
    sn =
      "Voltage too high for discharge/rest estimation. Use a pre-charge reading or manual SoC.";
  else if (socMode === "rest" && v < 46.03)
    sn += " Below 10% is extrapolated; recharge promptly.";
  else if (socMode === "load" && v < 42)
    sn += " Below the reference range; do not continue discharging.";
  set("socNote", sn);
  if (socMode !== "manual") voltageGuidance(v, soc, validSoc);
  let cap = (220 * n("health")) / 100,
    eta = n("eff") / 100,
    floor = 100 - n("dod");
  set(
    "reserveNote",
    `Reserve: ${floor}% SoC. Only charge above this reserve is counted as available.`,
  );
  show("dodWarning", n("dod") > 50);
  set(
    "dodWarning",
    n("dod") >= 80
      ? "Very deep discharge can severely shorten battery life. The inverter may cut out much earlier."
      : "More than 50% DoD can shorten battery life.",
  );
  if (tab === "run") {
    set("resultLabel", "Estimated backup remaining");
    let load = n("load"),
      idle = n("idle");
    set(
      "loadHint",
      !Number.isFinite(load)
        ? "Enter a load from 0 to 6,200 W."
        : load < 400
          ? "Light load: a few small appliances."
          : load < 1000
            ? "Medium load: typical household use."
            : "Heavy load: expect greater voltage sag and reduced runtime.",
    );
    let draw = (load / eta + idle) / 48,
      usable = validSoc ? Math.max(0, soc - floor) / 100 : NaN;
    const k = 1.15,
      factor =
        Number.isFinite(draw) && Number.isFinite(cap) && draw > 0
          ? Math.min(1, Math.pow(cap / 20 / draw, k - 1))
          : 1;
    const rateValid = Number.isFinite(draw) && Number.isFinite(cap);
    set(
      "rateLabel",
      !rateValid
        ? "Enter valid discharge settings"
        : draw === 0
          ? "No discharge"
          : load < 400
            ? "Light load"
            : load < 1000
              ? "Medium load"
              : "Heavy load",
    );
    set(
      "rateDetail",
      rateValid
        ? fmt(draw) +
            " A battery draw Â· " +
            Math.round((1 - factor) * 100) +
            "% estimated capacity reduction from discharge speed."
        : "Enter load, efficiency, health and idle draw to calculate.",
    );
    if (!validSoc || ![draw, cap, eta, floor].every(Number.isFinite)) {
      result(
        "Check inputs",
        "Enter a valid SoC and load.",
        "Usable AC energy",
        "â€”",
        "Battery draw",
        "â€”",
      );
      return;
    }
    let hours = draw > 0 ? (cap * usable * factor) / draw : NaN;
    let energy =
      draw > 0 ? (hours * load) / 1000 : (cap * 48 * usable * eta) / 1000;
    let warn =
      usable === 0
        ? "Selected reserve already reached. Recharge rather than continue discharging."
        : draw === 0
          ? "No drain entered. Set load or inverter idle consumption to estimate runtime."
          : load > 1500
            ? "High load: voltage sag and the inverter cutoff can substantially shorten this estimate."
            : "";
    result(
      usable === 0 ? "0 min" : draw === 0 ? "No load" : time(hours),
      `To ${floor}% SoC reserve Â· ${Math.round(usable * 100)}% of effective capacity available`,
      "Usable AC energy",
      fmt(energy, 2) + " kWh",
      "Battery draw",
      fmt(draw) + " A",
      warn,
    );
    return;
  }
  set(
    "resultLabel",
    tab === "ac"
      ? "Estimated AC recharge time"
      : "Estimated solar recharge time",
  );
  set("chargeTitle", tab === "ac" ? "AC charge inputs" : "Solar charge inputs");
  let method = $("chargeMethod").value,
    source = method === "source" || method === "vi";
  show("ampsField", method === "amps");
  show("wattsField", method === "watts");
  show("sourceFields", source);
  show("sourceWField", method === "source");
  show("viFields", method === "vi");
  show("pfField", method === "vi" && tab === "ac");
  show("chargeVField", true);
  set(
    "sourceWLabel",
    tab === "ac"
      ? "Total grid/generator input power"
      : "PV array power (actual)",
  );
  set("srcVLabel", tab === "ac" ? "AC input voltage" : "PV input voltage");
  set("srcALabel", tab === "ac" ? "AC input current" : "PV input current");
  let amps,
    raw,
    volts = n("chargeV"),
    sourcePower,
    loadDraw,
    limit = n("limit");
  if (method === "amps") amps = n("amps");
  else if (method === "watts") amps = n("batWatts") / volts;
  else {
    sourcePower =
      method === "source"
        ? n("sourceW")
        : n("srcV") * n("srcA") * (tab === "ac" ? n("pf") / 100 : 1);
    let load = n("house");
    loadDraw = tab === "pv" ? load / eta + n("idle") : load;
    raw = ((sourcePower - loadDraw) * n("conversion")) / 100;
    amps = Math.min(limit, Math.max(0, raw) / volts);
  }
  let target = n("target"),
    efficiency = n("chargeEff") / 100,
    need = validSoc ? (Math.max(0, target - soc) / 100) * cap : NaN;
  set(
    "chargeNote",
    method === "amps" || method === "watts"
      ? "Direct battery readings already account for house load. Voltage Ã— amps gives charging watts; amps determine how fast Ah are restored."
      : tab === "pv"
        ? "PV first supplies the entered AC load (including inverter losses and any added idle draw), then surplus charges the battery. Enter only the load supplied by PV if grid power is also present. Solar power varies throughout the day."
        : "AC assumes steady grid/generator power and that the entered household load is supplied by it.",
  );
  const power = amps * volts;
  set(
    "chargePower",
    Number.isFinite(power)
      ? fmt(power, 0) + " W into battery"
      : "Check charging inputs",
  );
  set(
    "powerDetail",
    source
      ? Number.isFinite(power)
        ? `${fmt(sourcePower, 0)} W source âˆ’ ${fmt(loadDraw, 0)} W load draw = ${fmt(Math.max(0, sourcePower - loadDraw), 0)} W surplus before charger losses and current limit.`
        : "Enter valid source, load, efficiency and voltage readings."
      : Number.isFinite(power)
        ? `${fmt(volts)} V Ã— ${fmt(amps)} A = ${fmt(power, 0)} W. House load is already excluded.`
        : "Enter valid battery voltage and current.",
  );
  if (
    !validSoc ||
    !Number.isFinite(amps) ||
    !Number.isFinite(volts) ||
    !Number.isFinite(need) ||
    !Number.isFinite(efficiency) ||
    (tab === "pv" && source && !Number.isFinite(eta))
  ) {
    result(
      "Check inputs",
      "Use a valid pre-charge SoC and inverter readings.",
      "Battery charge",
      "â€”",
      "Capacity to restore",
      "â€”",
    );
    return;
  }
  let warnings = [];
  if (amps > 22.01)
    warnings.push(
      "Above 22A manufacturer guidance for a 220Ah bank. Verify your exact model and charger setting.",
    );
  if (source && raw <= 0)
    warnings.push(
      "Source power is not enough for the entered load; no net charging.",
    );
  else if (amps <= 0 && need > 0)
    warnings.push("No charging current available.");
  if (tab === "pv")
    warnings.push(
      "Time is equivalent steady-sun charging time, not a clock-time promise.",
    );
  if (volts >= 57.6 && need > 0 && method === "amps")
    warnings.push(
      "High charging voltage: current may already be tapering. Voltage alone does not establish full charge.",
    );
  let slow = (cap * Math.max(0, target - Math.max(80, soc))) / 100,
    normal = Math.max(0, need - slow),
    ideal = amps > 0 ? need / (amps * efficiency) : NaN,
    estimate =
      amps > 0
        ? (normal + slow * ($("taper").checked ? 2 : 1)) / (amps * efficiency)
        : NaN;
  let headline =
    need === 0 ? "0 min" : amps <= 0 ? "No charging" : time(estimate);
  let sub =
    need === 0
      ? "Target already reached."
      : amps <= 0
        ? "Increase available charging power or reduce household load."
        : `To ${target}% SoC Â· ${$("taper").checked ? "with estimated absorption taper" : "constant-current estimate"}${$("taper").checked && slow > 0 ? " Â· ideal " + time(ideal) : ""}`;
  result(
    headline,
    sub,
    "Net battery charge",
    fmt(amps) + " A",
    "Capacity to restore",
    fmt(need) + " Ah",
    warnings.join(" "),
  );
}
for (const id of ids)
  $(id).addEventListener("input", () => {
    if (id === "voltage" && socMode !== "manual")
      voltageByMode[socMode] = $(id).value;
    render();
    store();
  });
document.querySelectorAll("[data-tab]").forEach((b) =>
  b.addEventListener("click", () => {
    modeSave();
    tab = b.dataset.tab;
    modeLoad();
    render();
    store();
  }),
);
document.querySelectorAll("[data-soc]").forEach((b) =>
  b.addEventListener("click", () => {
    socMode = b.dataset.soc;
    if (socMode !== "manual") $("voltage").value = voltageByMode[socMode];
    render();
    store();
  }),
);
document.addEventListener("click", (event) => {
  const b = event.target.closest("button[data-preset]");
  if (!b) return;
  $(b.dataset.preset).value = b.dataset.value;
  render();
  store();
});
$("reset").addEventListener("click", () => {
  try {
    localStorage.removeItem("battery-run-v1");
  } catch (e) {}
  location.reload();
});
modeLoad();
render();

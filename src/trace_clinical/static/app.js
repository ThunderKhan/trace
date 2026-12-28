"use strict";

const byId = (id) => document.getElementById(id);
const form = byId("query-form");
const customize = byId("customize-query");
const fields = {
  includeDiagnosis: byId("include-diagnosis"),
  diagnosis: byId("diagnosis-code"),
  includeMedication: byId("include-medication"),
  ingredient: byId("ingredient"),
  age: byId("min-age"),
  includeLab: byId("include-lab"),
  labCode: byId("lab-code"),
  operator: byId("lab-operator"),
  threshold: byId("lab-threshold"),
  unit: byId("lab-unit"),
  timing: byId("lab-timing"),
};
const controlValues = () => Object.values(fields).map((field) =>
  field.type === "checkbox" ? field.checked : field.value);
const presetValues = Object.values(fields).map((field) => {
  if (field.type === "checkbox") return field.defaultChecked;
  if (field instanceof HTMLSelectElement) return [...field.options].find((option) => option.defaultSelected)?.value;
  return field.defaultValue;
});
const presetSummary = byId("cohort-summary").textContent;
const runButton = byId("run-query");
const refreshButton = byId("refresh-status");
const result = byId("query-result");
const viewResult = byId("view-result");
const queryVerification = byId("query-verification");
const downloadButton = byId("download-receipt");
const receiptStatus = byId("receipt-status");
const formError = byId("form-error");
const readiness = byId("readiness");
const verifyStatus = byId("verify-status");
const scope = byId("scope").textContent;
const CODE = /^[A-Za-z0-9][A-Za-z0-9.:-]{0,39}$/;
const INGREDIENT = /^[a-z0-9][a-z0-9 (),.'/-]{0,95}$/;
const DECIMAL = /^[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]{1,3})?$/;
const PRESET_ID = "metformin-hba1c-v1";
const EMPTY_RESULT = "Run a query to view its aggregate result.";
const WITHHELD = "Withheld. No count is available.";
const UNAVAILABLE = "Query unavailable. Check dataset status and try again.";

// Numeric glyphs and geometry from Dot Tiles by Louis Studios (MIT).
// Source and full notice: static/credits.html. Adapted to static, verified counts only.
const GLYPHS = {
  "0": [".XXX.", "X...X", "X...X", "X...X", "X...X", "X...X", ".XXX."],
  "1": ["..X..", ".XX..", "X.X..", "..X..", "..X..", "..X..", "XXXXX"],
  "2": [".XXX.", "X...X", "....X", "..XX.", ".X...", "X....", "XXXXX"],
  "3": ["XXXXX", "....X", "...X.", "..XX.", "....X", "X...X", ".XXX."],
  "4": ["...X", "..XX", ".X.X", "X..X", "XXXX", "...X", "...X"],
  "5": ["XXXXX", "X....", "X.XX.", "XX..X", "....X", "X...X", ".XXX."],
  "6": ["..XX.", ".X...", "X....", "X.XX.", "XX..X", "X...X", ".XXX."],
  "7": ["XXXXX", "....X", "...X.", "...X.", "..X..", ".X...", ".X..."],
  "8": [".XXX.", "X...X", "X...X", ".XXX.", "X...X", "X...X", ".XXX."],
  "9": [".XXX.", "X...X", "X..XX", ".XX.X", "....X", "...X.", ".XX.."],
};
const PITCH = 7.35;
const DOT_R = 3.08;
const SVG_NS = "http://www.w3.org/2000/svg";

// Preserve Dot Tiles' one-column spacing, using coordinates instead of a fixed stride.
function layoutText(text) {
  const points = [];
  let cols = 0;
  let first = true;
  for (const ch of text) {
    if (!first) cols += 1;
    first = false;
    const glyph = GLYPHS[ch];
    const width = glyph[0].length;
    for (let row = 0; row < 7; row++) {
      for (let col = 0; col < width; col++) {
        if (glyph[row][col] === "X") points.push([cols + col + .5, row + .5]);
      }
    }
    cols += width;
  }
  return {cols, points};
}

function dotCount(count) {
  const text = String(count);
  // Long safe integers retain the readable text treatment even on a small screen.
  if (!Number.isSafeInteger(count) || count < 10 || text.length > 4) return null;
  const {cols, points} = layoutText(text);
  const svg = document.createElementNS(SVG_NS, "svg");
  svg.setAttribute("class", "dot-count-svg");
  svg.setAttribute("viewBox", "0 0 " + cols + " 7");
  svg.setAttribute("width", String(cols * 10));
  svg.setAttribute("height", "70");
  svg.setAttribute("aria-hidden", "true");
  svg.setAttribute("focusable", "false");
  for (const [x, y] of points) {
    const circle = document.createElementNS(SVG_NS, "circle");
    circle.setAttribute("cx", String(x));
    circle.setAttribute("cy", String(y));
    circle.setAttribute("r", String(DOT_R / PITCH));
    circle.setAttribute("fill", "currentColor");
    svg.append(circle);
  }
  return svg;
}


let ready = false;
let refreshController = null;
let queryGeneration = 0;
let activeQuery = null;
let capturedReceipt = null;

function syncQuestion() {
  const official = controlValues().every((value, i) => value === presetValues[i]);
  byId("question-kind").textContent = official ? "Official research question" : "Custom research question";
  byId("cohort-title").textContent = official ? "Metformin and HbA1c" : "Selected clinical criteria";
  if (official) {
    byId("cohort-summary").textContent = presetSummary;
    return;
  }
  const criteria = [];
  if (fields.includeDiagnosis.checked) criteria.push("diagnosis code " + (fields.diagnosis.value || "not set") + " (any date)");
  if (fields.includeMedication.checked) {
    let medication = "medication " + (fields.ingredient.value.toLowerCase() || "not set");
    if (fields.age.value) medication += ", minimum age " + fields.age.value + " at first use";
    criteria.push(medication);
  }
  if (fields.includeLab.checked) {
    const timing = {any: "on any date", before: "on a strictly earlier calendar day than first use", after: "on a strictly later calendar day than first use"};
    criteria.push("lab " + (fields.labCode.value || "not set") + " " + fields.operator.value + " "
      + (fields.threshold.value || "not set") + " " + (fields.unit.value || "unit not set")
      + " " + timing[fields.timing.value]);
  }
  byId("cohort-summary").textContent = criteria.length ? "Count distinct patients with " + criteria.join("; ") + "." : "No criteria selected.";
}

function syncControls() {
  fields.diagnosis.disabled = !fields.includeDiagnosis.checked;
  fields.ingredient.disabled = fields.age.disabled = !fields.includeMedication.checked;
  for (const field of [fields.labCode, fields.operator, fields.threshold, fields.unit]) {
    field.disabled = !fields.includeLab.checked;
  }
  fields.timing.disabled = !fields.includeLab.checked || !fields.includeMedication.checked;
  if (!fields.includeMedication.checked) fields.timing.value = "any";
  runButton.disabled = !ready;
  if (activeQuery) runButton.setAttribute("aria-disabled", "true");
  else runButton.removeAttribute("aria-disabled");
  downloadButton.disabled = capturedReceipt === null;
  syncQuestion();
}

function clearFormError() {
  formError.textContent = "";
  for (const field of Object.values(fields)) {
    field.removeAttribute("aria-invalid");
    field.removeAttribute("aria-describedby");
  }
}

function showFormError(message, field) {
  formError.textContent = message;
  if (field) {
    customize.open = true;
    field.setAttribute("aria-invalid", "true");
    field.setAttribute("aria-describedby", "form-error");
    field.focus();
  }
  return null;
}

function setResult(message, state = "idle", count = null) {
  result.dataset.state = state;
  viewResult.hidden = state === "idle" || state === "running";
  if (count === null) {
    result.textContent = message;
    return;
  }
  const leading = document.createElement("span");
  leading.className = "result-leading";
  leading.textContent = "Released: ";
  const value = document.createElement("strong");
  value.className = "result-count";
  value.textContent = String(count);
  const description = document.createElement("span");
  description.className = "result-description";
  description.textContent = " distinct patients.";
  const dots = dotCount(count);
  if (dots) {
    value.classList.add("dot-value");
    result.replaceChildren(leading, value, dots, description);
  } else {
    result.replaceChildren(leading, value, description);
  }
}

function showVerifiedMembership() {
  const methods = document.createElement("span");
  methods.className = "proof-methods";
  methods.textContent = "SQL + independent Python";
  const verdict = document.createElement("span");
  verdict.className = "proof-verdict";
  verdict.textContent = "Verified: independent membership comparison agrees exactly on the accepted snapshot.";
  queryVerification.replaceChildren(methods, verdict);
}

function setStatus(element, message, state) {
  element.textContent = message;
  element.dataset.state = state;
}

function invalidateQuery() {
  queryGeneration += 1;
  if (activeQuery) activeQuery.abort();
  activeQuery = null;
  clearFormError();
  setResult(EMPTY_RESULT);
  queryVerification.textContent = "";
  receiptStatus.textContent = "";
  capturedReceipt = null;
  syncControls();
}

function canonicalDecimal(value) {
  if (value.length > 128 || value !== value.trim() || !DECIMAL.test(value)) return null;
  const [coefficient, exponent = "0"] = value.replace(/^[+-]/, "").toLowerCase().split("e");
  const [integer, fraction = ""] = coefficient.split(".");
  const allDigits = integer + fraction;
  const significant = allDigits.replace(/^0+/, "").replace(/0+$/, "");
  if (!significant) return "0";
  const leadingZeros = allDigits.match(/^0*/)[0].length;
  const integerDigits = integer.length - leadingZeros + Number(exponent);
  if (integerDigits > 20 || Math.max(0, significant.length - integerDigits) > 18) return null;
  let unsigned;
  if (integerDigits <= 0) unsigned = "0." + "0".repeat(-integerDigits) + significant;
  else if (integerDigits >= significant.length) unsigned = significant + "0".repeat(integerDigits - significant.length);
  else unsigned = significant.slice(0, integerDigits) + "." + significant.slice(integerDigits);
  return (value.startsWith("-") ? "-" : "") + unsigned;
}

function sameJson(actual, expected) {
  if (actual === expected) return true;
  if (!actual || !expected || typeof actual !== "object" || typeof expected !== "object"
      || Array.isArray(actual) || Array.isArray(expected)) return false;
  const keys = Object.keys(expected);
  return Object.keys(actual).length === keys.length
    && keys.every((key) => Object.hasOwn(actual, key) && sameJson(actual[key], expected[key]));
}

function verifiedReceipt(data, query) {
  if (data?.status !== "released" || !Number.isSafeInteger(data.count) || data.count < 10) return null;
  const receipt = data.receipt;
  if (typeof receipt?.snapshotRef !== "string" || !/^[0-9a-f]{12}4[0-9a-f]{3}[89ab][0-9a-f]{15}$/.test(receipt.snapshotRef)) return null;
  const canonical = {...query};
  if (query.lab) canonical.lab = {...query.lab, threshold: canonicalDecimal(query.lab.threshold)};
  const expected = {
    receiptVersion: "1",
    snapshotRef: receipt.snapshotRef,
    rulesVersion: "trace-v2",
    query: canonical,
    count: data.count,
    scope,
    verification: {status: "passed", method: "accepted-snapshot-query-equivalence-v1"},
  };
  if (!sameJson(data, {status: "released", count: data.count, receipt: expected})) return null;
  return JSON.stringify(receipt, null, 2) + "\n";
}

function downloadReceipt() {
  if (capturedReceipt === null) return;
  const url = URL.createObjectURL(new Blob([capturedReceipt], {type: "application/json"}));
  const link = document.createElement("a");
  link.href = url;
  link.download = "trace-research-receipt.json";
  link.click();
  URL.revokeObjectURL(url);
  receiptStatus.textContent = "Receipt download requested.";
}

function buildQuery() {
  const query = {};
  if (!(fields.includeDiagnosis.checked || fields.includeMedication.checked || fields.includeLab.checked)) {
    return showFormError("Select at least one research criterion.", fields.includeDiagnosis);
  }
  if (fields.includeDiagnosis.checked) {
    if (!CODE.test(fields.diagnosis.value)) return showFormError("Enter a valid diagnosis code.", fields.diagnosis);
    query.diagnosisCode = fields.diagnosis.value;
  }
  if (fields.includeMedication.checked) {
    const ingredient = fields.ingredient.value.toLowerCase();
    if (!INGREDIENT.test(ingredient) || ingredient !== ingredient.trim()) {
      return showFormError("Enter a valid generic medication ingredient.", fields.ingredient);
    }
    query.ingredient = ingredient;
    if (fields.age.validity.badInput || (fields.age.value !== "" &&
        (!/^[0-9]{1,3}$/.test(fields.age.value) || Number(fields.age.value) > 150))) {
      return showFormError("Enter a whole number from 0 to 150, or leave age blank.", fields.age);
    }
    if (fields.age.value !== "") query.minAgeAtFirstUse = Number(fields.age.value);
  }
  if (fields.includeLab.checked) {
    if (!CODE.test(fields.labCode.value)) return showFormError("Enter a valid lab code.", fields.labCode);
    if (canonicalDecimal(fields.threshold.value) === null) {
      return showFormError("Enter an exact decimal with at most 20 integer and 18 fractional digits.", fields.threshold);
    }
    const unit = fields.unit.value;
    if (!unit || unit.length > 64 || unit !== unit.trim() || /[\p{C}\p{Z}]/u.test(unit.replace(/ /g, ""))) {
      return showFormError("Enter a valid lab unit.", fields.unit);
    }
    query.lab = {code: fields.labCode.value, unit, operator: fields.operator.value,
                 threshold: fields.threshold.value, timing: fields.timing.disabled ? "any" : fields.timing.value};
  }
  return query;
}

async function runQuery(event) {
  event.preventDefault();
  if (!ready || activeQuery) return;
  invalidateQuery();
  const query = buildQuery();
  if (!query) return;
  const generation = queryGeneration;
  const controller = new AbortController();
  activeQuery = controller;
  const timeout = setTimeout(() => controller.abort(), 20000);
  syncControls();
  setResult("Running query…", "running");
  try {
    const response = await fetch("/query/verified", {
      method: "POST",
      headers: {"Content-Type": "application/json"},
      body: JSON.stringify(query),
      cache: "no-store",
      signal: controller.signal,
    });
    if (generation !== queryGeneration) return;
    if (!response.ok) {
      setResult(response.status === 422 ? "Query invalid. Review the criteria and try again." : UNAVAILABLE, "unavailable");
      return;
    }
    const data = await response.json();
    if (generation !== queryGeneration) return;
    if (data?.status === "withheld") {
      setResult(WITHHELD, "withheld");
    } else {
      capturedReceipt = verifiedReceipt(data, query);
      if (capturedReceipt !== null) {
        setResult("", "released", data.count);
        showVerifiedMembership();
      } else {
        setResult(UNAVAILABLE, "unavailable");
      }
    }
  } catch {
    if (generation === queryGeneration) setResult(UNAVAILABLE, "unavailable");
  } finally {
    clearTimeout(timeout);
    if (generation === queryGeneration) {
      activeQuery = null;
      syncControls();
    }
  }
}

async function refreshStatus() {
  if (refreshController) return;
  const controller = new AbortController();
  refreshController = controller;
  const timeout = setTimeout(() => controller.abort(), 15000);
  refreshButton.setAttribute("aria-disabled", "true");
  ready = false;
  invalidateQuery();
  setStatus(readiness, "Checking dataset status…", "checking");
  setStatus(verifyStatus, "Official preset raw-source verification: checking…", "checking");
  try {
    const health = await fetch("/health", {cache: "no-store", signal: controller.signal});
    const healthData = health.ok ? await health.json() : null;
    if (refreshController !== controller) return;
    ready = healthData?.status === "ready";
    setStatus(readiness, ready ? "Dataset ready." : "Dataset not ready. Run the local ingestion command, then refresh.", ready ? "ready" : "unavailable");
    if (!ready) {
      setStatus(verifyStatus, "Official preset raw-source verification: not available.", "unavailable");
      return;
    }
    syncControls();
    try {
      const quality = await fetch("/quality", {cache: "no-store", signal: controller.signal});
      if (!quality.ok) throw new Error();
      const data = await quality.json();
      if (refreshController !== controller) return;
      const states = {passed: "Passed", failed: "Failed", not_run: "Not run", withheld: "Withheld"};
      if (data?.scope !== scope || data.preset !== PRESET_ID || !Object.hasOwn(states, data.verification)) throw new Error();
      setStatus(verifyStatus, "Official preset raw-source verification: " + states[data.verification] + ".", data.verification);
    } catch {
      if (refreshController === controller) setStatus(verifyStatus, "Official preset raw-source verification: unavailable.", "unavailable");
    }
  } catch {
    if (refreshController === controller) {
      setStatus(readiness, "Dataset status unavailable. Refresh to try again.", "unavailable");
      setStatus(verifyStatus, "Official preset raw-source verification: unavailable.", "unavailable");
    }
  } finally {
    clearTimeout(timeout);
    if (refreshController === controller) {
      refreshController = null;
      refreshButton.removeAttribute("aria-disabled");
      syncControls();
    }
  }
}

function handleOffline() {
  if (refreshController) refreshController.abort();
  refreshController = null;
  refreshButton.removeAttribute("aria-disabled");
  ready = false;
  invalidateQuery();
  setStatus(readiness, "Connection unavailable. Refresh dataset status to try again.", "unavailable");
  setStatus(verifyStatus, "Official preset raw-source verification: unavailable.", "unavailable");
}

function syncNavigation() {
  const links = document.querySelectorAll("nav a");
  const active = [...links].find((link) => link.hash === window.location.hash) || links[0];
  for (const link of links) {
    if (link === active) link.setAttribute("aria-current", "location");
    else link.removeAttribute("aria-current");
  }
}

form.addEventListener("submit", runQuery);
form.addEventListener("input", invalidateQuery);
byId("reset-query").addEventListener("click", () => {
  form.reset();
  invalidateQuery();
});
refreshButton.addEventListener("click", refreshStatus);
downloadButton.addEventListener("click", downloadReceipt);
window.addEventListener("offline", handleOffline);
window.addEventListener("hashchange", syncNavigation);
syncNavigation();
refreshButton.disabled = false;
byId("reset-query").disabled = false;
byId("js-notice").hidden = true;
refreshStatus();

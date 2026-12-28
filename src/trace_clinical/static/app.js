"use strict";

const byId = (id) => document.getElementById(id);
const form = byId("query-form");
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
const runButton = byId("run-query");
const refreshButton = byId("refresh-status");
const result = byId("query-result");
const queryVerification = byId("query-verification");
const downloadButton = byId("download-receipt");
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

let ready = false;
let refreshController = null;
let queryGeneration = 0;
let activeQuery = null;
let capturedReceipt = null;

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
    field.setAttribute("aria-invalid", "true");
    field.setAttribute("aria-describedby", "form-error");
    field.focus();
  }
  return null;
}

function invalidateQuery() {
  queryGeneration += 1;
  if (activeQuery) activeQuery.abort();
  activeQuery = null;
  clearFormError();
  result.textContent = EMPTY_RESULT;
  queryVerification.textContent = "";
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
  result.textContent = "Running query…";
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
      result.textContent = response.status === 422 ? "Query invalid. Review the criteria and try again." : UNAVAILABLE;
      return;
    }
    const data = await response.json();
    if (generation !== queryGeneration) return;
    if (data?.status === "withheld") {
      result.textContent = WITHHELD;
    } else {
      capturedReceipt = verifiedReceipt(data, query);
      if (capturedReceipt !== null) {
        result.textContent = "Released: " + data.count + " distinct patients.";
        queryVerification.textContent = "Verified: independent membership comparison agrees for this query on the accepted snapshot.";
      } else {
        result.textContent = UNAVAILABLE;
      }
    }
  } catch {
    if (generation === queryGeneration) result.textContent = UNAVAILABLE;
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
  readiness.textContent = "Checking dataset status…";
  verifyStatus.textContent = "Official preset verification: checking…";
  try {
    const health = await fetch("/health", {cache: "no-store", signal: controller.signal});
    const healthData = health.ok ? await health.json() : null;
    if (refreshController !== controller) return;
    ready = healthData?.status === "ready";
    readiness.textContent = ready ? "Dataset ready." : "Dataset not ready. Run the local ingestion command, then refresh.";
    if (!ready) {
      verifyStatus.textContent = "Official preset verification: not available.";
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
      verifyStatus.textContent = "Official preset verification: " + states[data.verification] + ".";
    } catch {
      if (refreshController === controller) verifyStatus.textContent = "Official preset verification: unavailable.";
    }
  } catch {
    if (refreshController === controller) {
      readiness.textContent = "Dataset status unavailable. Refresh to try again.";
      verifyStatus.textContent = "Official preset verification: unavailable.";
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
  readiness.textContent = "Connection unavailable. Refresh dataset status to try again.";
  verifyStatus.textContent = "Official preset verification: unavailable.";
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
refreshStatus();

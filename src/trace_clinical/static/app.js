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
const controlValues = () => Object.values(fields).map((field) =>
  field.type === "checkbox" ? field.checked : field.value);
const presetValues = Object.values(fields).map((field) => {
  if (field.type === "checkbox") return field.defaultChecked;
  if (field instanceof HTMLSelectElement) return [...field.options].find((option) => option.defaultSelected)?.value;
  return field.defaultValue;
});
const summary = byId("cohort-summary");
const presetSummary = summary.textContent;
const runButtons = [byId("run-query"), byId("builder-run")];
const refreshButtons = [byId("refresh-status"), byId("retry-status"), byId("data-refresh-status")];
const resultPanel = byId("result-panel");
const result = byId("query-result");
const queryVerification = byId("query-verification");
const resultProof = byId("result-proof");
const inlineSourceProof = byId("inline-source-proof");
const inlineQueryTime = byId("inline-query-time");
const resultEmpty = byId("result-empty");
const downloadButton = byId("download-receipt");
const viewButton = byId("view-receipt");
const receiptDialog = byId("receipt-dialog");
const receiptJson = byId("receipt-json");
const receiptFeedback = byId("receipt-feedback");
const withheldPolicy = byId("withheld-policy");
const queryAnnouncement = byId("query-announcement");
const actionAnnouncement = byId("action-announcement");
const toast = byId("action-toast");
const completedTrace = byId("completed-query-trace");
const queryElapsed = byId("query-elapsed");
const formError = byId("form-error");
const connectionNotice = byId("connection-notice");
const readiness = byId("readiness");
const verifyStatus = byId("verify-status");
const scopeElement = byId("scope");
const scope = scopeElement.textContent;
const pages = {research: byId("research"), builder: byId("builder"), library: byId("library"), data: byId("data"), verification: byId("verification")};
const headings = {research: summary, builder: byId("builder-heading"), library: byId("library-heading"), data: byId("data-heading"), verification: byId("verification-heading")};
const pageTitles = {research: "Research", builder: "Build a query", library: "Research library", data: "Data sources", verification: "Verification"};
const dataSnapshotStatus = byId("data-snapshot-status");
const dataSourceProof = byId("data-source-proof");
const recentQuestions = byId("recent-questions");
const clearRecent = byId("clear-recent");
const recentDefinitions = [];
const protocols = [
  {id: "official", title: "Official research question", detail: "Type 2 diabetes (44054006), first metformin start at age ≥18, HbA1c (4548-4) >5.7% on a later calendar day.", query: null},
  {id: "diagnosis", title: "Type 2 diabetes", detail: "SNOMED 44054006 on any date, no medication or lab requirement.", query: {diagnosisCode: "44054006"}},
  {id: "medication", title: "Recorded metformin exposure", detail: "Any accepted metformin start, no minimum age or laboratory requirement.", query: {ingredient: "metformin"}},
  {id: "lab", title: "Recorded HbA1c above 5.7%", detail: "LOINC 4548-4 >5.7% on any date, no diagnosis or medication requirement.", query: {lab: {code: "4548-4", unit: "%", operator: ">", threshold: "5.7", timing: "any"}}},
];
const navLinks = document.querySelectorAll("nav a");
const shell = document.querySelector(".workspace-shell");
const sidebarToggle = byId("sidebar-toggle");
const brand = document.querySelector(".wordmark");
const mobileNavigation = window.matchMedia("(max-width: 58rem)");

function syncSidebar() {
  const collapsed = shell.dataset.sidebarCollapsed === "true" && !mobileNavigation.matches;
  sidebarToggle.setAttribute("aria-expanded", String(!collapsed));
  const label = collapsed ? "Expand sidebar" : "Collapse sidebar";
  sidebarToggle.setAttribute("aria-label", label);
  sidebarToggle.title = label + " (Ctrl+Shift+S)";
  brand.tabIndex = collapsed ? -1 : 0;
  if (collapsed) brand.setAttribute("aria-hidden", "true");
  else brand.removeAttribute("aria-hidden");
  for (const link of navLinks) {
    if (collapsed) link.title = link.getAttribute("aria-label");
    else link.removeAttribute("title");
  }
}
function toggleSidebar() {
  if (mobileNavigation.matches) return;
  const collapsing = shell.dataset.sidebarCollapsed !== "true";
  const brandFocused = collapsing && document.activeElement === brand;
  shell.dataset.sidebarCollapsed = String(collapsing);
  syncSidebar();
  if (brandFocused) sidebarToggle.focus();
}
sidebarToggle.addEventListener("click", toggleSidebar);
window.addEventListener("keydown", event => {
  if (mobileNavigation.matches || receiptDialog.open || event.defaultPrevented || event.repeat || event.isComposing ||
      !event.ctrlKey || !event.shiftKey || event.altKey || event.metaKey || event.key.toLowerCase() !== "s") return;
  event.preventDefault();
  toggleSidebar();
});
mobileNavigation.addEventListener("change", syncSidebar);
const CODE = /^[A-Za-z0-9][A-Za-z0-9.:-]{0,39}$/;
const INGREDIENT = /^[a-z0-9][a-z0-9 (),.'/-]{0,95}$/;
const DECIMAL = /^[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]{1,3})?$/;
const PRESET_ID = "metformin-hba1c-v1";
const WITHHELD = "Withheld. No count is available.";
const UNAVAILABLE = "Query unavailable. Try again or recheck verification.";

let activePage = null;
let ready = false;
let refreshController = null;
let queryGeneration = 0;
let activeQuery = null;
let capturedReceipt = null;
let toastTimer = null;

function showPage(page, focus = true) {
  if (activePage === page) return;
  closeReceiptView();
  activePage = page;
  byId("navigation").dataset.active = page === "verification" ? "docs" : page === "builder" ? "research" : page;
  for (const [name, section] of Object.entries(pages)) section.hidden = page !== name;
  for (const link of navLinks) {
    const current = link.hash === "#" + (page === "builder" ? "research" : page);
    if (current) link.setAttribute("aria-current", "page");
    else link.removeAttribute("aria-current");
  }
  document.title = "TRACE — " + pageTitles[page];
  if (focus) {
    headings[page].focus({preventScroll: true});
    window.scrollTo(0, 0);
  }
}

function goTo(page, focus = true) {
  if (location.hash !== "#" + page) history.pushState(null, "", "#" + page);
  showPage(page, focus);
}

function syncNavigation() {
  const page = location.hash.slice(1);
  showPage(Object.hasOwn(pages, page) ? page : "research", activePage !== null);
}

function isOfficialPreset() {
  return controlValues().every((value, i) => value === presetValues[i]);
}

function syncQuestion() {
  if (isOfficialPreset()) {
    summary.textContent = presetSummary;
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
  summary.textContent = criteria.length ? "How many distinct patients match " + criteria.join("; ") + "?" : "No criteria selected.";
}

function syncCriteriaSummary() {
  const diagnosis = fields.diagnosis.value;
  const ingredient = fields.ingredient.value.toLowerCase();
  const age = fields.age.value;
  const code = fields.labCode.value;
  const threshold = fields.threshold.value;
  const unit = fields.unit.value;
  const timing = {any: "Any date", before: "Strictly earlier calendar day before first start", after: "Strictly later calendar day after first start"};
  const rows = [
    ["diagnosis", fields.includeDiagnosis.checked, diagnosis === "44054006" ? "Diabetes" : (diagnosis || "Code not set"), "SNOMED " + (diagnosis || "not set") + " · Any date"],
    ["medication", fields.includeMedication.checked, ingredient === "metformin" ? "Metformin" : (ingredient || "Ingredient not set"), age === "" ? "No minimum age" : "Age ≥" + age + " at earliest accepted start"],
    ["lab", fields.includeLab.checked, (code === "4548-4" ? "HbA1c" : "LOINC " + (code || "not set")) + " " + fields.operator.value + " " + (threshold || "not set") + (unit === "%" ? "%" : " " + (unit || "unit not set")), (code === "4548-4" ? "LOINC 4548-4 · " : "") + timing[fields.timing.value]],
  ];
  for (const [name, enabled, value, detail] of rows) {
    byId("summary-" + name).hidden = !enabled;
    byId("summary-" + name + "-value").textContent = value;
    byId("summary-" + name + "-detail").textContent = detail;
  }
  byId("no-criteria").hidden = rows.some(row => row[1]);
  byId("criteria-summary").hidden = !rows.some(row => row[1]);
}

function syncInlineSourceProof() {
  const show = capturedReceipt !== null && result.dataset.state === "released" && isOfficialPreset()
    && verifyStatus.dataset.state !== "checking";
  inlineSourceProof.hidden = !show;
  // Quality status is last fetched and cannot identify the receipt snapshot across a server restart.
  inlineSourceProof.textContent = show
    ? "Official question · " + verifyStatus.textContent.replace(/^Raw-source check: /, "Last checked raw-source status: ") : "";
}

function loadResearchDefinition(query) {
  form.reset();
  if (query !== null) {
    fields.includeDiagnosis.checked = Object.hasOwn(query, "diagnosisCode");
    if (fields.includeDiagnosis.checked) fields.diagnosis.value = query.diagnosisCode;
    fields.includeMedication.checked = Object.hasOwn(query, "ingredient");
    if (fields.includeMedication.checked) fields.ingredient.value = query.ingredient;
    fields.age.value = Object.hasOwn(query, "minAgeAtFirstUse") ? String(query.minAgeAtFirstUse) : "";
    fields.includeLab.checked = Object.hasOwn(query, "lab");
    if (fields.includeLab.checked) {
      fields.labCode.value = query.lab.code;
      fields.operator.value = query.lab.operator;
      fields.threshold.value = query.lab.threshold;
      fields.unit.value = query.lab.unit;
      fields.timing.value = query.lab.timing;
    } else fields.timing.value = "any";
  }
  invalidateQuery();
  goTo("builder");
}

function describeDefinition(query) {
  const parts = [];
  if (query.diagnosisCode) parts.push("SNOMED " + query.diagnosisCode + " (any date)");
  if (query.ingredient) parts.push(query.ingredient + (Object.hasOwn(query, "minAgeAtFirstUse") ? ", age ≥" + query.minAgeAtFirstUse + " at first start" : ", any accepted start"));
  if (query.lab) {
    const timing = {any: "any date", before: "earlier calendar day than first start", after: "later calendar day than first start"};
    parts.push("LOINC " + query.lab.code + " " + query.lab.operator + " " + query.lab.threshold + " " + query.lab.unit + " (" + timing[query.lab.timing] + ")");
  }
  return parts.join(" AND ");
}

function questionItem(title, detail, action) {
  const button = document.createElement("button");
  button.type = "button";
  button.className = "question-item";
  const copy = document.createElement("span");
  copy.className = "question-copy";
  const heading = document.createElement("strong");
  heading.textContent = title;
  copy.append(heading);
  if (detail) {
    const text = document.createElement("span");
    text.textContent = detail;
    copy.append(text);
  }
  const label = document.createElement("span");
  label.className = "question-action";
  label.textContent = action;
  button.append(copy, label);
  return button;
}

function renderLibrary() {
  const list = byId("protocol-list");
  for (const protocol of protocols) {
    const button = questionItem(protocol.title, protocol.detail, "Use question");
    button.dataset.protocol = protocol.id;
    button.addEventListener("click", () => loadResearchDefinition(protocol.query));
    list.append(button);
  }
  renderRecentDefinitions();
}

function renderRecentDefinitions() {
  recentQuestions.replaceChildren();
  recentDefinitions.forEach((query, index) => {
    const button = questionItem(describeDefinition(query), "", "Reopen");
    button.dataset.historyEntry = String(index);
    button.addEventListener("click", () => loadResearchDefinition(query));
    recentQuestions.append(button);
  });
  clearRecent.disabled = recentDefinitions.length === 0;
  byId("recent-empty").hidden = recentDefinitions.length > 0;
}

function rememberDefinition(query) {
  // Only the locally validated canonical definition, never a result or receipt.
  const canonical = {...query};
  if (query.lab) canonical.lab = {...query.lab, threshold: canonicalDecimal(query.lab.threshold)};
  const key = JSON.stringify(canonical);
  const existing = recentDefinitions.findIndex(item => JSON.stringify(item) === key);
  if (existing !== -1) recentDefinitions.splice(existing, 1);
  recentDefinitions.unshift(canonical);
  recentDefinitions.length = Math.min(recentDefinitions.length, 5);
  renderRecentDefinitions();
}

function syncDataOverview() {
  const message = ready ? "Last readiness check: approved snapshot available."
    : refreshController ? "Checking dataset status…" : "Last readiness check: approved snapshot unavailable.";
  if (dataSnapshotStatus.textContent !== message) dataSnapshotStatus.textContent = message;
  dataSourceProof.hidden = !ready;
  dataSourceProof.textContent = ready ? "All four source files were reconciled during ingestion. This is not a fresh audit." : "";
}

function syncControls() {
  fields.diagnosis.disabled = !fields.includeDiagnosis.checked;
  fields.ingredient.disabled = fields.age.disabled = !fields.includeMedication.checked;
  for (const field of [fields.labCode, fields.operator, fields.threshold, fields.unit]) {
    field.disabled = !fields.includeLab.checked;
  }
  fields.timing.disabled = !fields.includeLab.checked || !fields.includeMedication.checked;
  if (!fields.includeMedication.checked) fields.timing.value = "any";
  let previousIncluded = false;
  for (const [name, enabled] of [["diagnosis", fields.includeDiagnosis.checked],
    ["medication", fields.includeMedication.checked], ["lab", fields.includeLab.checked]]) {
    byId(name + "-criterion").dataset.included = String(enabled);
    const connector = byId("and-" + name);
    if (connector) connector.hidden = !enabled || !previousIncluded;
    if (enabled) previousIncluded = true;
  }
  for (const button of runButtons) {
    button.disabled = !ready;
    if (activeQuery) button.setAttribute("aria-disabled", "true");
    else button.removeAttribute("aria-disabled");
  }
  for (const button of [downloadButton, viewButton]) {
    button.disabled = capturedReceipt === null;
    button.hidden = capturedReceipt === null;
  }
  syncQuestion();
  syncCriteriaSummary();
  syncInlineSourceProof();
  syncDataOverview();
}

function clearFormError() {
  formError.textContent = "";
  for (const field of Object.values(fields)) {
    field.removeAttribute("aria-invalid");
    if (field === fields.age) field.setAttribute("aria-describedby", "age-help");
    else field.removeAttribute("aria-describedby");
  }
}

function showFormError(message, field) {
  goTo("builder", false);
  formError.textContent = message;
  if (field) {
    field.setAttribute("aria-invalid", "true");
    field.setAttribute("aria-describedby", field === fields.age ? "age-help form-error" : "form-error");
    field.focus();
  }
  return null;
}

// Native port of the supplied Ingot UI Axon Thinking Loader, plain variant.
// The visual begins/ends with the actual request, not simulated phase timers.
const SVG_NS = "http://www.w3.org/2000/svg";
function svgElement(name, attributes) {
  const node = document.createElementNS(SVG_NS, name);
  for (const [key, value] of Object.entries(attributes)) node.setAttribute(key, String(value));
  return node;
}

function thinkingLoader(message) {
  const wrapper = document.createElement("span");
  wrapper.className = "thinking-loader";
  const spinner = svgElement("svg", {width: 15, height: 15, viewBox: "0 0 15 15", class: "tl-spin", "aria-hidden": "true", focusable: "false"});
  [1, .85, .7, .55, .42, .32, .24, .18].forEach((opacity, i) => {
    spinner.append(svgElement("rect", {x: 6.5, y: .5, width: 2, height: 4, rx: .83, fill: "currentColor", opacity, transform: `rotate(${-i * 45} 7.5 7.5)`}));
  });
  const label = document.createElement("span");
  label.className = "tl-shine tl-anim";
  label.textContent = message;
  const line = document.createElement("span");
  line.className = "thinking-line";
  line.append(spinner, label);
  const elapsed = document.createElement("span");
  elapsed.className = "request-elapsed";
  elapsed.setAttribute("aria-hidden", "true");
  wrapper.append(line, elapsed);
  return wrapper;
}

function completionCheck() {
  const svg = svgElement("svg", {viewBox: "0 0 24 24", width: 14, height: 14, class: "tl-check", "aria-hidden": "true", focusable: "false"});
  const strokes = svgElement("g", {fill: "none", stroke: "currentColor", "stroke-width": 1.5});
  strokes.append(svgElement("path", {d: "M22 12c0-5.523-4.477-10-10-10S2 6.477 2 12s4.477 10 10 10s10-4.477 10-10Z"}), svgElement("path", {"stroke-linecap": "round", "stroke-linejoin": "round", d: "m8 12.5l2.5 2.5L16 9"}));
  svg.append(strokes);
  return svg;
}

function animateReleasedCount(value) {
  const digits = value.textContent;
  // The visible reels show only the released target digits, never a count-up,
  // previous membership, or intermediate numeric values. Keep exact readable
  // text in the accessible tree and skip motion for constrained presentations.
  if (digits.length > 7 || window.matchMedia("(prefers-reduced-motion: reduce), (forced-colors: active)").matches) return;
  // If the approved text already wraps at narrow or enlarged layouts, retain
  // its readable static presentation rather than compress or split any reel.
  if (!value.getClientRects().length || value.getBoundingClientRect().height > parseFloat(getComputedStyle(value).lineHeight) + 1) return;
  const exact = document.createElement("span");
  exact.className = "count-exact";
  exact.textContent = digits;
  const reels = document.createElement("span");
  reels.className = "digit-reels";
  reels.setAttribute("aria-hidden", "true");
  for (const digit of digits) {
    const frame = document.createElement("span");
    frame.className = "digit-window";
    const target = document.createElement("span");
    target.className = "digit-roller";
    target.dataset.digit = digit;
    frame.append(target);
    reels.append(frame);
  }
  value.classList.add("rolling");
  value.replaceChildren(exact, reels);
  // Remove decoration after the finite entrance. A hidden/navigated view or
  // interrupted animation must not replay when the researcher returns.
  const settle = () => {
    value.classList.remove("rolling");
    value.textContent = digits;
  };
  const firstDigit = reels.querySelector(".digit-roller");
  firstDigit.addEventListener("animationend", settle, {once: true});
  firstDigit.addEventListener("animationcancel", settle, {once: true});
  setTimeout(() => { if (value.isConnected && value.classList.contains("rolling")) settle(); }, 320);
}

function setResult(message, state = "idle", count = null) {
  resultPanel.hidden = state === "idle";
  resultEmpty.hidden = state !== "idle";
  result.dataset.state = state;
  resultProof.hidden = state !== "released";
  inlineQueryTime.hidden = true;
  inlineQueryTime.textContent = "";
  syncInlineSourceProof();
  scopeElement.hidden = state !== "released" && state !== "withheld";
  withheldPolicy.hidden = state !== "withheld";
  queryAnnouncement.textContent = count === null ? message : String(count) + " distinct patients. Independently verified.";
  if (count === null) {
    if (state === "running") result.replaceChildren(thinkingLoader(message));
    else result.textContent = message;
    return;
  }
  const value = document.createElement("strong");
  value.className = "result-count";
  value.textContent = String(count);
  if (value.textContent.length > 7) value.classList.add("long");
  const description = document.createElement("span");
  description.className = "result-description";
  description.textContent = " distinct patients.";
  result.replaceChildren(value, description);
  animateReleasedCount(value);
}

function showVerifiedMembership(elapsedMs) {
  queryVerification.hidden = false;
  resultProof.hidden = false;
  syncInlineSourceProof();
  const proof = document.createElement("span");
  proof.className = "tl-anim";
  proof.textContent = "SQL and independent Python found exactly the same patients in the accepted snapshot.";
  queryVerification.replaceChildren(completionCheck(), proof);
  const elapsed = (elapsedMs / 1000).toFixed(2) + " s end-to-end";
  queryElapsed.textContent = "Last completed query · " + elapsed + ".";
  inlineQueryTime.textContent = elapsed;
  inlineQueryTime.hidden = false;
  completedTrace.hidden = false;
}

function setStatus(element, message, state) {
  element.textContent = message;
  element.dataset.state = state;
  if (element === verifyStatus) syncInlineSourceProof();
}

function invalidateQuery() {
  closeReceiptView();
  queryGeneration += 1;
  if (activeQuery) activeQuery.abort();
  activeQuery = null;
  clearFormError();
  if (resultPanel.contains(document.activeElement)) headings[activePage].focus({preventScroll: true});
  setResult("");
  queryVerification.textContent = "";
  queryVerification.hidden = true;
  completedTrace.hidden = true;
  queryElapsed.textContent = "";
  clearActionNotice();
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

function closeReceiptView() {
  if (receiptDialog.open) receiptDialog.close();
  receiptJson.textContent = "";
  receiptFeedback.textContent = "";
}

function openReceiptView() {
  if (capturedReceipt === null || result.dataset.state !== "released" || receiptDialog.open) return;
  receiptJson.textContent = capturedReceipt;
  receiptFeedback.textContent = "";
  receiptDialog.showModal();
}

async function copyReceipt() {
  const receipt = capturedReceipt;
  const generation = queryGeneration;
  if (receipt === null || !receiptDialog.open) return;
  const stillCurrent = () => receiptDialog.open && generation === queryGeneration && receipt === capturedReceipt;
  try {
    await navigator.clipboard.writeText(receipt);
    if (stillCurrent()) receiptFeedback.textContent = "Receipt copied.";
  } catch {
    if (!stillCurrent()) return;
    const range = document.createRange();
    range.selectNodeContents(receiptJson);
    const selection = window.getSelection();
    selection.removeAllRanges();
    selection.addRange(range);
    receiptFeedback.textContent = "JSON selected. Copy it using your keyboard or menu.";
  }
}

function downloadReceipt() {
  if (capturedReceipt === null) return;
  const url = URL.createObjectURL(new Blob([capturedReceipt], {type: "application/json"}));
  const link = document.createElement("a");
  link.href = url;
  link.download = "trace-research-receipt.json";
  link.click();
  URL.revokeObjectURL(url);
  actionNotice("Receipt download requested.");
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
  queryAnnouncement.textContent = "Validating query criteria…";
  const query = buildQuery();
  if (!query) { queryAnnouncement.textContent = ""; return; }
  const fromBuilder = activePage === "builder";
  const generation = queryGeneration;
  const controller = new AbortController();
  activeQuery = controller;
  const timeout = setTimeout(() => controller.abort(), 20000);
  const start = performance.now();
  syncControls();
  if (fromBuilder) goTo("research", false);
  // The API is atomic: show only observed client stages, not imagined internal
  // progress. Elapsed time is measured locally and never a live announcement.
  const updateElapsed = () => {
    if (generation !== queryGeneration || result.dataset.state !== "running") return;
    const elapsed = result.querySelector(".request-elapsed");
    if (elapsed) elapsed.textContent = ((performance.now() - start) / 1000).toFixed(1) + " s elapsed";
  };
  const pending = message => { setResult(message, "running"); updateElapsed(); };
  pending("Running SQL and independent Python checks…");
  const elapsedTimer = setInterval(updateElapsed, 100);
  if (fromBuilder) resultPanel.focus();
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
    pending("Checking returned result and receipt…");
    const data = await response.json();
    if (generation !== queryGeneration) return;
    if (data?.status === "withheld") {
      setResult(WITHHELD, "withheld");
      if (sameJson(data, {status: "withheld"})) rememberDefinition(query);
    } else {
      capturedReceipt = verifiedReceipt(data, query);
      if (capturedReceipt !== null) {
        setResult("", "released", data.count);
        showVerifiedMembership(performance.now() - start);
        rememberDefinition(query);
      } else {
        setResult(UNAVAILABLE, "unavailable");
      }
    }
  } catch {
    if (generation === queryGeneration) setResult(UNAVAILABLE, "unavailable");
  } finally {
    clearTimeout(timeout);
    clearInterval(elapsedTimer);
    if (generation === queryGeneration) {
      activeQuery = null;
      syncControls();
    }
  }
}

function connectionState(message, state) {
  connectionNotice.hidden = state === "ready" || (state === "checking" && connectionNotice.hidden);
  byId("retry-status").hidden = state !== "unavailable" && state !== "checking";
  setStatus(readiness, message, state);
}

async function refreshStatus() {
  if (refreshController) return;
  const controller = new AbortController();
  refreshController = controller;
  const timeout = setTimeout(() => controller.abort(), 15000);
  const retryFocused = document.activeElement === byId("retry-status");
  for (const button of refreshButtons) button.setAttribute("aria-disabled", "true");
  ready = false;
  invalidateQuery();
  connectionState("Checking dataset…", "checking");
  setStatus(verifyStatus, "Raw-source check: checking…", "checking");
  try {
    const health = await fetch("/health", {cache: "no-store", signal: controller.signal});
    const healthData = health.ok ? await health.json() : null;
    if (refreshController !== controller) return;
    ready = sameJson(healthData, {status: "ready"});
    connectionState(ready ? "" : "Dataset not ready. Run local ingestion, then retry.", ready ? "ready" : "unavailable");
    if (ready && retryFocused && (document.activeElement === document.body || document.activeElement === byId("retry-status"))) headings[activePage].focus();
    if (!ready) {
      setStatus(verifyStatus, "Raw-source check: not available.", "unavailable");
      return;
    }
    syncControls();
    try {
      const quality = await fetch("/quality", {cache: "no-store", signal: controller.signal});
      if (!quality.ok) throw new Error();
      const data = await quality.json();
      if (refreshController !== controller) return;
      const states = {passed: "Passed", failed: "Failed", not_run: "Not run", withheld: "Withheld"};
      if (!data || !Object.hasOwn(states, data.verification) || !sameJson(data, {scope, preset: PRESET_ID, verification: data.verification})) throw new Error();
      setStatus(verifyStatus, "Raw-source check: " + states[data.verification] + ".", data.verification);
    } catch {
      if (refreshController === controller) setStatus(verifyStatus, "Raw-source check: unavailable.", "unavailable");
    }
  } catch {
    if (refreshController === controller) {
      connectionState("Dataset status unavailable. Retry to reconnect.", "unavailable");
      setStatus(verifyStatus, "Raw-source check: unavailable.", "unavailable");
    }
  } finally {
    clearTimeout(timeout);
    if (refreshController === controller) {
      refreshController = null;
      for (const button of refreshButtons) button.removeAttribute("aria-disabled");
      syncControls();
    }
  }
}

function handleOffline() {
  if (refreshController) refreshController.abort();
  refreshController = null;
  for (const button of refreshButtons) button.removeAttribute("aria-disabled");
  ready = false;
  invalidateQuery();
  connectionState("Connection unavailable. Retry to reconnect.", "unavailable");
  setStatus(verifyStatus, "Raw-source check: unavailable.", "unavailable");
}

function clearActionNotice() {
  clearTimeout(toastTimer);
  toast.hidden = true;
  toast.textContent = "";
  actionAnnouncement.textContent = "";
}

function actionNotice(message, confirmed = false) {
  clearTimeout(toastTimer);
  toast.hidden = false;
  toast.textContent = "";
  if (confirmed) toast.append(completionCheck());
  const text = document.createElement("span");
  text.textContent = message;
  toast.append(text);
  actionAnnouncement.textContent = message;
  toastTimer = setTimeout(clearActionNotice, 3500);
}

async function copyCommand(button) {
  const command = byId(button.dataset.copyCommand);
  try {
    await navigator.clipboard.writeText(command.textContent);
    actionNotice("Command copied.", true);
  } catch {
    const selection = window.getSelection();
    const range = document.createRange();
    range.selectNodeContents(command);
    selection.removeAllRanges();
    selection.addRange(range);
    actionNotice("Command selected. Copy it using your keyboard or menu.");
  }
}

form.addEventListener("submit", runQuery);
form.addEventListener("input", invalidateQuery);
byId("reset-query").addEventListener("click", () => {
  form.reset();
  invalidateQuery();
});
for (const button of refreshButtons) button.addEventListener("click", refreshStatus);
downloadButton.addEventListener("click", downloadReceipt);
viewButton.addEventListener("click", openReceiptView);
byId("close-receipt").addEventListener("click", closeReceiptView);
byId("copy-receipt").addEventListener("click", copyReceipt);
receiptDialog.addEventListener("close", () => {
  if (!receiptDialog.open) closeReceiptView();
});
for (const button of document.querySelectorAll("[data-copy-command]")) {
  button.addEventListener("click", () => copyCommand(button));
}
byId("skip-link").addEventListener("click", (event) => {
  event.preventDefault();
  headings[activePage].focus();
});
window.addEventListener("offline", handleOffline);
for (const link of [...navLinks, byId("edit-criteria"), byId("data-docs-link"), brand]) {
  link.addEventListener("click", (event) => {
    if (event.button !== 0 || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
    event.preventDefault();
    goTo(link.hash.slice(1));
  });
}
window.addEventListener("hashchange", syncNavigation);
window.addEventListener("popstate", () => {
  syncNavigation();
  const page = activePage;
  // Focus restoration follows popstate; defer until hidden prior targets are settled.
  setTimeout(() => {
    if (activePage === page && (document.activeElement === document.body ||
        document.activeElement.closest("[hidden]"))) {
      headings[page].focus({preventScroll: true});
    }
  }, 0);
});
byId("navigation").hidden = false;
sidebarToggle.hidden = false;
syncSidebar();
byId("edit-criteria").hidden = false;
byId("js-notice").hidden = true;
byId("reset-query").disabled = false;
byId("refresh-status").disabled = false;
byId("data-refresh-status").disabled = false;
clearRecent.addEventListener("click", () => {
  recentDefinitions.length = 0;
  renderRecentDefinitions();
  headings.library.focus();
});
renderLibrary();
syncNavigation();
refreshStatus();

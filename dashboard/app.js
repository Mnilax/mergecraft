"use strict";

const byId = id => document.getElementById(id);
const data = JSON.parse(byId("data").textContent);
const { rows, history: hasHistory } = data;
const names = { all: "All PRs", action: "Needs action", waiting: "Waiting", merged: "Merged", closed: "Closed" };
const categories = Object.keys(names);
const count = name => rows.filter(row => name === "all" || row.category === name).length;
const changed = rows.filter(row => row.changed).length;
const groups = [...new Set(rows.map(row => row.project))].sort();
const number = n => n == null ? "—" : n.toLocaleString("en-US");
const hours = n => n == null ? "—" : number(n) + " h";
const paths = {
  all: "M5 8v8m0-14a3 3 0 1 0 0 6 3 3 0 0 0 0-6m0 14a3 3 0 1 0 0 6 3 3 0 0 0 0-6M19 16V9q0-4-4-4h-3m3-3-3 3 3 3m4 8a3 3 0 1 0 0 6 3 3 0 0 0 0-6",
  action: "M12 3 1.8 20h20.4L12 3Zm0 6v5m0 3v.2",
  waiting: "M12 2a10 10 0 1 0 0 20 10 10 0 0 0 0-20m0 5v5l3 2",
  merged: "M6 8v8m0-14a3 3 0 1 0 0 6 3 3 0 0 0 0-6m0 14a3 3 0 1 0 0 6 3 3 0 0 0 0-6M7 8q1 10 9 10m3-3a3 3 0 1 0 0 6 3 3 0 0 0 0-6",
  closed: "M12 2a10 10 0 1 0 0 20 10 10 0 0 0 0-20M8 8l8 8m0-8-8 8",
  tick: "M12 2a10 10 0 1 0 0 20 10 10 0 0 0 0-20M7 12l3.5 3.5L17 9",
  arrow: "M9 5l7 7-7 7",
  close: "M6 6l12 12M6 18 18 6",
  sun: "M12 7a5 5 0 1 0 0 10 5 5 0 0 0 0-10m0-5v2m0 16v2M2 12h2m16 0h2M5 5l1 1m12 12 1 1M5 19l1-1M18 6l1-1",
  moon: "M20 14A9 9 0 0 1 10 3a9 9 0 1 0 10 11Z",
  lens: "M10 3a7 7 0 1 0 0 14 7 7 0 0 0 0-14m5 12 6 6",
  scout: "M12 2a10 10 0 1 0 0 20 10 10 0 0 0 0-20m5 5-3 7-7 3 3-7Z",
  tests: "M8 3h8m-6 0v7L4 20a1 1 0 0 0 1 1h14a1 1 0 0 0 1-1l-6-10V3M8 14h8",
  changes: "M3 12h4l3-8 4 16 3-8h4",
  info: "M12 2a10 10 0 1 0 0 20 10 10 0 0 0 0-20m0 9v5m0-9v.3",
  report: "M4 20V4m0 16h16M9 16v-5m5 5V6m5 10v-3"
};
function icon(name, size = 17) {
  const ns = "http://www.w3.org/2000/svg";
  const svg = document.createElementNS(ns, "svg");
  const path = document.createElementNS(ns, "path");
  for (const [key, val] of Object.entries({ viewBox: "0 0 24 24", width: size, height: size,
    fill: "none", stroke: "currentColor", "stroke-width": 1.8,
    "stroke-linecap": "round", "stroke-linejoin": "round", "aria-hidden": true })) {
    svg.setAttribute(key, val);
  }
  path.setAttribute("d", paths[name]);
  svg.append(path);
  return svg;
}

function el(tag, cls, ...children) {
  const node = document.createElement(tag);
  node.className = cls;
  node.append(...children);
  return node;
}
const span = (cls, ...text) => el("span", cls, ...text);
const div = (cls, ...nodes) => el("div", cls, ...nodes);
const pair = (key, value, cls = "") => div("pair", span(cls, key), el("b", "", String(value)));
const line = () => div("rule");
function openDetail(kicker, title, ...parts) {
  const h = el("h2", "", title);
  h.id = "dialog-title";
  byId("content").replaceChildren(div("eyebrow", kicker), h, ...parts);
  byId("detail").showModal();
}
function rowButton(row) {
  const { project, label, title, category, reason, ci, review, changes } = row;
  const display = title || project + " · " + label;
  const ident = title ? span("ident", span("", project), span("number", label)) : span("ident", span("", row.next));
  if (row.changed) {
    const mark = span("changed");
    mark.title = "Changed since previous snapshot";
    mark.setAttribute("aria-label", "Updated");
    ident.prepend(mark);
  }
  const [glyph, tone] = ({
    Passed: ["tick", "ok"], Failed: ["closed", "fail"], Approval: ["waiting", "hold"],
    Running: ["changes", "hold"], Skipped: ["arrow", ""], Unknown: ["info", ""]
  })[ci];
  const btn = el("button", "columns row " + category, span("info", span("title", display), ident),
    span("chip", icon(category, 14), reason), span("flex check " + tone, icon(glyph, 15), ci),
    span("arrow muted", icon("arrow", 15)));
  btn.setAttribute("aria-haspopup", "dialog");
  btn.onclick = () => {
    const parts = [span("chip " + category, icon(category, 15), reason), line(),
      pair("Review", review), pair("Open threads", number(row.unresolved)), pair("CI", ci),
      pair("Check contexts", row.passed + " passed · " + row.failed + " failed"),
      pair("Other contexts", row.pending + " pending · " + row.skipped + " skipped")];
    const flags = row.flags.filter(flag => flag !== reason);
    if (flags.length) parts.push(line(), el("h3", "", "Also flagged"), el("p", "", flags.join(" · ")));
    if (hasHistory) {
      parts.push(line(), el("h3", "", "Since the last snapshot"),
        el("p", "", changes.length ? changes.join(" · ") : "No recorded changes"));
    }
    parts.push(div("next", el("h3", "eyebrow", "Next step"), el("p", "", row.next)));
    if (data.details && !data.demo && project.includes("/") && label.startsWith("#")) {
      const link = el("a", "upstream", "Open on GitHub ↗");
      link.href = "https://github.com/" + project + "/pull/" + label.slice(1);
      link.target = "_blank";
      link.rel = "noopener noreferrer";
      parts.push(link);
    }
    openDetail(title ? project + "  " + label : "Pull request", display, ...parts);
  };
  return btn;
}

let active = "all";
let onlyChanges = false;
let limit = 30;
const search = byId("search");
const projects = byId("projects");
const controls = new Map();
for (const name of categories) {
  const btn = el("button", "category " + name, span("name", names[name]), span("count", number(count(name))),
    span("symbol", icon(name, 19)));
  btn.onclick = () => { active = name; render(); };
  byId("categories").append(btn);
  controls.set(name, btn);
}
for (const name of groups) {
  const option = el("option", "", name);
  option.value = name;
  projects.append(option);
}
function render(expand = false) {
  if (!expand) limit = 30;
  const term = search.value.trim().toLowerCase();
  const matches = rows.filter(r =>
    (active === "all" || active === r.category) && (!onlyChanges || r.changed) &&
    (!projects.value || projects.value === r.project) &&
    [r.title, r.project, r.label, r.reason, r.ci, r.review, ...r.flags].some(v => v.toLowerCase().includes(term)));
  matches.sort((a, b) => categories.indexOf(a.category) - categories.indexOf(b.category));
  for (const [name, btn] of controls) btn.setAttribute("aria-pressed", active === name);
  byId("changes").setAttribute("aria-pressed", onlyChanges);
  byId("changes").replaceChildren(icon("changes"), (onlyChanges ? "Showing changes" : "Changes only") + " · " + changed);
  const target = byId("rows");
  target.replaceChildren(...matches.slice(0, limit).map(rowButton));
  if (!matches.length) {
    target.append(div("empty", el("h2", "", rows.length ? "No matching pull requests" : "Empty snapshot"),
      el("p", "", rows.length ? "Try another search or clear the filters." : "Generate a new report with a populated snapshot.")));
  }
  byId("shown").textContent = "Showing " + number(Math.min(limit, matches.length)) + " of " + number(matches.length);
  byId("more").hidden = limit >= matches.length;
  byId("reset").hidden = !term && !projects.value && active === "all" && !onlyChanges;
}
byId("reset").onclick = () => {
  active = "all"; onlyChanges = false; search.value = ""; projects.value = ""; render(); search.focus();
};
byId("changes").hidden = !hasHistory;
byId("changes").onclick = () => { onlyChanges = !onlyChanges; render(); };
byId("more").onclick = () => {
  const first = limit;
  limit += 30;
  render(true);
  byId("rows").children[first]?.focus();
};
search.oninput = () => render();
projects.onchange = () => render();
byId("close").append(icon("close"));
byId("lens").append(icon("lens"));
byId("detail").onclick = event => {
  if (event.target === byId("detail")) byId("detail").close();
};
document.addEventListener("keydown", event => {
  if (event.key === "/" && !event.ctrlKey && !event.metaKey && !event.altKey &&
      document.activeElement !== search && !byId("detail").open) {
    event.preventDefault();
    search.focus();
  }
});
function theme(light) {
  document.documentElement.classList.toggle("light", light);
  byId("theme").replaceChildren(icon(light ? "moon" : "sun"));
  byId("theme").setAttribute("aria-label", "Switch to " + (light ? "dark" : "light") + " theme");
}
byId("theme").onclick = () => theme(!document.documentElement.classList.contains("light"));

function track(values) {
  const bar = div("track");
  bar.setAttribute("aria-hidden", "true");
  for (const [cls, amount] of values) {
    if (amount <= 0) continue;
    const item = el("i", cls);
    item.style.flex = String(amount);
    bar.append(item);
  }
  if (!bar.childElementCount) bar.hidden = true;
  return bar;
}
function card(key, title, description, ...stats) {
  const info = el("button", "", icon("info"));
  info.setAttribute("aria-label", "About " + title);
  info.onclick = () => openDetail("How to read this", title, el("p", "", description), ...stats);
  const panel = el("section", "panel", div("block-title",
    el("h2", "flex", icon(key, 19), title), info));
  byId("insights").append(panel);
  return panel;
}
function insights() {
  const s = data.scout, t = data.tests;
  if (s) {
    const panel = card("scout", "Repository Scout",
      "This separate sample covers likely external pull requests opened from " + s.since + " to " + s.until +
      " UTC. Only decisions enter the merge share. Unreviewed submissions do not contribute to review time.",
      line(), pair("All submissions", s.opened), pair("Likely external", s.likely_external),
      pair("Contributors with merges", s.distinct_merged_authors),
      pair("Median time to merge", hours(s.median_hours_to_merge)), pair("Reviewed", s.reviewed),
      pair("Review histories missing", s.reviews_missing));
    const rate = s.merged_pct_of_decided == null ? "—" : number(s.merged_pct_of_decided) + "%";
    panel.append(div("big", span("value", rate), span("muted fine", "of decisions merged")),
      track([["merged", s.merged], ["closed", s.closed_unmerged]]),
      pair("Merged", s.merged, "status-dot merged"), pair("Closed", s.closed_unmerged, "status-dot closed"),
      pair("Still open · excluded", s.open, "status-dot waiting"), line(),
      pair("Median first review", hours(s.median_hours_to_first_maintainer_review)));
  }
  if (t) {
    const panel = card("tests", "Test Comparison",
      "A separate pair of test reports. A clean comparison requires complete evidence and a successful candidate run. Inspect raw failures privately.",
      line(), pair("Before / after exit", number(t.before.exit_code) + " / " + number(t.after.exit_code)),
      pair("Skipped after", t.after.skipped), pair("Missing", t.missing), pair("Ambiguous", t.ambiguous),
      pair("Existing failures", t.existing_failures), pair("Added", t.added),
      pair("Unhandled after", t.after.unhandled_errors), pair("Previously seen errors", t.unhandled_errors.existing));
    for (const [label, report] of [["Before", t.before], ["After", t.after]]) {
      panel.append(div("test-line", span("", label),
        track([["merged", report.passed], ["failed", report.failed + report.errors], ["waiting", report.skipped]]),
        el("b", "", report.passed + "/" + report.tests)));
    }
    panel.append(line(), pair("Fixed", t.fixed), pair("New failures", t.new_failures), pair("Untested", t.untested),
      line(), div("pair", span("", "Verdict"), span("state " + (t.verdict === "clean" ? "merged" : "action"),
        t.verdict === "clean" ? "Clean" : "Review needed")));
  }
  if (!s && !t) {
    const panel = card("report", "Open PRs by CI", "One status per open PR. An approval gate may have zero check contexts. Missing signals are unknown.");
    for (const status of ["Failed", "Approval", "Running", "Passed", "Skipped", "Unknown"]) {
      panel.append(pair(status, rows.filter(r => ["waiting", "action"].includes(r.category) && r.ci === status).length));
    }
  }
  const note = div("notes", el("strong", "", s || t ? "Independent reports" : "Reading this snapshot"),
    el("p", "", s || t ? "The reports above use separate inputs and stay fixed when you filter the queue." :
      "A passed check does not imply a merge. Open any row for the next step."));
  if (hasHistory) note.append(el("p", "", "An orange dot marks a new or updated pull request."));
  byId("insights").append(note);
}
byId("mode").textContent = data.demo ? "Demo data" : data.details ? "Private details" : "Masked";
byId("subtitle").textContent = number(groups.length) + (groups.length === 1 ? " project" : " projects") +
  " · " + number(count("action") + count("waiting")) + " open" + (hasHistory ? " · " + changed + " new or updated" : "");
byId("privacy").textContent = data.demo ? "Synthetic examples only" : data.details ?
  "Contains private details · Keep this file local" : "Project names, numbers and titles hidden";
theme(false);
insights();
render();

// Keeps one issue in this repository that says where every "awesome list"
// request stands. It only reads other repositories and only writes here.
//
// New requests are picked up by themselves: any pull request or issue opened
// by the owner on someone else's repository with an app name in the title.
//
// Links to other repositories go through redirect.github.com so that this
// issue does not leave a "mentioned in" note on a maintainer's pull request.

const OWNER = process.env.GITHUB_REPOSITORY_OWNER || "abooodbah";
const HERE = process.env.GITHUB_REPOSITORY || "abooodbah/abooodbah.github.io";
const TOKEN = process.env.GITHUB_TOKEN;
const DRY_RUN = process.env.DRY_RUN === "1";

const TITLE = "Listing status";
const APP = /Lean(Mark|Rows|Doc|Slides|Book)/;
// Package manifests, not lists. Release automation looks after these.
const SKIP = new Set(["microsoft/winget-pkgs", "ScoopInstaller/Extras"]);

async function api(path, { method = "GET", body, raw = false } = {}) {
  const response = await fetch(`https://api.github.com/${path}`, {
    method,
    headers: {
      accept: raw ? "application/vnd.github.raw+json" : "application/vnd.github+json",
      ...(TOKEN ? { authorization: `Bearer ${TOKEN}` } : {}),
    },
    body: body && JSON.stringify(body),
  });
  if (!response.ok) throw new Error(`${method} ${path}: ${response.status}`);
  return raw ? response.text() : response.json();
}

async function pages(path) {
  const all = [];
  for (let page = 1; ; page++) {
    const batch = await api(`${path}${path.includes("?") ? "&" : "?"}per_page=100&page=${page}`);
    const items = batch.items ?? batch;
    all.push(...items);
    if (items.length < 100) return all;
  }
}

async function requests() {
  const found = [];
  for (const kind of ["pr", "issue"]) {
    const q = encodeURIComponent(`author:${OWNER} -user:${OWNER} is:${kind}`);
    found.push(...(await pages(`search/issues?q=${q}`)));
  }
  // A token without pull-requests: read gets an answer with the pull requests
  // silently left out. Fail instead of writing a table that lost them.
  if (!found.some((item) => item.pull_request)) throw new Error("search returned no pull requests");
  return [...new Map(found.map((item) => [item.html_url, item])).values()]
    .map((item) => ({ ...item, repo: item.repository_url.split("/repos/")[1] }))
    .filter((item) => APP.test(item.title) && !SKIP.has(item.repo));
}

const isPerson = (user) =>
  user && user.type !== "Bot" && user.login !== OWNER && !/(\[bot\]|-bot|bot)$/i.test(user.login);

// The newest thing anyone said, the owner included, ignoring bots.
async function lastWord(item) {
  const base = `repos/${item.repo}`;
  const said = await pages(`${base}/issues/${item.number}/comments`);
  if (item.pull_request) {
    said.push(...(await pages(`${base}/pulls/${item.number}/comments`)));
    const reviews = await pages(`${base}/pulls/${item.number}/reviews`);
    said.push(...reviews.map((r) => ({ ...r, created_at: r.submitted_at })));
  }
  return said
    .filter((c) => c.user?.login === OWNER || isPerson(c.user))
    .sort((a, b) => a.created_at.localeCompare(b.created_at))
    .at(-1);
}

// A merged entry carries no version number, so it only goes stale if it is
// removed or one of its links stops working.
async function entryCheck(repo) {
  const readme = await api(`repos/${repo}/readme`, { raw: true });
  const ours = readme.split("\n").filter((line) => line.includes(OWNER));
  if (ours.length === 0) return "entry is no longer in the README";
  const links = new Set(
    ours
      .join("\n")
      .match(/https:\/\/[^\s)\]"'<>]+/g)
      ?.filter((url) => url.includes(OWNER)),
  );
  const broken = [];
  for (const url of links) {
    const status = await fetch(url, { signal: AbortSignal.timeout(30000) }).then(
      (r) => r.status,
      () => "no answer",
    );
    if (status !== 200) broken.push(`${url} (${status})`);
  }
  return broken.length ? `broken link: ${broken.join(", ")}` : "links work";
}

async function rows() {
  const out = [];
  const checked = new Map();
  for (const item of await requests()) {
    const merged = Boolean(item.pull_request?.merged_at);
    const open = item.state === "open";
    const word = merged ? undefined : await lastWord(item);
    const theirs = word && word.user.login !== OWNER;
    let group = "closed";
    let note = "";
    if (merged) {
      group = "listed";
      if (!checked.has(item.repo)) checked.set(item.repo, await entryCheck(item.repo));
      note = checked.get(item.repo);
      if (note !== "links work") group = "attention";
    } else if (theirs) {
      note = `${word.user.login} wrote on ${word.created_at.slice(0, 10)}`;
      group = open ? "attention" : "closed";
    } else if (open) {
      group = "waiting";
      note = word ? "answered, waiting for the maintainer" : "no word from the maintainer yet";
    }
    const url = word?.html_url ?? item.html_url;
    const link = url.replace("//github.com/", "//redirect.github.com/");
    out.push({
      group,
      line: `| ${item.repo} | ${item.title.replaceAll("|", "/").replaceAll("@", "")} | ${item.created_at.slice(0, 10)} | ${note} | [open](${link}) |`,
    });
  }
  return out;
}

function render(all) {
  const section = (group, heading) => {
    const lines = all.filter((r) => r.group === group).map((r) => r.line).sort();
    if (!lines.length) return `## ${heading}\n\nNothing.\n`;
    return `## ${heading}\n\n| List | Request | Opened | Note | Link |\n| --- | --- | --- | --- | --- |\n${lines.join("\n")}\n`;
  };
  return [
    "Written by the listing status workflow. Edits here are overwritten.",
    "A comment is added below when a row changes. Nothing is ever posted on a list.",
    "",
    section("attention", "Needs you"),
    section("waiting", "Waiting for the maintainer"),
    section("listed", "Listed"),
    section("closed", "Closed without listing"),
  ].join("\n");
}

const tableRows = (body) => body.split(/\r?\n/).filter((l) => l.startsWith("| ") && l.includes("](https://"));

const body = render(await rows());
if (DRY_RUN) {
  console.log(body);
  process.exit(0);
}

const mine = await pages(`repos/${HERE}/issues?state=open&creator=${encodeURIComponent("github-actions[bot]")}`);
const issue = mine.find((i) => i.title === TITLE);
if (!issue) {
  await api(`repos/${HERE}/issues`, { method: "POST", body: { title: TITLE, body } });
} else {
  const before = new Set(tableRows(issue.body ?? ""));
  const changed = tableRows(body).filter((l) => !before.has(l));
  await api(`repos/${HERE}/issues/${issue.number}`, { method: "PATCH", body: { body } });
  if (changed.length) {
    const text = `@${OWNER} changed since the last check:\n\n| List | Request | Opened | Note | Link |\n| --- | --- | --- | --- | --- |\n${changed.join("\n")}`;
    await api(`repos/${HERE}/issues/${issue.number}/comments`, { method: "POST", body: { body: text } });
  }
}

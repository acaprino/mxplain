import { readFileSync } from "node:fs";
import path from "node:path";

const policy = readFileSync(new URL("../policy.md", import.meta.url), "utf8");
const reminder = readFileSync(new URL("../reminder.md", import.meta.url), "utf8");

import { createHash } from "node:crypto";
import { realpathSync, statSync } from "node:fs";
import { homedir } from "node:os";
const _MAP_ID_RE = /^[0-9a-f]{32}$/;
const _STEP_REF_RE = /^[a-z0-9]+(?:-[a-z0-9]+)*(?:#[1-9][0-9]*)?$/;

const hash = (data) => createHash("sha256").update(data).digest("hex");
function checkoutIdentity(project, windows) {
  const fileId = (s) => windows ? `${s.ino}:${s.birthtimeNs}` : `${s.dev}:${s.ino}`;
  const folder = fileId(statSync(project, {bigint: true}));
  for (let dir = project; ; dir = path.dirname(dir)) {
    const marker = path.join(dir, ".git");
    const info = statSync(marker, {bigint: true, throwIfNoEntry: false});
    if (info?.isDirectory()) {
      const config = path.join(marker, "config");
      const bytes = statSync(config, {throwIfNoEntry: false})?.isFile() ? readFileSync(config, "latin1") : "";
      const urls = bytes.match(/^[ \t]*url[ \t]*=[^\r\n]*/gim) || [];
      return `${folder}:git:${fileId(info)}:${hash(Buffer.from(urls.join("\n"), "latin1"))}`;
    }
    if (info?.isFile()) return `${folder}:gitfile:${fileId(info)}:${hash(readFileSync(marker))}`;
    if (dir === path.dirname(dir)) return folder;
  }
}

function activeAnchor(slug, name) {
  try {
    const project = realpathSync.native(process.cwd());
    const windows = process.platform === "win32";
    const key = hash((windows ? project.toLowerCase() : project) + "\0" + checkoutIdentity(project, windows));
    const base = (windows ? process.env.LOCALAPPDATA : process.env.XDG_STATE_HOME) || path.join(homedir(), ".local", "state");
    const root = process.env.MURO_STATE_HOME || path.join(base, "muro");
    const raw = readFileSync(path.join(root, "projects", key, slug, "state.json"), "utf8");
    const state = JSON.parse(raw);
    if (!state || typeof state !== "object" || state.schema_version !== 2 || state.map_status !== "active"
        || typeof state.map_id !== "string" || !_MAP_ID_RE.test(state.map_id)
        || !Array.isArray(state.plan) || state.plan.length === 0 || state.plan.length > 25
        || !state.plan.every((s) => typeof s === "string" && _STEP_REF_RE.test(s))) {
      return "";
    }
    const outputs = state.outputs === undefined ? {} : state.outputs;
    if (!outputs || typeof outputs !== "object" || Array.isArray(outputs)) {
      return "";
    }
    const count = Object.keys(outputs).length;
    return `Active ${name} map ${state.map_id}: plan ${state.plan.join(", ")} (${count} outputs recorded). Run resume or amend before changing plan.`;
  } catch {
    return "";
  }
}

export default function packagePolicy(pi) {
  pi.on("before_agent_start", (event) => {
    event.systemPromptOptions.sections["muro_policy_mxplain"] = policy;
    event.systemPromptOptions.sections["muro_reminder_mxplain"] = reminder;
    const anchor = activeAnchor("mxplain", "MXplain");
    if (anchor) {
      event.systemPromptOptions.sections["muro_anchor_mxplain"] = anchor;
    } else {
      delete event.systemPromptOptions.sections["muro_anchor_mxplain"];
    }
  });
}

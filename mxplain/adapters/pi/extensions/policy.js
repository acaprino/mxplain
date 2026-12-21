import { readFileSync } from "node:fs";
import path from "node:path";

const policy = readFileSync(new URL("../policy.md", import.meta.url), "utf8");
const reminder = readFileSync(new URL("../reminder.md", import.meta.url), "utf8");

import { createHash } from "node:crypto";
import { lstatSync, realpathSync, statSync } from "node:fs";
import { tmpdir } from "node:os";
const _MAP_ID_RE = /^[0-9a-f]{32}$/;
const _STEP_REF_RE = /^[a-z0-9]+(?:-[a-z0-9]+)*(?:#[1-9][0-9]*)?$/;

const hash = (data) => createHash("sha256").update(data).digest("hex");
function checkoutState(project, windows) {
  const fileId = (s) => windows ? `${s.ino}:${s.birthtimeNs}` : `${s.dev}:${s.ino}`;
  const folder = fileId(statSync(project, {bigint: true}));
  for (let dir = project; ; dir = path.dirname(dir)) {
    const marker = path.join(dir, ".git");
    const info = statSync(marker, {bigint: true, throwIfNoEntry: false});
    if (info?.isDirectory()) {
      const config = path.join(marker, "config");
      const bytes = statSync(config, {throwIfNoEntry: false})?.isFile() ? readFileSync(config, "latin1") : "";
      const urls = bytes.match(/^[ \t]*url[ \t]*=[^\r\n]*/gim) || [];
      return {
        identity: `${folder}:git:${fileId(info)}:${hash(Buffer.from(urls.join("\n"), "latin1"))}`,
        gitDir: marker,
      };
    }
    if (info?.isFile()) {
      const contents = readFileSync(marker);
      const pointer = contents.toString("utf8");
      const gitDir = pointer.startsWith("gitdir:") ? pointer.slice(7).trim() : "";
      return {
        identity: `${folder}:gitfile:${fileId(info)}:${hash(contents)}`,
        gitDir: gitDir ? path.resolve(dir, gitDir) : undefined,
      };
    }
    if (dir === path.dirname(dir)) return {identity: folder};
  }
}

function activeAnchor(slug, name) {
  try {
    const project = realpathSync.native(process.cwd());
    const windows = process.platform === "win32";
    const checkout = checkoutState(project, windows);
    const key = hash((windows ? project.toLowerCase() : project) + "\0" + checkout.identity);
    const override = process.env.MUKADE_STATE_HOME || process.env.MURO_STATE_HOME;
    const metadata = (name) => statSync(path.join(checkout.gitDir, name), {throwIfNoEntry: false});
    const gitDir = checkout.gitDir && metadata("HEAD")?.isFile()
      && (metadata("objects")?.isDirectory() || metadata("commondir")?.isFile()) ? checkout.gitDir : undefined;
    const parent = override || gitDir || [process.env.TMPDIR, process.env.TEMP, process.env.TMP, tmpdir()]
      .find((candidate) => candidate && statSync(candidate, {throwIfNoEntry: false})?.isDirectory());
    const uid = !override && !gitDir ? process.getuid?.() : undefined;
    const scope = override ? "projects" : uid === undefined ? "workflow-state" : "workflow-state-" + uid;
    const root = path.join(parent, scope);
    if (uid !== undefined) {
      const info = lstatSync(root);
      if (!info.isDirectory() || info.uid !== uid || (info.mode & 0o077) !== 0) return "";
    }
    const file = realpathSync.native(path.join(root, key, slug, "state.json"));
    const relative = path.relative(realpathSync.native(override || gitDir ? parent : root), file);
    if (relative === ".." || relative.startsWith(".." + path.sep) || path.isAbsolute(relative)) return "";
    const raw = readFileSync(file, "utf8");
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
    event.systemPromptOptions.sections["mukade_policy_mxplain"] = policy;
    event.systemPromptOptions.sections["mukade_reminder_mxplain"] = reminder;
    const anchor = activeAnchor("mxplain", "MXplain");
    if (anchor) {
      event.systemPromptOptions.sections["mukade_anchor_mxplain"] = anchor;
    } else {
      delete event.systemPromptOptions.sections["mukade_anchor_mxplain"];
    }
  });
}

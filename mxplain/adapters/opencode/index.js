import { readFileSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const skills = JSON.parse(readFileSync(new URL("./skills.json", import.meta.url), "utf8"));
const policy = readFileSync(new URL("./policy.md", import.meta.url), "utf8");
const reminder = readFileSync(new URL("./reminder.md", import.meta.url), "utf8");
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
const serverRoot = fileURLToPath(new URL("./skills/mxplain", import.meta.url));
const place = (value) => value.replaceAll("<package_root>", () => serverRoot);
const servers = [
  {
    "name": "mxplain-coordinator",
    "command": "python",
    "args": [
      "<package_root>/muro.py",
      "coordinator-server"
    ],
    "env": {}
  }
].map((server) => ({...server, args: server.args.map(place),
  env: Object.fromEntries(Object.entries(server.env).map(([key, value]) => [key, place(value)]))}));

export default {
  id: "mxplain",
  async setup(ctx) {
    await ctx.skill.transform((editor) => {
      for (const skill of skills) {
        editor.add({...skill, path: fileURLToPath(new URL(skill.path, import.meta.url))});
      }
    });
    const appendPolicy = (event) => {
      if (!event.system.some((part) => part.type === "text" && part.text === policy)) {
        event.system.push({type: "text", text: policy});
      }
    };
    for (const kind of ["context", "compaction", "generate", "title"]) {
      await ctx.session.hook(kind, appendPolicy);
    }
    const appendReminder = (event) => {
      const anchor = activeAnchor("mxplain", "MXplain");
      const text = anchor ? reminder + "\n" + anchor : reminder;
      for (let i = event.system.length - 1; i >= 0; i--) {
        const part = event.system[i];
        if (part && part.type === "text" && typeof part.text === "string" && part.text.startsWith(reminder)) {
          event.system.splice(i, 1);
        }
      }
      event.system.push({type: "text", text});
    };
    await ctx.session.hook("generate", appendReminder);
    await ctx.mcp.transform((editor) => {
      for (const {name, command, args, env} of servers) {
        editor.set(name, {type: "local", command: [command, ...args], environment: env});
      }
    });
  },
};

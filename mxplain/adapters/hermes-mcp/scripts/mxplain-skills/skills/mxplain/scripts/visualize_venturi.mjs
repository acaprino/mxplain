#!/usr/bin/env node
import { createHash } from "node:crypto";
import { readFileSync } from "node:fs";
import { createRequire, registerHooks } from "node:module";
import { dirname, join, resolve } from "node:path";
import { pathToFileURL } from "node:url";

const REVISION = "688a8640815cfe7de3264bc7b822ca398dfc6089";
const BUILD = "examples/venturi-atomizer/build.mjs";
const DIRECTOR = "src/studio/director.mjs";
const INPUT_HASHES = {
  [BUILD]: "2c4ebb56aff0294d407389c9a63aa596c538f31a054a4ee72aa9687276a16d78",
  [DIRECTOR]: "346b4779e118f6312183b4dc10f0a0fd746aa70a7c6091288bc8c0359aa1a6a9",
  "examples/venturi-atomizer/scene.mjs": "b05e4eb979245995868a61bbe860717bf8d9daf5a6763339ae3cfef72f26665d",
  "src/studio/engine-a.ts": "40a7da445394cc165a4fdae1bcf15b0af04da97411c09f6c614bb18990179eca",
  "src/studio/director.css": "8bd6db501b223ab0a8d6e661d9e733ffa2a42d323db66cfaf72293197b0b91fe",
  "src/render/fonts/ibm-plex-mono-latin-500.woff2": "f17f51948d10b67d907393ccbac551912f2c2bd2c5af19be3aabe2f456f8fe54",
  "src/render/fonts/manrope-latin.woff2": "8bd97e6bbbc1f602a8f791530eed1064c9a357d5731bbc76e3fc587fb068728f",
  "LICENSE": "347f1b25cac6bd6f563a248d91a389d342996b6ea1eb451a6f8ef1f74729ab7d",
};

function replaceOnce(source, before, after) {
  const index = source.indexOf(before);
  if (index < 0 || source.indexOf(before, index + before.length) !== -1) {
    throw new Error(`Expected one Visualize source block: ${before}`);
  }
  return source.slice(0, index) + after + source.slice(index + before.length);
}

export function fixVenturiLift(source) {
  // The scene, mist telemetry and challenge use this ratio to make decisions.
  return replaceOnce(source,
    "const liftRatio = +(pressureDropKpa / LIFT_THRESHOLD_KPA).toFixed(2);",
    "const liftRatio = pressureDropPa / (LIFT_THRESHOLD_KPA * 1000);");
}

function staticStudioCallbacks(source) {
  let patched = replaceOnce(source,
    "function directorRuntime(CONFIG, externalSimModel) {",
    "function directorRuntime(CONFIG, externalSimModel, callbacks) {");
  patched = replaceOnce(patched,
    'const fn = new Function("return (" + src + ");")();',
    "const fn = callbacks.get(src);");
  patched = replaceOnce(patched,
    "  const cleanedBundle = safeScript(o.engineBundle);",
    `  const cleanedBundle = safeScript(o.engineBundle);
  const callbacks = new Set([
    ...telemetry.map((item) => item.formatSrc),
    ...steps.map((step) => step.tryOut?.checkSrc),
  ].filter(Boolean));
  const callbackEntries = Array.from(callbacks, (src) =>
    "[" + safeJson(src) + ", (" + safeScript(src) + ")]").join(",");`);
  return replaceOnce(patched,
    ')(STUDIO_CONFIG, typeof simModel === "function" ? simModel : null);',
    ')(STUDIO_CONFIG, typeof simModel === "function" ? simModel : null, new Map([${callbackEntries}]));');
}

function readPinnedInputs(checkout) {
  const sources = {};
  for (const [file, hash] of Object.entries(INPUT_HASHES)) {
    const bytes = readFileSync(join(checkout, file));
    const contents = file.endsWith(".woff2") ? bytes : bytes.toString("utf8").replaceAll("\r\n", "\n");
    if (createHash("sha256").update(contents).digest("hex") !== hash) {
      throw new Error(`Unexpected Visualize input ${file}. Use revision ${REVISION}.`);
    }
    sources[file] = contents;
  }
  return sources;
}

function licenseNotice(checkout, buildPath, visualizeLicense) {
  const require = createRequire(buildPath);
  const threeRoot = resolve(require.resolve("three"), "../..");
  const paths = [
    join(threeRoot, "LICENSE"),
    join(checkout, "src/render/fonts/Manrope-OFL.txt"),
    join(checkout, "src/render/fonts/IBMPlexMono-OFL.txt"),
  ];
  const notices = [visualizeLicense, ...paths.map((path) => readFileSync(path, "utf8"))];
  return `\n<!-- Visualize ${REVISION}, Three.js and embedded font notices\n${notices.join("\n").replaceAll("-->", "--&gt;")}\n-->\n`;
}

async function buildVenturi(checkout, output) {
  const sources = readPinnedInputs(checkout);
  const buildPath = join(checkout, BUILD);
  const buildUrl = pathToFileURL(buildPath).href;
  const directorUrl = pathToFileURL(join(checkout, DIRECTOR)).href;
  const notice = licenseNotice(checkout, buildPath, sources.LICENSE);
  let build = fixVenturiLift(sources[BUILD]);
  build = replaceOnce(build,
    'const VOICE = existsSync(voicePath) ? JSON.parse(readFileSync(voicePath, "utf8")) : null;',
    "const VOICE = null;");
  build = replaceOnce(build, "writeFileSync(out, html);",
    `writeFileSync(out, html + ${JSON.stringify(notice)});`);
  const patches = new Map([
    [buildUrl, build],
    [directorUrl, staticStudioCallbacks(sources[DIRECTOR])],
  ]);
  const hooks = registerHooks({
    load(url, context, nextLoad) {
      const source = patches.get(url);
      return source === undefined ? nextLoad(url, context) : { format: "module", shortCircuit: true, source };
    },
  });
  const args = process.argv;
  try {
    process.argv = [args[0], buildPath, "--out", output];
    await import(buildUrl);
  } finally {
    process.argv = args;
    hooks.deregister();
  }
}

if (process.argv[1] && pathToFileURL(resolve(process.argv[1])).href === import.meta.url) {
  const [checkout, output, extra] = process.argv.slice(2);
  if (!checkout || !output?.endsWith(".html") || extra !== undefined) {
    process.stderr.write("Usage: node visualize_venturi.mjs <pinned-visualize-checkout> <output.html>\n");
    process.exitCode = 2;
  } else {
    try {
      await buildVenturi(resolve(checkout), resolve(output));
    } catch (error) {
      process.stderr.write(`Venturi build failed: ${error.message}\n`);
      process.exitCode = 1;
    }
  }
}

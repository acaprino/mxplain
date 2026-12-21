import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { mkdtempSync, readFileSync, rmdirSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import test from "node:test";
import { fileURLToPath } from "node:url";
import { runInNewContext } from "node:vm";

import { fixVenturiLift } from "../skills/mxplain/scripts/visualize_venturi.mjs";

const PRESSURE_THRESHOLD_PA = 860 * 9.81 * 0.075;
const OLD_LIFT = "const liftRatio = +(pressureDropKpa / LIFT_THRESHOLD_KPA).toFixed(2);";
const CHECKOUT = process.env.MXPLAIN_VISUALIZE_HOME;
const CLI = fileURLToPath(new URL("../skills/mxplain/scripts/visualize_venturi.mjs", import.meta.url));

test("the pressure display can round up while lift remains below threshold", () => {
  const fragment = `(pressureDropPa, LIFT_THRESHOLD_KPA) => {
    const pressureDropKpa = +(pressureDropPa / 1000).toFixed(2);
    ${OLD_LIFT}
    return [pressureDropKpa, liftRatio >= 1];
  }`;
  const pressure = 626.7160493827162;
  const old = runInNewContext(fragment)(pressure, PRESSURE_THRESHOLD_PA / 1000);
  const classify = runInNewContext(fixVenturiLift(fragment));
  assert.equal(old[1], true);
  assert.deepEqual(Array.from(classify(pressure, PRESSURE_THRESHOLD_PA / 1000)), [0.63, false]);
  assert.equal(classify(PRESSURE_THRESHOLD_PA, PRESSURE_THRESHOLD_PA / 1000)[1], true);
  assert.equal(classify(PRESSURE_THRESHOLD_PA + 0.001, PRESSURE_THRESHOLD_PA / 1000)[1], true);
});

test("the Venturi fix rejects changed or ambiguous model source", () => {
  assert.throws(() => fixVenturiLift("const liftRatio = 1;"), /Expected one Visualize source block/);
  assert.throws(() => fixVenturiLift(`${OLD_LIFT}\n${OLD_LIFT}`), /Expected one Visualize source block/);
});

test("the pinned output has no dynamic callback compilation and passes all 810 lift states", {
  skip: !CHECKOUT && "set MXPLAIN_VISUALIZE_HOME to the pinned checkout with esbuild and three",
}, () => {
  const workspace = mkdtempSync(join(tmpdir(), "mxplain-venturi-test-"));
  try {
    const out = join(workspace, "venturi.html");
    execFileSync(process.execPath, [CLI, CHECKOUT, out]);
    const html = readFileSync(out, "utf8");
    const build = readFileSync(join(CHECKOUT, "examples/venturi-atomizer/build.mjs"), "utf8");
    const model = fixVenturiLift(build.split("const modelSrc = `", 2)[1].split("`;", 1)[0].trim());
    assert.ok(html.includes(model), "the executed model must be present in the generated HTML");
    assert.ok(html.includes("callbacks.get(src)"));
    assert.ok(!html.includes('new Function("return ("'));
    const simulate = runInNewContext(`${model}\nsimModel`);
    const outcomes = new Set();
    let states = 0;
    for (let pump = 20; pump <= 100; pump++) {
      for (let tenths = 3; tenths <= 12; tenths++) {
        const width = tenths / 10;
        const speed = Math.round(960 * pump / 100 * (0.4 / width) ** 0.65) / 10;
        const expectedPressurePa = 0.6125 * speed ** 2 * (1 - (width / 4.2) ** 4);
        const sim = simulate({ pumpSpeedPct: pump, nozzleWidthMm: width }, "fine");
        assert.equal(sim.sprayMode === "No lift", expectedPressurePa < PRESSURE_THRESHOLD_PA,
          `pump ${pump}%, nozzle ${width} mm`);
        outcomes.add(sim.sprayMode);
        states++;
      }
    }
    assert.equal(states, 810);
    assert.deepEqual(outcomes, new Set(["No lift", "Fine mist", "Medium spray", "Coarse jet"]));
    assert.equal(simulate({ pumpSpeedPct: 48, nozzleWidthMm: 0.7 }, "fine").sprayMode, "No lift");
  } finally {
    // The test owns this unique temp directory and creates only its generated HTML in it.
    rmSync(join(workspace, "venturi.html"), { force: true });
    rmdirSync(workspace);
  }
});

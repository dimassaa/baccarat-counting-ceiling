#!/usr/bin/env node
/*
 * Compare the embedded JavaScript engine against Python fixtures and measure
 * the interactive compute budget. Usage:
 *   node explorer_bench.js <engine.js> <fixtures.json>
 * Prints one JSON object with fixture count, max abs error, median and p95 ms.
 */
"use strict";

const fs = require("fs");
const path = require("path");
const engine = require(path.resolve(process.argv[2]));
const fixtures = JSON.parse(fs.readFileSync(process.argv[3], "utf8"));

if (!engine || typeof engine.computeEV !== "function") {
  console.error("engine module did not export computeEV");
  process.exit(2);
}

// Warm up the JIT on the first few fixtures without recording timings.
for (let i = 0; i < Math.min(5, fixtures.length); i++) {
  engine.computeEV(fixtures[i].counts);
}

let maxError = 0;
let worst = -1;
const times = [];
for (let i = 0; i < fixtures.length; i++) {
  const f = fixtures[i];
  const t0 = process.hrtime.bigint();
  const got = engine.computeEV(f.counts);
  const t1 = process.hrtime.bigint();
  times.push(Number(t1 - t0) / 1e6);
  for (let k = 0; k < 3; k++) {
    const err = Math.abs(got[k] - f.ev[k]);
    if (err > maxError) {
      maxError = err;
      worst = i;
    }
  }
}
times.sort((a, b) => a - b);
const p50 = times[Math.floor(times.length * 0.5)];
const p95 = times[Math.floor(times.length * 0.95)];
process.stdout.write(
  JSON.stringify({
    fixtures: fixtures.length,
    max_abs_error: maxError,
    worst_fixture: worst,
    p50_ms: p50,
    p95_ms: p95,
  }) + "\n"
);

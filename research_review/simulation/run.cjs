"use strict";

function check(condition, message) {
  if (!condition) throw new Error(message);
}

// xoshiro128** with a deterministic 32-bit seed expansion.
function generator(seed) {
  let state = seed | 0;
  function initialize() {
    state = (state + 0x9e3779b9) | 0;
    let mixed = Math.imul(state ^ (state >>> 16), 0x21f0aaad);
    mixed = Math.imul(mixed ^ (mixed >>> 15), 0x735a2d97);
    return (mixed ^ (mixed >>> 15)) | 0;
  }
  let a = initialize(), b = initialize(), c = initialize(), d = initialize();
  const rotate = (x, k) => (x << k) | (x >>> (32 - k));
  return function uniform() {
    const value = Math.imul(rotate(Math.imul(b, 5), 7), 9) >>> 0;
    const temporary = b << 9;
    c ^= a;
    d ^= b;
    b ^= c;
    a ^= d;
    c ^= temporary;
    d = rotate(d, 11);
    return value / 4294967296;
  };
}

function measure(events, limit) {
  const counts = [new Int32Array(limit + 1), new Int32Array(limit + 1)];
  const layout = [];
  let sum = 0;
  for (const [time, cause, mass] of events.slice().sort((a, b) => a[0] - b[0])) {
    check(Number.isInteger(mass) && mass > 0 && Number.isInteger(time) && time > 0 && time <= limit &&
      (cause === 1 || cause === 2), "Invalid event atom");
    counts[cause - 1][time] += mass;
    sum += mass;
    layout.push([time, cause - 1, sum]);
  }
  check(sum <= 100, "Mass exceeds one");
  return { counts, layout };
}

function scoreRanges(counts, h, n, config, error = 0, closeLower = false) {
  const limit = config.monthLimit;
  const levels = [config.p0Percent * n, config.p1Percent * n];
  const lower = [null, null], upper = [null, null];
  const offset = error * 100 * n;
  let first = 0, second = 0;
  for (let t = 0; t <= h; t++) {
    first += counts[0][t];
    second += counts[1][t];
    const f = [100 * (first + second), 100 * first];
    for (let j = 0; j < 2; j++) {
      if (lower[j] === null && f[j] + offset >= levels[j]) lower[j] = t;
      if (upper[j] === null && f[j] - offset >= levels[j]) upper[j] = t;
    }
  }
  const open = lower.map(x => x === null && h < limit && !closeLower);
  const lo = lower.map(x => x ?? h);
  const hi = upper.map(x => x ?? limit);
  if (100 * second - offset > (100 - config.p1Percent) * n) {
    lo[1] = hi[1] = limit;
    open[1] = false;
  }
  const triangle = open[0] && open[1] &&
    100 * second >= (config.p0Percent - config.p1Percent) * n;
  return { lo, hi, open, triangle };
}

function decision(q, delta) {
  const d = q[0][0] - q[1][0];
  if (d > delta) return 0;
  if (d < -delta) return 1;
  if (q[0][1] > q[1][1]) return 0;
  if (q[1][1] > q[0][1]) return 1;
  return d >= 0 ? 0 : 1;
}

function sets(ranges, delta) {
  let possible = 0, safe = 0;
  for (const a of [0, 1]) {
    const b = 1 - a;
    const favorable = ranges[a].hi;
    const adverse = ranges[b].lo;
    const justAbove = ranges[b].open;
    const overall = favorable[0] - adverse[0];
    const priority = favorable[1] - adverse[1];
    // Lexicographic comparison of the constant and right derivative
    // at a positive infinitesimal. Only the opposing lower end can be open.
    const onlyA = overall > delta;
    const eligibleA = overall > -delta || (overall === -delta && !justAbove[0]);
    const winsPriority = priority > 0 ||
      (priority === 0 && !justAbove[1] &&
        (overall > 0 || (overall === 0 && !justAbove[0] && a === 0)));
    if (onlyA || (eligibleA && winsPriority)) possible |= 1 << a;
    if (ranges[b].hi[0] - ranges[a].lo[0] <= delta) safe |= 1 << a;
  }
  check(possible > 0, "Every rectangle must have an optimal label");
  check(possible === 3 || (possible & safe) === possible,
    "A unique label across an uncertainty set must be safe throughout it");
  return { possible, safe };
}

function costBound(ranges, delta, useJoint) {
  return Math.max(...[0, 1].map(a => {
    const own = ranges[a], other = ranges[1 - a];
    const k = other.lo[0] + delta;
    if (own.hi[0] <= k) return 0;
    const floor = useJoint && own.triangle ? Math.max(own.lo[1], k) : own.lo[1];
    return Math.max(0, other.hi[1] - floor);
  }));
}

function armEndpoints(counts, config) {
  const limit = config.monthLimit;
  const q = scoreRanges(counts, limit, 100, config).hi;
  let f1 = 0, f2 = 0, rmet = limit;
  for (let t = 0; t <= limit; t++) {
    f1 += counts[0][t] / 100;
    f2 += counts[1][t] / 100;
    rmet -= (counts[0][t] + counts[1][t]) / 100 * (limit - t);
  }
  return { q, f1, f2, rmet };
}

function prepare(config) {
  const limit = config.monthLimit;
  const distributions = config.scenarios.map(s => s.tails.map(tail =>
    s.prefix.map((prefix, arm) => {
      check(Number.isInteger(s.h[arm]) && s.h[arm] >= 0 && s.h[arm] <= limit,
        "The cutoff must be an integer month in the evaluation window");
      check(prefix.every(atom => atom[0] <= s.h[arm]) &&
        tail[arm].every(atom => atom[0] > s.h[arm]), "Atom on wrong side of cutoff");
      return measure(prefix.concat(tail[arm]), limit);
    })));
  const short = config.scenarios.map((s, z) => {
    const ranges = distributions[z][0].map((m, a) =>
      scoreRanges(m.counts, s.h[a], 100, config));
    return { ...sets(ranges, config.delta), ranges,
      jointCost: costBound(ranges, config.delta, true),
      separateCost: costBound(ranges, config.delta, false) };
  });
  const full = [0, 1].map(law => distributions.map(stratum => {
    const outcomes = stratum[law].map(m => armEndpoints(m.counts, config));
    const q = outcomes.map(a => a.q);
    return { outcomes, label: decision(q, config.delta),
      ...sets(q.map(v => ({ lo: v, hi: v, open: [false, false] })), config.delta) };
  }));
  check(short[2].possible === 2, "Exact open endpoint target");
  check(short[3].possible === 3 && short[3].safe === 3, "Priority-only ambiguity");
  check(short[4].possible === 3 && short[4].safe === 0, "Protection ambiguity");
  check(short[4].jointCost === 9 && short[4].separateCost === 24, "Sharp cost witness");
  check(full[0][4].label === 1 && full[1][4].label === 0, "Opposite tail witnesses");
  check(short[5].ranges[0].hi[1] === limit && short[5].ranges[0].lo[1] === limit,
    "Impossible priority threshold");
  check(full[0][7].outcomes[0].q[0] === 20 && full[0][7].label === 1,
    "Exact plateau target");
  return { distributions, short, full };
}

function appendDraw(layout, sample, u) {
  for (const [time, cause, cumulative] of layout) {
    if (u < cumulative) {
      sample[cause][time]++;
      return;
    }
  }
}

function assess(samples, h, n, config, error) {
  const estimated = samples.map((a, i) => scoreRanges(a, h[i], n, config));
  const plugin = decision(estimated.map(a => a.hi), config.delta);
  const empirical = sets(estimated, config.delta);
  const bands = samples.map((a, i) => scoreRanges(a, h[i], n, config, error));
  const honest = sets(bands, config.delta);
  const closed = sets(bands.map(a => ({ ...a, open: [false, false] })), config.delta);
  check((empirical.possible & (1 << plugin)) !== 0 &&
    (empirical.possible & honest.possible) === empirical.possible &&
    (honest.safe & empirical.safe) === honest.safe &&
    (honest.possible & closed.possible) === honest.possible,
    "Inconsistent ordering of the plug-in, empirical and confidence outputs");
  return [plugin, empirical.possible, empirical.safe,
    honest.possible, honest.safe, closed.possible, closed.safe];
}

function encode(strata) {
  return Array.from({ length: 7 }, (_, j) => strata.map(x => x[j]).join("")).join("/");
}

function decode(text) {
  return text.split("/").map(s => [...s].map(Number));
}

function replicate(config, truth, seed) {
  const rng = generator(seed);
  const limit = config.monthLimit;
  const cellSizes = config.cellSizes;
  const output = cellSizes.map(() => [[], [], []]);
  const margins = cellSizes.map(n => Math.sqrt(
    Math.log(2 * config.scenarios.length * 2 * 3 / config.alpha) / (2 * n)));
  for (const [z, scenario] of config.scenarios.entries()) {
    const samples = [0, 1].map(() => [0, 1].map(() =>
      [new Int32Array(limit + 1), new Int32Array(limit + 1)]));
    let oldSize = 0;
    for (const [k, n] of cellSizes.entries()) {
      for (let t = oldSize; t < n; t++) {
        for (const a of [0, 1]) {
          const u = rng() * 100;
          for (const law of [0, 1]) {
            appendDraw(truth.distributions[z][law][a].layout, samples[law][a], u);
          }
        }
      }
      oldSize = n;
      for (const a of [0, 1]) {
        for (let j = 0; j < 2; j++) {
          for (let t = 0; t <= scenario.h[a]; t++) {
            check(samples[0][a][j][t] === samples[1][a][j][t],
              "Paired prefixes differ");
          }
        }
      }
      output[k][0].push(assess(samples[0], scenario.h, n, config, margins[k]));
      output[k][1].push(assess(samples[0], [limit, limit], n, config, margins[k]));
      output[k][2].push(assess(samples[1], [limit, limit], n, config, margins[k]));
    }
  }
  return output.map(designs => designs.map(encode));
}

const methods = [
  ["plugin", 0, null],
  ["empirical", 1, 2],
  ["dkw", 3, 4],
  ["dkw_closed", 5, 6]
];

function summarize(raw, config, truth) {
  const k = config.scenarios.length;
  const result = [];
  function mean(values) {
    const estimate = values.reduce((a, b) => a + b, 0) / values.length;
    const variance = values.reduce((a, b) => a + (b - estimate) ** 2, 0);
    return { estimate, mcse: Math.sqrt(variance / ((values.length - 1) * values.length)) };
  }
  function ratio(numerator, denominator) {
    const d = mean(denominator).estimate;
    if (!d) return { estimate: null, mcse: null, count: 0 };
    const estimate = mean(numerator).estimate / d;
    const linear = numerator.map((x, i) => (x - estimate * denominator[i]) / d);
    return { estimate, mcse: mean(linear).mcse, count: d * denominator.length };
  }
  function proportion(values) {
    const summary = mean(values);
    const p = summary.estimate, n = values.length, z2 = 1.959963984540054 ** 2;
    const radius = Math.sqrt(z2 * (p * (1 - p) / n + z2 / (4 * n * n)));
    summary.wilson95 = [(p + z2 / (2 * n) - radius) / (1 + z2 / n),
      (p + z2 / (2 * n) + radius) / (1 + z2 / n)];
    return summary;
  }
  for (const n of config.cellSizes) {
    const rows = raw[n].trimEnd().split("\n").slice(1).map(line =>
      line.split(",").slice(1).map(decode));
    for (const [name, source, law] of [["short_A", 0, 0], ["short_B", 0, 1],
      ["full_A", 1, 0], ["full_B", 2, 1]]) {
      const prefixes = source === 0 ? truth.short : truth.full[law];
      for (const [method, choiceColumn, safeColumn] of methods) {
        const replicateStats = rows.map(rep => {
          const choices = rep[source][choiceColumn];
          const safe = safeColumn === null ? null : rep[source][safeColumn];
          let covered = true, safetyCorrect = true, deployed = 0, errors = 0;
          let violations = 0, excess = 0, dq0 = 0, dq1 = 0;
          let f1 = 0, f2 = 0, rmet = 0, protection = 0, missedArm = 0;
          const singleByStratum = [];
          for (let z = 0; z < k; z++) {
            const mask = method === "plugin" ? 1 << choices[z] : choices[z];
            if ((prefixes[z].possible & mask) !== prefixes[z].possible) covered = false;
            if (safe !== null && (safe[z] & ~prefixes[z].safe)) safetyCorrect = false;
            if (safe !== null && safe[z]) protection++;
            const a = mask === 1 ? 0 : mask === 2 ? 1 : null;
            singleByStratum.push(Number(a !== null));
            if (a === null) continue;
            const cell = truth.full[law][z];
            const arm = cell.outcomes[a], other = cell.outcomes[1 - a];
            const oracle = cell.outcomes[cell.label];
            const over = Math.max(0, other.q[0] - arm.q[0] - config.delta);
            deployed++;
            errors += Number(a !== cell.label);
            violations += Number(over > 0);
            excess += over;
            dq0 += oracle.q[0] - arm.q[0];
            dq1 += oracle.q[1] - arm.q[1];
            f1 += arm.f1;
            f2 += arm.f2;
            rmet += arm.rmet;
            if (safe !== null && !(safe[z] & (1 << a))) missedArm++;
          }
          return { covered: Number(covered), safetyCorrect: Number(safetyCorrect),
            deployed, errors, violations, excess, dq0, dq1, rq: Math.hypot(dq0, dq1) / k,
            f1, f2, rmet, protection, missedArm, singleByStratum };
        });
        const field = key => replicateStats.map(row => row[key]);
        const deployments = field("deployed");
        const byStratum = config.scenarios.map((s, z) => ({
          name: s.name,
          singleton: proportion(replicateStats.map(row => row.singleByStratum[z]))
        }));
        result.push({ n, name, method, byStratum,
          simultaneousLabelCoverage: proportion(field("covered")),
          simultaneousSafeValidity: safeColumn === null ? null : proportion(field("safetyCorrect")),
          singleton: mean(deployments.map(x => x / k)),
          safetyReported: safeColumn === null ? null : mean(field("protection").map(x => x / k)),
          error: ratio(field("errors"), deployments),
          violation: ratio(field("violations"), deployments),
          excess: ratio(field("excess"), deployments),
          deltaV0: ratio(field("dq0"), deployments),
          deltaV1: ratio(field("dq1"), deployments),
          rq: method === "plugin" ? mean(field("rq")) : null,
          f1: ratio(field("f1"), deployments), f2: ratio(field("f2"), deployments),
          rmet: ratio(field("rmet"), deployments),
          singletonWithoutSameArmCertificate: safeColumn === null ? null :
            ratio(field("missedArm"), deployments)
        });
      }
    }
  }
  return result;
}

function runStudy(config, pilot = false) {
  const truth = prepare(config);
  const total = pilot ? config.pilotReplicates : config.replicates;
  const seed = pilot ? config.pilotSeed : config.seed;
  const raw = Object.fromEntries(config.cellSizes.map(n =>
    [n, ["rep,short_common,full_A,full_B"]]));
  for (let r = 1; r <= total; r++) {
    const output = replicate(config, truth, (seed + Math.imul(r, 0x9e3779b9)) | 0);
    config.cellSizes.forEach((n, i) => raw[n].push([r, ...output[i]].join(",")));
  }
  for (const n of config.cellSizes) raw[n] = raw[n].join("\n") + "\n";
  const oracle = { names: config.scenarios.map(x => x.name), short: truth.short, full: truth.full };
  return { pilot, seed, total, raw, oracle, summary: summarize(raw, config, truth) };
}

if (typeof module !== "undefined" && require.main === module) {
  const fs = require("node:fs");
  const path = require("node:path");
  const [, , configFile, output, flag] = process.argv;
  if (!configFile || !output || (flag && flag !== "--pilot")) {
    throw new Error("Usage: node run.cjs config.json OUTPUT [--pilot]");
  }
  const config = JSON.parse(fs.readFileSync(configFile, "utf8"));
  const run = runStudy(config, flag === "--pilot");
  fs.mkdirSync(output, { recursive: true });
  const write = (name, contents) => fs.writeFileSync(path.join(output, name), contents, "utf8");
  for (const [n, csv] of Object.entries(run.raw)) write("replicates_" + n + ".csv", csv);
  write("oracle.json", JSON.stringify(run.oracle, null, 2) + "\n");
  write("summary.json", JSON.stringify(run.summary, null, 2) + "\n");
}

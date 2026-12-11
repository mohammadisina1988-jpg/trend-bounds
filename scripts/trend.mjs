import assert from "node:assert/strict";
import { createHash } from "node:crypto";

const source = "https://api.npmjs.org/downloads/range/";
const name = "semver";
const dates = ["2024-06-01", "2024-06-08"];
export const sha = input => createHash("sha256").update(input).digest("hex");

export function canonical(value) {
  if (typeof value === "bigint") return Number(value);
  if (Array.isArray(value)) return value.map(canonical);
  if (value instanceof Map) return canonical(Object.fromEntries(value));
  if (value !== null && typeof value === "object") {
    return Object.fromEntries(Object.keys(value).sort().map(key => [key, canonical(value[key])]));
  }
  return value;
}

const dayAfter = (start, offset) => new Date(Date.parse(start) + offset * 86400000).toISOString().slice(0, 10);

async function acquire(start) {
  const end = dayAfter(start, 6);
  const response = await fetch(`${source}${start}:${end}/${name}`, { signal: AbortSignal.timeout(22000) });
  assert(response.ok, `npm HTTP ${response.status}`);
  const document = await response.json();
  assert.deepEqual([document.package, document.start, document.end], [name, start, end]);
  const rows = document.downloads.toSorted((a, b) => a.day.localeCompare(b.day));
  assert.deepEqual(rows.map(row => row.day), Array.from({ length: 7 }, (_, i) => dayAfter(start, i)));
  return rows.map(row => {
    assert(Number.isSafeInteger(row.downloads) && row.downloads >= 0 && row.downloads <= 1e10);
    return row.downloads;
  });
}

function profile(start, samples) {
  const feasible = radius => {
    let last = 0;
    return samples.every(value => {
      last = Math.max(last, value - radius);
      return last <= value + radius;
    });
  };
  let lo = -1, hi = Math.max(...samples);
  while (hi - lo > 1) {
    const mid = Math.floor((lo + hi) / 2);
    if (feasible(mid)) hi = mid;
    else lo = mid;
  }
  const radius = hi;
  const lower = samples.map((_, i) => Math.max(0, ...samples.slice(0, i + 1).map(value => value - radius)));
  const upper = samples.map((_, i) => Math.min(...samples.slice(i).map(value => value + radius)));
  let maximumDrop = 0, drawdown_witness = null;
  for (const [right, value] of samples.entries()) {
    for (let left = 0; left < right; left++) {
      if (samples[left] - value > maximumDrop) {
        maximumDrop = samples[left] - value;
        drawdown_witness = [left, right];
      }
    }
  }
  assert(feasible(radius) && (radius === 0 || !feasible(radius - 1)));
  const content = { package: name, samples, start };
  return canonical({ id: sha(JSON.stringify(content)), ...content, radius, lower, upper, drawdown_witness });
}

export async function independentlyEvaluate() {
  const observations = await Promise.all(dates.map(acquire));
  const [left, right] = observations.map((samples, index) => profile(dates[index], samples));
  const merged = profile(dates[0], observations.flat());
  assert.deepEqual([left.radius, right.radius, merged.radius], [5784781, 4323762, 24740059]);
  assert.deepEqual(merged.drawdown_witness, [3, 7]);
  const thresholds = [38260834, 38260835, 100000000];
  const first = (values, target) => {
    const index = values.findIndex(value => value >= target);
    return index < 0 ? null : index;
  };
  const readback = thresholds.map(threshold => ({ threshold,
    earliest_possible: first(merged.upper, threshold), latest_guaranteed: first(merged.lower, threshold) }));
  return { steps: [
    { label: "deploy" },
    { label: "observe-first-week", method: "observe", args: [name, dates[0], 7n], record: left },
    { label: "observe-second-week", method: "observe", args: [name, dates[1], 7n], record: right },
    { label: "merge-weeks", method: "merge", args: [left.id, right.id], record: merged },
  ], merged, readback };
}

// Before and after for one Pine file: node compare.mjs old.pine new.pine
// Same alerts, trades, FLAT zones, plots, drawings and table? And what does each version cost?
// Exit code 1 if anything differs. The order of the drawings is not compared.
import { run, load, mk, draw, last, SYM } from './lib.mjs';
const [a, b = a] = process.argv.slice(2);
const views = [[1, '15', 1500, 200], [2, '5', 1500, 1000], [3, '60', 1200, 1200], [4, 'D', 396, 250]];   // seed, timeframe, history, candles on screen
const text = x => JSON.stringify(x, (k, v) => ['id', 'context', 'pine'].includes(k) || k.startsWith('_') ? undefined : v);
const bag = x => (x ?? []).map(text).sort().join('\n');
async function once(file, [, tf, bars, view], prov) {
  try {
    const { ctx, ms } = await run(load(file).code, { prov, tf, bars, view }); const d = draw(ctx);
    const plots = Object.fromEntries(Object.entries(ctx.plots).filter(([k]) => !k.startsWith('__')));
    return { ms, n: d.labels.length + d.lines.length + d.boxes.length, alerts: ctx.alerts.length, parts: { alerts: text(ctx.alerts), plots: text(plots), table: text(d.tables), labels: bag(d.labels), lines: bag(d.lines), boxes: bag(d.boxes), trades: text(last(ctx, 'deals')?.array), zones: text(last(ctx, 'zones')?.array) } };
  } catch (e) { const m = String(e.message).split('\n')[0].slice(0, 120); return { ms: NaN, n: 0, alerts: 0, stop: m, parts: { stop: m } }; }
}
let bad = 0;
for (const v of views) {
  const prov = mk({ seed: v[0] });   // the same candles for all four runs, built once and before the clock starts
  for (const s of Object.keys(SYM)) for (const tf of [v[1], 'D', 'W', 'M']) await prov.getMarketData(s, tf);
  const A = [], B = []; for (let i = 0; i < 2; i++) { A.push(await once(a, v, prov)); B.push(await once(b, v, prov)); }
  const [x, y] = [A[0], B[0]]; const diff = [...new Set([...Object.keys(x.parts), ...Object.keys(y.parts)])].filter(k => x.parts[k] !== y.parts[k]); bad += diff.length;
  const ms = r => Math.min(...r.map(q => q.ms));
  console.log(`${diff.length ? 'DIFFERENT: ' + diff.join(', ') : 'same'} | ${v[1]}, ${v[2]} candles, ${v[3]} on screen | ` + (x.stop ? `stops: ${x.stop}` : `${x.alerts} alerts, ${(x.parts.trades?.match(/"why"/g) ?? []).length} trades | drawings on screen ${x.n} -> ${y.n} | whole run ${ms(A)} -> ${ms(B)} ms`));
}
process.exit(bad ? 1 : 0);

// Runs a Pine file offline in the pinets emulator, on made-up candles. Not TradingView: its time is emulator time.
import { PineTS } from 'pinets'; import fs from 'fs'; import { build, SynthProvider, etParts, etToUtc } from './synth.mjs';
export { etParts, etToUtc };
// The emulator builds a new date formatter for every candle and every date call. Formatters never change, so equal ones are shared
// (locale and all options are the key; a locale that is not plain text is not shared).
const Real = Intl.DateTimeFormat, made = new Map();
Intl.DateTimeFormat = function (loc, o) { if (loc !== undefined && typeof loc !== 'string') return new Real(loc, o); const k = JSON.stringify([loc, o]); let f = made.get(k); if (!f) made.set(k, f = new Real(loc, o)); return f; };
Object.setPrototypeOf(Intl.DateTimeFormat, Real); Intl.DateTimeFormat.prototype = Real.prototype;
export const SYM = { 'NASDAQ:TEST': { px: 250, beta: 1.5, idio: 0.0006, vol: 40000 }, 'AMEX:SPY': { px: 600, beta: 1, idio: 0.00012, vol: 300000 }, 'NASDAQ:QQQ': { px: 520, beta: 1.25, idio: 0.0002, vol: 200000 } };
// Two emulator gaps are patched in the TEST COPY ONLY (never in the delivered file):
//  1. it runs the whole script inside each request.security context, so the
//     "needs a Daily chart" guard would fire on the weekly context;
//  2. its time_close("D") returns the day's open. The daily bar's own time_close is used.
export function load(f) {
  let s = fs.readFileSync(f, 'utf8');
  s = s.replace(/^( *)runtime\.error\("SR Daily needs.*\)$/m, '$1float _guard = 0.0');
  const n = (s.match(/time_close\("D"\)/g) || []).length;
  s = s.replace(/^(float minsLeft = )\(time_close\("D"\) - time_close\)/m, 'float _dc = request.security(syminfo.tickerid, "D", time_close, lookahead=barmerge.lookahead_on)\n$1(_dc - time_close)');
  return { code: s, patchedCloses: n };
}
export const mk = ({ until, ...o } = {}) => new SynthProvider(build({ seed: 1, from: '2025-06-02', to: '2026-12-31', symbols: SYM, ...o }), until);
export async function run(code, { prov, tf = '15', bars = 3000, sym = 'NASDAQ:TEST', view, left, right, maxLoops } = {}) {
  const p = new PineTS(prov, sym, tf, bars); await p.ready(); p.setAlertMode('all'); if (maxLoops) p.setMaxLoops(maxLoops);
  const ot = p.openTime?.data ?? p.openTime; 
  if (view) p.setVisibleRange(ot[Math.max(0, ot.length - view)], ot[ot.length - 1]);
  if (left) p.setVisibleRange(left, right);
  const t0 = Date.now(); const ctx = await p.run(code); return { ctx, p, ms: Date.now() - t0 };
}
export const last = (ctx, n) => { const k = Object.keys(ctx.var).concat(Object.keys(ctx.let), Object.keys(ctx.const)).find(k => k.endsWith('_' + n)); const v = ctx.var[k] ?? ctx.let[k] ?? ctx.const[k]; const d = v?.data ?? v; return Array.isArray(d) ? d[d.length - 1] : d; };
export const ser = (ctx, n) => { const k = Object.keys(ctx.var).concat(Object.keys(ctx.let), Object.keys(ctx.const)).find(k => k.endsWith('_' + n)); const v = ctx.var[k] ?? ctx.let[k] ?? ctx.const[k]; return v?.data ?? v; };
export const draw = ctx => Object.fromEntries(['__labels__', '__lines__', '__boxes__', '__tables__'].map(k => { const d = ctx.plots[k]?.data ?? []; const v = d.flatMap(x => x.value ?? []); return [k.replaceAll('_', ''), v.filter(x => !x._deleted)]; }));

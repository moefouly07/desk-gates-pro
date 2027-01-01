// Deterministic synthetic US-equity sessions for functional checks only.
// Nothing here says anything about profitability.
const TZ = 'America/New_York';
const fmt = new Intl.DateTimeFormat('en-US', { timeZone: TZ, hourCycle: 'h23', year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit' });
// The formatter is slow, so it is asked once per UTC hour: New York only ever changes its clock on a whole hour.
const offs = new Map();
function off(ms) { const k = Math.floor(ms / 3600e3); let o = offs.get(k); if (o === undefined) { const p = Object.fromEntries(fmt.formatToParts(new Date(k * 3600e3)).map(x => [x.type, x.value])); offs.set(k, o = Date.UTC(p.year, p.month - 1, p.day, p.hour, p.minute) - k * 3600e3); } return o; }
export function etParts(ms) { const d = new Date(ms + off(ms)); return { d: d.toISOString().slice(0, 10), h: d.getUTCHours(), m: d.getUTCMinutes() }; }
const utcs = new Map();   // each day's open and close are asked for once per candle
export function etToUtc(date, hh, mm) { const k = `${date} ${hh}:${mm}`; let t = utcs.get(k); if (t === undefined) utcs.set(k, t = findUtc(date, hh, mm)); return t; }
function findUtc(date, hh, mm) { // date 'YYYY-MM-DD'
  const guess = Date.parse(`${date}T${String(hh).padStart(2, '0')}:${String(mm).padStart(2, '0')}:00Z`);
  for (const off of [4, 5]) { const t = guess + off * 3600e3; const p = etParts(t); if (p.d === date && p.h === hh && p.m === mm) return t; }
  throw new Error('time ' + date);
}
export function rng(seed) { let a = seed >>> 0; return () => { a |= 0; a = a + 0x6D2B79F5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }
function gauss(r) { let u = 0, v = 0; while (u === 0) u = r(); while (v === 0) v = r(); return Math.sqrt(-2 * Math.log(u)) * Math.cos(2 * Math.PI * v); }
const HOL = new Set(['2025-01-01', '2025-01-20', '2025-02-17', '2025-04-18', '2025-05-26', '2025-06-19', '2025-07-04', '2025-09-01', '2025-11-27', '2025-12-25', '2026-01-01', '2026-01-19', '2026-02-16', '2026-04-03', '2026-05-25', '2026-06-19', '2026-07-03', '2026-09-07', '2026-11-26', '2026-12-25']);
const HALF = new Set(['2025-07-03', '2025-11-28', '2025-12-24', '2026-11-27', '2026-12-24']);
export function tradingDays(from, to) { const out = []; for (let t = Date.parse(from + 'T12:00:00Z'); t <= Date.parse(to + 'T12:00:00Z'); t += 86400e3) { const d = new Date(t); const s = d.toISOString().slice(0, 10); if (d.getUTCDay() % 6 && !HOL.has(s)) out.push(s); } return out; }
const r2 = x => Math.round(x * 100) / 100;
// 5-minute base bars; the market factor is shared so SPY / QQQ / the symbol co-move.
export function build({ seed = 1, from = '2025-06-02', to = '2026-12-31', symbols, dropRate = 0, tailCut = 0, spike = 0, ext = false }) {
  const days = tradingDays(from, to); const mk = rng(seed * 7919 + 13);
  const F = {}; // market factor per day
  for (const d of days) { const n = HALF.has(d) ? 42 : 78; const kind = mk(); const vol = kind < 0.25 ? 0.00022 : kind < 0.8 ? 0.0006 : 0.0011; const drift = (kind > 0.55 ? gauss(mk) * 0.00022 : 0); const gap = gauss(mk) * 0.0035; F[d] = { n, gap, rets: Array.from({ length: n }, (_, i) => drift + gauss(mk) * vol * (i < 6 || i > n - 6 ? 1.7 : 1)) }; }
  const out = {};
  for (const [name, o] of Object.entries(symbols)) {
    const r = rng(seed * 104729 + (o.salt ?? name.length * 31 + name.charCodeAt(name.length - 1))); let px = o.px; const bars = [];
    for (const d of days) {
      if (o.listed && d < o.listed) continue;
      const tail = tailCut && name.includes('TEST') && r() < tailCut; const f = F[d]; const quiet = r() < (o.quiet ?? 0.25) ? 0.35 : 1;
      px *= 1 + o.beta * f.gap + gauss(r) * o.idio * 6;
      const t0 = etToUtc(d, 9, 30);
      if (ext) for (let i = 0; i < 66; i++) { const op = px, c = px * (1 + gauss(r) * o.idio * 0.3); bars.push({ t: t0 - (66 - i) * 300e3, o: r2(op), h: r2(Math.max(op, c) * 1.0002), l: r2(Math.min(op, c) * 0.9998), c: r2(c), v: 500, s: 'pre' }); px = c; }
      for (let i = 0; i < f.n; i++) {
        const op = px; const ret = (o.beta * f.rets[i] + gauss(r) * o.idio) * quiet; px = op * (1 + ret);
        const w = Math.abs(ret) * op * 0.6 + op * o.idio * 0.5 * quiet; const sp = spike && name.includes('TEST') && r() < spike ? op * 0.02 : 0; const h = Math.max(op, px) + r() * w + sp, l = Math.min(op, px) - r() * w - sp;
        if (dropRate && r() < dropRate) continue; if (tail && i >= f.n - 12) continue;
        bars.push({ t: t0 + i * 300e3, o: r2(op), h: r2(h), l: r2(l), c: r2(px), v: Math.round(o.vol * (0.5 + r()) * (i < 6 || i > f.n - 8 ? 2.2 : 1)), s: 'reg' });
      }
      if (ext && f.n === 78) for (let i = 0; i < 48; i++) { const op = px, c = px * (1 + gauss(r) * o.idio * 0.3); bars.push({ t: t0 + (78 + i) * 300e3, o: r2(op), h: r2(Math.max(op, c) * 1.0002), l: r2(Math.min(op, c) * 0.9998), c: r2(c), v: 400, s: 'post' }); px = c; }
    }
    out[name] = bars;
  }
  return { bars: out, half: HALF, days };
}
const K = (t, o, h, l, c, v, ct) => ({ openTime: t, open: o, high: h, low: l, close: c, volume: v, closeTime: ct, quoteAssetVolume: 0, numberOfTrades: 0, takerBuyBaseAssetVolume: 0, takerBuyQuoteAssetVolume: 0, ignore: 0 });
export function agg(base, tf, half, regOnly) {
  const src = regOnly ? base.filter(b => b.s === 'reg') : base; const out = []; let cur = null, key = null;
  const mins = /^\d+$/.test(tf) ? +tf : null;
  for (const b of src) {
    if (mins === null && b.s !== 'reg') continue;
    const p = etParts(b.t); let k, t, ct;
    const closeH = half.has(p.d) ? [13, 0] : [16, 0];
    if (mins !== null) { const open = etToUtc(p.d, 9, 30); const slot = Math.floor((b.t - open) / (mins * 60e3)); k = p.d + '|' + slot; t = open + slot * mins * 60e3; ct = t + mins * 60e3; const end = etToUtc(p.d, ...closeH); if (b.s === 'reg' && ct > end) ct = end; }
    else { const dt = new Date(p.d + 'T12:00:00Z'); if (tf.endsWith('D')) k = p.d; else if (tf.endsWith('W')) { const m = new Date(dt); m.setUTCDate(m.getUTCDate() - (m.getUTCDay() + 6) % 7); k = m.toISOString().slice(0, 10); } else k = p.d.slice(0, 7); t = etToUtc(p.d, 9, 30); ct = etToUtc(p.d, ...closeH); }
    if (k !== key) { if (cur) out.push(cur); cur = K(t, b.o, b.h, b.l, b.c, b.v, ct); key = k; }
    else { cur.high = Math.max(cur.high, b.h); cur.low = Math.min(cur.low, b.l); cur.close = b.c; cur.volume += b.v; cur.closeTime = ct; }
  }
  if (cur) out.push(cur); return out;
}
export class SynthProvider {
  constructor(data, until) { this.d = until ? { ...data, bars: Object.fromEntries(Object.entries(data.bars).map(([k, v]) => [k, v.filter(b => b.t < until)])) } : data; this.cache = {}; }
  configure() { }
  name(id) { const s = String(id); for (const n of Object.keys(this.d.bars)) if (s.includes(n)) return n; for (const n of Object.keys(this.d.bars)) if (s === n.split(':')[1]) return n; const m = s.match(/"symbol":"([^"]+)"/); throw new Error('unknown symbol ' + s + (m ? m[1] : '')); }
  async getMarketData(id, tf, limit, s, e) {
    const n = this.name(id); let t = String(tf).toUpperCase(); if (t === 'D') t = '1D'; if (t === 'W') t = '1W'; if (t === 'M') t = '1M'; const mm = { '1H': '60', '4H': '240', '15M': '15', '5M': '5', '30M': '30' }; if (mm[t]) t = mm[t];
    const key = n + t; if (!this.cache[key]) this.cache[key] = agg(this.d.bars[n], t, this.d.half, n.includes('SPY') || n.includes('QQQ'));
    let a = this.cache[key]; if (s) a = a.filter(b => b.closeTime > s); if (e) a = a.filter(b => b.openTime <= e); if (limit && a.length > limit) a = a.slice(-limit); return a.map(x => ({ ...x }));
  }
  async getSymbolInfo(id) { const n = this.name(id); const [prefix, ticker] = n.split(':'); return { current_contract: '', description: n, isin: '', main_tickerid: n, prefix, root: ticker, ticker, tickerid: n, type: 'stock', basecurrency: '', country: 'US', currency: 'USD', timezone: TZ, employees: 0, industry: '', sector: '', shareholders: 0, shares_outstanding_float: 0, shares_outstanding_total: 0, expiration_date: 0, session: '0930-1600', volumetype: 'base', mincontract: 1, minmove: 1, mintick: 0.01, pointvalue: 1, pricescale: 100 }; }
}

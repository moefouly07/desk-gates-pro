# siglog: one page

Signal log and lottery wallet in one file. It needs a computer with Python 3.9 or newer, nothing else. Open it once and leave the window open:

```bash
python3 siglog.py
```

On Windows type `python siglog.py`. Every line goes to `signal_log.jsonl` next to the tool. Nothing in that file is ever changed or deleted by the tool, and git ignores it because this repository is public.

## 1. The signal, before its result

Symbol, codes in any order, then the reason in your words. The time is filled in, Cairo and ET.

| Field | You type |
|---|---|
| Direction | `l` long, `s` short |
| Level | the price |
| Decision | `a` accept, `r` reject, `w` watch |
| Source | `sr` SR Daily, `desk`, `gut` |
| Book | `sc` scalp, `sw` swing |
| Market | `+m` with it, `-m` against it, `=m` mixed |
| FOMO | `fomo` if you were in before logging |

- **Fastest:** paste the SR Daily v8.3 alert and add `a` and your reason. Everything else is read from the alert.
- **In a hurry:** `spy l 727.64 a`. Finish it later by number: `1 sr sc +m reason bounced off support`.
- **No alert:** TradingView's pricing page (January 2027) lists no alerts on indicators for the free plan. Hold the mouse over the mark on the chart and type what it says: `spy l 727.64 a sr sc +m` and your reason. On a 15m chart look from 10:15 to 11:15 ET, when about three in four scalp entries came in the offline run, and at 15:45 ET, when the swing decision is made.
- It happened earlier: add `@10:30` (ET). The log shows how late the line was written.

## 2. The result, later

Record number, then what happened, in the order it happened: `1 +25`, `1 +50`, `1 stop`, `1 close 733.20`, `1 in 3.10 out 4.20`. For a swing LONG, `stop` means that a day closed under STOP, a touch is not enough. For a swing SHORT a touch is a stop. A `w` can still become `a` or `r` until a result is in.

Add results for rejected signals too, from the contract you would have bought. Without them there is nothing to compare your accepted ones with.

## 3. Report

`report` shows how often the goal came before the stop: accepted next to rejected, with the market next to against it, and the FOMO count. The goal is +25% premium for a scalp, +50% for a swing. `list` shows the last records. `undo` cancels your last line, the line stays in the file and is counted.

Under 20 results there is no verdict. Twenty is a start, not proof: if your accepted signals really work 60% of the time and the rejected ones 40%, twenty results show it in about 5 of 100 cases, two hundred in about 80 of 100.

## 4. Lottery

```
lotto                                                   wallet and next ticket size
lotto NVDA put 145P 11/20 at 1.78 exit Wed session, Fri close at the latest
lotto fill 1.80                                         the real fill, if different
lotto close 4.28                                        exit premium, 0 if worthless
```

The tool sets the number of contracts (`x1` before `exit` buys fewer) and refuses a ticket without an exit window, over the size limit, or while another one is open. Start 700, ticket 200. After a win: 200 plus half of the net profit so far. After a loss: 200. Never more than the wallet holds. It warns at 1400 (take the original 700 out), at 5000 (closed) and under 100 (over). There is no command to add money. Broker fees are not counted.

## Example: two records

The levels come from the desk file of Dec 30. Times, source and AMD's direction are **placeholders**, put the real ones in.

```
> spy l 727.64 a sr sc +m bounced off support
#1  SPY LONG 727.64 | ACCEPT | SCALP | SR Daily | WITH MARKET | FOMO no
    2026-12-31 5:30 PM Cairo, 2026-12-31 10:30 ET
    reason: bounced off support
> amd s 460.44 r sr sc -m short while SPY and QQQ are up
#2  AMD SHORT 460.44 | REJECT | SCALP | SR Daily | AGAINST MARKET | FOMO no
    2026-12-31 5:45 PM Cairo, 2026-12-31 10:45 ET
    reason: short while SPY and QQQ are up
```

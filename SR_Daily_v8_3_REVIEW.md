# SR Daily v8.3: review of v8.2, changes, open decisions

2027-01-02. Paper only. No version has passed a test. v8.3 had one offline run on real candles and stayed under the mark, see section 2.

## 1. What was checked

**Compile-unverified.** TradingView could not be reached from where this was built. Paste `SR_Daily_v8_3.pine` into the Pine Editor and press "Add to chart". If it reports an error, the message and its line number are enough to fix it.

Checked offline:

- The whole file parses with an independent Pine parser. All 187 built-in calls and their argument names exist in the v6 reference. The same check caught typing errors planted on purpose.
- It runs from start to end in a Pine emulator, on made-up candles from 5m to Daily and on real candles, without an error.
- **Apart from the two rules in section 2, nothing else changed against v8.2 in what opens a trade.** Shown in two steps, each in 32 combinations of timeframe and settings. First v8.2 against v8.3 without the two rules: every scalp entry, swing entry, swing exit, blocked candidate and FLAT zone was identical. Then v8.3 without them against this file with the two rules taken out of a test copy: every trade, alert, mark, line and box was identical.
- **The two rules do what they say.** The trades were calculated a second time, from the rules in plain words: no difference on real candles of 27 symbols (2,037 scalps, 3,953 swings). `SR_Daily_v8_3_Strategy.pine` gives the same trades too, there and on 60 made-up charts.
- Twenty-two bugs were planted in copies of the new lines, and the second calculation caught all of them. Eight planted in the rest of the file before the rules were caught too.
- The market tag was calculated a second time, separately, for 15,476 candles: no difference.
- No two marks cover each other in 22 views. At 4,000 candles on screen it draws 216 boxes and 76 labels. TradingView allows 500 of each.
- All 483 alert lines from four more runs were read by `siglog.py` without a wrong field.

All of this shows that the code does what it says. It says nothing about profit.

Not checked: anything on TradingView itself, such as its speed, extended hours, half days and the look on a real chart.

## 2. Decisions

### Made on 2027-01-02

Both are your own rules, with an exception for SHORT in the first one. They are now in `SR_Daily_v8_3.pine`. The numbers are from the offline run: real candles of 27 symbols, after costs, the move of the stock and not of the option.

| # | Rule | Without it | With it | What that means |
|---|---|---|---|---|
| 1 | The stop of a swing LONG counts only on a completed daily close under it. The stop of a SHORT counts on a touch | 4,034 trades, profit factor 1.10 | 3,953 trades, 1.13 | Chance alone can give that difference. A daily close for the SHORT stop was tried too and dropped: the profit factor of SHORT was 0.81 either way, and the worst loss 31% instead of 19%, because a SHORT ends after one day anyway |
| 2 | A scalp needs more volume than the average of the 20 regular-session candles before it | 2,818 trades, 0.93 | 2,037 trades, 0.94 | Fewer trades, not better ones |

1.30 was needed, so neither rule makes a plan pass. Both can be switched off in `SR_Daily_v8_3_Strategy.pine` to measure them again on TradingView. On a chart other than 15m the 20 candles are 20 candles of that chart.

### Still open

The last column is not built, except the day-direction setting in 8. Each choice changes a rule, so it waits for a yes.

| # | Question | v8.3 now | The other choice |
|---|---|---|---|
| 3 | Which charts give scalps? | Every chart under 4 hours | 15m only, the chart your rule and the v8.1 test use |
| 4 | What is a swing entry? | A dip: close under yesterday's low, over the 200-day average | Your own rule: a break, 4H close plus volume plus daily confirmation |
| 5 | Can yesterday's FLAT block this morning? | Yes | Start every day without it |
| 6 | Entry far from the level after FLAT ends? | Allowed at any distance, so the risk can be large | A maximum distance |
| 7 | Where is the scalp TARGET? | As far as the stop. This is only a rough stand-in for +25% to +50% premium, the script cannot see the contract | Another distance, once the log shows what your contracts really do |
| 8 | How is the market judged? | Session VWAP of SPY and QQQ. If they disagree the tag is MIXED MARKET | Day direction (already in the settings), or count MIXED as AGAINST |
| 9 | Last hour on extended-hours charts and half days? | The table warns when extended hours are on. On a half day nothing warns, and the last-hour rule may be wrong | A fixed rule for these days |
| 10 | Lottery size after a loss and then a win? | The PLAYBOOK formula: 200 plus half of the net profit since the start. Results +300, -100, +50 give 325 | Half of the last win only: 225 |
| 11 | When does the lottery reach 5000? | When the wallet alone holds 5000, without the 700 taken out | Count the 700 as well |
| 12 | What is a success in the log? | Scalp: +25% before the stop. Swing: +50% before the stop | Another mark |
| 13 | After a swing stop, may the same side open again at the close of that same day? | Yes, as in v8.2. In the offline run it did after 184 of 274 stops, because a close that far out is often a new entry signal too | Wait for the next day |

## 3. Review of v8.2 full (845 lines)

No certain compile error was found in v8.2. "Ran" means it was reproduced on made-up candles.

### Exits against your way of trading

| Lines | Note | v8.3 |
|---|---|---|
| 349-385, 366-368 | TARGET only moves the stop to the entry, then the trade waits for twice the distance. Ran: of 915 scalps that touched TARGET, 190 came back and were recorded as about 0% | Closes at TARGET |
| 364-368 | If TARGET is touched on the candle that closes the day, the TARGET message never comes | Fixed |
| 426-443 | The swing stop counts on a touch | LONG needs a completed daily close, decision 1 |
| 388-390 | The scalp entry has no volume condition | Needs volume, decision 2 |
| 133 | Scalps run on any chart under 4 hours | Decision 3 |
| 462-464 | The swing entry buys a dip, your rule is a break | Decision 4 |

### Left over from the removed filter

| Lines | Note | v8.3 |
|---|---|---|
| 25-26, 35, 62 | Header still describes it | Removed |
| 126, 201, 786-792 | SKIP setting, an always-empty list and its drawing code | Removed |
| 386 | Comment "skip-retry" | Removed |
| light file 15-17, 61-62, 337 | The 521-line file still describes a filter that is not there, and has an `if true` | Not touched, v8.3 replaces the full file |

### Repeated code

| Lines | Note | v8.3 |
|---|---|---|
| 234 and 283, 324 and 446 | `decided` / `sDecided` and `decide` / `sDecide` are the same thing twice | One of each |
| 282, 469-470 | `sPendAlertDir` guards a decision that happens once a day anyway | Removed |
| 437-443 and 453-461 | The swing close is written out twice | Once |
| 132-133 | `not timeframe.isdaily` can never matter under 4 hours | Removed |
| 558 | Looks for a name that no line has | Removed |

### Timing

| Lines | Note | v8.3 |
|---|---|---|
| 312, 324, 389 | Time to the close comes from the daily candle. With extended hours on, or on a half day, "no entry in the last hour" can be wrong | Warns for extended hours only, decision 9 |
| 320-323 | The opening range is whole candles: 40 minutes on 20m, 45 on 45m, 60 on 1h | Same rule, the table shows the real number |
| 139 | "2 hours" of FLAT is a whole number of candles too | Same rule |
| 328-338 | FLAT is carried over from yesterday | Decision 5 |
| 388-390 | After FLAT ends the entry can be far from the level | Decision 6 |
| 355-384 | If the last candles of a day are missing, the trade closes next morning and uses up that day's scalp | Same rule |
| 449-492 | A swing can close and a new one open on the same candle | Same rule, decision 13 |
| 175-177 | The comment says closes, lines 328-334 use highs and lows | Same rule |

### Alerts and table

| Lines | Note | v8.3 |
|---|---|---|
| 418-420, 484-492 | Entry alerts lack the level, the market and the time. The swing alert lacks TARGET | One full line for each event |
| 398, 469 | "One alert per side per day" fails when the side changes. Ran: rare, 1 case in 169 | Each side is remembered |
| 506 | After the daily decision the swing TARGET still shows yesterday's high, the next check uses today's | Fixed |
| 800, 832-840 | With fewer than 200 daily candles the table still says "SHORT if today closes over", a signal that cannot come | Says so |
| 811-819 | In the last hour the table still says "LONG over, SHORT under" | Says no new scalp |
| 77 | No version in the title | Added |

### Drawing, limits and speed

| Lines | Note | v8.3 |
|---|---|---|
| 565-575 | The search for free space stops early and can miss a mark when scalp and swing trades mix. Ran: 2 overlaps in 16 views | 0 in 22 views |
| 579 | One fixed width, too small for "W SHORT" | Measured from the text |
| 586, 643, 720 | Boxes stop at 500, labels have no limit of their own. Ran: 94 labels at 4,000 candles, so not a problem in practice | Marks for the newest 150 trades |
| 739 | The scalp risk box disappears once the stop is at the entry | Stays |
| 514-518 | TradingView runs the script again on every scroll and zoom | Needed for this drawing style |
| 645-657 | Every live tick deletes and redraws everything | Same. The first thing to change if the chart feels slow |
| 314-503 | One `if` block of 190 lines, TradingView can refuse very long blocks | Three blocks |
| 200, 210 | The trade and zone lists grow without a limit, far under the allowed size | Same |
| 149-155 | Daily, weekly and monthly data use completed candles, no repaint | Same |
| all | No warning on Heikin Ashi and similar charts, where candles are not real prices | Warns |

## 4. Change list, v8.2 full to v8.3

In file order. Every line that differs between the two files is covered by a row below, checked by script.

### Header

| v8.2 lines | v8.3 lines | Change |
|---|---|---|
| 3-6 | 3 | Title says v8.3. |
| 8-26 | 5-12 | STATUS block: v8.1 failed, v8.2 never tested, v8.3 did not pass its first offline run and is compile-unverified. |
| 28-35 | 14-34 | Rules A and B, then five more changes, in place of the v8.2 list. The lines about the removed filter and SKIP marks are gone. |
| new | 51-52 | New: the v8.1 scalp numbers do not describe v8.3, because v8.3 needs volume and exits earlier. The v8.1 numbers themselves (36-50) are kept word for word. |
| 53-54 | 54-56 | Scalp STOP and TARGET count on a touch, and so does RUNNER. |
| 57 | 58-61 | The scalp entry needs volume. |
| 59-62 | 63-67 | TARGET is where the profit is taken, RUNNER is optional. The FILTER line is gone. |
| 66 | 71-72 | The STOP of a swing LONG needs a daily close. The far price moved to its own line. |
| new | 75-77 | RUNNER and FLAT explained. |
| new | 79-81 | Which levels and which book run on which chart (was 29-31). |

### Settings

| v8.2 lines | v8.3 lines | Change |
|---|---|---|
| 77 | 89 | Version in the title. Short title "SR v8.3", short enough to avoid the length warning. |
| 82, 85 | 94, 97 | Comment and tooltip wording. |
| 101 | 113-119 | New group: judge SPY / QQQ by VWAP or by day direction, and the two index symbols. Trade plan group renamed, its tooltip says that no version has passed. |
| 104-107 | 122-126 | `tpR` is now `runR`, `tpAtr` is now `runAtr`, same defaults. Labels say RUNNER. The swing STOP has a tooltip. |
| 112 | removed | Empty line removed. |
| 126 | removed | SKIP setting removed. |
| 132-133 | 149-151 | Chart seconds read once. `and not timeframe.isdaily` dropped, it could never matter. |
| 139 | 157-158 | Same FLAT length. `openReal`: how long the opening range really is on this chart. |
| new | 163 | Gray for the RUNNER line. |
| new | 168-169 | Tag texts. |

### Data and helpers

| v8.2 lines | v8.3 lines | Change |
|---|---|---|
| new | 179-187 | SPY and QQQ: price, session VWAP, yesterday's close. Same timeframe as the chart. |
| 175-177 | 206-207 | FLAT comment shortened. |
| 184 | 214-224 | One place builds every alert line: symbol, side, tag, event, level, TARGET, STOP (swing LONG: `daily close only`), RUNNER, close time in ET and Cairo. |
| 201 | 240 | Each trade keeps its market tag. The always-empty `skips` list is gone. |
| 234-237 | 274-280 | `dayT`: start of today's session. `toldL` / `toldS`: blocked LONG and blocked SHORT are each alerted once a day. `lowVol`: the last candle left the open range without the volume. |
| new | 295 | `lastV`: the volume of the last 20 regular-session candles. |
| 253-262 | 297-309 | Scalp state: runner side, level, tag. `tTP` is now `tRun`. |
| 266-274 | 313-323 | Swing state: level, tag. `sTP` is now `sRun`. |
| 282-283 | removed | `sPendAlertDir` and `sDecided` removed, they repeated what was already there. |
| 295-305 | 341-353 | Day reset follows the new state. The day counter also counts for an open runner. |
| new | 358-370 | The market tag: 1 up, -1 down, 0 the two disagree, empty when there is no data. |

### Engine

| v8.2 lines | v8.3 lines | Change |
|---|---|---|
| 314-315 | 374-378 | `engine`, `first` and `decide` are worked out once. One block of 190 lines is now three, in case TradingView refuses very long blocks. |
| 324-326 | 387 | The second copy of the decision rule is gone. Same rule, line 376. |
| 339 | 400 | Comment wording. |
| new | 409-414 | **Volume rule.** The average of the 20 regular-session candles before this one. This candle is added after the average is taken. |
| 348-351 | 416-422 | Scalp block. Reads the RUNNER price in place of the old TAKE PROFIT. |
| 359 | 429 | The stop no longer moves during the trade, so a stop is always STOP. |
| 361-363 | 431-433 | **The trade closes at TARGET** and is counted there. Before: only at the far price. |
| 366-368 | removed | Moving the stop at TARGET and waiting: removed. |
| 371-373 | 438-443 | The TARGET alert gives the result and says whether a runner is possible. `lastRes` names the reason. |
| 382 | 452-453 | The trade keeps its tag. The optional runner starts here. |
| new | 456-478 | The runner: stop at the entry, ends at ENTRY, RUNNER or CLOSE, has its own alert, **never counted**. The comment at 478: a trade carried overnight still uses up the next day, as in v8.2. |
| 386-388 | 480-488 | **The v8.2 entry rule, then the volume rule.** A candle that leaves the open range without the volume is no candidate, so it gives no alert either. `scalpOn` is now checked at line 417. |
| 391-425 | 489-518 | Same prices. Blocked and real entries share one set of numbers, and both alerts carry the full plan and the tag. The entry alert also says how many times the average the volume was. |
| 426-443 | 520-548 | Swing exits in one place. **The STOP of a LONG counts on a completed daily close**, the STOP of a SHORT and RUNNER on a touch, TARGET / EXIT / TIME at the daily decision. |
| 445-461 | 550-552 | The second copy of the swing exit is gone (now 539-541). |
| 465-492 | 556-582 | **Swing entry rule unchanged.** The alert and the tooltip now hold TARGET, level, tag and time. |
| 494-495 | 584-585 | No gray zone while a runner is open, as v8.2 did while it waited for the far price. |
| 506 | 596-597 | After the daily decision the swing TARGET shows today's high (SHORT: low), the one the next check uses. |

### Drawing

| v8.2 lines | v8.3 lines | Change |
|---|---|---|
| 508 | 599 | Comment. |
| 533-536 | 624-628 | Table has five rows, MARKET first. |
| new | 632-633 | `f_head` writes the three colored table cells (was written out twice). |
| 558 | 652 | A check for the name "TAKE PROFIT" that never matched is gone. |
| 564-574 | 658-664 | A mark is compared with every mark already placed. The old shortcut missed some when scalp and swing trades mixed. |
| 577-590 | 667-686 | Mark size comes from its text and text size. Before: one fixed width, too small for "W SHORT". |
| new | 689-696 | One function draws every entry mark: side and tag, orange when AGAINST MARKET, one letter when there is no room. |
| 594 | 698 | The `slot` argument is gone. |
| 602-618 | 706-719 | Same gray zone and FLAT label, without the insert-at-a-position code. Ends on a plain value. |
| 639-643 | 739-743 | Box transparency is a parameter. |
| 670-680 | 745, 780 | The level list for the tooltip is kept for the table block. |
| 685-691 | 782-796 | TARGET is the thick line, RUNNER a thin gray dotted one. For a LONG the swing STOP line says `daily close`. Extra names while only the runner is open. |
| 732-747 | 837-852 | Open trade: risk box to STOP, reward box to TARGET, a faint box from TARGET to RUNNER. |
| 748-769 | 854-872 | Closed trades: marks for the newest 150 on screen, boxes for all. The tooltip holds the tag. |
| 771-792 | 874-881 | FLAT zones are drawn after the trades. The SKIP drawing code is gone. |
| 795 | 884 | A little more room over the table, the marks have two lines. |

### Table and alerts

| v8.2 lines | v8.3 lines | Change |
|---|---|---|
| 799-805 | 887-901 | Own block. MARKET row with the tag for LONG and for SHORT, and a warning for Heikin Ashi type candles and for extended hours. |
| 806-810 | 902-907 | SCALP row: tag, "TARGET take profit", "RUNNER optional", state while a runner is open, and `volume too low` when a candle left the open range without the volume. |
| 811-819 | 908-920 | Next step: take the profit at TARGET, or at +25% to +50% premium. Says "No new scalp in the last hour" and the real opening minutes, and names the volume that the next candle has to beat. |
| 820-831 | 921-931 | SWING row: tag, TARGET and RUNNER named the same way, `STOP daily close` for a LONG. |
| 832-840 | 932-940 | Says so when a symbol has too few daily candles for any swing signal. Before, it promised a SHORT that could not come. While a trade is open it names what ends it. |
| 843-845 | 943-945 | Alert name. The symbol is now part of every line. |

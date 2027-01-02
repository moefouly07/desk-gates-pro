# SR Daily v8.3: review of v8.2, changes, open decisions

2027-01-02. Paper only. No version has passed a test. v8.3 had one offline run on real candles and stayed under the mark, see section 2.

## 1. What was checked

**Compile.** Both files compile and run on TradingView without an error, tested there by hand on 2027-01-02. TradingView can not be reached from where they are built, so after any later change they count as compile-unverified again until they were tried there. If TradingView reports an error, the message and its line number are enough to fix it.

Remove the old copy from the chart and add the new one. A copy that is updated in place keeps its drawings behind the candles, and the table can not be read there.

Checked offline:

- Both files parse with an independent Pine parser. All their built-in calls (193 and 132) and the argument names exist in the v6 reference. The same check caught typing errors planted on purpose.
- Both run from start to end in a Pine emulator, on made-up candles from 5m to Daily and on real candles, without an error.
- **The clean chart changed no trade and no alert.** The part that trades is the same text as before, character for character, in both files, and so are the alerts of the indicator. Old and new were also run side by side, on real candles of 27 symbols (15m and Daily), on 56 made-up charts with other settings, and 34 times with a display switch turned. Every trade, every alert line and the state on every candle were identical.
- **Apart from the two rules in section 2, nothing else changed against v8.2 in what opens a trade.** Checked before the chart was cleaned up, in 32 combinations of timeframe and settings: with both rules taken out of a test copy, every scalp entry, swing entry, swing exit, blocked candidate and FLAT zone was identical.
- **The two rules do what they say.** The trades were calculated a second time, from the rules in plain words: no difference on real candles of 27 symbols (2,037 scalps, 3,953 swings). `SR_Daily_v8_3_Strategy.pine` gives the same trades too, there and on 60 made-up charts.
- What both files draw was compared with their trades and with the candles in 393 views: every table cell, line name, mark, result and color was right.
- 54 bugs were planted in copies of the two files, in the rules, the table, the marks and the lines. These checks caught all of them.
- No two labels cover each other in 144 pictures of both files, drawn with the real text width on a chart of 1205 x 425 pixels, 34 to 250 candles wide.
- The market tag was calculated a second time, separately, for 15,476 candles: no difference.
- All 483 alert lines from four more runs were read by `siglog.py` without a wrong field.

All of this shows that the code does what it says. It says nothing about profit.

Not checked: speed on TradingView, extended hours and half days.

## 2. Decisions

### Made on 2027-01-02

Both are your own rules, with an exception for SHORT in the first one. They are now in `SR_Daily_v8_3.pine`. The numbers are from the offline run: real candles of 27 symbols, after costs, the move of the stock and not of the option.

| # | Rule | Without it | With it | What that means |
|---|---|---|---|---|
| 1 | The stop of a swing LONG counts only on a completed daily close under it. The stop of a SHORT counts on a touch | 4,034 trades, profit factor 1.10 | 3,953 trades, 1.13 | Chance alone can give that difference. A daily close for the SHORT stop was tried too and dropped: the profit factor of SHORT was 0.81 either way, and the worst loss 31% instead of 19%, because a SHORT ends after one day anyway |
| 2 | A scalp needs more volume than the average of the 20 regular-session candles before it | 2,818 trades, 0.93 | 2,037 trades, 0.94 | Fewer trades, not better ones |

1.30 was needed, so neither rule makes a plan pass. Both can be switched off in `SR_Daily_v8_3_Strategy.pine` to measure them again on TradingView. On a chart other than 15m the 20 candles are 20 candles of that chart.

### Rules fixed for the first 20 results

Decided on 2027-01-02: logging starts with the rules of `SR_Daily_v8_3.pine` as they are, and no rule changes before 20 results are in. A change in between would mix the results of two plans. That goes for the settings too: only the switches in the Display group may be turned.

Counted are accepted and rejected signals of this indicator that have a result. A watched one does not count. `report` in `siglog.py` adds up all sources, so signals from another source have to be taken off its number. Twenty results are a first look, not a proof, see `SIGLOG_GUIDE.md`.

### First run on TradingView

The Strategy on SPY Daily, 1993-11-12 to 2026-12-31, both rules on, after costs: 1,102 trades, 60.6% winners, average win 1.10%, average loss 1.28%, profit factor 1.32, order check OK.

That is one symbol in a market that rose for most of those years, so it is not a pass. The 27 symbols together gave 1.13. The offline candles are adjusted for dividends and a TradingView chart is not unless that is switched on, so a single trade can differ between the two.

### Still open

The last column is not built, except the day-direction setting in 8. Each choice changes a rule, so it waits until the first 20 results are in, and then for a yes.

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
| 565-575 | The search for free space stops early and can miss a mark when scalp and swing trades mix. Ran: 2 overlaps in 16 views | 0 in 144 views |
| 579 | One fixed width, too small for "W SHORT" | Measured from the text |
| 586, 643, 720 | Boxes stop at 500, labels have no limit of their own. Ran: 94 labels at 4,000 candles, so not a problem in practice | Marks for the last 50 candles only |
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
| 8-26 | 5-14 | STATUS block: v8.1 failed, v8.2 never tested, v8.3 did not pass its first offline run, and it compiles on TradingView. |
| 28-35 | 16-36 | Rules A and B, then five more changes, in place of the v8.2 list. The lines about the removed filter and SKIP marks are gone. |
| new | 53-54 | New: the v8.1 scalp numbers do not describe v8.3, because v8.3 needs volume and exits earlier. The v8.1 numbers themselves (38-52) are kept word for word. |
| 53-54 | 56-58 | Scalp STOP and TARGET count on a touch, and so does RUNNER. |
| 57 | 60-63 | The scalp entry needs volume. |
| 59-62 | 65-69 | TARGET is where the profit is taken, RUNNER is optional. The FILTER line is gone. |
| 66 | 73-74 | The STOP of a swing LONG needs a daily close. The far price moved to its own line. |
| new | 77-79 | RUNNER and FLAT explained. |
| new | 81-85 | New: what the chart shows, where the switches are, and what to do after an update. |
| new | 87-89 | Which levels and which book run on which chart (was 29-31). |

### Settings

| v8.2 lines | v8.3 lines | Change |
|---|---|---|
| 77 | 97 | Version in the title. Short title "SR v8.3", short enough to avoid the length warning. Drawn in front of the candles, so that the table can be read. |
| 82, 85 | 102, 105 | Comment and tooltip wording. |
| 101 | 121-127 | New group: judge SPY / QQQ by VWAP or by day direction, and the two index symbols. Trade plan group renamed, its tooltip says that no version has passed. |
| 104-107 | 130-134 | `tpR` is now `runR`, `tpAtr` is now `runAtr`, same defaults. Labels say RUNNER. The swing STOP has a tooltip. |
| 112 | removed | Empty line removed. |
| 118-130 | 144-159 | **New switches:** Signals, with "on the last N candles" (50), and Lines. The table and its place share one row. The SKIP switch is gone. One price label gets 6.5% of the height in place of 5.5%, its text is one size larger. The numbers of this group no longer fill the line at the top of the chart. |
| 132-133 | 161-163 | Chart seconds read once. `and not timeframe.isdaily` dropped, it could never matter. |
| 139 | 169-170 | Same FLAT length. `openReal`: how long the opening range really is on this chart. |
| new | 175 | Gray for the RUNNER line. |
| 146-147 | 178 | The color of the old table cells is gone. FLAT zones are lighter. |
| new | 179-180 | Tag texts. |

### Data and helpers

| v8.2 lines | v8.3 lines | Change |
|---|---|---|
| new | 190-198 | SPY and QQQ: price, session VWAP, yesterday's close. Same timeframe as the chart. |
| 175-177 | 217-218 | FLAT comment shortened. |
| 184 | 225-235 | One place builds every alert line: symbol, side, tag, event, level, TARGET, STOP (swing LONG: `daily close only`), RUNNER, close time in ET and Cairo. |
| 201 | 251 | Each trade keeps its market tag. The always-empty `skips` list is gone. |
| 234-237 | 285-291 | `dayT`: start of today's session. `toldL` / `toldS`: blocked LONG and blocked SHORT are each alerted once a day. `lowVol`: the last candle left the open range without the volume. |
| new | 306 | `lastV`: the volume of the last 20 regular-session candles. |
| 253-262 | 308-320 | Scalp state: runner side, level, tag. `tTP` is now `tRun`. |
| 266-274 | 324-334 | Swing state: level, tag. `sTP` is now `sRun`. |
| 282-283 | removed | `sPendAlertDir` and `sDecided` removed, they repeated what was already there. |
| 295-305 | 352-364 | Day reset follows the new state. The day counter also counts for an open runner. |
| new | 369-381 | The market tag: 1 up, -1 down, 0 the two disagree, empty when there is no data. |

### Engine

| v8.2 lines | v8.3 lines | Change |
|---|---|---|
| 314-315 | 385-389 | `engine`, `first` and `decide` are worked out once. One block of 190 lines is now three, in case TradingView refuses very long blocks. |
| 324-326 | 398 | The second copy of the decision rule is gone. Same rule, line 387. |
| 339 | 411 | Comment wording. |
| new | 420-425 | **Volume rule.** The average of the 20 regular-session candles before this one. This candle is added after the average is taken. |
| 348-351 | 427-433 | Scalp block. Reads the RUNNER price in place of the old TAKE PROFIT. |
| 359 | 440 | The stop no longer moves during the trade, so a stop is always STOP. |
| 361-363 | 442-444 | **The trade closes at TARGET** and is counted there. Before: only at the far price. |
| 366-368 | removed | Moving the stop at TARGET and waiting: removed. |
| 371-373 | 449-454 | The TARGET alert gives the result and says whether a runner is possible. `lastRes` names the reason. |
| 382 | 463-464 | The trade keeps its tag. The optional runner starts here. |
| new | 467-489 | The runner: stop at the entry, ends at ENTRY, RUNNER or CLOSE, has its own alert, **never counted**. The comment at 489: a trade carried overnight still uses up the next day, as in v8.2. |
| 386-388 | 491-499 | **The v8.2 entry rule, then the volume rule.** A candle that leaves the open range without the volume is no candidate, so it gives no alert either. `scalpOn` is now checked at line 428. |
| 391-425 | 500-529 | Same prices. Blocked and real entries share one set of numbers, and both alerts carry the full plan and the tag. The entry alert also says how many times the average the volume was. |
| 426-443 | 531-559 | Swing exits in one place. **The STOP of a LONG counts on a completed daily close**, the STOP of a SHORT and RUNNER on a touch, TARGET / EXIT / TIME at the daily decision. |
| 445-461 | 561-563 | The second copy of the swing exit is gone (now 550-552). |
| 465-492 | 567-593 | **Swing entry rule unchanged.** The alert and the tooltip now hold TARGET, level, tag and time. |
| 494-495 | 595-596 | No gray zone while a runner is open, as v8.2 did while it waited for the far price. |
| 506 | 607-608 | After the daily decision the swing TARGET shows today's high (SHORT: low), the one the next check uses. |

### Drawing

| v8.2 lines | v8.3 lines | Change |
|---|---|---|
| 508 | 610-615 | Comment. The high and low of every candle are kept, so that a mark can stay clear of the candles beside it. |
| 531-539 | removed | The table is set up in its own block now. |
| 558 | 656 | A check for the name "TAKE PROFIT" that never matched is gone. |
| 564-574 | 662-668 | A mark is compared with every mark already placed. The old shortcut missed some when scalp and swing trades mixed. |
| 577-591 | 671-690 | **One mark for each trade, at its entry:** the side and the result, or the side and the tag while the trade is open. Orange when against the market. Before: one at the entry and one at the exit, cut to one letter or an X where there was no room. It keeps clear of the candles beside it, and next to the newest candle it hangs to the left, away from the prices. |
| 594 | 693 | The `slot` argument is gone. |
| 602-618 | 701-714 | Same gray zone and FLAT label, without the insert-at-a-position code. Ends on a plain value. |
| 639-643 | 734-738 | Box transparency is a parameter. |
| 670-680 | 740-775 | The level list for the tooltip is kept for the table block. The Lines switch. |
| 682-691 | 777-792 | TARGET is the thick line, RUNNER a thin gray dotted one. Shorter names, SWING is written only on charts that show both books. For a LONG the swing STOP line says `STOP daily close`. Extra names while only the runner is open. |
| 720-729 | 821-831 | Price labels one size larger. |
| 732-747 | 833-848 | The Signals switch. Open trade: risk box to STOP, reward box to TARGET, a faint box from TARGET to RUNNER, all lighter than before. |
| 748-784 | 849-870 | **Only trades of the last N candles, newest first.** A mark that would cover a newer one is left out, and its box with it. Before: every trade on the screen. FLAT zones come after the trades, with the same limit. The tooltip holds the tag. |
| 786-792 | removed | The SKIP drawing code is gone. |
| 794-797 | 872-875 | Room for the table under the candles whenever it is at the bottom edge. |

### Table and alerts

| v8.2 lines | v8.3 lines | Change |
|---|---|---|
| 799-840 | 877-962 | **One header row and one short row for each book.** Before: four rows of long text. Always there: market and tag, and the state. Only when they say something: the price that gives a signal, the volume that the next candle has to beat, STOP (`daily close` for a swing LONG), TARGET, RUNNER, and a warning on Heikin Ashi type candles or extended hours. The rest moved to the tooltips: what ends the trade, results so far, test results, levels and distances. It says so when a symbol has too few daily candles for any swing signal, before it promised a SHORT that could not come. |
| 843-845 | 965-967 | Alert name. The symbol is now part of every line. |

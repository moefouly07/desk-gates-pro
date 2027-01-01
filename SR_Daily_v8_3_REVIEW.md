# SR Daily v8.3: review of v8.2, changes, open decisions

2027-01-01. Paper only. v8.2 and v8.3 have never been tested for results, and nothing below claims any.

## 1. What was checked

**Compile-unverified.** TradingView could not be reached from where this was built. Paste `SR_Daily_v8_3.pine` into the Pine Editor and press "Add to chart". If it reports an error, the message and its line number are enough to fix it.

Checked offline:

- The whole file parses with an independent Pine parser. All 185 built-in calls and their argument names exist in the v6 reference. The same check caught typing errors planted on purpose.
- It runs from start to end in a Pine emulator on made-up candles, on 5m to Daily charts, without an error.
- **The entries are the v8.2 entries.** Both versions ran side by side in 32 combinations of timeframe and settings. Every scalp entry, swing entry, swing exit, blocked candidate and FLAT zone was identical. The new scalp exits match a separate calculation of the plan. Eight bugs planted on purpose were all caught.
- The market tag was calculated a second time, separately, for 16,119 candles: no difference.
- No two marks cover each other in 22 views. At 4,000 candles on screen it draws 243 boxes and 70 labels. TradingView allows 500 of each.
- All 1,496 alert lines from four more runs were read by `siglog.py` without a wrong field.

Made-up candles show that the code does what it says. They say nothing about profit.

Not checked: real prices, speed on TradingView, extended hours, half days, the look on a real chart.

## 2. Decisions that need your approval

The last column is not built, except the day-direction setting in 8. Each choice changes a rule, so it waits for a yes.

| # | Question | v8.3 now | The other choice |
|---|---|---|---|
| 1 | When does a swing stop count? | On a touch, as in v8.1 and v8.2 | Your own rule: only a completed daily close beyond it |
| 2 | Does a scalp need volume? | No volume condition | Your own rule: 15m candle with volume over the average of the last 20 regular-session candles |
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

## 3. Review of v8.2 full (845 lines)

No certain compile error was found in v8.2. "Ran" means it was reproduced on made-up candles.

### Exits against your way of trading

| Lines | Note | v8.3 |
|---|---|---|
| 349-385, 366-368 | TARGET only moves the stop to the entry, then the trade waits for twice the distance. Ran: of 915 scalps that touched TARGET, 190 came back and were recorded as about 0% | Closes at TARGET |
| 364-368 | If TARGET is touched on the candle that closes the day, the TARGET message never comes | Fixed |
| 426-443 | The swing stop counts on a touch | Decision 1 |
| 388-390 | The scalp entry has no volume condition | Decision 2 |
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
| 449-492 | A swing can close and a new one open on the same candle | Same rule |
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
| 8-26 | 5-10 | STATUS block: v8.1 failed, v8.2 and v8.3 never tested, v8.3 compile-unverified. |
| 28-35 | 12-24 | The five v8.3 changes replace the v8.2 list. The lines about the removed filter and SKIP marks are gone. |
| new | 41-42 | New: the v8.1 scalp numbers do not describe v8.3, because v8.3 exits earlier. The v8.1 numbers themselves (26-40) are kept word for word. |
| 53-54 | 44-45 | STOP, scalp TARGET and RUNNER count on touch. |
| 57 | 48-49 | Wording only. |
| 59-62 | 51-55 | TARGET is where the profit is taken, RUNNER is optional. The FILTER line is gone. |
| 66 | 59 | The swing far price moved to its own line. |
| new | 62-64 | RUNNER and FLAT explained. |
| new | 66-68 | Which levels and which book run on which chart (was 29-31). |

### Settings

| v8.2 lines | v8.3 lines | Change |
|---|---|---|
| 77 | 76 | Version in the title. Short title "SR v8.3", short enough to avoid the length warning. |
| 82, 85 | 81, 84 | Comment and tooltip wording. |
| 101 | 100-106 | New group: judge SPY / QQQ by VWAP or by day direction, and the two index symbols. Trade plan group renamed. |
| 104-107 | 109-112 | `tpR` is now `runR`, `tpAtr` is now `runAtr`, same defaults. Labels say RUNNER. |
| 112 | removed | Empty line removed. |
| 126 | removed | SKIP setting removed. |
| 132-133 | 135-137 | Chart seconds read once. `and not timeframe.isdaily` dropped, it could never matter. |
| 139 | 143-144 | Same FLAT length. `openReal`: how long the opening range really is on this chart. |
| new | 149 | Gray for the RUNNER line. |
| new | 154-155 | Tag texts. |

### Data and helpers

| v8.2 lines | v8.3 lines | Change |
|---|---|---|
| new | 165-173 | SPY and QQQ: price, session VWAP, yesterday's close. Same timeframe as the chart. |
| 175-177 | 192-193 | FLAT comment shortened. |
| 184 | 200-209 | One place builds every alert line: symbol, side, tag, event, level, TARGET, STOP, RUNNER, close time in ET and Cairo. |
| 201 | 225 | Each trade keeps its market tag. The always-empty `skips` list is gone. |
| 234-237 | 259-264 | `dayT`: start of today's session. `toldL` / `toldS`: blocked LONG and blocked SHORT are each alerted once a day. |
| 253-262 | 280-292 | Scalp state: runner side, level, tag. `tTP` is now `tRun`. |
| 266-274 | 296-306 | Swing state: level, tag. `sTP` is now `sRun`. |
| 282-283 | removed | `sPendAlertDir` and `sDecided` removed, they repeated what was already there. |
| 295-305 | 324-335 | Day reset follows the new state. The day counter also counts for an open runner. |
| new | 340-352 | The market tag: 1 up, -1 down, 0 the two disagree, empty when there is no data. |

### Engine

| v8.2 lines | v8.3 lines | Change |
|---|---|---|
| 314-315 | 356-360 | `engine`, `first` and `decide` are worked out once. One block of 190 lines is now three, in case TradingView refuses very long blocks. |
| 324-326 | 369 | The second copy of the decision rule is gone. Same rule, line 358. |
| 339 | 382 | Comment wording. |
| 348-351 | 391-397 | Scalp block. Reads the RUNNER price in place of the old TAKE PROFIT. |
| 359 | 404 | The stop no longer moves during the trade, so a stop is always STOP. |
| 361-363 | 406-408 | **The trade closes at TARGET** and is counted there. Before: only at the far price. |
| 366-368 | removed | Moving the stop at TARGET and waiting: removed. |
| 371-373 | 413-418 | The TARGET alert gives the result and says whether a runner is possible. `lastRes` names the reason. |
| 382 | 427-428 | The trade keeps its tag. The optional runner starts here. |
| new | 431-453 | The runner: stop at the entry, ends at ENTRY, RUNNER or CLOSE, has its own alert, **never counted**. The comment at 453: a trade carried overnight still uses up the next day, as in v8.2. |
| 386-388 | 455-457 | **Entry rule unchanged.** `scalpOn` is now checked at line 392. |
| 391-425 | 460-494 | Same decisions, same prices. Blocked and real entries share one set of numbers, and both alerts carry the full plan and the tag. |
| 426-443 | 494-515 | Swing exits in one place: STOP and RUNNER on touch, TARGET / EXIT / TIME at the daily decision. Same results as v8.2. |
| 445-461 | 517-519 | The second copy of the swing exit is gone (now 507-509). |
| 465-492 | 523-549 | **Swing entry rule unchanged.** The alert and the tooltip now hold TARGET, level, tag and time. |
| 494-495 | 551-552 | No gray zone while a runner is open, as v8.2 did while it waited for the far price. |
| 506 | 563-564 | After the daily decision the swing TARGET shows today's high (SHORT: low), the one the next check uses. |

### Drawing

| v8.2 lines | v8.3 lines | Change |
|---|---|---|
| 508 | 566 | Comment. |
| 533-536 | 591-595 | Table has five rows, MARKET first. |
| new | 599-600 | `f_head` writes the three colored table cells (was written out twice). |
| 558 | 619 | A check for the name "TAKE PROFIT" that never matched is gone. |
| 564-574 | 625-631 | A mark is compared with every mark already placed. The old shortcut missed some when scalp and swing trades mixed. |
| 577-590 | 634-653 | Mark size comes from its text and text size. Before: one fixed width, too small for "W SHORT". |
| new | 656-663 | One function draws every entry mark: side and tag, orange when AGAINST MARKET, one letter when there is no room. |
| 594 | 665 | The `slot` argument is gone. |
| 602-618 | 673-686 | Same gray zone and FLAT label, without the insert-at-a-position code. Ends on a plain value. |
| 639-643 | 706-710 | Box transparency is a parameter. |
| 670-680 | 712, 747 | The level list for the tooltip is kept for the table block. |
| 685-691 | 749-763 | TARGET is the thick line, RUNNER a thin gray dotted one. Extra names while only the runner is open. |
| 732-747 | 804-819 | Open trade: risk box to STOP, reward box to TARGET, a faint box from TARGET to RUNNER. |
| 748-769 | 821-839 | Closed trades: marks for the newest 150 on screen, boxes for all. The tooltip holds the tag. |
| 771-792 | 841-848 | FLAT zones are drawn after the trades. The SKIP drawing code is gone. |
| 795 | 851 | A little more room over the table, the marks have two lines. |

### Table and alerts

| v8.2 lines | v8.3 lines | Change |
|---|---|---|
| 799-805 | 854-867 | Own block. MARKET row with the tag for LONG and for SHORT, and a warning for Heikin Ashi type candles and for extended hours. |
| 806-810 | 868-873 | SCALP row: tag, "TARGET take profit", "RUNNER optional", state while a runner is open. |
| 811-819 | 874-885 | Next step: take the profit at TARGET, or at +25% to +50% premium. Says "No new scalp in the last hour" and the real opening minutes. |
| 820-831 | 886-896 | SWING row: tag, TARGET and RUNNER named the same way. |
| 832-840 | 897-905 | Says so when a symbol has too few daily candles for any swing signal. Before, it promised a SHORT that could not come. |
| 843-845 | 908-910 | Alert name. The symbol is now part of every line. |

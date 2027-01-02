#!/usr/bin/env python3
"""siglog: a one-line signal log and the lottery wallet. Python 3.9+, nothing to install.

    python3 siglog.py            opens a prompt, type one line for each signal
    python3 siglog.py report     or give a single line as arguments

Everything goes to signal_log.jsonl next to this file, one JSON line for each thing typed.
Lines are only ever added. A correction is a new line, the old line stays in the file.
"""
import json
import math
import os
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

LOG = Path(os.environ.get("SIGLOG_FILE") or Path(__file__).with_name("signal_log.jsonl"))
NEED = 20                               # accept/reject decisions with a result before any verdict
LATE = 30                               # minutes: a signal logged later than this is counted as late
GOAL = {"SCALP": 25, "SWING": 50}       # premium gain that counts as reached, before the stop

# Lottery rules (PLAYBOOK, lottery sleeve)
START, BASE, DOUBLE, FINISH, FLOOR = 700.0, 200.0, 1400.0, 5000.0, 100.0

CODES = {
    "side": {"l": "LONG", "long": "LONG", "call": "LONG", "s": "SHORT", "short": "SHORT", "put": "SHORT"},
    "decision": {"a": "ACCEPT", "accept": "ACCEPT", "r": "REJECT", "reject": "REJECT", "w": "WATCH", "watch": "WATCH"},
    "source": {"sr": "SR Daily", "desk": "Desk", "gut": "Gut"},
    "book": {"sc": "SCALP", "scalp": "SCALP", "sw": "SWING", "swing": "SWING"},
    "market": {"+m": "WITH", "-m": "AGAINST", "=m": "MIXED"},
    "fomo": {"fomo": True},
}
WORDS = {word: (field, value) for field, words in CODES.items() for word, value in words.items()}
FIELDS = ("side", "level", "source", "decision", "market", "book", "reason")

HELP = """
NEW SIGNAL   symbol, then codes in any order, then your reason
    spy l 727.64 a sr sc +m bounced off support
      l  s            LONG, SHORT
      a  r  w         accept, reject, watch
      sr  desk  gut   where the level came from: SR Daily, the desk, your gut
      sc  sw          scalp, swing
      +m  -m  =m      with the market, against it, mixed
      fomo            you were in before you logged it
      @10:30          it happened at 10:30 ET today (another day: @2026-12-31T10:30)
    Or paste an SR Daily v8.3 alert and type your decision and reason after it.
    In a hurry "spy l 727.64 a" is enough. Finish it later: 12 sr sc +m reason bounced off support
RESULT       record number, then what happened, in the order it happened
    12 +25     12 +50     12 stop     12 close 733.20     12 in 3.10 out 4.20
    12 fomo    12 note any words
REPORT       report     list     undo (cancels the last line, which stays in the file)
LOTTERY      lotto                                         wallet and next ticket size
    lotto NVDA put 145P 11/20 at 1.78 exit Wed session, Fri close at the latest
                        the tool sets the number of contracts, x1 before "exit" buys fewer
    lotto fill 1.80     the real fill, if it was not the planned premium
    lotto close 4.28    the exit premium, 0 if it expired worthless
LEAVE        quit
"""


class Refused(Exception):
    """The line was not understood or breaks a rule. Nothing was written."""


# ---------------------------------------------------------------- time
def rule_offset(zone, utc):
    """Hours from UTC by the current US and Egyptian clock rules, for computers without time zone data."""
    def nth(month, weekday, n):
        days = [datetime(utc.year, month, 1, tzinfo=timezone.utc) + timedelta(i) for i in range(31)]
        return [d for d in days if d.month == month and d.weekday() == weekday][n]
    if zone == "America/New_York":      # second Sunday of March to first Sunday of November, 2 AM local
        return -4 if nth(3, 6, 1) + timedelta(hours=7) <= utc < nth(11, 6, 0) + timedelta(hours=6) else -5
    # Cairo: last Friday of April 00:00 to last Thursday of October 24:00, local
    return 3 if nth(4, 4, -1) - timedelta(hours=2) <= utc < nth(10, 3, -1) + timedelta(hours=21) else 2


def local(utc, zone):
    try:
        from zoneinfo import ZoneInfo
        return utc.astimezone(ZoneInfo(zone))
    except Exception:                   # Windows without the tzdata package
        return utc.astimezone(timezone(timedelta(hours=rule_offset(zone, utc))))


def stamp(utc):
    et, cairo = local(utc, "America/New_York"), local(utc, "Africa/Cairo")
    return {"utc": utc.strftime("%Y-%m-%dT%H:%M:%SZ"), "et": et.strftime("%Y-%m-%d %H:%M"),
            "cairo": f"{cairo:%Y-%m-%d} {cairo.hour % 12 or 12}:{cairo:%M} {'AM' if cairo.hour < 12 else 'PM'}"}


def from_et(text, now):
    """10:30 or 2026-12-31T10:30, New York time, as UTC."""
    m = re.fullmatch(r"(?:(\d{4}-\d\d-\d\d)[T ])?(\d{1,2}:\d\d)", text)
    try:
        wall = datetime.strptime(f"{m[1] or local(now, 'America/New_York').strftime('%Y-%m-%d')} {m[2]}", "%Y-%m-%d %H:%M")
    except (TypeError, ValueError):
        raise Refused(f'I cannot read the time "{text}". Write @10:30 or @2026-12-31T10:30, New York time.')
    for hours in (4, 5):
        utc = (wall + timedelta(hours=hours)).replace(tzinfo=timezone.utc)
        if local(utc, "America/New_York").replace(tzinfo=None) == wall:
            break
    return utc


# ---------------------------------------------------------------- file: read all, add one line
SEEN = {"keep": True, "data": b"", "rows": [], "bad": [], "next": 1}     # what the prompt has parsed so far


def read():
    """Every line of the log. The file is read each time, but only what was added since the last time is parsed."""
    data = LOG.read_bytes() if LOG.exists() else b""
    if not (SEEN["data"].endswith(b"\n") and data.startswith(SEEN["data"])):    # anything else changed: start over
        SEEN.update(data=b"", rows=[], bad=[], next=1)
    text = data[len(SEEN["data"]):].decode("utf-8", errors="replace")
    if "\r" in text:                    # Windows line ends
        text = text.replace("\r\n", "\n").replace("\r", "\n")
    rows, bad = SEEN["rows"][:], SEEN["bad"][:]
    for i, raw in enumerate(text.split("\n"), SEEN["next"]):
        if raw.strip():
            try:
                rows.append(json.loads(raw))
            except ValueError:
                bad.append(i)
    if SEEN["keep"]:
        SEEN.update(data=data, rows=rows[:], bad=bad, next=SEEN["next"] + text.count("\n"))    # a copy, add() puts its new line in rows
    for i in bad:
        print(f"WARNING: line {i} of {LOG.name} cannot be read and was left out.")
    return rows


def add(rows, now, do, **data):
    row = {"line": max((r["line"] for r in rows), default=0) + 1, "do": do, **stamp(now), **data}
    with open(LOG, "ab+") as f:
        f.seek(0, os.SEEK_END)
        if f.tell():
            f.seek(-1, os.SEEK_END)
            if f.read(1) != b"\n":      # the last write was cut short
                f.write(b"\n")
        f.write((json.dumps(row, ensure_ascii=False) + "\n").encode("utf-8"))
        f.flush()
        os.fsync(f.fileno())
    rows.append(row)
    return row


def replay(rows):
    """The current state of every signal and ticket, from the lines that were not cancelled."""
    off = {r["cancels"] for r in rows if r["do"] == "undo"}
    signals, tickets = {}, []
    for r in rows:
        if r["line"] in off:
            continue
        if r["do"] == "signal":
            signals[r["id"]] = {**r, "steps": []}
        elif r["do"] == "update" and r["id"] in signals:
            signals[r["id"]].update(r["set"])
            signals[r["id"]]["steps"] += r["steps"]
        elif r["do"] == "ticket":
            tickets.append({**r, "out": None})
        elif r["do"] in ("fill", "out") and tickets:
            tickets[-1][r["do"]] = r["premium"]
    return signals, tickets


# ---------------------------------------------------------------- signals
def number(word):
    """727.64, $727.64 and 1,234.50 are numbers. 727,64 is not, it could mean two things."""
    m = re.fullmatch(r"\$?(\d+(?:\.\d+)?|\d{1,3}(?:,\d{3})+(?:\.\d+)?|\.\d+)", word)
    return float(m[1].replace(",", "")) if m else None


def plain(x):
    return f"{x:.4f}".rstrip("0").rstrip(".")


def parse(words, new, known=()):
    """Reads codes from the left. Returns the fields, and for a result line the steps in typed order.

    In a new signal the first word that is not a code, or repeats one, starts the reason.
    """
    got, steps, i = {}, [], 0
    while i < len(words):
        word = words[i].lower().replace("\u2212", "-").replace("\u2013", "-").rstrip("%")     # minus and dash from phones, +25%
        field, value = WORDS.get(word, (None, None))
        used = 1
        if new and word in ("+25", "+50"):
            raise Refused("A new signal has no result yet. Log it first, then add the result to its number.")
        if new and number(word) is not None:
            field, value = "level", number(word)
        if not new and word in ("+25", "+50", "stop"):
            steps.append(word)
            i += 1
            continue
        if not new and i + 1 < len(words):
            if word in ("level", "in", "out", "close") and number(words[i + 1]) is not None:
                field, value, used = word, number(words[i + 1]), 2
            elif word in ("reason", "note"):
                field, value, used = word, " ".join(words[i + 1:]), len(words)
        if new and (field is None or field in got or field in known):
            got["reason"] = " ".join(words[i:])
            break
        if field is None or field in got:
            raise Refused(f'I do not know "{words[i]}" here. Type help to see the format.' if field is None else f"{field} is there twice.")
        got[field] = value
        i += used
    return got, steps


# One event of an SR Daily v8.3 alert
ALERT = re.compile(
    r"(?P<symbol>\S+) \| (?P<side>LONG|SHORT) \| (?P<tag>WITH|AGAINST|MIXED|NO) MARKET(?: DATA)? \| (?P<book>SCALP|SWING) "
    r"(?P<what>.+?) \| LEVEL (?P<level>[\d.]+) (?P<name>\w+ \w+) \| (?P<target>TARGET [\d.]+).*? \| (?P<stop>STOP [\d.]+) \|"
    r".*?CLOSE (?P<close>\d{4}-\d\d-\d\d \d\d:\d\d) ET")


def new_signal(text, rows, now):
    signals, _ = replay(rows)
    body, _, rest = text.rpartition("PAPER ONLY")
    m, got, when = ALERT.search(body.rpartition("PAPER ONLY")[2]), {}, now
    if m:
        if not re.match("entry|candidate", m["what"]):
            same = [i for i, s in signals.items() if (s["symbol"], s.get("side"), s.get("book")) == (m["symbol"], m["side"], m["book"])]
            raise Refused(f"This alert reports an exit, not a new signal. Add the result to its record, for example: {same[-1] if same else 12} +25")
        got = {"side": m["side"], "level": float(m["level"]), "source": "SR Daily", "book": m["book"],
               "alert": f'{m["what"]} | {m["name"]} | {m["target"]} | {m["stop"]}'}
        if m["tag"] != "NO":
            got["market"] = m["tag"]
        symbol, words, when = m["symbol"], rest.split(), min(from_et(m["close"], now), now)
    else:
        symbol, *words = text.split()
        if not re.fullmatch(r"[A-Za-z][A-Za-z0-9.\-]{0,11}", symbol):
            raise Refused(f'"{symbol}" is not a symbol. Type help to see the format.')
        for w in [w for w in words if re.match(r"@\d", w)][:1]:
            words.remove(w)
            when = from_et(w[1:], now)
            if when > now:
                raise Refused(f"{w[1:]} New York time has not happened yet.")
    got.update(parse(words, True, got)[0])
    if "side" not in got and "decision" not in got:
        raise Refused("I need at least LONG or SHORT (l, s) or your decision (a, r, w). Type help to see the format.")
    new_id = max((r["id"] for r in rows if r["do"] == "signal"), default=0) + 1
    return show({**add(rows, now, "signal", id=new_id, symbol=symbol.upper(), when=stamp(when), **got), "steps": []})


def update(text, rows, now):
    head, *words = text.lstrip("#").split()
    s = replay(rows)[0].get(int(head))
    if not s:
        raise Refused(f"There is no signal #{head}.")
    got, steps = parse(words, False)
    if not got and not steps:
        return show(s)
    if "decision" in got and (s["steps"] or "close" in s or "out" in s):
        raise Refused("The result is already in the log, so the decision can no longer be added or changed.")
    for field in got:
        if field in s and not (field == "decision" and s[field] == "WATCH"):
            raise Refused(f"#{head} already has {field} {s[field]}. If your last line was the mistake, type: undo")
    add(rows, now, "update", id=int(head), set=got, steps=steps)
    return show(replay(rows)[0][int(head)])


def gain(s):
    """Premium change from in to out, percent."""
    return round((s["out"] / s["in"] - 1) * 100, 6) if s.get("in") and "out" in s else None


def result(s):
    """True: the goal came before the stop. False: it did not. None: not known yet."""
    goal = GOAL.get(s.get("book"))
    if not goal:
        return None
    for step in s["steps"]:
        if step == "stop":
            return False
        if step == "+50" or goal == 25:
            return True
    if gain(s) is not None:
        return gain(s) >= goal
    return False if "close" in s else None


def minutes_late(s):
    typed, when = (datetime.strptime(x, "%Y-%m-%dT%H:%M:%SZ") for x in (s["utc"], s["when"]["utc"]))
    return int((typed - when).total_seconds() // 60)


def show(s):
    late = minutes_late(s)
    lines = [f'#{s["id"]}  {s["symbol"]} {s.get("side", "?")} {plain(s["level"]) if "level" in s else "?"} | {s.get("decision", "NO DECISION")} | '
             f'{s.get("book", "?")} | {s.get("source", "?")} | {s["market"] + " MARKET" if "market" in s else "?"} | FOMO {"YES" if s.get("fomo") else "no"}',
             f'{s["when"]["cairo"]} Cairo, {s["when"]["et"]} ET' + (f", logged {late} min later" if late else "")]
    lines += [f"{field}: {s[field]}" for field in ("reason", "alert", "note") if field in s]
    trade = s["steps"] + [f"{field} {plain(s[field])}" for field in ("close", "in", "out") if field in s]
    if trade:
        won = result(s)
        lines.append("result: " + " ".join(trade) + (f" = {gain(s):+.1f}%" if gain(s) is not None else "") +
                     ("" if won is None else f' -> goal +{GOAL[s["book"]]}% {"reached" if won else "not reached"}'))
    missing = [f for f in FIELDS if f not in s]
    return "\n    ".join(lines + (["missing: " + ", ".join(missing)] if missing else []))


# ---------------------------------------------------------------- report
def by_luck(a, n, b, m):
    """Fisher's exact test, two-sided: the share of logs this size that show a gap at least this rare
    when the choice makes no difference."""
    hits, ways = a + b, math.comb(n + m, a + b)
    low, high = max(0, hits - m), min(n, hits)
    part, chances = math.comb(n, low) * math.comb(m, hits - low), []
    for x in range(low, high + 1):      # whole numbers: each step divides evenly, so nothing is rounded on the way
        chances.append(part / ways)
        part = part * ((n - x) * (hits - x)) // ((x + 1) * (m - hits + x + 1))
    limit = chances[a - low] * (1 + 1e-9)
    return sum(c for c in chances if c <= limit)


def verdict(name, a, n, b, m, first, second):
    if n + m < NEED:
        return f"{name}: no verdict, {n + m} of {NEED} results are in."
    if not n or not m:
        return f"{name}: no verdict, one side has no results."
    p = by_luck(a, n, b, m)
    luck = f"Luck alone gives a gap like this in about {max(1, round(p * 100))} of 100 logs of this size."
    return f"{name}: not proven either way. {luck}" if p >= 0.05 else f"{name}: {first if a / n > b / m else second}. {luck}"


def report(rows):
    signals, tickets = replay(rows)
    sig = list(signals.values())
    def count(keep):
        r = [result(s) for s in sig if keep(s)]
        return sum(x is True for x in r), sum(x is not None for x in r)
    def row(name, c):
        return f"  {name:<16}{c[0]:>4} of {c[1]:<4}{f'{100 * c[0] / c[1]:>4.0f}%' if c[1] else '   -'}"
    def ids(keep):
        return " ".join(f'#{s["id"]}' for s in sig if keep(s)) or "none"
    acc, rej, wat = (count(lambda s, d=d: s.get("decision") == d) for d in ("ACCEPT", "REJECT", "WATCH"))
    wth, agn = (count(lambda s, k=k: s.get("market") == k) for k in ("WITH", "AGAINST"))
    mix = count(lambda s: s.get("market") not in ("WITH", "AGAINST"))
    paid = [gain(s) for s in sig if s.get("decision") == "ACCEPT" and gain(s) is not None]
    lines = [f"SIGNALS: {len(sig)}, with a result: {sum(result(s) is not None for s in sig)}",
             "                  goal reached", row("Accepted", acc), row("Rejected", rej), row("Watched", wat),
             row("With market", wth), row("Against market", agn), row("Mixed or no tag", mix),
             f"  Goal: premium +{GOAL['SCALP']}% for a scalp, +{GOAL['SWING']}% for a swing, before the stop.",
             verdict("Your choice", *acc, *rej, "accepted signals did better than rejected ones", "rejected signals did better than accepted ones"),
             verdict("Market tag", *wth, *agn, "signals with the market did better", "signals against the market did better"),
             f'FOMO, in before logging: {sum(bool(s.get("fomo")) for s in sig)} ({ids(lambda s: s.get("fomo"))})']
    if paid:
        lines.append(f"Premium of accepted trades with in and out: {len(paid)}, {sum(p > 0 for p in paid)} up, average {sum(paid) / len(paid):+.1f}%")
    lines += [f"Waiting for a result: {ids(lambda s: result(s) is None)}",
              f"Something missing: {ids(lambda s: any(f not in s for f in FIELDS))}",
              f"Logged more than {LATE} minutes late: {ids(lambda s: minutes_late(s) > LATE)}",
              f'Cancelled lines: {sum(r["do"] == "undo" for r in rows)}', "", lotto_status(tickets)]
    return "\n".join(lines)


# ---------------------------------------------------------------- lottery
def wallet(tickets):
    """Replays the lottery rules over the closed tickets and writes the outcome of each into it."""
    bal, profit, limit, pulled, over, alerts = START, 0.0, BASE, False, "", []
    for t in tickets:
        if t["out"] is None:
            continue
        pl = round((t["out"] - t.get("fill", t["premium"])) * 100 * t["contracts"], 2)
        bal, profit, alerts = round(bal + pl, 2), round(profit + pl, 2), []
        if bal >= FINISH:
            over = "the goal was reached"
            alerts.append(f"*** {FINISH:.0f} REACHED. The game is closed, the winnings are banked. ***")
        elif bal >= DOUBLE and not pulled:
            bal, pulled = round(bal - START, 2), True
            alerts.append(f"*** {DOUBLE:.0f} REACHED. Take the original {START:.0f} out now. House money only from here: {bal:.2f}. ***")
        elif bal < FLOOR:
            over = f"less than {FLOOR:.0f} is left"
            alerts.append(f"*** UNDER {FLOOR:.0f}: {bal:.2f} left. The run is over. No refill. ***")
        # a win adds half of the net profit so far to the base, anything else goes back to the base
        size = max(BASE, BASE + profit / 2) if pl > 0 else BASE
        limit = 0.0 if over else math.floor(min(size, bal) * 100 + 1e-6) / 100
        t.update(pl=pl, balance=bal, next=limit)
    return {"balance": bal, "profit": profit, "limit": limit, "pulled": pulled, "over": over, "alerts": alerts}


def ticket_text(t):
    out = f'T{t["id"]}  {t["symbol"]} {t["side"]} {t["contract"]}, {t["contracts"]} x {plain(t.get("fill", t["premium"]))}'
    if t["out"] is None:
        return out + f' | OPEN | exit: {t["exit"]}'
    return out + f' -> {plain(t["out"])} | {t["pl"]:+.2f} | wallet {t["balance"]:.2f} | next ticket {t["next"]:.2f}'


def lotto_status(tickets):
    w = wallet(tickets)
    live = tickets[-1] if tickets and tickets[-1]["out"] is None else None
    lines = [f'LOTTERY: wallet {w["balance"]:.2f}, goal {FINISH:.0f}, net result {w["profit"]:+.2f}, the original {START:.0f} is {"out, house money only" if w["pulled"] else "still inside"}']
    lines += ["  " + ticket_text(t) for t in tickets[-10:]]
    lines += ["  " + a for a in w["alerts"]]
    lines.append(f'  CLOSED: {w["over"]}.' if w["over"] else "  One ticket is open. Close it before the next one." if live else f'  Next ticket: {w["limit"]:.2f} at most.')
    return "\n".join(lines)


def lotto(text, rows, now):
    _, tickets = replay(rows)
    w = wallet(tickets)
    live = tickets[-1] if tickets and tickets[-1]["out"] is None else None
    words = text.split()
    if not words:
        return lotto_status(tickets)
    if words[0].lower() in ("fill", "close"):
        price = number(words[1]) if len(words) == 2 else None
        if price is None or not live:
            raise Refused("No ticket is open." if not live else f"Write the premium, for example: lotto {words[0].lower()} 1.80")
        if words[0].lower() == "fill":
            if not price or "fill" in live:
                raise Refused("The fill is already in the log." if price else "A fill cannot be 0.")
            add(rows, now, "fill", premium=price)
            over = round(price * 100 * live["contracts"] - live["limit"], 2)
            return lotto_status(replay(rows)[1]) + (f"\n  WARNING: {over:.2f} over the ticket limit of {live['limit']:.2f}." if over > 0 else "")
        add(rows, now, "out", premium=price)
        return lotto_status(replay(rows)[1])
    m = re.fullmatch(r"(\S+) (call|put) (.+?) at \$?(\d*\.?\d+)(?: x(\d+))?(?: exit (.+))?", " ".join(words), re.I)
    if not m:
        raise Refused("Write it like this: lotto NVDA put 145P 11/20 at 1.78 exit Wed session, Fri close at the latest")
    if w["over"]:
        raise Refused(f'The lottery is closed: {w["over"]}. No refills, ever.')
    if live:
        raise Refused(f'T{live["id"]} is still open. The next size depends on its result.')
    if not m[6]:
        raise Refused("No exit window. Write it before you buy: ... exit <when and how you get out>")
    premium = float(m[4])
    fits = int((w["limit"] + 1e-6) // (premium * 100)) if premium > 0 else 0
    if not fits or int(m[5] or 1) not in range(1, fits + 1):
        raise Refused(f'One contract costs {premium * 100:.2f}. This ticket may cost {w["limit"]:.2f} at most, so {fits} contract(s).')
    n = int(m[5] or fits)
    add(rows, now, "ticket", id=max((r["id"] for r in rows if r["do"] == "ticket"), default=0) + 1, symbol=m[1].upper(),
        side=m[2].upper(), contract=m[3], premium=premium, contracts=n, limit=w["limit"], exit=m[6])
    return lotto_status(replay(rows)[1]) + f"\n  Written before the entry: {n} contract(s), {premium * 100 * n:.2f} at risk, all of it."


# ---------------------------------------------------------------- one typed line
def handle(text, now=None):
    now = (now or datetime.now(timezone.utc)).replace(microsecond=0)
    text = " ".join(text.split())
    rows, word = read(), text.split(" ")[0].lower()
    if not text or word == "help":
        return HELP.strip("\n")
    if text.lower() == "report":
        return report(rows)
    if text.lower() == "list":
        return "\n".join(show(s) for s in list(replay(rows)[0].values())[-15:]) or "The log is empty."
    if text.lower() == "undo":
        off = {r["cancels"] for r in rows if r["do"] == "undo"}
        live = [r for r in rows if r["do"] != "undo" and r["line"] not in off]
        if not live:
            raise Refused("There is nothing to cancel.")
        add(rows, now, "undo", cancels=live[-1]["line"])
        r = live[-1]
        what = {k: v for k, v in r.items() if k in ("id", "symbol", "side", "decision", "set", "steps", "contract", "premium")}
        return f'Cancelled line {r["line"]} ({r["do"]}): {json.dumps(what, ensure_ascii=False)}\nIt stays in the file and the report counts it.'
    if word == "lotto":
        return lotto(text[5:].strip(), rows, now)
    if re.fullmatch(r"#?\d+", word):
        return update(text, rows, now)
    return new_signal(text, rows, now)


def main():
    for stream in (sys.stdin, sys.stdout):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    if len(sys.argv) > 1:
        SEEN["keep"] = False            # one line, then the end
        try:
            print(handle(" ".join(sys.argv[1:])))
        except Refused as e:
            sys.exit(f"NOT WRITTEN. {e}")
        return
    print(f"Log: {LOG}\nType a signal, help, report or quit.")
    while True:
        try:
            text = input("> ").strip()
        except (EOFError, KeyboardInterrupt):
            return
        if text.lower() in ("quit", "exit"):
            return
        if text:
            try:
                print(handle(text))
            except Refused as e:
                print(f"NOT WRITTEN. {e}")


if __name__ == "__main__":
    main()

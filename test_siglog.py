"""Tests for siglog.py. Run: python3 -m unittest test_siglog"""
import contextlib
import io
import itertools
import math
import random
import os
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest import mock

import siglog

NOW = datetime(2026, 12, 31, 15, 30, tzinfo=timezone.utc)       # 10:30 ET, 5:30 PM Cairo
ALERT = ("SPY | LONG | {tag} | {what} | LEVEL 727.64 OPEN high | TARGET 730.10 take profit | STOP 726.20 | "
         "RUNNER 732.05 optional | SPY\u25b2 QQQ\u25b2 by VWAP | CLOSE 2026-12-31 10:15 ET, 5:15 PM Cairo | PAPER ONLY")
SWING = ALERT.replace("OPEN high", "DAY low").replace("726.20 |", "726.20 | daily close only |")


class Case(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        siglog.LOG = Path(self.dir.name) / "log.jsonl"

    def say(self, *lines, now=NOW):
        """Types the lines. What is already in the file must never change."""
        for text in lines:
            before = siglog.LOG.read_bytes() if siglog.LOG.exists() else b""
            out = siglog.handle(text, now)
            after = siglog.LOG.read_bytes() if siglog.LOG.exists() else b""
            self.assertTrue(after.startswith(before), text)
        return out

    def no(self, text, part, now=NOW):
        """The line must be refused and nothing may be written."""
        before = siglog.LOG.read_bytes() if siglog.LOG.exists() else b""
        with self.assertRaises(siglog.Refused) as e:
            siglog.handle(text, now)
        self.assertIn(part, str(e.exception))
        self.assertEqual(before, siglog.LOG.read_bytes() if siglog.LOG.exists() else b"")

    def signal(self, n=1):
        return siglog.replay(siglog.read())[0][n]

    def wallet(self):
        return siglog.wallet(siglog.replay(siglog.read())[1])


class Signals(Case):
    def test_full_line(self):
        self.say("spy l 727.64 a sr sc +m bounced off support")
        s = self.signal()
        self.assertEqual([s[f] for f in ("symbol", *siglog.FIELDS)],
                         ["SPY", "LONG", 727.64, "SR Daily", "ACCEPT", "WITH", "SCALP", "bounced off support"])
        self.assertEqual((s["when"]["cairo"], s["when"]["et"]), ("2026-12-31 5:30 PM", "2026-12-31 10:30"))

    def test_reason_keeps_words_that_look_like_codes(self):
        self.say("amd s 460.44 r sr sc -m a long wick with 3 touches, stop too far")
        self.assertEqual(self.signal()["reason"], "a long wick with 3 touches, stop too far")

    def test_signs_typed_in_a_hurry(self):
        self.say("nflx l $1,234.50 a sr sc +m bounced", "1 +25% in $3.10 out $4.20")
        s = self.signal()
        self.assertEqual([s[f] for f in ("level", "decision", "reason", "steps", "in", "out")],
                         [1234.5, "ACCEPT", "bounced", ["+25"], 3.1, 4.2])
        self.assertIn("missing: level", self.say("spy l 727,64 a"))         # 727.64 or 72764: not guessed
        self.say("lotto SPY call 700C 1/15 at $1.00 exit Friday close", "lotto fill $0.95", "lotto close $2")
        self.assertEqual(self.wallet()["balance"], 910)

    def test_fast_line_then_the_rest(self):
        self.assertIn("missing: source, market, book, reason", self.say("spy l 727.64 a"))
        self.assertNotIn("missing", self.say("1 sr sc +m reason bounced off support"))

    def test_refused_lines(self):
        for text, part in [("hello there", "at least"), ("+25", "not a symbol"), ("spy l 727 a +25", "no result yet"), ("7 +25", "no signal #7"),
                           ("spy l 727 a @25:00", "cannot read the time"), ("spy l 727 a @15:45", "not happened yet"), ("undo", "nothing to cancel")]:
            self.no(text, part)
        self.say("spy l 727.64 a sr sc +m bounced")
        for text, part in [("1 clse 733", "do not know"), ("1 -m", "already has market WITH"), ("1 r", "already has decision"), ("1 reason other", "already has reason")]:
            self.no(text, part)

    def test_late_line_is_marked(self):
        self.assertIn("logged 60 min later", self.say("spy l 727.64 a sr sc +m bounced @09:30"))
        self.assertIn("more than 30 minutes late: #1", self.say("report"))
        self.assertEqual(self.signal()["when"]["et"], "2026-12-31 09:30")
        self.say("spy l 727.64 a @10:30", now=datetime(2027, 7, 1, 15, 0, tzinfo=timezone.utc))
        self.assertEqual((self.signal(2)["when"]["utc"], self.signal(2)["when"]["cairo"]), ("2027-07-01T14:30:00Z", "2027-07-01 5:30 PM"))

    def test_computer_clock_behind_the_alert(self):
        text = ALERT.format(tag="WITH MARKET", what="SCALP entry 728.15") + " a"
        self.assertNotIn("later", self.say(text, now=NOW - timedelta(minutes=20)))

    def test_pasted_alert(self):
        self.say(ALERT.format(tag="WITH MARKET", what="SCALP entry 728.15, volume 1.4x") + " a long wick held")
        s = self.signal()
        self.assertEqual([s[f] for f in ("symbol", *siglog.FIELDS)],
                         ["SPY", "LONG", 727.64, "SR Daily", "ACCEPT", "WITH", "SCALP", "long wick held"])
        self.assertEqual(s["when"]["et"], "2026-12-31 10:15")
        self.assertEqual(s["alert"], "entry 728.15, volume 1.4x | OPEN high | TARGET 730.10 | STOP 726.20")
        self.say(ALERT.format(tag="NO MARKET DATA", what="SCALP candidate 728.15 blocked by FLAT 726.00 to 728.40") + " r sideways")
        self.assertNotIn("market", self.signal(2))
        self.no(ALERT.format(tag="WITH MARKET", what="SCALP TARGET reached at 730.10, take profit +0.27%"), "for example: 2 +25")

    def test_two_events_pasted_as_one_line(self):
        closed = SWING.format(tag="MIXED MARKET", what="SWING closed at 729.00, TIME +0.10%")
        self.say(closed + " " + SWING.format(tag="AGAINST MARKET", what="SWING entry 729.00, max 5 day(s)") + " w")
        self.assertEqual((self.signal()["book"], self.signal()["market"], self.signal()["decision"]), ("SWING", "AGAINST", "WATCH"))
        self.assertEqual(self.signal()["alert"], "entry 729.00, max 5 day(s) | DAY low | TARGET 730.10 | STOP 726.20")

    def test_results(self):
        cases = {"sc": [("+25", True), ("stop", False), ("stop +25", False), ("+25 stop", True), ("+50", True), ("close 730", False), ("close 730 +25", True),
                        ("in 2 out 2.5", True), ("in 2 out 2.49", False), ("close 730 in 2 out 3", True), ("out 3", None), ("in 2", None), ("stop in 2 out 3", False)],
                 "sw": [("+25", None), ("+25 stop", False), ("+25 +50 stop", True), ("in 2 out 2.9", False), ("in 2 out 3", True)]}
        n = 0
        for book, rows in cases.items():
            for text, want in rows:
                n += 1
                self.say(f"spy l 727 a {book}", f"{n} {text}")
                self.assertIs(siglog.result(self.signal(n)), want, (book, text))

    def test_decision_is_locked_by_the_result(self):
        self.say("spy l 727 w sc", "1 a", "spy l 727 w sc", "2 +25", "spy l 727 sc", "3 close 730")
        self.assertEqual(self.signal()["decision"], "ACCEPT")
        self.no("2 a", "already in the log")
        self.no("3 r", "already in the log")

    def test_undo_keeps_the_line(self):
        self.say("spy l 727 a sc", "1 +25", "undo")
        self.assertIsNone(siglog.result(self.signal()))
        self.assertEqual(len(siglog.read()), 3)
        self.say("undo", "qqq s 600 r")
        self.assertEqual(list(siglog.replay(siglog.read())[0]), [2])
        self.assertIn("Cancelled lines: 2", self.say("report"))

    def test_a_cut_off_line_does_not_damage_the_next(self):
        self.say("spy l 727 a sc")
        with open(siglog.LOG, "ab") as f:
            f.write('{"line": 2, "reason": "caf\u00e9'.encode()[:-1])       # cut in the middle of a letter
        self.say("qqq s 600 r sc")
        self.assertEqual(sorted(siglog.replay(siglog.read())[0]), [1, 2])

    def test_report(self):
        plan = [("a +m", "+25")] * 9 + [("a +m", "stop")] * 3 + [("r -m", "+25")] * 2 + [("r -m", "stop")] * 5 + [("w", "+25"), ("a fomo", "")]
        for n, (codes, outcome) in enumerate(plan, 1):
            self.say(f"spy l 727 sc {codes}", f"{n} {outcome}")
        text = self.say("report")
        for part in ("SIGNALS: 21, with a result: 20", "Accepted           9 of 12    75%", "Rejected           2 of 7     29%", "Watched            1 of 1    100%",
                     "With market        9 of 12    75%", "Against market     2 of 7     29%", "Your choice: no verdict, 19 of 20", "FOMO, in before logging: 1 (#21)", "Waiting for a result: #21"):
            self.assertIn(part, text)
        self.say("spy l 727 sc r", "22 stop")
        self.assertIn("Your choice: not proven either way. Luck alone gives a gap like this in about 6 of 100", self.say("report"))

    def test_luck_against_known_values(self):
        self.assertAlmostEqual(siglog.by_luck(3, 4, 1, 4), 34 / 70)     # the lady tasting tea
        self.assertAlmostEqual(siglog.by_luck(4, 4, 0, 4), 2 / 70)
        self.assertAlmostEqual(siglog.by_luck(5, 10, 5, 10), 1)

    def test_luck_is_exactly_the_textbook_formula(self):
        def textbook(a, n, b, m):
            hits, ways = a + b, math.comb(n + m, a + b)
            chances = [math.comb(n, x) * math.comb(m, hits - x) / ways for x in range(max(0, hits - m), min(n, hits) + 1)]
            limit = math.comb(n, a) * math.comb(m, b) / ways * (1 + 1e-9)
            return sum(c for c in chances if c <= limit)
        sizes = range(9)                # with empty sides, no hits and nothing but hits
        cases = [(a, n, b, m) for n in sizes for m in sizes for a in range(n + 1) for b in range(m + 1)]
        for case in cases + [(330, 700, 210, 500), (0, 700, 0, 500), (700, 700, 500, 500)]:
            self.assertEqual(siglog.by_luck(*case), textbook(*case), case)


class Clock(unittest.TestCase):
    def test_rules_match_the_time_zone_database(self):
        try:
            from zoneinfo import ZoneInfo
            zones = [(z, ZoneInfo(z)) for z in ("America/New_York", "Africa/Cairo")]
        except Exception:
            self.skipTest("no time zone data on this computer")
        t = datetime(2026, 1, 1, tzinfo=timezone.utc)
        while t.year < 2029:
            for name, zone in zones:
                self.assertEqual(timedelta(hours=siglog.rule_offset(name, t)), t.astimezone(zone).utcoffset(), (name, t))
            t += timedelta(hours=1)


class Lottery(Case):
    def play(self, *trades):
        """(entry, exit) or (entry, exit, contracts). Returns the wallet after the last one."""
        for entry, out, *n in trades:
            self.say(f"lotto NVDA put 145P 11/20 at {entry}{f' x{n[0]}' if n else ''} exit Wed session, Fri close at the latest", f"lotto close {out}")
        return self.wallet()

    def check(self, trades, balance, limit, pulled=False, over=""):
        w = self.play(*trades)
        self.assertEqual((w["balance"], w["limit"], w["pulled"], w["over"]), (balance, limit, pulled, over))

    def test_start(self):
        w = self.wallet()
        self.assertEqual((w["balance"], w["limit"], w["over"]), (700, 200, ""))

    def test_growth_reset_and_the_700_out(self):
        self.check([(2, 5)], 1000, 350)                         # +300: 200 + 150
        self.check([(1.75, 0, 2)], 650, 200)                    # -350: back to 200
        self.check([(2, 4)], 850, 275)                          # +200, net +150: 200 + 75
        self.check([(2.75, 8.75)], 750, 575, True)              # +600: 1450, the 700 comes out
        self.check([(5.75, 0)], 175, 175, True)                 # -575: the base is capped by what is left
        self.check([(1.75, 0)], 0, 0, True, "less than 100 is left")

    def test_the_700_comes_out_once_and_no_ticket_after_the_end(self):
        self.check([(2, 9), (5.5, 15)], 1650, 1025, True)
        self.check([(10, 0)], 650, 200, True)
        self.check([(2, 0)] * 3, 50, 0, True, "less than 100 is left")
        self.no("lotto NVDA put 1P 1/1 at 0.10 exit any time", "No refills")

    def test_three_total_losses_leave_one_ticket_of_100(self):
        self.check([(2, 0)] * 3, 100, 100)
        self.check([(1, 0)], 0, 0, False, "less than 100 is left")

    def test_edges(self):
        for trade, want in [((2, 9), (700, 550, True, "")), ((2, 8.99), (1399, 549.5, False, "")), ((2, 45), (5000, 0, False, "the goal was reached")),
                            ((2, 44.99), (4299, 2349.5, True, "")), ((2, 2), (700, 200, False, ""))]:
            siglog.LOG = siglog.LOG.with_name(f"{trade[1]}.jsonl")
            self.check([trade], *want)

    def test_alerts(self):
        self.assertIn("*** 1400 REACHED. Take the original 700 out now", self.say("lotto AMD call 500C 1/8 at 2 exit Fri", "lotto close 9"))
        self.assertIn("*** 5000 REACHED. The game is closed", self.say("lotto AMD call 500C 1/8 at 5.5 exit Fri", "lotto close 50"))
        siglog.LOG = siglog.LOG.with_name("b.jsonl")
        self.play((2, 0), (2, 0), (2, 0.5))
        self.assertIn("*** UNDER 100: 50.00 left", self.say("lotto AMD call 500C 1/8 at 1.5 exit Fri", "lotto close 0.5"))

    def test_ticket_rules(self):
        self.no("lotto NVDA put 145P 11/20 at 1.78", "No exit window")
        self.no("lotto NVDA put 145P 11/20 at 4.28 exit Wed", "costs 428.00. This ticket may cost 200.00 at most")
        self.no("lotto NVDA put 145P 11/20 at 1 x3 exit Wed", "so 2 contract(s)")
        self.no("lotto close 3", "No ticket is open")
        self.assertIn("4 contract(s), 200.00 at risk", self.say("lotto NVDA put 145P 11/20 at 0.5 exit Wed"))
        self.no("lotto AMD call 500C 1/8 at 1 exit Fri", "T1 is still open")
        self.assertIn("WARNING: 8.00 over the ticket limit", self.say("lotto fill 0.52"))
        self.no("lotto fill 0.5", "already in the log")
        self.say("lotto close 1.02")
        self.assertEqual(self.wallet()["balance"], 900)         # from the real fill, not from the plan

    def test_size_never_rises_after_a_loss(self):
        rnd = random.Random(1)
        for _ in range(3000):
            tickets, before = [], siglog.BASE
            for _ in itertools.count():
                n, entry = rnd.randint(1, 4), rnd.randint(5, 900) / 100
                if entry * 100 * n > before:
                    continue
                out = 0 if rnd.random() < 0.4 else rnd.randint(0, 3000) / 100
                tickets.append({"premium": entry, "contracts": n, "out": out})
                w = siglog.wallet(tickets)
                if out <= entry:
                    self.assertLessEqual(w["limit"], min(before, 200) if before <= 200 else 200)
                self.assertLessEqual(w["limit"], w["balance"])
                before = w["limit"]
                if w["over"] or len(tickets) > 30 or before < 5:
                    break


class OpenPrompt(Case):
    """The prompt does not parse old lines again. It must still see exactly what is in the file."""
    def setUp(self):
        super().setUp()
        self.say("spy l 727.64 a sr sc +m bounced", "qqq s 520 r", "1 +25")

    def fresh(self):
        """Read by the open prompt, then by one that has just started: same rows, same warnings."""
        def once():
            with contextlib.redirect_stdout(io.StringIO()) as out:
                return siglog.read(), out.getvalue()
        kept = once()
        with mock.patch.dict(siglog.SEEN, data=b"", rows=[], bad=[], next=1):
            new = once()
        self.assertEqual(kept, new)
        return kept

    def test_old_lines_are_not_parsed_again(self):
        self.fresh()
        with mock.patch.object(siglog.json, "loads", side_effect=AssertionError("parsed again")):
            self.say("list")

    def test_line_added_by_another_program(self):
        other = siglog.LOG.read_bytes().splitlines(True)[1].replace(b"QQQ", b"AMD").replace(b'"id": 2', b'"id": 3')
        with open(siglog.LOG, "ab") as f:
            f.write(other)
        self.assertEqual(len(self.fresh()[0]), 4)
        self.assertIn("#4  TSLA", self.say("tsla l 400 a"))
        self.fresh()

    def test_same_size_edit_with_the_old_time(self):
        self.fresh()
        st = os.stat(siglog.LOG)
        siglog.LOG.write_bytes(siglog.LOG.read_bytes().replace(b"SPY", b"XYZ"))
        os.utime(siglog.LOG, ns=(st.st_atime_ns, st.st_mtime_ns))
        self.assertEqual(self.fresh()[0][0]["symbol"], "XYZ")

    def test_cut_short_then_repaired(self):
        siglog.LOG.write_bytes(siglog.LOG.read_bytes()[:-9])
        for _ in range(2):
            rows, warning = self.fresh()
            self.assertEqual((len(rows), warning), (2, "WARNING: line 3 of log.jsonl cannot be read and was left out.\n"))
        with contextlib.redirect_stdout(io.StringIO()):
            self.say("2 stop")
        rows, warning = self.fresh()
        self.assertEqual((len(rows), warning.count("line 3 of")), (3, 1))

    def test_replaced_deleted_and_new_line_ends(self):
        whole = siglog.LOG.read_bytes()
        new = siglog.LOG.with_name("new")
        new.write_bytes(whole.splitlines(True)[1])
        os.replace(new, siglog.LOG)
        self.assertEqual(len(self.fresh()[0]), 1)
        siglog.LOG.write_bytes(whole.replace(b"\n", b"\r\n") + b"junk\r\n")
        self.assertIn("line 4 of", self.fresh()[1])
        siglog.LOG.unlink()
        self.assertEqual(self.fresh(), ([], ""))
        self.assertIn("#1  AMD", self.say("amd l 100 a"))

    def test_failed_write(self):
        class Full:
            """A disk that takes half of the line and is then full."""
            def __init__(self, f): self.f = f
            def __enter__(self): return self
            def __exit__(self, *_): self.f.close()
            def __getattr__(self, name): return getattr(self.f, name)
            def write(self, data):
                self.f.write(data[:len(data) // 2])
                self.f.flush()
                raise OSError("disk full")
        real = open
        with mock.patch.object(siglog, "open", lambda *a: Full(real(*a)), create=True), self.assertRaises(OSError):
            siglog.handle("amd l 100 a", NOW)
        rows, warning = self.fresh()
        self.assertEqual((len(rows), "line 4 of" in warning), (3, True))
        with mock.patch.object(siglog.os, "fsync", side_effect=OSError("disk gone")), contextlib.redirect_stdout(io.StringIO()), self.assertRaises(OSError):
            siglog.handle("amd l 100 a", NOW)
        self.assertEqual(len(self.fresh()[0]), 4)           # it did reach the file, so it counts


if __name__ == "__main__":
    unittest.main()

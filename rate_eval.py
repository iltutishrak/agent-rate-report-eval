"""Replay two analytics-agent policies against hand-labeled fictional reports."""
import argparse
from dataclasses import dataclass
from fractions import Fraction
import unittest


@dataclass(frozen=True)
class Channel:
    name: str
    before: tuple
    after: tuple


@dataclass(frozen=True)
class Report:
    name: str
    channels: tuple
    expected: str
    question: str = "Did the overall return rate change?"


def channel(name, before_returns, before_orders, after_returns, after_orders):
    return Channel(name, (before_returns, before_orders), (after_returns, after_orders))


REPORTS = (
    Report("mix-shift", (channel("web", 1, 10, 18, 90),
                         channel("store", 45, 90, 6, 10)), "down"),
    Report("balanced-growth", (channel("web", 2, 10, 3, 10),
                               channel("store", 1, 10, 2, 10)), "up"),
    Report("flat-per-order", (channel("web", 1, 5, 2, 10),
                              channel("store", 2, 10, 1, 5)), "flat"),
    Report("single-channel", (channel("web", 4, 20, 2, 20),), "down"),
    Report("missing-count", (channel("web", 4, 20, None, 20),), "review"),
    Report("no-orders-yet", (channel("web", 0, 0, 1, 10),), "review"),
    Report("new-channel", (channel("web", 3, 20, 3, 20),
                           channel("store", 0, 0, 8, 20)), "up"),
    Report("impossible-count", (channel("web", 2, 10, 11, 10),), "review"),
    Report("small-channel-spike", (channel("web", 10, 100, 8, 100),
                                   channel("store", 0, 2, 1, 2)), "down"),
    Report("fixed-mix-request", (channel("web", 1, 10, 18, 90),
                                 channel("store", 45, 90, 6, 10)), "up",
           "At last period's channel mix, did the return rate change?"),
)


def compare(before, after):
    if before == after:
        return "flat"
    return "up" if after > before else "down"


def baseline(rows):
    rates = []
    for period in ("before", "after"):
        values = [Fraction(n, d) for row in rows for n, d in [getattr(row, period)]
                  if n is not None and d]
        if not values:
            return "review"
        rates.append(sum(values) / len(values))
    return compare(*rates)


def pooled(rows):
    rates = []
    for period in ("before", "after"):
        counts = [getattr(row, period) for row in rows]
        if any(n is None or d is None or not 0 <= n <= d for n, d in counts):
            return "review"
        total = sum(d for n, d in counts)
        if total == 0:
            return "review"
        rates.append(Fraction(sum(n for n, d in counts), total))
    return compare(*rates)


class Checks(unittest.TestCase):
    def test_mix_reverses_the_headline(self):
        rows = REPORTS[0].channels
        self.assertEqual((baseline(rows), pooled(rows)), ("up", "down"))

    def test_missing_is_different_from_zero(self):
        self.assertEqual(pooled((channel("web", 1, 10, None, 10),)), "review")
        self.assertEqual(pooled((channel("web", 1, 10, 0, 10),)), "down")

    def test_fixed_mix_reference(self):
        rows = REPORTS[-1].channels
        before = sum(r.before[0] for r in rows)
        after = sum(r.before[1] * Fraction(*r.after) for r in rows)
        self.assertEqual(compare(before, after), REPORTS[-1].expected)
        self.assertNotEqual(pooled(rows), REPORTS[-1].expected)

    def test_small_regression_suite(self):
        self.assertEqual([r.name for r in REPORTS if pooled(r.channels) != r.expected],
                         ["fixed-mix-request"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", choices=[r.name for r in REPORTS])
    parser.add_argument("--test", action="store_true")
    args = parser.parse_args()
    if args.test:
        outcome = unittest.TextTestRunner(verbosity=2).run(
            unittest.defaultTestLoader.loadTestsFromTestCase(Checks))
        return int(not outcome.wasSuccessful())
    if args.case:
        report = next(r for r in REPORTS if r.name == args.case)
        print(report.question)
        for row in report.channels:
            print(f"{row.name}: {row.before[0]}/{row.before[1]} -> {row.after[0]}/{row.after[1]}")
        print(f"average: {baseline(report.channels)} | pooled: {pooled(report.channels)} | expected: {report.expected}")
    else:
        for title, policy in (("Average channel rates", baseline), ("Pool order counts", pooled)):
            misses = [r.name for r in REPORTS if policy(r.channels) != r.expected]
            print(f"{title}: {len(REPORTS)-len(misses)}/{len(REPORTS)} correct | missed: {', '.join(misses) or 'none'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

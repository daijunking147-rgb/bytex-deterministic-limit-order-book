"""Tests for the Bytex trading engine. Run: python3 -m unittest -v"""
import unittest
from decimal import Decimal

from engine import D, Engine, Order, FEE_ACCOUNT


def fresh():
    eng = Engine()
    eng.open_account("alice", cash="10000")
    eng.open_account("bob", cash="5000", positions={"ACME": 100})
    eng.open_account("carol", cash="5000", positions={"ACME": 50})
    return eng


class MatchingTests(unittest.TestCase):
    def test_price_time_priority_and_partial_fill(self):
        eng = fresh()
        eng.submit(Order("s1", "bob", "ACME", "sell", 40, D("10.00")))
        eng.submit(Order("s2", "carol", "ACME", "sell", 30, D("10.05")))
        result = eng.submit(Order("b1", "alice", "ACME", "buy", 50, D("10.10")))
        self.assertEqual(result["status"], "filled")
        self.assertEqual([(str(t.price), t.qty) for t in result["fills"]],
                         [("10.00", 40), ("10.05", 10)])  # cheapest first
        self.assertEqual(eng.depth("ACME")["asks"], [("10.05", 20)])

    def test_time_priority_same_price(self):
        eng = fresh()
        eng.submit(Order("s1", "bob", "ACME", "sell", 10, D("10.00")))
        eng.submit(Order("s2", "carol", "ACME", "sell", 10, D("10.00")))
        result = eng.submit(Order("b1", "alice", "ACME", "buy", 10, D("10.00")))
        self.assertEqual(result["fills"][0].seller, "bob")  # earlier first

    def test_trade_price_is_resting_price(self):
        eng = fresh()
        eng.submit(Order("s1", "bob", "ACME", "sell", 10, D("10.00")))
        result = eng.submit(Order("b1", "alice", "ACME", "buy", 10, D("11.00")))
        self.assertEqual(result["fills"][0].price, D("10.00"))  # improvement

    def test_no_cross_rests_on_book(self):
        eng = fresh()
        eng.submit(Order("s1", "bob", "ACME", "sell", 10, D("10.00")))
        result = eng.submit(Order("b1", "alice", "ACME", "buy", 10, D("9.00")))
        self.assertEqual((result["status"], result["fills"]), ("open", []))
        self.assertEqual(eng.depth("ACME")["bids"], [("9.00", 10)])

    def test_market_order_ioc_remainder_cancelled(self):
        eng = fresh()
        eng.submit(Order("s1", "bob", "ACME", "sell", 10, D("10.00")))
        result = eng.submit(Order("b1", "alice", "ACME", "buy", 25))
        self.assertEqual((result["status"], result["remaining"]),
                         ("cancelled", 15))
        self.assertEqual(eng.accounts["alice"].position("ACME"), 10)

    def test_market_buy_limited_by_cash(self):
        eng = Engine()
        eng.open_account("poor", cash="105")
        eng.open_account("bob", cash="0", positions={"ACME": 100})
        eng.submit(Order("s1", "bob", "ACME", "sell", 100, D("10.00")))
        result = eng.submit(Order("b1", "poor", "ACME", "buy", 100))
        filled = sum(t.qty for t in result["fills"])
        self.assertEqual(filled, 10)  # 10*10*(1+fee) <= 105 < 11*10
        self.assertGreaterEqual(eng.accounts["poor"].cash, 0)

    def test_self_trade_prevention(self):
        eng = fresh()
        eng.submit(Order("s1", "bob", "ACME", "sell", 10, D("10.00")))
        result = eng.submit(Order("b1", "bob", "ACME", "buy", 10, D("10.00")))
        self.assertEqual(result["fills"], [])
        self.assertEqual(eng.trades, [])

    def test_cancel(self):
        eng = fresh()
        eng.submit(Order("s1", "bob", "ACME", "sell", 10, D("10.00")))
        self.assertFalse(eng.cancel("s1", "alice"))   # not the owner
        self.assertTrue(eng.cancel("s1", "bob"))
        self.assertFalse(eng.cancel("s1", "bob"))     # already cancelled
        self.assertEqual(eng.depth("ACME")["asks"], [])


class RiskTests(unittest.TestCase):
    def test_rejections(self):
        eng = fresh()
        cases = [
            (Order("x1", "alice", "ACME", "buy", 0, D("10")), "bad_qty"),
            (Order("x2", "alice", "ACME", "buy", 10**9, D("10")), "qty_over_max"),
            (Order("x3", "alice", "ACME", "buy", 10, D("10.005")), "off_tick"),
            (Order("x4", "alice", "ACME", "buy", 10, D("-1")), "bad_price"),
            (Order("x5", "ghost", "ACME", "buy", 10, D("10")), "unknown_account"),
            (Order("x6", "alice", "ACME", "hold", 10, D("10")), "bad_side"),
            (Order("x7", "alice", "ACME", "sell", 10, D("10")),
             "insufficient_position"),
            (Order("x8", "alice", "ACME", "buy", 5000, D("10")),
             "insufficient_cash"),
        ]
        for order, reason in cases:
            result = eng.submit(order)
            self.assertEqual((result["status"], result["reason"]),
                             ("rejected", reason), order.order_id)
        self.assertEqual(eng.trades, [])

    def test_duplicate_order_id_rejected(self):
        eng = fresh()
        eng.submit(Order("s1", "bob", "ACME", "sell", 10, D("10.00")))
        result = eng.submit(Order("s1", "bob", "ACME", "sell", 10, D("10.00")))
        self.assertEqual(result["reason"], "duplicate_order_id")

    def test_price_collar(self):
        eng = fresh()
        eng.submit(Order("s1", "bob", "ACME", "sell", 10, D("10.00")))
        eng.submit(Order("b1", "alice", "ACME", "buy", 10, D("10.00")))
        result = eng.submit(Order("s2", "bob", "ACME", "sell", 10, D("13.00")))
        self.assertEqual(result["reason"], "price_collar")  # +30% > 20%

    def test_resting_orders_commit_balance(self):
        eng = fresh()
        # bob has 100 ACME: two resting sells of 60 cannot both stand.
        self.assertEqual(
            eng.submit(Order("s1", "bob", "ACME", "sell", 60, D("10")))["status"],
            "open")
        self.assertEqual(
            eng.submit(Order("s2", "bob", "ACME", "sell", 60, D("10")))["reason"],
            "insufficient_position")
        # alice has 10000: resting buy 900x10 commits ~9000.
        self.assertEqual(
            eng.submit(Order("b1", "alice", "ACME", "buy", 900, D("9.00")))["status"],
            "open")
        self.assertEqual(
            eng.submit(Order("b2", "alice", "ACME", "buy", 300, D("9.00")))["reason"],
            "insufficient_cash")

    def test_float_money_rejected(self):
        with self.assertRaises(ValueError):
            D(10.5)


class LedgerTests(unittest.TestCase):
    def test_cash_conserved_and_fees_collected(self):
        eng = fresh()
        before = eng.total_cash()
        eng.submit(Order("s1", "bob", "ACME", "sell", 40, D("10.00")))
        eng.submit(Order("s2", "carol", "ACME", "sell", 30, D("10.05")))
        eng.submit(Order("b1", "alice", "ACME", "buy", 50, D("10.10")))
        self.assertEqual(eng.total_cash(), before)
        self.assertGreater(eng.accounts[FEE_ACCOUNT].cash, 0)
        # Positions conserved too (150 shares before and after).
        total = sum(a.position("ACME") for a in eng.accounts.values())
        self.assertEqual(total, 150)

    def test_exact_decimal_accounting(self):
        eng = Engine(maker_fee_bps=0, taker_fee_bps=0)
        eng.open_account("a", cash="100")
        eng.open_account("b", cash="0", positions={"X": 3})
        eng.submit(Order("s", "b", "X", "sell", 3, D("33.33")))
        eng.submit(Order("t", "a", "X", "buy", 3, D("33.33")))
        self.assertEqual(eng.accounts["a"].cash, Decimal("0.01"))
        self.assertEqual(eng.accounts["b"].cash, Decimal("99.99"))

    def test_deterministic_replay(self):
        def run():
            eng = fresh()
            eng.submit(Order("s1", "bob", "ACME", "sell", 40, D("10.00")))
            eng.submit(Order("b1", "alice", "ACME", "buy", 25, D("10.00")))
            return eng.snapshot()
        self.assertEqual(run(), run())


if __name__ == "__main__":
    unittest.main()

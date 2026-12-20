import unittest
import time
from unittest.mock import patch
from server import validate_quote, validate_book, validate_trade, ValidationError

NOW = int(time.time() * 1000)

class GatewayValidationTests(unittest.TestCase):
    def setUp(self):
        clock=patch("server.time.time",return_value=NOW/1000)
        clock.start()
        self.addCleanup(clock.stop)

    def quote(self, **changes):
        value = {"symbol":"THYAO", "status":"LIVE", "last":300.0, "bid":299.9,
                 "ask":300.0, "volume":100000, "exchange_ts_ms":NOW,
                 "received_ts_ms":NOW, "source":"Matriks"}
        value.update(changes)
        return value

    def test_live_quote_accepted(self):
        self.assertEqual(validate_quote(self.quote())["symbol"], "THYAO")

    def test_delayed_quote_rejected(self):
        with self.assertRaises(ValidationError): validate_quote(self.quote(status="DELAYED"))

    def test_stale_quote_rejected(self):
        with self.assertRaises(ValidationError): validate_quote(self.quote(exchange_ts_ms=NOW-5000))

    def test_future_quote_rejected(self):
        with self.assertRaises(ValidationError): validate_quote(self.quote(exchange_ts_ms=NOW+10000))

    def test_crossed_quote_rejected(self):
        with self.assertRaises(ValidationError): validate_quote(self.quote(bid=301, ask=300))

    def test_invalid_price_rejected(self):
        with self.assertRaises(ValidationError): validate_quote(self.quote(last=0))

    def test_25_level_book_accepted(self):
        bids = [{"price": 299-i*.1, "quantity": 100+i} for i in range(25)]
        asks = [{"price": 300+i*.1, "quantity": 100+i} for i in range(25)]
        book = {"symbol":"THYAO", "status":"LIVE", "bids":bids, "asks":asks,
                "exchange_ts_ms":NOW, "received_ts_ms":NOW}
        self.assertEqual(len(validate_book(book)["bids"]), 25)

    def test_insufficient_depth_rejected(self):
        book = {"symbol":"THYAO", "status":"LIVE", "bids":[{"price":299,"quantity":1}],
                "asks":[{"price":300,"quantity":1}], "exchange_ts_ms":NOW, "received_ts_ms":NOW}
        with self.assertRaises(ValidationError): validate_book(book)

    def test_unknown_trade_side_preserved(self):
        trade = {"symbol":"THYAO", "status":"LIVE", "price":300, "quantity":5,
                 "aggressor_side":"UNKNOWN", "exchange_ts_ms":NOW, "received_ts_ms":NOW}
        self.assertEqual(validate_trade(trade)["aggressor_side"], "UNKNOWN")

    def test_invalid_symbol_rejected(self):
        with self.assertRaises(ValidationError): validate_quote(self.quote(symbol="NOT A SYMBOL"))

if __name__ == "__main__":
    unittest.main(verbosity=2)

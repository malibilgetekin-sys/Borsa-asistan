package com.kisiselborsa.asistani;

import java.util.ArrayList;
import java.util.Collections;
import java.util.List;
import java.util.Locale;

/**
 * Provider-neutral contract for licensed BIST market data.
 * This class validates data supplied by an adapter; it does not connect to a vendor.
 */
public final class MarketDataContract {
    private MarketDataContract() {}

    public enum Status { LIVE, DELAYED, STALE, UNAVAILABLE }
    public enum AggressorSide { BUY, SELL, UNKNOWN }

    public static final class Quote {
        public final String symbol;
        public final double lastPrice;
        public final double bestBid;
        public final double bestAsk;
        public final double dayVolume;
        public final long exchangeTimeMillis;
        public final Status status;

        public Quote(String symbol, double lastPrice, double bestBid, double bestAsk,
                     double dayVolume, long exchangeTimeMillis, Status status) {
            this.symbol = normalizeSymbol(symbol);
            this.lastPrice = lastPrice;
            this.bestBid = bestBid;
            this.bestAsk = bestAsk;
            this.dayVolume = dayVolume;
            this.exchangeTimeMillis = exchangeTimeMillis;
            this.status = status == null ? Status.UNAVAILABLE : status;
        }
    }

    public static final class DepthLevel {
        public final int level;
        public final double price;
        public final double quantity;
        public DepthLevel(int level, double price, double quantity) {
            this.level = level; this.price = price; this.quantity = quantity;
        }
    }

    public static final class OrderBook {
        public final String symbol;
        public final List<DepthLevel> bids;
        public final List<DepthLevel> asks;
        public final long exchangeTimeMillis;
        public final Status status;
        public OrderBook(String symbol, List<DepthLevel> bids, List<DepthLevel> asks,
                         long exchangeTimeMillis, Status status) {
            this.symbol = normalizeSymbol(symbol);
            this.bids = immutableCopy(bids);
            this.asks = immutableCopy(asks);
            this.exchangeTimeMillis = exchangeTimeMillis;
            this.status = status == null ? Status.UNAVAILABLE : status;
        }
    }

    public static final class TradePrint {
        public final String symbol;
        public final double price;
        public final double quantity;
        public final long exchangeTimeMillis;
        public final AggressorSide aggressorSide;
        public TradePrint(String symbol, double price, double quantity, long exchangeTimeMillis,
                          AggressorSide aggressorSide) {
            this.symbol = normalizeSymbol(symbol);
            this.price = price; this.quantity = quantity; this.exchangeTimeMillis = exchangeTimeMillis;
            this.aggressorSide = aggressorSide == null ? AggressorSide.UNKNOWN : aggressorSide;
        }
    }

    public static String normalizeSymbol(String symbol) {
        if (symbol == null) throw new IllegalArgumentException("symbol is null");
        String s = symbol.trim().toUpperCase(Locale.ROOT);
        if (!s.matches("[A-Z0-9.]{3,12}")) throw new IllegalArgumentException("invalid symbol");
        return s;
    }

    public static boolean validQuote(Quote q, long nowMillis, long maxAgeMillis) {
        if (q == null || q.status != Status.LIVE || q.exchangeTimeMillis <= 0 || maxAgeMillis < 0) return false;
        if (!positiveFinite(q.lastPrice) || !nonNegativeFinite(q.dayVolume)) return false;
        if (q.bestBid != 0 && !positiveFinite(q.bestBid)) return false;
        if (q.bestAsk != 0 && !positiveFinite(q.bestAsk)) return false;
        if (q.bestBid > 0 && q.bestAsk > 0 && q.bestBid > q.bestAsk) return false;
        return fresh(q.exchangeTimeMillis, nowMillis, maxAgeMillis);
    }

    public static boolean validOrderBook(OrderBook book, long nowMillis, long maxAgeMillis, int requiredDepth) {
        if (book == null || book.status != Status.LIVE || requiredDepth < 1 ||
                book.exchangeTimeMillis <= 0 || !fresh(book.exchangeTimeMillis, nowMillis, maxAgeMillis)) return false;
        if (book.bids.size() < requiredDepth || book.asks.size() < requiredDepth) return false;
        double previousBid = Double.POSITIVE_INFINITY;
        double previousAsk = 0;
        for (int i = 0; i < requiredDepth; i++) {
            DepthLevel bid = book.bids.get(i), ask = book.asks.get(i);
            if (bid == null || ask == null || bid.level != i + 1 || ask.level != i + 1 ||
                    !positiveFinite(bid.price) || !positiveFinite(ask.price) ||
                    !positiveFinite(bid.quantity) || !positiveFinite(ask.quantity)) return false;
            if (bid.price > previousBid || ask.price < previousAsk) return false;
            previousBid = bid.price; previousAsk = ask.price;
        }
        return book.bids.get(0).price <= book.asks.get(0).price;
    }

    public static boolean validTrade(TradePrint trade, long nowMillis, long maxAgeMillis) {
        return trade != null && positiveFinite(trade.price) && positiveFinite(trade.quantity) &&
                trade.aggressorSide != null && trade.exchangeTimeMillis > 0 &&
                fresh(trade.exchangeTimeMillis, nowMillis, maxAgeMillis);
    }

    private static boolean fresh(long timestamp, long now, long maxAge) {
        return timestamp <= now && now - timestamp <= maxAge;
    }
    private static boolean positiveFinite(double x) { return Numbers.finite(x) && x > 0; }
    private static boolean nonNegativeFinite(double x) { return Numbers.finite(x) && x >= 0; }
    private static List<DepthLevel> immutableCopy(List<DepthLevel> source) {
        if (source == null) return Collections.emptyList();
        return Collections.unmodifiableList(new ArrayList<>(source));
    }
}

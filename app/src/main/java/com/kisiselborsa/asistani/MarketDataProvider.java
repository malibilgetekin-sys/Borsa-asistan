package com.kisiselborsa.asistani;

import java.io.Closeable;
import java.io.IOException;
import java.util.List;

/** Adapter boundary for a licensed market-data vendor. No vendor protocol is assumed here. */
public interface MarketDataProvider extends Closeable {
    String providerName();
    boolean isConnected();
    MarketDataContract.Quote getQuote(String symbol) throws IOException;
    MarketDataContract.OrderBook getOrderBook(String symbol, int depth) throws IOException;
    List<MarketDataContract.TradePrint> getRecentTrades(String symbol, int limit) throws IOException;
    void subscribe(String symbol, Listener listener) throws IOException;
    void unsubscribe(String symbol) throws IOException;

    interface Listener {
        void onQuote(MarketDataContract.Quote quote);
        void onOrderBook(MarketDataContract.OrderBook orderBook);
        void onTrade(MarketDataContract.TradePrint trade);
        void onProviderError(String message, boolean retryable);
    }

    @Override void close() throws IOException;
}

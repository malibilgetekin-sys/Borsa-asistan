package com.kisiselborsa.asistani;

import java.text.SimpleDateFormat;
import java.util.Date;
import java.util.Locale;
import java.util.TimeZone;

/** Guards daily indicators from using the still-forming Istanbul trading-day candle. */
public final class MarketDataRules {
    private MarketDataRules() {}

    public static boolean isCompletedDailyCandle(long candleEpochSeconds, long nowEpochMillis) {
        SimpleDateFormat day = new SimpleDateFormat("yyyyMMdd", Locale.US);
        day.setTimeZone(TimeZone.getTimeZone("Europe/Istanbul"));
        String candleDay = day.format(new Date(candleEpochSeconds * 1000L));
        String today = day.format(new Date(nowEpochMillis));
        return candleDay.compareTo(today) < 0;
    }

    /** Rejects stale provider history rather than presenting an old close as a current quote. */
    public static boolean isFreshCompletedDailyCandle(long candleEpochSeconds, long nowEpochMillis) {
        long ageMillis = nowEpochMillis - candleEpochSeconds * 1000L;
        long maxAgeMillis = 10L * 24L * 60L * 60L * 1000L;
        return ageMillis >= 0L && ageMillis <= maxAgeMillis
                && isCompletedDailyCandle(candleEpochSeconds, nowEpochMillis);
    }
}

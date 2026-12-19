package com.kisiselborsa.asistani;

import java.text.SimpleDateFormat;
import java.util.Date;
import java.util.Calendar;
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
        // Without an exchange calendar a holiday gap is unavailable, never an assumed session.
        if(candleEpochSeconds<=0 || candleEpochSeconds>=nowEpochMillis/1000) return false;
        Calendar expected=Calendar.getInstance(TimeZone.getTimeZone("Europe/Istanbul"),Locale.US);
        expected.setTimeInMillis(nowEpochMillis);
        do {
            expected.add(Calendar.DATE,-1);
        } while(expected.get(Calendar.DAY_OF_WEEK)==Calendar.SUNDAY ||
                expected.get(Calendar.DAY_OF_WEEK)==Calendar.SATURDAY);
        Calendar bar=(Calendar)expected.clone();
        bar.setTimeInMillis(candleEpochSeconds*1000);
        return expected.get(Calendar.YEAR)==bar.get(Calendar.YEAR) &&
                expected.get(Calendar.DAY_OF_YEAR)==bar.get(Calendar.DAY_OF_YEAR);
    }
}

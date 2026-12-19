import com.kisiselborsa.asistani.MarketDataRules;
import java.util.Calendar;
import java.util.TimeZone;

public class MarketDataRulesTest {
  static void check(String name, boolean ok) {
    System.out.println((ok ? "PASS " : "FAIL ") + name);
    if (!ok) throw new AssertionError(name);
  }
  static long at(int year, int month, int day, int hour, int minute) {
    Calendar c=Calendar.getInstance(TimeZone.getTimeZone("Europe/Istanbul"));
    c.clear(); c.set(year,month-1,day,hour,minute,0); return c.getTimeInMillis();
  }
  public static void main(String[] args) {
    long now=at(2026,12,21,11,0);
    check("previous Istanbul day is completed", MarketDataRules.isCompletedDailyCandle(at(2026,12,18,17,0)/1000,now));
    check("same Istanbul day is still forming", !MarketDataRules.isCompletedDailyCandle(at(2026,12,21,10,0)/1000,now));
    check("future dated candle is rejected", !MarketDataRules.isCompletedDailyCandle(at(2026,12,22,10,0)/1000,now));
    check("Istanbul midnight boundary is respected", !MarketDataRules.isCompletedDailyCandle(at(2026,12,21,0,5)/1000,at(2026,12,21,0,10)));
    check("weekend candle rejected", !MarketDataRules.isFreshCompletedDailyCandle(at(2026,12,20,17,0)/1000,now));
    check("missing weekday rejected", !MarketDataRules.isFreshCompletedDailyCandle(at(2026,12,17,17,0)/1000,now));
    check("epoch overflow rejected", !MarketDataRules.isFreshCompletedDailyCandle(Long.MAX_VALUE,now));
    check("recent completed candle is accepted", MarketDataRules.isFreshCompletedDailyCandle(at(2026,12,18,17,0)/1000,now));
    check("stale candle older than ten days is rejected", !MarketDataRules.isFreshCompletedDailyCandle(at(2026,12,1,17,0)/1000,now));
    check("future candle is rejected by freshness check", !MarketDataRules.isFreshCompletedDailyCandle(at(2026,12,22,10,0)/1000,now));
  }
}

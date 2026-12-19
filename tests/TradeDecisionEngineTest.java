import com.kisiselborsa.asistani.TradeDecisionEngine;

public class TradeDecisionEngineTest {
  static void check(String name, boolean ok) {
    System.out.println((ok ? "PASS " : "FAIL ") + name);
    if (!ok) throw new AssertionError(name);
  }
  static TradeDecisionEngine.Input good() {
    TradeDecisionEngine.Input x=new TradeDecisionEngine.Input();
    x.price=100; x.sma20=98; x.sma50=95; x.rsi14=58;
    x.macd=2; x.macdSignal=1; x.atr14=2;
    x.averageDailyTurnoverTl=50_000_000; x.spreadPercent=0.2;
    x.currentVolume=200_000; x.averageVolume20=100_000;
    x.resistance=99; x.quoteAgeMinutes=3;
    x.verified=true; x.sameSession=true;
    return x;
  }
  public static void main(String[] args) {
    TradeDecisionEngine.Config c=new TradeDecisionEngine.Config();
    TradeDecisionEngine.Result r=TradeDecisionEngine.evaluate(good(),c);
    check("strong aligned setup qualifies as paper candidate",r.eligible && r.score==100);
    check("stop and target are ATR-derived",r.stop==97.0 && r.target==105.0);
    check("risk reward is calculated",Math.abs(r.riskReward-(5.0/3.0))<1e-9);
    check("position size respects risk and allocation caps",r.suggestedLots==333);
    TradeDecisionEngine.Input x=good(); x.verified=false;
    check("unverified price is rejected",!TradeDecisionEngine.evaluate(x,c).eligible);
    x=good(); x.quoteAgeMinutes=21;
    check("stale quote is rejected",!TradeDecisionEngine.evaluate(x,c).eligible);
    x=good(); x.averageDailyTurnoverTl=1_000_000;
    check("illiquid stock is rejected",!TradeDecisionEngine.evaluate(x,c).eligible);
    x=good(); x.spreadPercent=1.2;
    check("wide spread is rejected",!TradeDecisionEngine.evaluate(x,c).eligible);
    x=good(); x.tradingHalted=true;
    check("halted stock is rejected",!TradeDecisionEngine.evaluate(x,c).eligible);
    x=good(); x.limitLocked=true;
    check("limit-locked stock is rejected",!TradeDecisionEngine.evaluate(x,c).eligible);
    x=good(); x.sameSession=false;
    check("mixed timestamp data is rejected",!TradeDecisionEngine.evaluate(x,c).eligible);
    x=good(); x.currentVolume=100_000; x.price=97; x.sma20=98;
    x.macd=0; x.macdSignal=1; x.resistance=99;
    check("weak setup does not qualify",!TradeDecisionEngine.evaluate(x,c).eligible);
    x=good(); x.atr14=100;
    check("invalid ATR stop is rejected",!TradeDecisionEngine.evaluate(x,c).eligible);
    x=good(); x.rsi14=Double.NaN;
    check("NaN indicator is rejected",!TradeDecisionEngine.evaluate(x,c).eligible);
    x=good(); TradeDecisionEngine.Config badConfig=new TradeDecisionEngine.Config(); badConfig.riskBudgetTl=-1;
    check("invalid risk configuration is rejected",!TradeDecisionEngine.evaluate(x,badConfig).eligible);
    x=good(); x.currentVolume=-10;
    check("negative volume is rejected",!TradeDecisionEngine.evaluate(x,c).eligible);
  }
}

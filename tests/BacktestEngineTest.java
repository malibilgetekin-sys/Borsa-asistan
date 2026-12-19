import java.util.Arrays;
import java.util.List;
import com.kisiselborsa.asistani.BacktestEngine;

public class BacktestEngineTest {
  static void check(String n, boolean ok) { System.out.println((ok?"PASS ":"FAIL ")+n); if(!ok) throw new AssertionError(n); }
  static BacktestEngine.Bar b(long t,double o,double h,double l,double c,boolean s){return new BacktestEngine.Bar(t,o,h,l,c,s);}
  static BacktestEngine.Config cfg(){BacktestEngine.Config c=new BacktestEngine.Config(); c.initialCashTl=100000;c.riskBudgetTl=1000;c.maxPositionValueTl=50000;c.stopPercent=5;c.targetPercent=10;c.commissionPercent=0.1;c.slippagePercent=0;return c;}
  public static void main(String[] args) {
    BacktestEngine.Config c=cfg();
    BacktestEngine.Result r=BacktestEngine.run(Arrays.asList(b(1,100,101,99,100,true),b(2,100,111,99,110,false)),c);
    check("entry occurs next bar and target exits",r.trades.size()==1&&r.trades.get(0).exitReason.equals("Target"));
    check("round-trip commissions reduce net profit",r.trades.get(0).netPnl<r.trades.get(0).grossPnl&&r.totalCosts>0);
    r=BacktestEngine.run(Arrays.asList(b(1,100,101,99,100,true),b(2,100,111,94,105,false)),c);
    check("same-bar stop and target resolves conservatively to stop",r.trades.get(0).exitReason.equals("Stop (same-bar ambiguity)"));
    r=BacktestEngine.run(Arrays.asList(b(1,100,101,99,100,true),b(2,100,102,99,101,false),b(3,90,95,85,92,false)),c);
    check("gap through stop exits at worse open",r.trades.get(0).exitReason.equals("Stop gap")&&r.trades.get(0).exitPrice<95);
    r=BacktestEngine.run(Arrays.asList(b(1,100,101,99,100,true),b(2,100,102,99,101,false),b(3,101,103,100,102,false)),c);
    check("unclosed trade marked at final close",r.trades.get(0).exitReason.equals("Test sonu kapanışı"));
    r=BacktestEngine.run(Arrays.asList(b(1,100,101,99,100,false),b(2,100,102,99,101,false)),c);
    check("no signal means no trade",r.trades.isEmpty()&&r.netPnl==0);
    boolean rejected=false; try { BacktestEngine.run(Arrays.asList(b(2,100,101,99,100,false),b(1,100,102,99,101,false)),c); } catch(IllegalArgumentException e){rejected=true;}
    check("non-monotonic timestamps rejected",rejected);
    rejected=false; try { BacktestEngine.run(Arrays.asList(b(1,100,99,101,100,true),b(2,100,102,99,101,false)),c); } catch(IllegalArgumentException e){rejected=true;}
    check("invalid OHLC rejected",rejected);
    c=cfg();c.commissionPercent=-1;rejected=false;try{BacktestEngine.run(Arrays.asList(b(1,100,101,99,100,false),b(2,100,102,99,101,false)),c);}catch(IllegalArgumentException e){rejected=true;}
    check("negative costs rejected",rejected);
    c=cfg();
    r=BacktestEngine.run(Arrays.asList(b(1,100,101,99,100,true),b(2,100,111,99,110,false),
        b(3,100,101,99,100,true),b(4,100,102,94,95,false)),c);
    check("profit factor is calculated from net trade results",r.profitFactor>0&&Double.isFinite(r.profitFactor));
    check("maximum drawdown is reported",r.maxDrawdownTl>0&&r.maxDrawdownPercent>0);
    check("expectancy is net PnL per trade",Math.abs(r.expectancyTl-r.netPnl/r.trades.size())<0.000001);
    check("consecutive losing trades are tracked",r.maxConsecutiveLosses>=1);
    check("win rate is bounded",r.winRatePercent>=0&&r.winRatePercent<=100);
    c=cfg(); c.stopPercent=30; c.targetPercent=10; c.riskBudgetTl=10000;
    r=BacktestEngine.run(Arrays.asList(b(1,100,101,99,100,true),b(2,100,102,99,100,false),
        b(3,80,85,75,80,false),b(4,100,105,99,101,false),b(5,110,111,109,110,false)),c);
    check("maximum drawdown includes unrealized loss while position is open",r.maxDrawdownTl>5000);
    c=cfg(); c.stopPercent=30; c.targetPercent=50; c.riskBudgetTl=10000;
    r=BacktestEngine.run(Arrays.asList(b(1,100,101,99,100,true),
        b(2,100,110,99,105,false),b(3,105,110,96,108,false),b(4,108,120,107,115,false)),c);
    check("intrabar adverse low contributes to drawdown before later recovery",r.maxDrawdownTl>1000);
    c=cfg(); c.stopPercent=100; rejected=false;
    try { BacktestEngine.run(Arrays.asList(b(1,100,101,99,100,false),b(2,100,102,99,101,false)),c); }
    catch(IllegalArgumentException e){rejected=true;}
    check("stop at or above 100 percent rejected",rejected);
  }
}

import com.kisiselborsa.asistani.*;
import java.util.*;
public class CostStressTest {
    public static void main(String[] args){
        BacktestEngine.Config c=new BacktestEngine.Config();
        c.buyPercent=0.2; c.sellPercent=0.5; c.slippagePercent=0;
        List<BacktestEngine.Bar> bars=Arrays.asList(
            new BacktestEngine.Bar(1,100,101,99,100,true),
            new BacktestEngine.Bar(2,100,107,99,105,false));
        BacktestEngine.Result r=BacktestEngine.run(bars,c);
        assert Math.abs(r.totalCosts-r.trades.get(0).lots*(.20+.53))<1e-6;
        assert BreakoutStudy.score(r).contains("1/1");
        assert BreakoutStudy.describe(r,2,c).contains("0.500%");
        c.slippagePercent=.2;
        assert BacktestEngine.run(bars,c).netPnl<r.netPnl;
        List<Double> prices=new ArrayList<>(Collections.nCopies(24,100.0));
        List<Double> vol=new ArrayList<>(Collections.nCopies(24,1.0));
        prices.set(20,101.0); prices.set(21,105.0); prices.set(23,110.0);
        vol.set(20,2.0); vol.set(23,2.0);
        List<Double> opens=Collections.nCopies(24,100.0);
        String measured=BreakoutStudy.nextSession(opens,prices,prices,vol,c,20);
        assert measured.contains("1/1") && measured.contains("2/3"):measured;
        assert BreakoutStudy.nextSession(opens,prices,prices,vol,c,21).contains("sinyal yok");
        c.sellPercent=Double.NaN;
        try{BacktestEngine.run(bars,c);throw new AssertionError();}
        catch(IllegalArgumentException expected){}
        System.out.println("PASS asymmetric costs and slippage stress");
    }
}

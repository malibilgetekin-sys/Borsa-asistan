import com.kisiselborsa.asistani.*;
import java.util.*;
public class BreakoutStudyTest {
    public static void main(String[] args){
        List<Long> t=new ArrayList<>();
        List<Double> c=new ArrayList<>(),v=new ArrayList<>();
        for(long i=1;i<=24;i++){
            t.add(i);
            c.add(i==24?110.:i>=21?101.:100.);
            v.add(10.);
        }
        assert BreakoutStudy.run(t,c,c,c,c,v).trades.isEmpty();
        v.set(20,11.);
        BacktestEngine.Result r=BreakoutStudy.run(t,c,c,c,c,v);
        assert r.trades.size()==1 && r.trades.get(0).entryTime==22;
        assert r.netPnl>0 && r.totalCosts>0;
        assert BreakoutStudy.describe(r,24).contains("Bileşik");
        v.set(20,Double.NaN);
        try { BreakoutStudy.run(t,c,c,c,c,v); throw new AssertionError(); }
        catch(IllegalArgumentException expected) {}
        System.out.println("PASS breakout");
    }
}

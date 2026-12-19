import com.kisiselborsa.asistani.RiskPlan;
public class RiskPlanTest {
    public static void main(String[] args){
        RiskPlan p=new RiskPlan(10000,200,100,95,110,0,0,0);
        assert p.lots==40 && p.ratio==2 && p.reward==400 && p.risk==200;
        for(int i=1;i<=500;i++){
            RiskPlan q=new RiskPlan(5000,i,100,95,110,.001,.002,.005);
            assert q.risk<=i && q.requiredCash<=5000 && q.ratio<2 && q.lots>=0;
        }
        for(double bad:new double[]{0,101,Double.NaN}){
            try{new RiskPlan(500,10,100,bad,110,0,0,0);throw new AssertionError();}
            catch(IllegalArgumentException expected){}
        }
        System.out.println("PASS manual position sizing");
    }
}

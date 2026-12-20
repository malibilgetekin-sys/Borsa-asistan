import static com.kisiselborsa.asistani.PortfolioMath.*;
public class PortfolioMathTest {
    public static void main(String[] args) {
        assert average(30,100,10,80)==95;
        assert Math.abs(breakEven(99,.01,.01)-101)<1e-8;
        for(double bad:new double[]{Double.NaN,1,-1,Double.POSITIVE_INFINITY}) {
            try { breakEven(10,0,bad); throw new AssertionError(); }
            catch(IllegalArgumentException expected) {}
        }
        assert needed(100,10,7,9)==50;
        assert needed(101,10,7,9)==51;
        assert needed(100,10.1,9.9,10)==100;
        assert scenario(100,10,7,9,71,.001,.001).contains("toplam lot 110");
        try { needed(100,10,9,9); throw new AssertionError(); } catch(IllegalArgumentException expected){}
        System.out.println("PASS portfolio");
    }
}

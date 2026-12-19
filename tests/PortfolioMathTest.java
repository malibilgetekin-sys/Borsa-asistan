import static com.kisiselborsa.asistani.PortfolioMath.*;
public class PortfolioMathTest {
    public static void main(String[] args) {
        assert average(30,100,10,80)==95;
        assert Math.abs(breakEven(99,.01,.01)-101)<1e-8;
        for(double bad:new double[]{Double.NaN,1,-1,Double.POSITIVE_INFINITY}) {
            try { breakEven(10,0,bad); throw new AssertionError(); }
            catch(IllegalArgumentException expected) {}
        }
        System.out.println("PASS portfolio");
    }
}

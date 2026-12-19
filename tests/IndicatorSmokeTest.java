import java.util.*;
import com.kisiselborsa.asistani.TechnicalIndicators;
public class IndicatorSmokeTest {
  static boolean failed=false; static void check(String n, boolean ok) { System.out.println((ok?"PASS ":"FAIL ")+n); if(!ok) failed=true; }
  public static void main(String[] args) {
    check("SMA20 exact average", Math.abs(TechnicalIndicators.sma(Arrays.asList(1d,2d,3d,4d), 4)-2.5)<1e-9);
    check("RSI all gains = 100", Math.abs(TechnicalIndicators.rsi(Arrays.asList(1d,2d,3d,4d,5d),4)-100)<1e-9);
    check("RSI all losses = 0", Math.abs(TechnicalIndicators.rsi(Arrays.asList(5d,4d,3d,2d,1d),4)-0)<1e-9);
    check("RSI flat = 50", Math.abs(TechnicalIndicators.rsi(Arrays.asList(5d,5d,5d,5d,5d),4)-50)<1e-9);
    check("MACD insufficient history = NaN", Double.isNaN(TechnicalIndicators.macd(Arrays.asList(1d,2d,3d))[0]));
    ArrayList<Double> rising=new ArrayList<>(); for(int i=0;i<80;i++) rising.add(100d+i);
    double[] m=TechnicalIndicators.macd(rising);
    check("MACD rising series finite", Double.isFinite(m[0])&&Double.isFinite(m[1])&&Double.isFinite(m[2]));
    check("MACD rising series positive", m[0]>0 && m[1]>0 && m[2]>=0);
    ArrayList<Double> flat=new ArrayList<>(); for(int i=0;i<60;i++) flat.add(100d);
    double[] fm=TechnicalIndicators.macd(flat);
    check("MACD flat series is zero", Math.abs(fm[0])<1e-9 && Math.abs(fm[1])<1e-9 && Math.abs(fm[2])<1e-9);
    ArrayList<Double> bad=new ArrayList<>(rising); bad.set(40,Double.NaN);
    check("MACD rejects non-finite input", Double.isNaN(TechnicalIndicators.macd(bad)[0]));
    check("RSI rejects non-finite input", Double.isNaN(TechnicalIndicators.rsi(bad,14)));
    check("ATR simple true-range average", Math.abs(TechnicalIndicators.atr(
        Arrays.asList(12d,13d,14d), Arrays.asList(10d,11d,12d),
        Arrays.asList(11d,12d,13d), 3)-2.0)<1e-9);
    check("ATR rejects malformed OHLC", Double.isNaN(TechnicalIndicators.atr(
        Arrays.asList(10d,9d), Arrays.asList(11d,8d),
        Arrays.asList(10d,8.5), 2)));
    check("average volume exact mean", Math.abs(TechnicalIndicators.averageVolume(
        Arrays.asList(10d,20d,30d,40d),3)-30.0)<1e-9);
    check("average volume rejects negative data", Double.isNaN(
        TechnicalIndicators.averageVolume(Arrays.asList(10d,-1d,30d),3)));
    if(failed) System.exit(1);
  }
}

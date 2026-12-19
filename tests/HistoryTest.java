import java.util.*;
import static com.kisiselborsa.asistani.TechnicalIndicators.*;
public class HistoryTest {
    public static void main(String[] args) {
        List<Double> closes=new ArrayList<>(), volume=new ArrayList<>();
        for(int i=1;i<=40;i++){ closes.add((double)i); volume.add(10.0); }
        volume.set(39,20.0);
        String s=summary(closes,closes,closes,volume);
        assert s.contains("yukarı") && s.contains("33.33%") && s.contains("2.00×") && s.contains("ATR14"):s;
        volume.set(38,Double.NaN);
        assert !summary(closes,closes,closes,volume).contains("Hacim");
        System.out.println("PASS history");
    }
}

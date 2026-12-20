import com.kisiselborsa.asistani.ResearchView;
import org.json.*;
import java.io.*;
public class ReportTest {
    public static void main(String[] args) throws Exception {
        if(args.length==0){
            try {ResearchView.render(2,"ABC",new JSONObject("{\"symbol\":\"XYZ\"}")); throw new AssertionError();}
            catch(JSONException expected){}
            System.out.println("PASS report symbol");
            return;
        }
        BufferedReader reader=new BufferedReader(new InputStreamReader(System.in,"UTF-8"));
        String[] checks={"Alıcı baskısı","Yeterli veri","Serbest nakit","Satış"};
        for(int i=0;i<4;i++){
            String result=ResearchView.render(i,"ABC",new JSONObject(reader.readLine()));
            assert result.contains(checks[i]):result;
            if(i==3) assert result.contains("AKDE · net lot") && result.contains("Hacim");
            if(i==2) assert result.contains("Tarihsel takas") && result.contains("BEKLE") && result.contains("KAP") && result.contains("SMA20"):result;
        }
        JSONObject outside=new JSONObject(reader.readLine());
        assert ResearchView.outside(outside,java.util.Collections.emptySet()).contains("ABC");
        assert !ResearchView.outside(outside,java.util.Collections.singleton("ABC")).contains("ABC");
        String health=ResearchView.render(5,"",new JSONObject(reader.readLine()));
        assert health.contains("Seans") && health.contains("doğrulanmadı") && health.contains("Fiyat"):health;
        System.out.println("PASS HTTP -> JVM reports");
    }
}

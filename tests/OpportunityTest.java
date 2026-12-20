import java.util.*;
import org.json.*;
import com.kisiselborsa.asistani.ResearchView;
public class OpportunityTest {
    public static void main(String[] args) throws Exception {
        JSONArray up=new JSONArray();
        for(int i=0;i<10;i++) up.put(new JSONObject().put("symbol","FX"+i));
        JSONObject doc=new JSONObject().put("universe_size",576).put("observed_ms",1)
            .put("live",new JSONObject().put("up",up).put("down",new JSONArray()))
            .put("research",new JSONArray())
            .put("coverage",new JSONObject().put("financial",0).put("custody",0).put("kap",0).put("combined",0));
        String text=ResearchView.outside(doc,new HashSet<>(Arrays.asList("FX0","FX1")));
        assert !text.contains("FX0") && !text.contains("FX1") && text.contains("FX6") && !text.contains("FX7");
        System.out.println("PASS portfolio exclusion before ranking limit");
    }
}

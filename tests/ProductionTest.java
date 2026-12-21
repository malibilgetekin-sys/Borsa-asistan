import com.kisiselborsa.asistani.*;
import org.json.*;
public class ProductionTest {
 public static void main(String[] args)throws Exception{
  JSONObject b=Journal.paste("ABC 100 10").put("schema",2).put("cash",100).put("history",new JSONArray());
  assert Math.abs(Journal.apply(b,"fee","Alış","AAA",2,5,0,1).getDouble("cash")-89.991)<1e-8;
  b.put("buyFeeRate",0).put("sellFeeRate",0);
  JSONObject a=Journal.apply(b,"one","Alış","AAA",2,5,0,1);
  JSONObject c=Journal.apply(b,"two","Alış","BBB",1,5,0,2);
  JSONObject combined=SyncPolicy.merge(SyncPolicy.fingerprints(b),a,c);
  assert combined.getDouble("cash")==85&&combined.getJSONArray("items").length()==3;
  assert combined.getJSONArray("history").length()==2;
  long now=1735819200000L;
  assert !Performance.archive(b,now);
  b.getJSONArray("items").getJSONObject(0).put("quoteEpochSeconds",now/1000-86400)
    .put("quoteStatus","delayed_verified").put("quotedCode","ABC").put("price",11);
  assert Performance.archive(b,now);
  assert !Performance.archive(b,now);
  assert b.getJSONArray("history").getJSONObject(0).getDouble("amount")==1200;
  System.out.println("PASS separate trades, NAV and duplicate close");
 }
}

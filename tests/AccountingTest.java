import com.kisiselborsa.asistani.*;
import org.json.*;
public class AccountingTest {
 public static void main(String[] args)throws Exception{
  JSONObject base=Journal.paste("ABC 100 10").put("schema",2).put("cash",100).put("history",new JSONArray());
  JSONObject split=Capital.apply(base,"doc1","Bedelsiz","ABC","ABC",200,0,1);
  assert split.getJSONArray("items").getJSONObject(0).getDouble("cost")==5;
  JSONObject paid=Capital.apply(split,"doc2","Bedelli","ABC","ABC",220,100,2);
  assert paid.getDouble("cash")==0;
  assert paid.getJSONArray("items").getJSONObject(0).getDouble("cost")==5;
  try{Capital.apply(paid,"doc2","Bedelli","ABC","ABC",240,1,3);throw new AssertionError();}catch(IllegalArgumentException ok){}
  JSONObject renamed=Capital.apply(paid,"doc3","Kod değişimi","ABC","XYZ",220,0,3);
  assert renamed.getJSONArray("items").getJSONObject(0).getString("code").equals("XYZ");
  JSONObject left=new JSONObject(base.toString()).put("buyFeeRate",.0009);
  JSONObject result=SyncPolicy.merge(SyncPolicy.fingerprints(base),left,paid);
  assert result.getDouble("cash")==0&&result.getDouble("buyFeeRate")==.0009;
  try{SyncPolicy.merge(SyncPolicy.fingerprints(base),split,paid);throw new AssertionError();}catch(IllegalArgumentException ok){}
  JSONObject nav=Journal.apply(base,"a","Ekstre değeri","",0,1000,0,1);
  nav=Journal.apply(nav,"b","Para yatırma","",0,200,0,2);
  nav=Journal.apply(nav,"c","Ekstre değeri","",0,1310,0,3);
  assert Performance.dietz(nav.getJSONArray("history"),0,2)==10;
  assert Performance.report(nav).contains("+10.00");
  nav.getJSONArray("history").put(nav.getJSONArray("history").get(0));
  try{SyncPolicy.clean(nav);throw new AssertionError();}catch(IllegalArgumentException ok){}
  System.out.println("PASS Accounting, cash flows, corporate actions, sync conflicts and duplicate IDs");
 }
}

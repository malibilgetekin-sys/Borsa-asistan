import com.kisiselborsa.asistani.*;
import org.json.*;
public class SyncPolicyTest {
 public static void main(String[] args)throws Exception{
  assert SyncPolicy.direction("a","b","p","q",false).equals("conflict");
  assert SyncPolicy.direction("a","a","p","q",false).equals("send");
  assert SyncPolicy.direction("a","b","p","p",false).equals("receive");
  assert SyncPolicy.direction("","b","","p",true).equals("receive");
  assert SyncPolicy.direction("","b","","p",false).equals("conflict");
  assert SyncPolicy.direction("a","","p","p",false).equals("conflict");
  assert Journal.withholding("Temettü",100,2,15)==30;
  try{Journal.withholding("Alış",100,2,15);throw new AssertionError();}catch(IllegalArgumentException ok){}
  JSONObject b=Journal.paste("ABC 100 10").put("schema",2).put("cash",100).put("history",new JSONArray());
  JSONObject clean=SyncPolicy.clean(b);
  b.getJSONArray("items").getJSONObject(0).put("price",222);
  assert clean.toString().equals(SyncPolicy.clean(b).toString());
  assert Journal.apply(b,"e","Temettü","ABC",100,2,30,1000).getDouble("cash")==270;
  JSONObject base=SyncPolicy.fingerprints(clean);
  JSONObject buy=Journal.apply(clean,"buy","Alış","ABC",5,10,1,1000);
  JSONObject sale=Journal.apply(clean,"sell","Satış","ABC",10,12,2,2000);
  JSONObject result=SyncPolicy.reviewTrades(base,sale,buy);
  assert result.getJSONArray("items").getJSONObject(0).getLong("lot")==95;
  assert Math.abs(result.getDouble("cash")-166.847)<1e-7;
  assert clean.getDouble("cash")==100;
  assert result.getJSONArray("history").length()==2;
  try{SyncPolicy.reviewTrades(base,buy,buy);throw new AssertionError();}catch(IllegalArgumentException ok){}
  try{SyncPolicy.reviewTrades(base,sale.put("cash",999),buy);throw new AssertionError();}catch(IllegalArgumentException ok){}
  System.out.println("PASS sync direction, conflict, price exclusion, confirmed dividend withholding");
 }
}

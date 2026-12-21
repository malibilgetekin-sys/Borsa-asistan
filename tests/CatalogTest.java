import com.kisiselborsa.asistani.*;
import org.json.*;
public class CatalogTest {
 public static void main(String[] args)throws Exception{
  JSONObject row=new JSONObject().put("code","THYAO").put("isin","TR0000000001").put("name","Synthetic").put("state","ACTIVE");
  JSONObject catalog=new JSONObject().put("shares",new JSONObject().put("THYAO",row)).put("as_of_ms",1)
   .put("expires_ms",10).put("source","https://www.borsaistanbul.com/synthetic");
  assert ShareCatalog.check(catalog,"thyao",2).isEmpty();
  for(String s:new String[]{"ABCD","ZZZZZ","12345","THYOL","SARA"})
   assert ShareCatalog.check(catalog,s,2).contains("bulunamadı");
  assert !ShareCatalog.check(catalog,"THYAO",10).isEmpty();
  assert !ShareCatalog.check(null,"THYAO",2).isEmpty();
  row.put("state","HALTED");
  assert !ShareCatalog.check(catalog,"THYAO",2).isEmpty();
  JSONObject b=Journal.paste("THYAO 10 12").put("history",new JSONArray().put(new JSONObject().put("id","=1+2")));
  assert !ShareCatalog.checkRows(catalog,b.getJSONArray("items"),2).isEmpty();
  assert LedgerCsv.render(b).contains("'=1+2");
  JSONObject old=Journal.paste("AAA 10 10").put("schema",2).put("history",new JSONArray()).put("cash",5);
  JSONObject result=Capital.allocations(old,"doc1","AAA","BBB 3 50 0\nCCC 2 45 0",.5,7,5,1);
  assert result.getDouble("cash")==12&&result.getJSONArray("items").length()==2;
  assert result.getJSONArray("history").getJSONObject(0).getDouble("net")==2;
  try{Capital.allocations(old,"doc1","AAA","BBB 3 50 0",.5,7,5,1);throw new AssertionError();}catch(IllegalArgumentException ok){}
  System.out.println("PASS catalog, missing/expired/invalid/suspended, CSV quoting");
 }
}

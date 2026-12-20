import com.kisiselborsa.asistani.*;
import org.json.*;
public class CompanionTest{
 public static void main(String[] args)throws Exception{
  JSONObject b=Journal.paste("ABC 100 20").put("buyFeeRate",.0009).put("sellFeeRate",.0009).put("cash",200);
  JSONObject request=Companion.request(b,3);
  JSONObject row=request.getJSONArray("rows").getJSONObject(0).put("buy",.0009).put("sell",.0009).put("budget",20);
  JSONObject watch=new JSONObject().put("ABC",row);
  assert Companion.matches(b,watch);
  row.put("lot",101);
  assert !Companion.matches(b,watch);
  assert Companion.answer(b,new JSONObject(),"risk",1).contains("Yoğunlaşma");
  assert Companion.answer(b,new JSONObject(),"maliyet",1).contains("hesaplanmadı");
  System.out.println("PASS portfolio binding, offline assistant");
 }
}

import com.kisiselborsa.asistani.DepthScreen;
import org.json.*;
public class DepthScreenTest {
    public static void main(String[] args)throws Exception{
        for(int n:new int[]{10,15,20,25}){
            JSONArray bids=new JSONArray(),asks=new JSONArray();
            for(int i=0;i<n;i++){
                bids.put(new JSONObject().put("price",100-i).put("quantity",5));
                asks.put(new JSONObject().put("price",101+i).put("quantity",8));
            }
            JSONObject book=new JSONObject().put("symbol","ABC").put("source","TEST").put("exchange_ts_ms",1000).put("bids",bids).put("asks",asks);
            JSONObject data=new JSONObject().put("order_book",book).put("depth_levels",n).put("observed_ms",1100).put("max_age_ms",500);
            assert DepthScreen.read(data,"ABC",n,1200).contains(n+"/"+n);
            try{DepthScreen.read(data,"ABC",n,1600);throw new AssertionError();}catch(JSONException ok){}
            try{DepthScreen.read(data,"XYZ",n,1200);throw new AssertionError();}catch(JSONException ok){}
            bids.getJSONObject(n-1).put("price",100);
            try{DepthScreen.read(data,"ABC",n,1200);throw new AssertionError();}catch(JSONException ok){}
        }
        System.out.println("PASS four book sizes, stale and mismatched screen rejection");
    }
}

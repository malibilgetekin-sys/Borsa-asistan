import com.kisiselborsa.asistani.PortfolioTransfer;
import org.json.*;
public class PortfolioTransferTest {
    public static void main(String[] args) throws Exception {
        String row="{\"code\":\"ABC\",\"cost\":11.45,\"lot\":25,\"price\":99}";
        String json="{\"schema\":1,\"items\":["+row+"],\"buyFeeRate\":0.001}";
        PortfolioTransfer parsed=new PortfolioTransfer(json);
        JSONObject holding=parsed.items.getJSONObject(0);
        assert holding.getDouble("cost")==11.45 && holding.getDouble("lot")==25;
        assert holding.getDouble("price")==0 && parsed.buy==0.001f && parsed.sell==null;
        for(String bad:new String[]{json.replace(row,row+","+row),json.replace("25","0"),
                json.replace("25","2.5"),json.replace("0.001","-1"),json.replace(row,"")}){
            try {new PortfolioTransfer(bad); throw new AssertionError();}
            catch(JSONException expected){}
        }
        System.out.println("PASS portfolio transfer, no stale price, duplicate and invalid input rejection");
    }
}

import com.kisiselborsa.asistani.*;
import org.json.*;
import java.util.Arrays;
public class JournalTest {
    public static void main(String[] args) throws Exception {
        JSONObject base=Journal.paste("ABC 10 20,5\nDEF 20 30").put("history",new JSONArray()).put("cash",1000)
            .put("buyFeeRate",.0009).put("sellFeeRate",.0009);
        JSONObject a=Journal.apply(base,"a","Alış","ABC",10,19.5,0,1);
        assert a.getJSONArray("items").getJSONObject(0).getDouble("cost")==20;
        assert Math.abs(a.getDouble("cash")-804.8245)<1e-6;
        JSONObject b=Journal.apply(a,"b","Satış","ABC",5,22,1,2);
        assert Math.abs(b.getJSONArray("history").getJSONObject(1).getDouble("net")-8.811)<1e-6;
        assert b.getJSONArray("items").getJSONObject(0).getLong("lot")==15;
        assert base.getJSONArray("history").length()==0;
        for(String id:new String[]{"b","c"})try{
            Journal.apply(b,id,"Satış","ABC",id.equals("b")?1:16,10,0,3);throw new AssertionError();
        }catch(IllegalArgumentException expected){}
        JSONObject c=Journal.apply(b,"d","Temettü","ABC",15,1,1,4);
        assert Math.abs(c.getDouble("cash")-b.getDouble("cash")-14)<1e-7;
        assert Journal.overview(c).contains("Temettü");
        byte[] raw=c.toString().getBytes("UTF-8");
        String password="test only fixture";
        byte[] enc=BackupBox.process(raw,password.toCharArray(),true);
        assert Arrays.equals(raw,BackupBox.process(enc,password.toCharArray(),false));
        enc[35]^=1;
        try{BackupBox.process(enc,password.toCharArray(),false);throw new AssertionError();}
        catch(javax.crypto.AEADBadTagException expected){}
        System.out.println("PASS phone transfer, partial sale, fees, dividend, encrypted backup and tamper rejection");
    }
}

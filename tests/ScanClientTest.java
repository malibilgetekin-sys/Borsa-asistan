import com.kisiselborsa.asistani.ScanClient;
public class ScanClientTest {
    public static void main(String[] args) throws Exception {
        assert ScanClient.endpoint("https://example.org:8080/").toString().equals("https://example.org:8080/v1/scan/experimental");
        for(String host:new String[]{"http://example.org","https://foo@example.org","https://example.org/x","https://example.org?token=x"}){
            try {ScanClient.endpoint(host); throw new AssertionError();}
            catch(IllegalArgumentException expected){}
        }
        System.out.println("PASS scan URL");
    }
}

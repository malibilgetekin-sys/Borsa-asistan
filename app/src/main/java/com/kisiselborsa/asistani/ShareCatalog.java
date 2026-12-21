package com.kisiselborsa.asistani;
import java.util.*;
import org.json.*;

public final class ShareCatalog {
    public static final String MISSING="Resmî pay kataloğu doğrulanamadı. Piyasa taramasından güncelleyin.";
    public static String check(JSONObject catalog,String code,long now){
        if(catalog==null||catalog.optLong("as_of_ms",Long.MAX_VALUE)>now||catalog.optLong("expires_ms",0)<=now||
           !catalog.optString("source").matches("https://(www[.])?(borsaistanbul[.]com|kap[.]org[.]tr)/[^ ]+"))return MISSING;
        JSONObject shares=catalog.optJSONObject("shares");
        if(shares==null||shares.length()==0)return MISSING;
        String symbol=code.trim().toUpperCase(Locale.ROOT);
        JSONObject row=shares.optJSONObject(symbol);
        if(row==null)return "BIST'te böyle bir hisse bulunamadı";
        if(!symbol.equals(row.optString("code"))||row.optString("name").trim().isEmpty()||
            !row.optString("isin").matches("TR[A-Z0-9]{9}[0-9]"))return MISSING;
        switch(row.optString("state")){
            case "ACTIVE":return "";
            case "HALTED":return "Pay geçici olarak durduruldu.";
            case "IPO_PENDING":return "İlk işlem günü bekleniyor.";
            case "RENAMED":return "Kod değişti. Güncel kodu resmî kayıttan kontrol edin.";
            case "DELISTED":return "Pay işlemden çıkarıldı.";
            default:return "Pay sürekli işleme açık değil.";
        }
    }
    public static String checkRows(JSONObject catalog,JSONArray rows,long now)throws JSONException{
        for(int i=0;i<rows.length();i++){
            String reason=check(catalog,rows.getJSONObject(i).getString("code"),now);
            if(!reason.isEmpty())return reason;
        }
        return "";
    }
}

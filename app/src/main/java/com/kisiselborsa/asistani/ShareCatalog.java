package com.kisiselborsa.asistani;
import java.util.*;
import org.json.*;

public final class ShareCatalog {
    public static final String MISSING="Resmî pay kataloğu doğrulanamadı. Piyasa taramasından güncelleyin.";
    static String issue(JSONObject data,long now){
        if(data==null||data.optJSONObject("shares")==null||data.optJSONObject("shares").length()==0)
            return "C01 · Pay kataloğu cihazda yok.";
        long at=data.optLong("as_of_ms",-1),expires=data.optLong("expires_ms",0);
        if(!(data.opt("as_of_ms") instanceof Number)||!(data.opt("expires_ms") instanceof Number)
            ||at<0||at>now||expires<=at||expires-at>604800000L||
            !data.optString("source").matches("https://(www[.])?(borsaistanbul[.]com|kap[.]org[.]tr)/[^\\s]+"))
            return "C02 · Katalog kaynağı veya tarihleri geçersiz.";
        return expires<=now?"C03 · Pay kataloğunun süresi dolmuş.":"";
    }
    static boolean valid(JSONObject data,long now){
        if(!issue(data,now).isEmpty())return false;
        JSONObject shares=data.optJSONObject("shares");
        if(shares.length()>10000)return false;
        Set<String> ids=new HashSet<>();
        Iterator<String> iterator=shares.keys();
        while(iterator.hasNext()){
            String code=iterator.next();
            JSONObject row=shares.optJSONObject(code);
            if(row==null||!code.matches("[A-Z][A-Z0-9]{1,11}")||!code.equals(row.optString("code"))||
               !(row.opt("name") instanceof String)||row.optString("name").trim().isEmpty()||
               row.optString("name").length()>160||!row.optString("isin").matches("TR[A-Z0-9]{9}[0-9]")||
               !ids.add(row.optString("isin"))||
               !row.optString("state").matches("ACTIVE|HALTED|IPO_PENDING|DELISTED|RENAMED|RESTRICTED"))return false;
        }
        return true;
    }
    public static String check(JSONObject catalog,String code,long now){
        if(!issue(catalog,now).isEmpty())return MISSING;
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

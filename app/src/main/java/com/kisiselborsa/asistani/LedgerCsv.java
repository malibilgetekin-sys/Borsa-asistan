package com.kisiselborsa.asistani;
import org.json.*;
public final class LedgerCsv {
    private static String cell(Object obj){
        if(obj==null||JSONObject.NULL.equals(obj))return "";
        String s=obj.toString().replace("\r"," ").replace("\n"," ");
        if(!(obj instanceof Number)&&s.trim().matches("^[=+@-].*"))s="'"+s;
        return "\""+s.replace("\"","\"\"")+"\"";
    }
    public static String render(JSONObject book)throws JSONException{
        StringBuilder out=new StringBuilder("\ufeffKayıt;Kod;Lot;Maliyet;Tutar;İşlem;Zaman_ms;Birim;Masraf;Net;Nakit_farkı;Kimlik;Kaynak\r\n");
        String[] fields={"code","lot","cost","amount","type","time","price","charges","net","delta","id","source"};
        if(book.has("cash"))out.append("Nakit;;;;").append(cell(book.get("cash"))).append(";;;;;;;;\r\n");
        for(String k:new String[]{"items","history"}){
            JSONArray rows=book.getJSONArray(k);
            for(int i=0;i<rows.length();i++){
                JSONObject r=rows.getJSONObject(i);
                out.append(k.equals("items")?"Portföy":"Hareket");
                for(String f:fields)out.append(';').append(k.equals("items")&&f.equals("price")?"":cell(r.opt(f)));
                out.append("\r\n");
            }
        }
        return out.toString();
    }
}

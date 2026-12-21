package com.kisiselborsa.asistani;
import org.json.*;
import java.util.*;

public final class Companion {
    public static JSONObject request(JSONObject book,int ticks)throws JSONException{
        JSONArray rows=new JSONArray(),items=book.getJSONArray("items");
        double buy=book.getDouble("buyFeeRate"),sell=book.getDouble("sellFeeRate");
        for(int i=0;i<items.length();i++){
            JSONObject h=items.getJSONObject(i);
            long lots=h.getLong("lot"); double cost=h.getDouble("cost");
            rows.put(new JSONObject().put("code",h.getString("code")).put("lot",lots).put("cost",cost)
                .put("charges",h.optDouble("charges",lots*cost*buy)));
        }
        return new JSONObject().put("op","watch").put("cashKnown",book.has("cash")).put("rows",rows).put("cash",Math.max(0,book.optDouble("cash",0)))
            .put("buy",buy).put("sell",sell).put("ticks",ticks);
    }
    public static boolean matches(JSONObject book,JSONObject holdings)throws JSONException{
        JSONObject payload=request(book,3);
        JSONArray rows=payload.getJSONArray("rows");
        if(holdings.length()!=rows.length())return false;
        for(int i=0;i<rows.length();i++){
            JSONObject row=rows.getJSONObject(i),other=holdings.getJSONObject(row.getString("code"));
            for(String k:new String[]{"lot","cost","charges"})if(row.getDouble(k)!=other.getDouble(k))return false;
            for(String k:new String[]{"buy","sell"})if(payload.getDouble(k)!=other.getDouble(k))return false;
            if(Math.abs(other.getDouble("budget")-payload.getDouble("cash")*.1/rows.length())>.00001)return false;
        }
        return true;
    }
    public static String outside(JSONObject data,long now)throws JSONException{
        if(data==null)return "";
        StringBuilder s=new StringBuilder();
        for(Iterator<String> it=data.keys();it.hasNext();){
            String symbol=it.next();
            JSONObject r=data.getJSONObject(symbol);
            if(!r.optBoolean("provider_verified")||!"AL".equals(r.optString("status"))||
               r.getLong("expires_ms")<=now||r.getLong("evidence_ms")>now)continue;
            s.append("\nPortföy dışı · ").append(symbol).append(" · ").append(r.getString("reason"))
             .append("\nFiyat ").append(r.getDouble("price")).append(" · Stop ").append(r.getDouble("scenario_stop"))
             .append(" · Hedef ").append(r.getDouble("scenario_target")).append(" · Brüt oran ").append(r.getDouble("ratio"))
             .append(" · Nakit ve risk sınırı ").append(r.getLong("size")).append(" lot\n")
             .append(r.getString("cancel_if")).append(" · ").append(new Date(r.getLong("expires_ms")));
        }
        return s.toString();
    }
    public static String answer(JSONObject book,JSONObject live,String question,long now)throws JSONException{
        String q=question.toLowerCase(new Locale("tr","TR"));
        JSONArray rows=book.getJSONArray("items");
        StringBuilder s=new StringBuilder("Yerel kural asistanı · Dil modeli bağlı değil.\n");
        boolean risk=q.contains("risk")||q.contains("stop");
        boolean cost=q.contains("maliyet")||q.contains("lot");
        if(q.contains("fırsat"))s.append("Portföy dışı adaylar için piyasa taramasını kullanın.\n");
        double basis=0;
        for(int i=0;i<rows.length();i++){
            JSONObject r=rows.getJSONObject(i);basis+=r.getDouble("lot")*r.getDouble("cost");
        }
        for(int i=0;i<rows.length();i++){
            JSONObject r=rows.getJSONObject(i);
            String code=r.getString("code");
            s.append("\n").append(code).append(" · ").append(r.getLong("lot")).append(" lot × ").append(r.getDouble("cost")).append(" TL\n");
            double share=r.getDouble("lot")*r.getDouble("cost")/basis;
            if(risk)s.append(String.format(Locale.US,"Maliyet payı %%%.1f · ",100*share)).append(share>.3?"Yoğunlaşma yüksek\n":"\n");
            JSONObject a=live.optJSONObject(code);
            if(a==null||a.optLong("expires")<=now||a.optLong("timestamp")>now){
                s.append("BEKLE · Güncel doğrulanmış veri yok.").append(cost?" Satış ve geri alım hesaplanmadı.":"").append("\n");
                continue;
            }
            s.append(a.getString("status")).append(" · ").append(a.getString("reason")).append("\n");
            s.append(a.getString("source")).append(" · ").append(new Date(a.getLong("timestamp"))).append("\n");
            JSONObject plan=a.optJSONObject("risk");
            if(plan!=null)s.append("Stop ").append(plan.getDouble("stop")).append(" · Hedef ").append(plan.getDouble("target")).append(" · ").append(plan.optString("reason","")).append("\n");
            if(a.has("support"))s.append("Destek ").append(a.getDouble("support")).append(" · Direnç ").append(a.getDouble("resistance")).append("\n");
            if(!a.has("buy"))continue;
            s.append("Koşullu satış ").append(a.getJSONArray("sell")).append(" → dönüş ").append(a.getJSONArray("buy")).append(" TL\n");
            JSONArray cases=a.getJSONArray("scenarios");
            for(int j=0;j<cases.length();j++){
                JSONObject c=cases.getJSONObject(j);
                s.append(String.format(new Locale("tr","TR"),"%d sat → %d geri al · toplam %d (+%d) lot\nEk %.2f TL · kalan %.2f TL · aynı lotta net avantaj %.2f TL\nEfektif %.4f TL · muhasebe %.4f TL\n",
                    c.getLong("sell_lots"),c.getLong("buy_lots"),r.getLong("lot")+c.getLong("gain_lots"),c.getLong("gain_lots"),c.getDouble("extra"),
                    c.getDouble("remaining"),c.getDouble("advantage"),c.getDouble("effective_cost"),c.getDouble("accounting_cost")));
            }
            s.append("Bir ATR yükselişte ").append(a.getLong("missed")).append(" lot eksik kalabilir.\n");
        }
        return s.toString();
    }
}

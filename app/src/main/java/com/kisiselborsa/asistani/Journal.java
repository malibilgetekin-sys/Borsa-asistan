package com.kisiselborsa.asistani;

import org.json.*;
import java.util.*;

/** User-confirmed local records. No network or broker. Prices exclude charges. */
public final class Journal {
    public static double withholding(String kind,long qty,double gross,double percent){
        if(!"Temettü".equals(kind)||qty<1||!Numbers.finite(gross)||gross<0||!Numbers.finite(percent)||percent<0||percent>100)throw new IllegalArgumentException();
        return java.math.BigDecimal.valueOf(gross).multiply(java.math.BigDecimal.valueOf(qty))
            .multiply(java.math.BigDecimal.valueOf(percent)).movePointLeft(2).setScale(2,java.math.RoundingMode.HALF_UP).doubleValue();
    }
    public static JSONObject paste(String raw) throws JSONException {
        JSONArray a=new JSONArray();
        for(String line:raw.trim().split("[\\r\\n]+")){
            String[] fields=line.trim().split("[;\\s]+");
            if(fields.length!=3) throw new IllegalArgumentException();
            a.put(new JSONObject().put("code",fields[0].toUpperCase(Locale.ROOT))
                .put("lot",Long.parseLong(fields[1])).put("cost",Double.parseDouble(fields[2].replace(',','.'))));
        }
        JSONObject doc=new JSONObject().put("schema",1).put("items",a);
        return doc.put("items",new PortfolioTransfer(doc.toString()).items);
    }
    public static JSONObject apply(JSONObject before,String id,String kind,String code,long lots,double price,double extra,long time) throws JSONException {
        JSONObject doc=new JSONObject(before.toString());
        JSONArray a=doc.getJSONArray("items"), history=doc.getJSONArray("history");
        for(int i=0;i<history.length();i++) if(id.equals(history.getJSONObject(i).getString("id")))throw new IllegalArgumentException();
        if(time<=0 || id.isEmpty() || !Numbers.finite(price) || price<0 || price>1e12 || !Numbers.finite(extra) || extra<0 || extra>1e12)throw new IllegalArgumentException();
        JSONObject event=new JSONObject().put("id",id).put("time",time).put("type",kind);
        if(kind.equals("Ekstre değeri")||kind.equals("Para yatırma")||kind.equals("Para çekme")){
            if(price<=0||extra!=0||lots!=0)throw new IllegalArgumentException();
            event.put("amount",price);
            if(!kind.equals("Ekstre değeri")){
                double delta=kind.equals("Para yatırma")?price:-price;
                double cash=doc.getDouble("cash")+delta;
                if(cash<0)throw new IllegalArgumentException();
                doc.put("cash",cash);
                event.put("delta",delta);
            }
        }else if(kind.equals("Nakit bakiyesi")){
            doc.put("cash",price);
            event.put("amount",price);
        }else{
            if(!code.matches("[A-Z0-9.]{3,12}") || lots<1 || lots>1000000000000L || price<=0)throw new IllegalArgumentException();
            int index=-1;
            for(int i=0;i<a.length();i++)if(code.equals(a.getJSONObject(i).getString("code")))index=i;
            JSONObject row=index<0?new JSONObject().put("code",code).put("price",0).put("quoteStatus","awaiting_quote"):a.getJSONObject(index);
            double old=row.optDouble("lot",0), avg=row.optDouble("cost",0), gross=price*lots;
            double buy=doc.optDouble("buyFeeRate",.0009),sell=doc.optDouble("sellFeeRate",.0009);
            double carried=row.optDouble("charges",old*avg*buy);
            double delta,fee;
            switch(kind){
                case "Alış":
                    fee=gross*buy+extra; delta=-gross-fee;
                    if(old+lots>1e12)throw new IllegalArgumentException();
                    row.put("cost",(avg*old+gross)/(old+lots)).put("lot",old+lots).put("charges",carried+fee);
                    if(index<0)a.put(row);
                    break;
                case "Satış":
                    if(old<lots)throw new IllegalArgumentException();
                    fee=gross*sell+extra; delta=gross-fee;
                    event.put("net",delta-avg*lots-carried*lots/old);
                    if(lots==old)a.remove(index);
                    else row.put("lot",old-lots).put("charges",carried*(old-lots)/old);
                    break;
                case "Temettü":
                    if(lots>old)throw new IllegalArgumentException();
                    fee=extra; delta=gross-fee;
                    event.put("net",delta);
                    break;
                case "Bakiye düzeltmesi":
                    if(index<0 || extra!=0)throw new IllegalArgumentException();
                    event.put("previousLot",old).put("previousCost",avg);
                    row.put("lot",lots).put("cost",price).remove("charges");
                    fee=0; delta=0;
                    break;
                default:throw new IllegalArgumentException();
            }
            if(doc.has("cash")){
                double cash=doc.getDouble("cash")+delta;
                if(cash< -0.000001)throw new IllegalArgumentException();
                doc.put("cash",Math.max(0,cash));
            }
            event.put("code",code).put("lot",lots).put("price",price).put("charges",fee).put("delta",delta);
        }
        history.put(event);
        return doc;
    }
    public static String overview(JSONObject doc) throws JSONException {
        JSONArray a=doc.getJSONArray("items"), events=doc.getJSONArray("history");
        double total=0,largest=0,net=0;
        String symbol="";
        for(int i=0;i<a.length();i++){
            JSONObject row=a.getJSONObject(i);
            double amount=row.getDouble("cost")*row.getDouble("lot");
            total+=amount;
            if(amount>largest){symbol=row.getString("code");largest=amount;}
        }
        StringBuilder out=new StringBuilder();
        java.text.SimpleDateFormat date=new java.text.SimpleDateFormat("dd.MM.yyyy HH:mm",Locale.US);
        date.setTimeZone(TimeZone.getTimeZone("Europe/Istanbul"));
        for(int i=events.length()-1;i>=0;i--){
            JSONObject e=events.getJSONObject(i);
            net+=e.optDouble("net",0);
            if(i<events.length()-150)continue;
            out.append("\n\n").append(date.format(new Date(e.getLong("time")))).append(" · ").append(e.getString("type"));
            if(e.has("code"))out.append(String.format(Locale.US," %s · %.0f × %.4f TL · gider %.2f",e.getString("code"),e.getDouble("lot"),e.getDouble("price"),e.getDouble("charges")));
            else out.append(String.format(Locale.US," %.2f TL",e.getDouble("amount")));
            if(e.has("source"))out.append(" · ").append(e.optString("source"));
            if(e.has("net"))out.append(String.format(Locale.US," · net %+.2f TL",e.getDouble("net")));
        }
        return String.format(Locale.US,"Maliyet toplamı %.2f TL\nNakit %s\nKayıtlı satış ve temettü neti %+.2f TL\n%s\n%d hareket · son 150 kayıt · İstanbul saati",
            total,doc.has("cash")?String.format(Locale.US,"%.2f TL",doc.getDouble("cash")):"girilmedi",net,
            total>0?String.format(Locale.US,"En büyük maliyet payı %s %%%.1f",symbol,100*largest/total):"Açık pozisyon yok",events.length())+out;
    }
}

package com.kisiselborsa.asistani;
import java.util.*;
import org.json.*;

public final class Performance {
    // Modified Dietz. A statement value includes cash. Never substitute cost for NAV.
    public static double dietz(JSONArray events,int start,int end)throws JSONException{
        JSONObject first=events.getJSONObject(start),last=events.getJSONObject(end);
        long t=first.getLong("time"),duration=last.getLong("time")-t;
        double capital=first.getDouble("amount"),profit=last.getDouble("amount")-capital;
        if(duration<=0||capital<=0)throw new IllegalArgumentException();
        long previous=t;
        for(int i=start+1;i<end;i++){
            JSONObject e=events.getJSONObject(i);
            long now=e.getLong("time");
            if(now<previous||now>t+duration)throw new IllegalArgumentException();
            previous=now;
            switch(e.getString("type")){
                case "Para yatırma":case "Para çekme":
                    double flow=e.getDouble("delta");
                    capital+=flow*((double)(t+duration-now)/duration);
                    profit-=flow;
                    break;
                case "Ekstre dönüşümü":case "Bedelli":case "Bedelsiz":case "Bölünme":case "Birleşme":case "Kod değişimi":case "Alış":case "Satış":case "Temettü":case "Ekstre değeri":break;
                default:throw new IllegalArgumentException();
            }
        }
        if(capital<=0)throw new IllegalArgumentException();
        return 100*profit/capital;
    }
    public static String report(JSONObject doc)throws JSONException{
        JSONArray events=doc.getJSONArray("history");
        double fees=0,div=0,sales=0,rights=0;
        int end=-1;
        for(int i=0;i<events.length();i++){
            JSONObject e=events.getJSONObject(i);
            fees+=e.optDouble("charges",0);
            switch(e.getString("type")){
                case "Ekstre değeri":end=i;break;
                case "Ekstre dönüşümü":rights+=e.optDouble("net",0);break;
                case "Satış":sales+=e.getDouble("net");break;
                case "Temettü":div+=e.getDouble("net");break;
            }
        }
        String out=String.format(Locale.US,"Kayıtlı hareketler · TL\nSatış neti %+.2f · Temettü neti %.2f\nKomisyon, vergi ve gider %.2f\n",sales,div,fees);
        out+=String.format(Locale.US,"Kesir neti %+.2f TL\n",rights);
        if(end<0)return out+"Getiri için nakit dahil toplam ekstre değerlerini kaydedin.";
        Calendar date=Calendar.getInstance(TimeZone.getTimeZone("Europe/Istanbul"));
        date.setTimeInMillis(events.getJSONObject(end).getLong("time"));
        out+=String.format(Locale.US,"Son ekstre %1$td.%1$tm.%1$tY · Modified Dietz",date);
        date.set(Calendar.HOUR_OF_DAY,0);date.set(Calendar.MINUTE,0);date.set(Calendar.SECOND,0);date.set(Calendar.MILLISECOND,0);
        int[] units={Calendar.DATE,Calendar.DATE,Calendar.MONTH,0};
        String[] names={"Günlük","Haftalık","Aylık","Toplam"};
        for(int k=0;k<4;k++){
            Calendar target=(Calendar)date.clone();
            if(k<3)target.add(units[k],k==1?-7:-1);
            long from=target.getTimeInMillis();
            target.add(Calendar.DATE,1);
            int start=-1;
            for(int i=0;i<end;i++){
                JSONObject e=events.getJSONObject(i);
                long t=e.getLong("time");
                if("Ekstre değeri".equals(e.getString("type"))&&(k==3||t>=from&&t<target.getTimeInMillis())){
                    start=i;if(k==3)break;
                }
            }
            out+="\n"+names[k]+" ";
            if(start<0)out+="başlangıç ekstresi eksik";
            else try{out+=String.format(Locale.US,"%%%+.2f",dietz(events,start,end));}
            catch(IllegalArgumentException ex){out+="kayıtlar yetersiz";}
        }
        return out+graph(events);
    }
    public static boolean archive(JSONObject book,long now)throws JSONException{
        if(!book.has("cash"))return false;
        JSONArray rows=book.getJSONArray("items"),h=book.getJSONArray("history");
        if(rows.length()==0)return false;
        double nav=book.getDouble("cash");
        long stamp=0;
        for(int i=0;i<rows.length();i++){
            JSONObject r=rows.getJSONObject(i);
            long ts=r.optLong("quoteEpochSeconds",0);
            if(!MarketDataRules.isFreshCompletedDailyCandle(ts,now)||i>0&&ts!=stamp||
                !"delayed_verified".equals(r.optString("quoteStatus"))||
                !r.getString("code").equals(r.optString("quotedCode"))||!(r.getDouble("price")>0))return false;
            stamp=ts;
            nav+=r.getDouble("lot")*r.getDouble("price");
        }
        Calendar day=Calendar.getInstance(TimeZone.getTimeZone("Europe/Istanbul"));
        day.setTimeInMillis(stamp*1000);
        day.set(Calendar.HOUR_OF_DAY,23);day.set(Calendar.MINUTE,59);day.set(Calendar.SECOND,59);
        long close=day.getTimeInMillis();
        if(h.length()>0&&h.getJSONObject(h.length()-1).getLong("time")>=close)return false;
        if(!Numbers.finite(nav)||nav<=0)return false;
        h.put(new JSONObject().put("type","Ekstre değeri").put("time",close).put("amount",nav)
            .put("source","Yahoo · gecikmeli kapanış").put("id","close-"+close));
        return true;
    }
    public static String graph(JSONArray events)throws JSONException{
        List<Double> values=new ArrayList<>();
        for(int i=events.length()-1;i>=0&&values.size()<30;i--){
            JSONObject e=events.getJSONObject(i);
            if("Ekstre değeri".equals(e.getString("type")))values.add(e.getDouble("amount"));
        }
        if(values.size()<2)return "";
        Collections.reverse(values);
        double low=Collections.min(values),high=Collections.max(values);
        StringBuilder chart=new StringBuilder("\nNakit dahil değer · eski → yeni\n");
        for(double v:values)chart.append("▁▂▃▄▅▆▇█".charAt(high==low?3:(int)Math.round(7*(v-low)/(high-low))));
        return chart+String.format(Locale.US,"\n%.2f – %.2f TL · para hareketleri dahil",low,high);
    }
}

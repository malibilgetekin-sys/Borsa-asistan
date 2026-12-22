package com.kisiselborsa.asistani;
import org.json.*;

public final class DepthScreen {
    public static boolean supported(int n){return n==10||n==15||n==20||n==25;}
    public static int check(JSONObject book,int expected)throws JSONException{
        JSONArray bids=book.getJSONArray("bids"),asks=book.getJSONArray("asks");
        if(!supported(expected)||bids.length()!=expected||asks.length()!=expected)throw new JSONException("Eksik derinlik");
        double lastBid=Double.POSITIVE_INFINITY,lastAsk=0;
        for(int i=0;i<expected;i++){
            JSONObject b=bids.getJSONObject(i),a=asks.getJSONObject(i);
            double bid=b.getDouble("price"),ask=a.getDouble("price");
            if(!(bid>0&&bid<lastBid&&ask>lastAsk&&ask>bid&&ask<Double.POSITIVE_INFINITY
               &&positive(b.getDouble("quantity"))&&positive(a.getDouble("quantity"))))throw new JSONException("Kademe sırası veya miktar hatalı");
            lastBid=bid;lastAsk=ask;
        }
        return expected;
    }
    static boolean positive(double v){return v>0&&v<Double.POSITIVE_INFINITY;}
    public static String read(JSONObject data,String symbol,int n,long now)throws JSONException{
        JSONObject book=data.getJSONObject("order_book");
        long age=data.getLong("max_age_ms"),stamp=book.getLong("exchange_ts_ms"),seen=data.getLong("observed_ms");
        if(!symbol.equals(book.getString("symbol"))||book.getString("source").trim().isEmpty()||
           stamp<=0||stamp>seen||seen>now||age<1||age>60000||now-stamp>age)throw new JSONException("Güncellik doğrulanamadı");
        int count=check(book,data.getInt("depth_levels"));
        if(!supported(n)||count<n)return symbol+" · "+count+" kademe geldi. Seçilen derinlik yok.";
        StringBuilder out=new StringBuilder(symbol+" · "+book.getString("source")+" · "+n+"/"+count+" kademe\nAnlık görüntü · canlılığı doğrulanmadı\nLot    Alış  |  Satış    Lot");
        for(int i=0;i<n;i++){
            JSONObject b=book.getJSONArray("bids").getJSONObject(i),a=book.getJSONArray("asks").getJSONObject(i);
            out.append("\n").append(b.get("quantity")).append("   ").append(b.get("price")).append("  |  ").append(a.get("price")).append("   ").append(a.get("quantity"));
        }
        return out.toString();
    }
}

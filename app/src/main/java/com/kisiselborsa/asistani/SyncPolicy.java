package com.kisiselborsa.asistani;
import org.json.*;
import java.security.MessageDigest;
import java.util.*;

public final class SyncPolicy {
    public static String direction(String base,String remote,String prior,String local,boolean empty){
        if(base.equals(remote))return prior.equals(local)?"same":"send";
        if(remote.isEmpty())return "conflict";
        return (prior.equals(local)||base.isEmpty()&&empty)?"receive":"conflict";
    }
    public static JSONObject clean(JSONObject b)throws Exception{
        if(b.getInt("schema")!=2)throw new IllegalArgumentException();
        JSONObject copy=new JSONObject(b.toString());
        JSONArray rows=copy.getJSONArray("items");
        if(rows.length()>0)new PortfolioTransfer(new JSONObject(copy.toString()).put("schema",1).toString());
        for(int i=0;i<rows.length();i++){
            JSONObject row=rows.getJSONObject(i),clean=new JSONObject();
            for(String k:new String[]{"code","lot","cost","charges"})if(row.has(k))clean.put(k,row.get(k));
            clean.put("price",0).put("quoteStatus","awaiting_quote");
            rows.put(i,clean);
        }
        Set<String> ids=new HashSet<>();
        JSONArray h=copy.getJSONArray("history");
        for(int i=0;i<h.length();i++){
            String id=h.getJSONObject(i).getString("id");
            if(id.trim().isEmpty()||!ids.add(id))throw new IllegalArgumentException();
        }
        Journal.overview(copy);
        return copy;
    }
    public static String digest(byte[] bytes)throws Exception{
        StringBuilder b=new StringBuilder();
        for(byte x:MessageDigest.getInstance("SHA-256").digest(bytes))b.append(String.format(Locale.ROOT,"%02x",x&255));
        return b.toString();
    }
    // Keep holdings, cash and transactions atomic. Fee preferences are independent.
    static final String[] groups={"ledger","buyFeeRate","sellFeeRate"};
    public static JSONObject fingerprints(JSONObject doc)throws Exception{
        JSONObject hashes=new JSONObject();
        JSONObject ledger=new JSONObject(doc.toString());
        ledger.remove("buyFeeRate");
        ledger.remove("sellFeeRate");
        for(String k:groups){
            String value=k.equals("ledger")?ledger.toString():doc.optString(k,"missing");
            hashes.put(k,digest(value.getBytes("UTF-8")));
        }
        return hashes;
    }
    public static JSONObject merge(JSONObject base,JSONObject left,JSONObject right)throws Exception{
        JSONObject a=fingerprints(left),b=fingerprints(right),out=null;
        for(String k:groups){
            String prior=base.getString(k),x=a.getString(k),y=b.getString(k);
            if(!x.equals(y)&&!prior.equals(x)&&!prior.equals(y))throw new IllegalArgumentException();
            JSONObject winner=prior.equals(x)?right:left;
            if(k.equals("ledger"))out=new JSONObject(winner.toString());
            else out.put(k,winner.opt(k));
        }
        return clean(out);
    }
}

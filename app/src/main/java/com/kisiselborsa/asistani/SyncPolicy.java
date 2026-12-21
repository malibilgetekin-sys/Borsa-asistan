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
        JSONArray h=doc.getJSONArray("history");
        hashes.put("count",h.length()).put("history",digest(h.toString().getBytes("UTF-8")));
        JSONObject rows=new JSONObject();
        for(JSONObject row:index(doc).values())rows.put(row.getString("code"),digest(row.toString().getBytes("UTF-8")));
        hashes.put("rows",rows).put("cash",digest((doc.has("cash")?Double.toString(doc.getDouble("cash")):"missing").getBytes("UTF-8")));
        return hashes;
    }
    public static JSONObject merge(JSONObject base,JSONObject left,JSONObject right)throws Exception{
        JSONObject a=fingerprints(left),b=fingerprints(right),out=null;
        for(String k:groups){
            String prior=base.getString(k),x=a.getString(k),y=b.getString(k);
            if(!x.equals(y)&&!prior.equals(x)&&!prior.equals(y)){
                if(!k.equals("ledger"))throw new IllegalArgumentException();
                out=combine(base,left,right);
                continue;
            }
            JSONObject winner=prior.equals(x)?right:left;
            if(k.equals("ledger"))out=new JSONObject(winner.toString());
            else out.put(k,winner.opt(k));
        }
        return clean(out);
    }
    static Map<String,JSONObject> index(JSONObject b)throws Exception{
        Map<String,JSONObject> rows=new LinkedHashMap<>();
        JSONArray a=b.getJSONArray("items");
        for(int i=0;i<a.length();i++){
            JSONObject row=a.getJSONObject(i);
            if(rows.put(row.getString("code"),row)!=null)throw new IllegalArgumentException();
        }
        return rows;
    }
    // Only reconcile independent, journaled trades. Never invent ordering for a shared stock.
    static JSONObject combine(JSONObject base,JSONObject left,JSONObject right)throws Exception{
        JSONObject out=new JSONObject(left.toString());
        int n=base.getInt("count");
        JSONArray h=new JSONArray();
        Map<String,JSONObject> rows=index(out);
        List<JSONObject> extra=new ArrayList<>();
        Set<String> used=new HashSet<>();
        for(JSONObject side:new JSONObject[]{left,right}){
            JSONArray events=side.getJSONArray("history"),prefix=new JSONArray();
            for(int i=0;i<n;i++)prefix.put(events.getJSONObject(i));
            if(!digest(prefix.toString().getBytes("UTF-8")).equals(base.getString("history")))throw new IllegalArgumentException();
            if(side==left)h=prefix;
            JSONObject orig=base.getJSONObject("rows"),now=fingerprints(side).getJSONObject("rows");
            Set<String> touched=new HashSet<>(),keys=new HashSet<>();
            double delta=0;
            for(int i=n;i<events.length();i++){
                JSONObject e=events.getJSONObject(i);
                if(!Arrays.asList("Alış","Satış","Temettü").contains(e.getString("type")))throw new IllegalArgumentException();
                touched.add(e.getString("code"));extra.add(e);delta+=e.getDouble("delta");
            }
            if(touched.isEmpty()||!Collections.disjoint(used,touched))throw new IllegalArgumentException();
            used.addAll(touched);
            for(JSONObject obj:new JSONObject[]{orig,now}){
                Iterator<String> it=obj.keys();while(it.hasNext())keys.add(it.next());
            }
            for(String code:keys)if(!touched.contains(code)&&!orig.optString(code).equals(now.optString(code)))throw new IllegalArgumentException();
            if(side.has("cash")){
                double initial=side.getDouble("cash")-delta;
                String cash=Double.toString(initial);
                if(!digest(cash.getBytes("UTF-8")).equals(base.getString("cash")))throw new IllegalArgumentException();
                if(side==right){
                    double balance=out.getDouble("cash")+delta;
                    if(balance<0)throw new IllegalArgumentException();
                    out.put("cash",balance);
                }
            }else if(!digest("missing".getBytes("UTF-8")).equals(base.getString("cash")))throw new IllegalArgumentException();
            if(side==right){
                Map<String,JSONObject> r=index(side);
                for(String code:touched)if(r.containsKey(code))rows.put(code,r.get(code));else rows.remove(code);
            }
        }
        Collections.sort(extra,(x,y)->Long.compare(x.optLong("time"),y.optLong("time")));
        for(JSONObject e:extra)h.put(e);
        return out.put("items",new JSONArray(rows.values())).put("history",h);
    }
    // Explicit review only. Do not infer order or silently drop either branch.
    public static JSONObject reviewTrades(JSONObject base,JSONObject left,JSONObject right)throws Exception{
        int n=base.getInt("count");
        for(JSONObject doc:new JSONObject[]{left,right}){
            JSONObject fp=fingerprints(doc);
            for(String k:new String[]{"buyFeeRate","sellFeeRate"})
                if(!fp.getString(k).equals(base.getString(k)))throw new IllegalArgumentException();
            JSONArray h=doc.getJSONArray("history"),prefix=new JSONArray();
            for(int i=0;i<n;i++)prefix.put(h.get(i));
            if(n>=h.length()||!digest(prefix.toString().getBytes("UTF-8")).equals(base.getString("history")))throw new IllegalArgumentException();
            long last=n==0?0:h.getJSONObject(n-1).getLong("time");
            double cash=doc.getDouble("cash");
            for(int i=h.length()-1;i>=n;i--)cash-=h.getJSONObject(i).getDouble("delta");
            if(!digest(Double.toString(cash).getBytes("UTF-8")).equals(base.getString("cash")))throw new IllegalArgumentException();
            Set<String> changed=new HashSet<>();
            for(int i=n;i<h.length();i++){
                JSONObject e=h.getJSONObject(i);
                if(e.getLong("time")<=last||!Arrays.asList("Alış","Satış").contains(e.getString("type")))throw new IllegalArgumentException();
                last=e.getLong("time");
                changed.add(e.getString("code"));
            }
            JSONObject orig=base.getJSONObject("rows"),now=fp.getJSONObject("rows");
            for(JSONObject rows:new JSONObject[]{orig,now}){
                Iterator<String> keys=rows.keys();
                while(keys.hasNext()){
                    String k=keys.next();
                    if(!changed.contains(k)&&!orig.optString(k).equals(now.optString(k)))throw new IllegalArgumentException();
                }
            }
        }
        JSONObject out=left,other=right;
        if(left.getJSONArray("history").getJSONObject(n).getLong("time")>right.getJSONArray("history").getJSONObject(n).getLong("time")){
            out=right;other=left;
        }
        JSONArray h=out.getJSONArray("history"),add=other.getJSONArray("history");
        long last=h.getJSONObject(h.length()-1).getLong("time");
        if(h.length()+add.length()-2*n>150||!out.has("cash")||!other.has("cash"))throw new IllegalArgumentException();
        for(int i=n;i<add.length();i++){
            JSONObject e=add.getJSONObject(i);
            long t=e.getLong("time"),lots=e.getLong("lot");
            double price=e.getDouble("price");
            if(t<=last||lots<=0||lots!=e.getDouble("lot")||price<=0)throw new IllegalArgumentException();
            String type=e.getString("type");
            double fee=price*lots*out.optDouble(type.equals("Alış")?"buyFeeRate":"sellFeeRate",.0009);
            double extra=e.getDouble("charges")-fee;
            if(extra < -1e-8)throw new IllegalArgumentException();
            out=Journal.apply(out,e.getString("id"),type,e.getString("code"),lots,price,Math.max(0,extra),t);
            JSONArray events=out.getJSONArray("history");
            if(Math.abs(events.getJSONObject(events.length()-1).getDouble("delta")-e.getDouble("delta"))>1e-8)throw new IllegalArgumentException();
            last=t;
        }
        return clean(out);
    }
}

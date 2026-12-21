package com.kisiselborsa.asistani;
import org.json.*;

// Only after the holder has checked the booked quantity and debit in a statement.
public final class Capital {
    public static JSONObject apply(JSONObject original,String reference,String kind,String from,String to,long quantity,double debit,long time)throws Exception{
        if(!reference.matches("[A-Za-z0-9._/-]{4,80}")||quantity<1||quantity>1000000000000L||
            !to.matches("[A-Z0-9]{3,12}")||!Numbers.finite(debit)||debit<0||time<=0)throw new IllegalArgumentException();
        JSONObject doc=new JSONObject(original.toString());
        JSONArray rows=doc.getJSONArray("items"),history=doc.getJSONArray("history");
        String id="action:"+reference+":"+from;
        for(int i=0;i<history.length();i++)if(history.getJSONObject(i).getString("id").equals(id))throw new IllegalArgumentException();
        JSONObject row=null;
        for(int i=0;i<rows.length();i++){
            JSONObject r=rows.getJSONObject(i);
            if(from.equals(r.getString("code")))row=r;
            else if(to.equals(r.getString("code")))throw new IllegalArgumentException();
        }
        if(row==null)throw new IllegalArgumentException();
        double old=row.getDouble("lot"),cost=row.getDouble("cost");
        boolean paid=kind.equals("Bedelli");
        if(paid!=(debit>0)||old!=Math.floor(old))throw new IllegalArgumentException();
        switch(kind){
            case "Kod değişimi":if(quantity!=old||from.equals(to))throw new IllegalArgumentException();break;
            case "Birleşme":if(from.equals(to))throw new IllegalArgumentException();break;
            case "Bedelli":case "Bedelsiz":if(quantity<=old||!from.equals(to))throw new IllegalArgumentException();break;
            case "Bölünme":if(!from.equals(to)||quantity==old)throw new IllegalArgumentException();break;
            default:throw new IllegalArgumentException();
        }
        if(paid){
            double cash=doc.getDouble("cash")-debit;
            if(cash<0)throw new IllegalArgumentException();
            doc.put("cash",cash);
        }
        double unit=(old*cost+debit)/quantity;
        row.put("code",to).put("lot",quantity).put("cost",unit).put("price",0).put("quoteStatus","awaiting_quote");
        history.put(new JSONObject().put("id",id).put("type",kind).put("time",time).put("code",to)
            .put("lot",quantity).put("price",unit).put("charges",0).put("previousCode",from)
            .put("previousLot",old).put("previousCost",cost).put("delta",-debit));
        SyncPolicy.clean(doc);
        return doc;
    }
    // Every allocation is supplied by the holder's booked statement, never by a ratio guess.
    public static JSONObject allocations(JSONObject before,String reference,String from,String legs,
        double fraction,double cashNet,double cashBasis,long time)throws Exception{
        if(!reference.matches("[A-Za-z0-9._/-]{4,80}")||time<=0||!Numbers.finite(fraction)||fraction<0||fraction>=1||
            !Numbers.finite(cashNet)||cashNet<0||!Numbers.finite(cashBasis)||cashBasis<0||
            (fraction==0&&(cashNet!=0||cashBasis!=0))||(fraction>0&&(cashNet==0||cashBasis==0)))
            throw new IllegalArgumentException();
        JSONObject doc=new JSONObject(before.toString()),source=null;
        JSONArray rows=doc.getJSONArray("items"),h=doc.getJSONArray("history"),parts=new JSONArray();
        String id="action:"+reference+":"+from;
        for(int i=0;i<h.length();i++)if(id.equals(h.getJSONObject(i).getString("id")))throw new IllegalArgumentException();
        for(int i=0;i<rows.length();i++)if(from.equals(rows.getJSONObject(i).getString("code"))){
            source=rows.getJSONObject(i);rows.remove(i);break;
        }
        if(source==null)throw new IllegalArgumentException();
        java.math.BigDecimal prior=java.math.BigDecimal.valueOf(source.getDouble("cost"))
             .multiply(java.math.BigDecimal.valueOf(source.getLong("lot")))
             .add(java.math.BigDecimal.valueOf(source.optDouble("charges",0)));
        java.math.BigDecimal total=java.math.BigDecimal.valueOf(cashBasis);
        for(String line:legs.trim().split("[\\r\\n]+")){
            String[] col=line.trim().split("\\s+");
            if(col.length!=4)throw new IllegalArgumentException();
            String symbol=col[0].toUpperCase(java.util.Locale.ROOT);
            long n=Long.parseLong(col[1]);
            java.math.BigDecimal basis=new java.math.BigDecimal(col[2].replace(',','.'));
            java.math.BigDecimal charges=new java.math.BigDecimal(col[3].replace(',','.'));
            if(n<=0||n>1000000000000L||basis.signum()<=0||charges.signum()<0||!symbol.matches("[A-Z][A-Z0-9]{2,11}"))throw new IllegalArgumentException();
            total=total.add(basis).add(charges);
            JSONObject leg=new JSONObject().put("code",symbol).put("lot",n).put("cost",basis.doubleValue()/n)
                .put("charges",charges.doubleValue()).put("price",0).put("quoteStatus","awaiting_quote");
            rows.put(leg);parts.put(leg);
        }
        if(total.subtract(prior).abs().compareTo(new java.math.BigDecimal("0.000001"))>0)throw new IllegalArgumentException();
        JSONObject event=new JSONObject().put("id",id).put("type","Ekstre dönüşümü").put("time",time)
            .put("amount",cashNet).put("delta",cashNet).put("previousCode",from).put("parts",parts)
            .put("fraction",fraction).put("fractionBasis",cashBasis);
        if(fraction>0){
            doc.put("cash",doc.getDouble("cash")+cashNet);
            event.put("net",cashNet-cashBasis);
        }
        h.put(event);
        SyncPolicy.clean(doc);
        return doc;
    }
}

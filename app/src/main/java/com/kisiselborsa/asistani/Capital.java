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
}

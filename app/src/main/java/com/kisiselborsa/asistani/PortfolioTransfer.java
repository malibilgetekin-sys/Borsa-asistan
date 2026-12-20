package com.kisiselborsa.asistani;

import org.json.*;
import java.util.HashSet;

/** Accept holdings and fees only. Re-fetch market values after transfer. */
public final class PortfolioTransfer {
    public final JSONArray items=new JSONArray();
    public final Float buy, sell;

    private static double value(JSONObject row, String field) throws JSONException {
        if(!(row.get(field) instanceof Number)) throw new JSONException("number");
        double n=row.getDouble(field);
        if(!Numbers.finite(n)) throw new JSONException("finite");
        return n;
    }
    private static Float fee(JSONObject data,String key) throws JSONException {
        if(!data.has(key)) return null;
        double n=value(data,key);
        if(n<0 || n>=1 || (float)n>=1) throw new JSONException("fee");
        return (float)n;
    }
    public PortfolioTransfer(String raw) throws JSONException {
        JSONObject data=new JSONObject(raw);
        if(value(data,"schema")!=1) throw new JSONException("schema");
        buy=fee(data,"buyFeeRate");
        sell=fee(data,"sellFeeRate");
        HashSet<String> codes=new HashSet<>();
        JSONArray source=data.getJSONArray("items");
        if(source.length()<1) throw new JSONException("empty");
        for(int i=0;i<source.length();i++){
            JSONObject row=source.getJSONObject(i);
            String code=row.getString("code");
            double lots=value(row,"lot"),cost=value(row,"cost");
            if(!(row.get("code") instanceof String) || !code.matches("[A-Z0-9.]{3,12}") ||
                    !codes.add(code) || lots<=0 || lots!=Math.rint(lots) || lots>9007199254740991L ||
                    cost<=0 || !Numbers.finite(lots*cost)) throw new JSONException("holding");
            items.put(new JSONObject().put("code",code).put("lot",lots).put("cost",cost)
                    .put("price",0).put("quoteStatus","awaiting_quote").put("priceSource","none"));
        }
    }
}

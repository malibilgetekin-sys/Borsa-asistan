package com.kisiselborsa.asistani;

import java.util.Collections;
import java.util.Set;

public class VisibleQuoteTest {
    static final Set<String> allowed=Collections.singleton("TEST");
    static VisibleQuote quote(String price,String volume){
        VisibleQuote q=new VisibleQuote();
        q.pair("Hisse","TEST");
        q.pair("Son Fiyat",price);
        q.pair("Alış","18,90");
        q.pair("Satış","18,92");
        if(volume!=null)q.pair("Hacim (Lot)",volume);
        return q;
    }
    public static void main(String[] args){
        VisibleQuote q=quote("18,91","123");
        assert q.preview(allowed).contains("Doğrulanmamış");
        assert q.preview(Collections.singleton("OTHER"))==null;
        q.pair("Hisse","TEST");
        assert q.preview(allowed)==null;
        for(String price:new String[]{"18.91","19,00","NaN","18,9","0,00"})
            assert quote(price,"123").preview(allowed)==null;
        for(String volume:new String[]{null,"0","1M","1.000"})
            assert quote("18,91",volume).preview(allowed)==null;
        for(String risk:new String[]{"GİRİŞ","Şifre","Emir ver","Portföy","Gecikmeli","OTP"}){
            q=quote("18,91","123");
            q.inspect(risk);
            assert q.preview(allowed)==null;
        }
        System.out.println("18 preview checks passed");
    }
}

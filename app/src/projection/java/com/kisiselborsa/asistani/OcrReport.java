package com.kisiselborsa.asistani;

import java.util.*;

/** Local test output only. No quote, trading, notification or network interfaces. */
final class OcrReport {
    private static final String[] TYPES={"Fiyat","Hacim","Kademe","AKD","AKDE"};
    private final Map<String,String> samples=new LinkedHashMap<>();
    private int frames, delayed, errors, sensitive;
    private String issue="Yok";

    void error(String reason){errors++;issue=reason;}
    void discard(){samples.clear();}
    boolean accept(TrialPage p,Set<String> allowed,int depth,long seconds){
        frames++;
        if(p.quote.sensitive()){
            sensitive++;
            discard();
            return false;
        }
        if(p.quote.delayed())delayed++;
        if(p.quote.oversized()){error("Metin sınırı aşıldı.");discard();return false;}
        String code=p.fields.get("Hisse");
        if(p.counts.isEmpty()){error("Metin okunamadı. Korumalı ekran olabilir.");return true;}
        if(code==null){error("Hisse/Sembol etiketi okunamadı.");return true;}
        if(!allowed.contains(code)){error("Farklı hisse kodu.");return true;}
        if(p.duplicate||!p.once(code)){error("Birden çok kod veya tekrarlı alan.");return true;}
        String tag=seconds+" sn · "+(p.quote.delayed()?"GECİKMELİ":delayed>0?"Oturumda GECİKMELİ uyarısı görüldü":"Güncellik bilinmiyor")+" · ";
        String price=p.fields.get("Son Fiyat"),bid=p.fields.get("Alış"),ask=p.fields.get("Satış");
        String vol=p.fields.get("Hacim (Lot)");
        boolean bad=false;
        if(valid(price)&&valid(bid)&&valid(ask)){
            double a=num(bid),b=num(ask),v=num(price);
            if(a<b && a<=v && v<=b)
                samples.put(code+"/Fiyat",tag+price+" · Alış "+bid+" · Satış "+ask);
            else{error("Fiyat ve makas tutarsız.");bad=true;}
        }else if(valid(price)&&bid==null&&ask==null){
            samples.put(code+"/Fiyat",tag+price+" · Alış/satış yok");
        }else if(price!=null||bid!=null||ask!=null){error("Fiyat biçimi veya makas eksik.");bad=true;}
        if(vol!=null){
            if(vol.matches("[1-9][0-9]{0,14}"))samples.put(code+"/Hacim",tag+vol+" lot");
            else{error("Hacim biçimi hatalı.");bad=true;}
        }
        boolean table=false;
        for(Map.Entry<String,String> e:p.tables(depth).entrySet()){
            if(e.getValue().contains("okunamadı"))continue;
            table=true;
            samples.put(code+"/"+e.getKey(),tag+e.getValue());
        }
        if(!bad && !table && price==null && vol==null)error("Tablo veya sayısal alan seçilemedi.");
        return true;
    }
    private static double num(String v){return Double.parseDouble(v.replace(',','.'));}
    private static boolean valid(String v){return v!=null&&v.matches(TrialPage.PRICE)&&num(v)>0;}
    String render(Set<String> symbols,String message){
        StringBuilder out=new StringBuilder("YALNIZ OCR TESTİ · Canlı analiz, stop ve alarm dışı\n");
        out.append(frames+" kare · "+message+"\nHassas ekran eşleşmesi · "+sensitive+
            "\nGecikmeli ibareli kare · "+delayed+"\nOCR ayrıştırma hatası · "+errors+" · Son hata · "+issue);
        for(String code:symbols){
            out.append("\n\n"+code+" · Son okunabilen örnekler");
            for(String kind:TYPES){
                String value=samples.get(code+"/"+kind);
                out.append("\n"+kind+" · "+(value==null?"Okunamadı":value));
            }
        }
        return out.toString();
    }
}

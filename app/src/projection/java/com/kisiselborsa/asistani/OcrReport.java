package com.kisiselborsa.asistani;

import java.util.*;

/** Local test output only. No quote, trading, notification or network interfaces. */
final class OcrReport {
    private static final String[] TYPES={"Fiyat","Hacim","Adet","Kademe","AKD","AKDE"};
    private final Map<String,String> samples=new LinkedHashMap<>();
    private int frames, delayed, errors, sensitive;
    private String issue="Yok", safety="Yok", quality="Ölçülmedi";
    private final Map<String,Integer> counts=new LinkedHashMap<>();
    void quality(int w,int h,List<OcrRows.Word> words){
        int[] sizes=new int[words.size()];
        for(int i=0;i<sizes.length;i++)sizes[i]=words.get(i).height;
        Arrays.sort(sizes);
        int median=sizes.length==0?0:sizes[sizes.length/2];
        quality=w+"×"+h+" · "+sizes.length+" kelime · ortanca yükseklik "+median+" px"+
            (median==0?" · Q00":median<16?" · Q01 küçük metin":"");
    }

    void error(String reason){errors++;issue=reason;
        String key=reason.split(" ")[0];
        counts.put(key,counts.containsKey(key)?counts.get(key)+1:1);}
    void discard(){samples.clear();}
    boolean accept(TrialPage p,Set<String> allowed,int depth,long seconds){
        frames++;
        if(p.quote.sensitive()){
            sensitive++;safety=p.quote.reason();
            discard();
            return false;
        }
        if(p.quote.delayed())delayed++;
        if(p.quote.oversized()){error("O01 Metin sınırı aşıldı.");discard();return false;}
        String code=p.fields.get("Hisse");
        if(p.counts.isEmpty()){error("O02 Metin okunamadı. Korumalı ekran olabilir.");return true;}
        if(code==null){error("O03 Etiket veya üst başlıkta tam kod yok.");return true;}
        if(!allowed.contains(code)){error("O04 Farklı hisse kodu.");return true;}
        if(p.duplicate||!p.once(code)){error("O05 Birden çok kod veya tekrarlı alan.");return true;}
        String tag=seconds+" sn · "+(p.quote.delayed()?"GECİKMELİ":delayed>0?"Oturumda GECİKMELİ uyarısı görüldü":"Güncellik bilinmiyor")+" · ";
        String price=p.fields.get("Son Fiyat"),bid=p.fields.get("Alış"),ask=p.fields.get("Satış");
        String vol=p.fields.get("Hacim (Lot)");
        boolean bad=false;
        if(valid(price)&&valid(bid)&&valid(ask)){
            double a=num(bid),b=num(ask),v=num(price);
            if(a<b && a<=v && v<=b)
                samples.put(code+"/Fiyat",tag+price+" · Alış "+bid+" · Satış "+ask);
            else{error("O06 Fiyat ve makas tutarsız.");bad=true;}
        }else if(valid(price)&&bid==null&&ask==null){
            String label=p.fields.containsKey("Başlık")
                    ?seconds+" sn · Başlık · Güncellik doğrulanmadı · "+price
                    :tag+price+" · Alış/satış yok";
            samples.put(code+"/Fiyat",label);
        }else if(price!=null||bid!=null||ask!=null){error("O07 Fiyat biçimi veya makas eksik.");bad=true;}
        if(vol!=null){
            if(vol.matches("[1-9][0-9]{0,14}"))samples.put(code+"/Hacim",tag+vol+" lot");
            else{error("O08 Hacim biçimi hatalı.");bad=true;}
        }
        boolean amount=false;
        for(String name:new String[]{"Adet","Hacim"}){
            String value=p.fields.get(name);
            if(value!=null && p.quote.delayed()){
                samples.put(code+"/"+name,tag+value);
                amount=true;
            }
        }
        boolean table=false;
        for(Map.Entry<String,String> e:p.tables(depth).entrySet()){
            if(e.getValue().contains("okunamadı"))continue;
            table=true;
            samples.put(code+"/"+e.getKey(),tag+e.getValue());
        }
        if(!amount && !bad && !table && price==null && vol==null)error("O09 Tablo veya sayısal alan seçilemedi.");
        return true;
    }
    private static double num(String v){return Double.parseDouble(v.replace(',','.'));}
    private static boolean valid(String v){return v!=null&&v.matches(TrialPage.PRICE)&&num(v)>0;}
    String render(Set<String> symbols,String message){
        StringBuilder out=new StringBuilder("YALNIZ OCR TESTİ · Canlı analiz, stop ve alarm dışı\n");
        out.append(frames+" kare · "+message+"\nHassas ekran eşleşmesi · "+sensitive+
            "\nGecikmeli ibareli kare · "+delayed+"\nOCR ayrıştırma hatası · "+errors+" · Son hata · "+issue);
        out.append("\nKoruma · "+safety+"\nOCR kodları · "+counts+"\nSon kare · "+quality);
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

package com.kisiselborsa.asistani;

import java.util.*;

/** Device trial only. No raw node text is retained in the session report. */
final class TrialPage {
    final VisibleQuote quote=new VisibleQuote();
    final Map<String,Integer> counts=new HashMap<>();
    final List<String[]> rows=new ArrayList<>();
    final Map<String,String> fields=new HashMap<>();
    boolean duplicate;
    static final String PRICE="[0-9]{1,10},[0-9]{2,4}", LOT="[0-9]{1,15}";
    void text(String s){
        quote.inspect(s);
        if(!s.isEmpty())counts.put(s,(counts.containsKey(s)?counts.get(s):0)+1);
    }
    boolean once(String s){return counts.containsKey(s)&&counts.get(s)==1;}
    void row(String... v){
        if(v.length==2){
            String key=v[0];
            if(key.equals("Sembol"))key="Hisse";
            if(key.equals("Son"))key="Son Fiyat";
            quote.pair(key,v[1]);
            if(Arrays.asList("Hisse","Alış","Satış","Son Fiyat","Hacim (Lot)").contains(key)
                && fields.put(key,v[1])!=null)duplicate=true;
        }
        if(v.length==3||v.length==4)rows.add(v);
    }
    boolean safe(){return !duplicate && !quote.blocked();}
    boolean detail(String s){
        return safe() && once(s) && s.equals(fields.get("Hisse"));
    }
    boolean watch(String a,String b){
        return safe() && !a.equals(b) && once(a)&&once(b) && !fields.containsKey("Hisse")
            && (once("İzleme Listem")||once("İzleme Listesi")||once("Favorilerim"))
            && !counts.containsKey("Al")&&!counts.containsKey("Sat");
    }
    Map<String,String> report(String s,int levels){
        Map<String,String> parts=new LinkedHashMap<>();
        if(!detail(s))return parts;
        StringBuilder out=new StringBuilder();
        String full=quote.preview(Collections.singleton(s));
        if(full!=null)out.append(full);
        else {
            out.append(s+" · Eksik veya tutarsız fiyat/hacim");
            for(String k:new String[]{"Son Fiyat","Alış","Satış","Hacim (Lot)"}){
                String v=fields.get(k);
                out.append("\n"+k+" "+(v!=null&&v.matches(k.startsWith("Hacim")?LOT:PRICE)?v:"okunamadı"));
            }
        }
        parts.put("Fiyat",out.toString());
        parts.putAll(tables(levels));
        return parts;
    }
    Map<String,String> tables(int levels){
        Map<String,String> parts=new LinkedHashMap<>();
        if(duplicate || quote.sensitive() || quote.oversized())return parts;
        for(String type:new String[]{"Kademe","AKD","AKDE"}){
            boolean book=type.equals("Kademe");
            String[] header=book?new String[]{"Alış Lot","Alış","Satış","Satış Lot"}:
                                  new String[]{"Kurum","Alış","Satış"};
            boolean active=false;
            int n=0;
            StringBuilder data=new StringBuilder();
            if(book || (once(type)&&!counts.containsKey(type.equals("AKD")?"AKDE":"AKD"))){
                for(String[] r:rows){
                    if(!active){active=Arrays.equals(header,r);continue;}
                    if(book){
                        if(r.length!=4||!r[0].matches(LOT)||!r[1].matches(PRICE)
                            ||!r[2].matches(PRICE)||!r[3].matches(LOT))break;
                    }else if(r.length!=3||!r[0].matches("[A-ZÇĞİÖŞÜ][A-ZÇĞİÖŞÜ ._-]{1,30}")
                        ||!r[1].matches(LOT)||!r[2].matches(LOT))break;
                    data.append("\n"+join(r));
                    if(++n==(book?levels:25))break;
                }
            }
            parts.put(type,type+" · "+(n==0?"başlık veya satır okunamadı":n+(book?"/"+levels:"")+" satır"+data));
        }
        return parts;
    }
    private static String join(String[] row){
        StringBuilder s=new StringBuilder();
        for(String v:row){if(s.length()>0)s.append(" | ");s.append(v);}
        return s.toString();
    }
}

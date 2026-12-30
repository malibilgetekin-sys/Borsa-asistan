package com.kisiselborsa.asistani;

import java.util.*;
import java.util.regex.Pattern;

/** Untrusted accessibility observations. Never a market data source by themselves. */
final class VisibleQuote {
    private static final int FLAGS=Pattern.CASE_INSENSITIVE | Pattern.UNICODE_CASE;
    private static final Pattern AUTH=Pattern.compile("giriş|şifre|parola|doğrula|\\bpin\\b|otp|login|password|giris|sifre|dogrula",FLAGS);
    private static final Pattern ACCOUNT=Pattern.compile("hesap|portföy|portfoy|bakiye|iban|müşteri no",FLAGS);
    private static final Pattern ORDER=Pattern.compile("emir|emri|order|alım satım|alim satim",FLAGS);
    private static final Pattern PUBLIC_TERM=Pattern.compile("\\b(demir|kardemir|erdemir|isdemir|demirtaş)\\b",FLAGS);
    private String reason="";
    String reason(){return reason;}
    private static final List<String> LABELS = Arrays.asList("Hisse","Son Fiyat","Alış","Satış","Hacim (Lot)");
    private final Map<String,String> values = new HashMap<>();
    private static final Pattern DELAY=Pattern.compile("gecikme|gecikmeli|delayed|delay|gecikmiş",Pattern.CASE_INSENSITIVE|Pattern.UNICODE_CASE);
    private boolean denied, sensitive, delayed, oversized;
    boolean sensitive(){return sensitive;}
    boolean delayed(){return delayed;}
    boolean oversized(){return oversized;}

    void inspect(String text) {
        if(AUTH.matcher(text).find())reason="S01";
        else if(ACCOUNT.matcher(text).find())reason="S02";
        else if(ORDER.matcher(PUBLIC_TERM.matcher(text).replaceAll(" ")).find())reason="S03";
        sensitive |= !reason.isEmpty();
        delayed |= DELAY.matcher(text).find();
        oversized |= text.length()>256;
        denied |= sensitive || oversized || delayed;
    }

    void pair(String label,String value) {
        if (LABELS.contains(label) && values.put(label,value)!=null) denied=true;
    }

    private static long units(String value) {
        if (!value.matches("(0|[1-9][0-9]{0,9}),[0-9]{2,4}")) return -1;
        int comma=value.indexOf(',');
        return Long.parseLong(value.substring(0,comma)+(value.substring(comma+1)+"0000").substring(0,4));
    }

    boolean blocked(){return denied;}
    String preview(Set<String> allowed) {
        if (denied || values.size()!=LABELS.size()) return null;
        String symbol=values.get("Hisse"), volume=values.get("Hacim (Lot)");
        if (!allowed.contains(symbol) || !symbol.matches("[A-Z0-9]{2,12}") ||
            !volume.matches("[1-9][0-9]{0,14}")) return null;
        long bid=units(values.get("Alış")), ask=units(values.get("Satış")), last=units(values.get("Son Fiyat"));
        if (bid<=0 || bid>last || last>ask || bid>=ask) return null;
        return "Doğrulanmamış ekran okuması · veri zamanı bilinmiyor\n"+symbol+
            " · Son "+values.get("Son Fiyat")+" · Alış "+values.get("Alış")+
            " · Satış "+values.get("Satış")+" · Hacim "+volume+" lot";
    }
}

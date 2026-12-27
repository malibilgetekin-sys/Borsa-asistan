package com.kisiselborsa.asistani;

import java.util.*;
import java.util.regex.Pattern;

/** Untrusted accessibility observations. Never a market data source by themselves. */
final class VisibleQuote {
    private static final Pattern SENSITIVE = Pattern.compile(
        "giriş|şifre|parola|doğrula|\\bpin\\b|otp|login|password|emir|order|hesap|portföy|bakiye|alım satım|gecikmeli|delayed",
        Pattern.CASE_INSENSITIVE | Pattern.UNICODE_CASE);
    private static final List<String> LABELS = Arrays.asList("Hisse","Son Fiyat","Alış","Satış","Hacim (Lot)");
    private final Map<String,String> values = new HashMap<>();
    private boolean denied;

    void inspect(String text) {
        if (text.length()>256 || SENSITIVE.matcher(text).find()) denied=true;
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

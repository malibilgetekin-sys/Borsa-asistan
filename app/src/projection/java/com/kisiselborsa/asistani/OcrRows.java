package com.kisiselborsa.asistani;

import java.util.*;
import java.util.regex.*;

/** One frame. No fuzzy ticker matches, guessed scales or digit substitutions. */
final class OcrRows {
    static final class Word {
        final String value;
        final int x,y,height;
        Word(String v,int x,int y,int h){value=v.trim();this.x=x;this.y=y;height=h;}
    }
    private static final Pattern HEADER=Pattern.compile("^(?:(?:Hisse|Sembol|Kod)\\s*:?\\s+)?(?:BIST:)?([A-Z][A-Z0-9]{1,11})(?:\\.E|\\.IS)?(?:\\s+.*)?$");
    private static final Pattern FIELD=Pattern.compile("(?iu)(?:^|\\s)(Son Fiyat|Son|Alış|Satış|Hacim \\(Lot\\)|Hacim Lot|İşlem Miktarı \\(Lot\\))\\s*:?\\s+([0-9][0-9.,]*)(?=\\s|$)");
    private static String normalize(String n){
        return n.matches("[1-9][0-9]{0,2}(?:[.][0-9]{3})+(?:,[0-9]{2,4})?")?n.replace(".",""):n;
    }
    static TrialPage parse(List<Word> words,Set<String> symbols){
        return parse(words,symbols,0);
    }
    static TrialPage parse(List<Word> words,Set<String> symbols,int height){
        TrialPage page=new TrialPage();
        if(words.size()>450)throw new IllegalArgumentException();
        words.sort(Comparator.comparingInt(w->w.y));
        int line=0;
        String title=null;
        boolean conflict=false;
        for(int i=0;i<words.size();){
            Word first=words.get(i);
            List<Word> row=new ArrayList<>();
            while(i<words.size()){
                Word w=words.get(i);
                if(w.y-first.y>Math.min(first.height,w.height)*0.45)break;
                String token=w.value.replaceFirst("^BIST:","").replaceFirst("[.](IS|E)$","");
                page.text(token);
                row.add(w);
                i++;
            }
            row.sort(Comparator.comparingInt(w->w.x));
            StringBuilder b=new StringBuilder();
            for(Word w:row)b.append(w.value).append(' ');
            String s=b.toString().trim().replaceAll("\\s+"," ");
            page.quote.inspect(s);
            boolean upper=++line<=6 && (height==0||first.y<height*0.35);
            Matcher head=HEADER.matcher(s);
            if(s.matches("(?iu)^(hisse|sembol|kod)\\s*:?\\s+.*") && s.contains(" ")){
                if(head.matches())page.row("Hisse",head.group(1));
                else conflict=true;
                continue;
            }
            if(upper && head.matches() && symbols.contains(head.group(1))){
                title=head.group(1);
                String[] parts=s.split(" ");
                if(parts.length==2&&normalize(parts[1]).matches(TrialPage.PRICE))
                    page.row("Son Fiyat",normalize(parts[1]));
                continue;
            }
            if(s.equalsIgnoreCase("Alış Lot Alış Satış Satış Lot")){
                page.row("Alış Lot","Alış","Satış","Satış Lot");continue;
            }
            if(s.equalsIgnoreCase("Kurum Alış Satış")){
                page.row("Kurum","Alış","Satış");continue;
            }
            Matcher field=FIELD.matcher(s);
            boolean parsed=false;
            while(field.find()){
                String label=field.group(1).toLowerCase(new Locale("tr","TR"));
                String key=label.startsWith("son")?"Son Fiyat":label.equals("alış")?"Alış":label.equals("satış")?"Satış":"Hacim (Lot)";
                page.row(key,normalize(field.group(2)));
                parsed=true;
            }
            if(parsed)continue;
            int sep=s.lastIndexOf(' ');
            if(sep>0 && Arrays.asList("Son Fiyat","Alış","Satış","Hacim (Lot)").contains(s.substring(0,sep))){
                page.row(s.substring(0,sep),s.substring(sep+1));continue;
            }
            String[] cells=s.split(" ");
            for(int j=0;j<cells.length;j++)cells[j]=normalize(cells[j]);
            if(cells.length==4||cells.length==3)page.row(cells);
            else page.row("","","");
        }
        int found=0;
        for(String code:symbols)if(page.counts.containsKey(code))found++;
        if(title!=null&&!page.fields.containsKey("Hisse"))page.row("Hisse",title);
        if(found!=1||conflict)page.duplicate=true;
        return page;
    }
}

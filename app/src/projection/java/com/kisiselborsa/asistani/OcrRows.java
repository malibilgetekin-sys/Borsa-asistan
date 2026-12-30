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
        List<List<Word>> lines=new ArrayList<>();

        for(int i=0;i<words.size();){
            Word first=words.get(i);
            List<Word> row=new ArrayList<>();
            while(i<words.size()){
                Word w=words.get(i);
                if(w.y-first.y>Math.min(first.height,w.height)*0.45)break;
                String token=w.value.replaceFirst("^BIST:","").replaceFirst("[.](IS|E)$","");
                if(!publicLink(token))page.text(token);
                row.add(w);
                i++;
            }
            row.sort(Comparator.comparingInt(w->w.x));
            lines.add(row);
            inspect(page,join(row));
        }
        if(page.quote.sensitive() || page.quote.oversized())return page;
        if(detail(page,lines,symbols,height))return page;
        int line=0;
        String title=null;
        boolean conflict=false;
        for(List<Word> row:lines){
            Word first=row.get(0);
            String s=join(row);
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

    private static String join(List<Word> row){
        StringBuilder b=new StringBuilder();
        for(Word w:row)b.append(w.value).append(' ');
        return b.toString().trim().replaceAll("\\s+"," ");
    }
    // Only the complete informational link, never a prefix or an order form.
    private static boolean publicLink(String line){
        return line.trim().matches("(?iu)Alım Satım Varantları(?: [>›❯])?");
    }
    static void inspect(TrialPage page,String line){
        if(!publicLink(line))page.quote.inspect(line);
    }
    // ML Kit may render the arrow as a standalone t. Never infer direction.
    private static final Pattern CHANGE=Pattern.compile(
        "^("+TrialPage.PRICE+")(?:\\s*[↑↓+-]?\\s*|\\s+t\\s+)%\\s*[+-]?[0-9]{1,3},[0-9]{2}$");
    private static final Pattern AMOUNT=Pattern.compile(
        "(?iu)^(Adet|Hacim) ([1-9][0-9]{0,2}(?:[.][0-9]{3}){1,4}|[1-9][0-9]{0,14})$");

    // ForInvest Android Özet / Veri. The title, price and tabs are adjacent.
    // Never take numbers from a chart, projection, change or bid/ask row.
    private static boolean detail(TrialPage page,List<List<Word>> rows,Set<String> symbols,int height){
        // Keep the existing book / institution parsers for their own tabs.
        for(List<Word> row:rows){
            String label=join(row);
            if(label.equalsIgnoreCase("Alış Lot Alış Satış Satış Lot") ||
                    label.equalsIgnoreCase("Kurum Alış Satış"))return false;
        }
        for(int i=0;i<6 && i+2<rows.size();i++){
            Word title=rows.get(i).get(0);
            String code=join(rows.get(i));
            if(!symbols.contains(code) || (height>0 && title.y>=height*.35))continue;
            if(!join(rows.get(i+2)).matches("(?iu)Özet Veri Derinlik(?: .*|$)"))continue;
            page.row("Hisse",code);
            page.fields.put("Başlık","ForInvest");
            Word next=rows.get(i+1).get(0);
            Matcher price=CHANGE.matcher(join(rows.get(i+1)));
            if(Math.abs(next.x-title.x)<=title.height && next.y-title.y<=3*title.height
                    && price.matches())page.row("Son Fiyat",price.group(1));
            boolean delayed=false;
            for(int j=0;j<rows.size();j++){
                String line=join(rows.get(j));
                if(j!=i && line.matches("ForMind Ai ile "+code+" için öne çıkan içgörüleri(?: keşfet)?")){
                    Integer n=page.counts.get(code);
                    if(n!=null && n>1)page.counts.put(code,n-1);
                }
                if(line.matches("(?iu)(Hisse|Sembol|Kod)\\s*:? +.*"))page.duplicate=true;
                if(j<=i+2)continue;
                if(line.equalsIgnoreCase("Gecikmeli Veriler")){delayed=true;continue;}
                if(!delayed)continue;
                Matcher amount=AMOUNT.matcher(line);
                if(!amount.matches())continue;
                List<Word> cells=rows.get(j);
                if(cells.size()!=2 || cells.get(1).x-cells.get(0).x<4*cells.get(0).height)continue;
                String key=amount.group(1).equalsIgnoreCase("Adet")?"Adet":"Hacim";
                if(page.fields.put(key,amount.group(2))!=null)page.duplicate=true;
            }
            for(String other:symbols)if(!other.equals(code)&&page.counts.containsKey(other))page.duplicate=true;
            return true;
        }
        return false;
    }
}

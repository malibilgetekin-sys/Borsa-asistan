package com.kisiselborsa.asistani;

import java.util.*;

/** A single frame only. Never repair OCR digits, infer timestamps or merge tables. */
final class OcrRows {
    static final class Word {
        final String value;
        final int x,y,height;
        Word(String v,int x,int y,int h){value=v.trim();this.x=x;this.y=y;height=h;}
    }
    static TrialPage parse(List<Word> words,Set<String> symbols){
        TrialPage page=new TrialPage();
        if(words.size()>450)throw new IllegalArgumentException();
        words.sort(Comparator.comparingInt(w->w.y));
        for(int i=0;i<words.size();){
            Word first=words.get(i);
            List<Word> row=new ArrayList<>();
            while(i<words.size()){
                Word w=words.get(i);
                if(w.y-first.y>Math.min(first.height,w.height)*0.45)break;
                page.text(w.value);
                row.add(w);
                i++;
            }
            row.sort(Comparator.comparingInt(w->w.x));
            StringBuilder b=new StringBuilder();
            for(Word w:row)b.append(w.value).append(' ');
            String s=b.toString().trim().replaceAll("\\s+"," ");
            page.quote.inspect(s);
            if(s.equals("Alış Lot Alış Satış Satış Lot")){
                page.row("Alış Lot","Alış","Satış","Satış Lot");continue;
            }
            String[] cells=s.split(" ");
            if(cells.length>=2){
                String label=s.substring(0,s.lastIndexOf(' ')).replaceFirst(":$","");
                if(Arrays.asList("Sembol","Hisse","Son Fiyat","Hacim (Lot)","Alış","Satış","Son").contains(label)){
                    page.row(label,cells[cells.length-1]);continue;
                }
            }
            if(cells.length==4||cells.length==3)page.row(cells);
            else page.row("","","");
        }
        int found=0;
        for(String code:symbols)if(page.counts.containsKey(code))found++;
        if(found!=1)page.duplicate=true;
        return page;
    }
}

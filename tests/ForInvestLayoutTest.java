package com.kisiselborsa.asistani;
import java.util.*;

/** Transcribed layout with substitute values, not an ML Kit or device test. */
public class ForInvestLayoutTest {
    static final Set<String> symbols=Collections.singleton("ABCDE");
    static List<OcrRows.Word> words;
    static void line(int x,int y,String text){
        for(String token:text.split(" ")){
            words.add(new OcrRows.Word(token,x,y,24));
            x+=token.length()*12+10;
        }
    }
    static void header(String symbol,String price){
        words=new ArrayList<>();
        line(113,110,symbol);
        line(113,151,price+" ↑ %10,00");
        line(62,213,"Özet Veri Derinlik Teknik Yeni Hab");
    }
    static String read(){
        TrialPage page=OcrRows.parse(words,symbols,2048);
        OcrReport report=new OcrReport();
        report.accept(page,symbols,10,1);
        return report.render(symbols,"");
    }
    public static void main(String[] args){
        header("ABCDE","23,450");
        line(26,263,"1,03 ↑ %10,00 Bugün");
        line(53,879,"ForMind Ai ile ABCDE için öne çıkan içgörüleri");
        line(176,1555,"Alım Satım Varantları");
        String summary=read();
        assert summary.contains("23,450") && summary.contains("Hacim · Okunamadı"):summary;
        line(50,1640,"Emir ver");
        assert read().contains("S03") && !read().contains("23,450");
        header("ABCDE","23,450");
        line(29,291,"Canlı Veriler Son Güncelleme: 01.01.2025, 18:10");
        line(29,360,"Alış 23,450");
        line(29,417,"Satış 0,000");
        line(29,1100,"PD (TL) 88.000.000.000,00");
        line(29,1380,"Gecikmeli Veriler");
        line(29,1449,"Adet");line(542,1448,"123.456.789");
        line(29,1506,"Hacim");line(526,1506,"2.345.678.901");
        line(29,1618,"Denge Fiyatı 23,450");
        String data=read();
        for(String value:new String[]{"Güncellik doğrulanmadı · 23,450","GECİKMELİ · 123.456.789",
                "GECİKMELİ · 2.345.678.901","Kademe · Okunamadı","AKD · Okunamadı","AKDE · Okunamadı"})
            assert data.contains(value):data;
        assert !data.contains("0,000") && !data.contains("88.000");
        System.out.println(data);
        line(29,1700,"Hacim");line(526,1700,"123");
        assert read().contains("O05");
        header("ABCDE","23,450");
        words.set(2,new OcrRows.Word("t",195,151,24));
        assert read().contains("23,450");
        words.set(2,new OcrRows.Word("1",195,151,24));
        assert !read().contains("23,450");
        header("ABCDE","23,45O");
        line(25,390,"23,450");
        assert !read().contains("23,450");
        header("ABCDX","23,450");
        assert !read().contains("23,450");
        header("ABCDE","23,450");
        line(29,1506,"Hacim");line(526,1506,"2.345.678.901");
        assert !read().contains("2.345");
        line(29,1600,"ABCDE");
        assert read().contains("O05");
        words.clear();
        line(30,110,"Yapay Zeka Projeksiyonu");
        line(48,644,"Modelimiz, ABCDE varlığının");
        assert read().contains("O03");
    }
}

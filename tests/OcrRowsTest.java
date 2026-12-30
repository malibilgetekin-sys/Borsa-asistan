package com.kisiselborsa.asistani;
import java.util.*;

public class OcrRowsTest {
    static TrialPage frame(String... lines){
        List<OcrRows.Word> words=new ArrayList<>();
        int y=0;
        for(String line:lines){
            int x=0;
            for(String s:line.split(" "))words.add(new OcrRows.Word(s,x+=50,y+x%3,20));
            y+=30;
        }
        Collections.reverse(words);
        return OcrRows.parse(words,new HashSet<>(Arrays.asList("EFOR","KTLEV")));
    }
    public static void main(String[] args){
        String id="Hisse EFOR";
        assert frame(id,"Son Fiyat 12,01","Alış 12,00","Satış 12,02","Hacim (Lot) 3000")
            .report("EFOR",10).get("Fiyat").contains("3000");
        for(String reject:new String[]{"Şifre","Giriş yap","Emir ver","KTLEV","EFOR","Gecikmeli"})
            assert !frame(id,reject).detail("EFOR");
        assert !frame().detail("EFOR");
        assert !frame("Hisse EFORX").detail("EFOR");
        assert frame(id,"Son Fiyat 1O,00").report("EFOR",10).get("Fiyat").contains("okunamadı");
        for(int n:new int[]{10,15,20,25}){
            List<String> lines=new ArrayList<>(Arrays.asList(id,"Alış Lot Alış Satış Satış Lot"));
            for(int i=0;i<n;i++)lines.add("100 "+(50-i)+",00 "+(51+i)+",00 25");
            assert frame(lines.toArray(new String[0])).report("EFOR",n).get("Kademe").contains(n+"/"+n);
        }
        for(String type:new String[]{"AKD","AKDE"}){
            Map<String,String> r=frame(id,type,"Kurum Alış Satış","TEST 40 50").report("EFOR",10);
            assert r.get(type).contains("TEST");
            assert !r.get(type.equals("AKD")?"AKDE":"AKD").contains("TEST");
        }
        System.out.println("18 OCR row assertions passed");
    }
}

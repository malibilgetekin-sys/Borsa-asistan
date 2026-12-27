package com.kisiselborsa.asistani;

import java.util.Map;

public class TrialPageTest {
    static TrialPage detail(){
        TrialPage p=new TrialPage();
        p.text("TEST");
        p.row("Sembol","TEST");
        return p;
    }
    public static void main(String[] args){
        for(int n:new int[]{10,15,20,25}){
            TrialPage p=detail();
            p.row("Alış Lot","Alış","Satış","Satış Lot");
            for(int i=0;i<n;i++)p.row("100","12,00","12,01","50");
            assert p.report("TEST",n).get("Kademe").contains(n+"/"+n);
            assert p.report("OTHER",n).isEmpty();
        }
        for(String type:new String[]{"AKD","AKDE"}){
            TrialPage p=detail();
            p.text(type);
            p.row("Kurum","Alış","Satış");
            p.row("TEST A","100","50");
            Map<String,String> r=p.report("TEST",10);
            assert r.get(type).contains("TEST A");
            assert !r.get(type.equals("AKD")?"AKDE":"AKD").contains("TEST A");
            assert r.get("Fiyat").contains("okunamadı");
            p.text(type.equals("AKD")?"AKDE":"AKD");
            assert !p.report("TEST",10).get(type).contains("TEST A");
        }
        TrialPage w=new TrialPage();
        w.text("AAA");w.text("BBB");
        assert !w.watch("AAA","BBB");
        w.text("İzleme Listem");
        assert w.watch("AAA","BBB");
        w.text("BBB");
        assert !w.watch("AAA","BBB");
        TrialPage z=detail();
        z.text("Emir ver");
        assert z.report("TEST",10).isEmpty();
        System.out.println("TrialPage OK");
    }
}

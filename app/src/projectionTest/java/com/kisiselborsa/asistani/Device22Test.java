package com.kisiselborsa.asistani;

import java.util.*;
import org.json.JSONObject;
import org.junit.Test;
import org.junit.runner.RunWith;
import org.robolectric.*;
import org.robolectric.annotation.Config;
import static org.junit.Assert.*;

@RunWith(RobolectricTestRunner.class)
@Config(sdk=36,application=android.app.Application.class)
public class Device22Test {
    final Set<String> codes=Collections.singleton("KTLEV");
    TrialPage frame(String... lines){
        List<OcrRows.Word> words=new ArrayList<>();
        int y=20;
        for(String line:lines){
            int x=0;
            for(String s:line.split(" "))words.add(new OcrRows.Word(s,x+=50,y,18));
            y+=30;
        }
        return OcrRows.parse(words,codes,1200);
    }
    @Test public void unlabeledTickerAndColumns(){
        for(String title:new String[]{"KTLEV","KTLEV.E","BIST:KTLEV","KTLEV.IS","Sembol: KTLEV"}){
            TrialPage p=frame(title,"Son Fiyat 12,00 Alış 11,99 Satış 12,01","Hacim (Lot) 1.234.567");
            assertTrue(title,p.detail("KTLEV"));
            assertEquals("1234567",p.fields.get("Hacim (Lot)"));
            assertEquals("11,99",p.fields.get("Alış"));
            assertEquals("12,01",p.fields.get("Satış"));
        }
    }
    @Test public void rejectConflictingOrSimilarSymbols(){
        assertFalse(frame("KTLEW","Hacim Lot 90").detail("KTLEV"));
        assertFalse(frame("KTLEV","Sembol EFOR").detail("KTLEV"));
        assertFalse(frame("KTLEV","KTLEV").detail("KTLEV"));
        assertFalse(frame("KTLEVX").detail("KTLEV"));
    }
    @Test public void sensitiveAndPublicWords(){
        assertFalse(frame("KTLEV","Ereğli Demir Çelik").quote.sensitive());
        assertEquals("S03",frame("KTLEV","Demir","Emir ver").quote.reason());
        assertEquals("S01",frame("KTLEV","Şifre").quote.reason());
        assertEquals("S02",frame("KTLEV","Portföy").quote.reason());
        OcrReport r=new OcrReport();
        r.accept(frame("KTL3V"),codes,10,2);
        assertTrue(r.render(codes,"").contains("O03"));
        assertFalse(r.render(codes,"").contains("KTL3V"));
    }
    @Test public void catalogRefreshAndRejection()throws Exception{
        JSONObject catalog=new JSONObject();
        assertTrue(ShareCatalog.issue(catalog,100).startsWith("C01"));
        JSONObject row=new JSONObject().put("name","Synthetic").put("code","KTLEV").put("isin","TR0000000001").put("state","ACTIVE");
        catalog.put("source","https://www.kap.org.tr/synthetic").put("as_of_ms",10).put("expires_ms",110)
            .put("shares",new JSONObject().put("KTLEV",row));
        assertTrue(ShareCatalog.valid(catalog,100));
        assertEquals("",ShareCatalog.check(catalog,"KTLEV",100));
        assertFalse(ShareCatalog.check(catalog,"KTLEW",100).isEmpty());
        assertTrue(ShareCatalog.issue(catalog,110).startsWith("C03"));
        row.put("state","HALTED");
        assertFalse(ShareCatalog.check(catalog,"KTLEV",100).isEmpty());
        row.put("code","KTLEW");
        assertFalse(ShareCatalog.valid(catalog,100));
        row.put("code","KTLEV");
        catalog.put("source","https://www.kap.org.tr.example.com/fake");
        assertFalse(ShareCatalog.valid(catalog,100));
    }
}

package com.kisiselborsa.asistani;

import android.util.AtomicFile;
import java.util.*;
import java.nio.charset.StandardCharsets;
import javax.crypto.KeyGenerator;
import javax.crypto.SecretKey;
import org.junit.Test;
import org.junit.runner.RunWith;
import org.robolectric.*;
import org.robolectric.annotation.Config;
import static org.junit.Assert.*;

@RunWith(RobolectricTestRunner.class)
@Config(sdk=36,application=android.app.Application.class)
public class OcrReportTest {
    private final Set<String> codes=Collections.singleton("KTLEV");
    private final OcrReport report=new OcrReport();
    private TrialPage frame(String... rows){
        List<OcrRows.Word> words=new ArrayList<>();
        int y=0;
        for(String line:rows){
            int x=0;
            for(String token:line.split(" "))words.add(new OcrRows.Word(token,x+=50,y,15));
            y+=25;
        }
        return OcrRows.parse(words,codes);
    }
    @Test public void delayedFrameTenIsTestOnly(){
        for(int i=1;i<10;i++)assertTrue(report.accept(frame("Hisse KTLEV"),codes,10,i));
        TrialPage page=frame("Hisse KTLEV","15 dk gecikmeli","Son Fiyat 49,50","Alış 49,49","Satış 49,51",
            "Hacim (Lot) 900","Alış Lot Alış Satış Satış Lot","50 49,49 49,51 10");
        assertTrue(page.quote.blocked());
        assertNull(page.quote.preview(codes));
        assertTrue(page.report("KTLEV",10).isEmpty());
        assertTrue(report.accept(page,codes,10,10));
        String value=report.render(codes,"");
        assertTrue(value.contains("10 kare"));
        assertTrue(value.contains("Fiyat · 10 sn · GECİKMELİ · 49,50"));
        assertTrue(value.contains("Hacim · 10 sn · GECİKMELİ · 900 lot"));
        assertTrue(value.contains("1/10 satır"));
        assertTrue(report.accept(frame("Hisse KTLEV","Delayed","AKD","Kurum Alış Satış","AAA 42 50"),codes,10,11));
        assertTrue(report.accept(frame("Hisse KTLEV","AKDE","Kurum Alış Satış","BBB 18 25"),codes,10,12));
        assertTrue(report.render(codes,"").contains("AKD · 1 satır\nAAA | 42 | 50"));
        assertTrue(report.render(codes,"").contains("AKDE · 1 satır\nBBB | 18 | 25"));
    }
    @Test public void sensitiveWinsAndPurges(){
        for(String marker:new String[]{"Şifre","Giriş","Hesap","Bakiye","Portföy","OTP","Emir","Parola","PIN","Login","Password","Alım satım","Doğrulama","Order"}){
            OcrReport r=new OcrReport();
            assertTrue(r.accept(frame("Hisse KTLEV","Hacim (Lot) 45678"),codes,10,1));
            assertFalse(r.accept(frame("Gecikmeli","Hisse KTLEV",marker+" 91234"),codes,10,2));
            String s=r.render(codes,"");
            assertTrue(s.contains("Hassas ekran eşleşmesi · 1"));
            assertFalse(s.contains("91234")||s.contains("45678"));
        }
    }
    @Test public void errorsStaySeparate(){
        assertTrue(report.accept(frame("Hisse KTLEV","Hisse KTLEV"),codes,10,1));
        assertTrue(report.accept(frame("Hisse EFOR"),codes,10,2));
        assertTrue(report.accept(frame("Hisse KTLEV","Son Fiyat 4O,12","Hacim (Lot) 200"),codes,10,3));
        String s=report.render(codes,"");
        assertTrue(s.contains("ayrıştırma hatası · 3"));
        assertTrue(s.contains("Fiyat · Okunamadı"));
        assertTrue(s.contains("200 lot"));
        assertFalse(s.contains("4O,12"));
    }
    @Test public void encryptedHistorySurvivesReopenAndRejectsTampering()throws Exception{
        AtomicFile f=OcrArchive.file(RuntimeEnvironment.getApplication());
        f.delete();
        SecretKey key=KeyGenerator.getInstance("AES").generateKey();
        for(int i=1;i<=6;i++)OcrArchive.append(f,key,"KTLEV-"+i);
        byte[] bytes=f.readFully();
        assertFalse(new String(bytes,StandardCharsets.UTF_8).contains("KTLEV"));
        org.json.JSONArray a=OcrArchive.read(new AtomicFile(f.getBaseFile()),key);
        assertEquals(5,a.length());
        assertEquals("KTLEV-6",a.getString(0));
        assertEquals("KTLEV-2",a.getString(4));
        bytes[15]^=1;
        java.nio.file.Files.write(f.getBaseFile().toPath(),bytes);
        assertThrows(javax.crypto.AEADBadTagException.class,()->OcrArchive.read(f,key));
    }
}

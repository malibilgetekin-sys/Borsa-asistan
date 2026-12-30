package com.kisiselborsa.asistani;

import android.content.Context;
import android.security.keystore.*;
import android.util.AtomicFile;
import java.io.*;
import java.nio.charset.StandardCharsets;
import java.security.KeyStore;
import java.util.*;
import java.util.concurrent.*;
import javax.crypto.*;
import javax.crypto.spec.GCMParameterSpec;
import org.json.JSONArray;

/** Bounded local history. Only formatted test reports, never frames or raw OCR. */
final class OcrArchive {
    private static final String ALIAS="ocr-trial-v1";
    static final ExecutorService io=Executors.newSingleThreadExecutor();
    private static SecretKey key(boolean create)throws Exception{
        KeyStore store=KeyStore.getInstance("AndroidKeyStore");
        store.load(null);
        if(store.containsAlias(ALIAS))return (SecretKey)store.getKey(ALIAS,null);
        if(!create)throw new IOException();
        KeyGenerator g=KeyGenerator.getInstance("AES","AndroidKeyStore");
        g.init(new KeyGenParameterSpec.Builder(ALIAS,KeyProperties.PURPOSE_ENCRYPT|KeyProperties.PURPOSE_DECRYPT)
            .setBlockModes(KeyProperties.BLOCK_MODE_GCM).setEncryptionPaddings(KeyProperties.ENCRYPTION_PADDING_NONE).build());
        return g.generateKey();
    }
    static AtomicFile file(Context c){return new AtomicFile(new File(c.getNoBackupFilesDir(),"ocr-test-v1"));}
    static JSONArray read(AtomicFile file,SecretKey key)throws Exception{
        byte[] data=file.readFully();
        Cipher cipher=Cipher.getInstance("AES/GCM/NoPadding");
        cipher.init(Cipher.DECRYPT_MODE,key,new GCMParameterSpec(128,data,0,12));
        return new JSONArray(new String(cipher.doFinal(data,12,data.length-12),StandardCharsets.UTF_8));
    }
    static void append(AtomicFile file,SecretKey key,String report)throws Exception{
        JSONArray old=file.getBaseFile().exists()?read(file,key):new JSONArray();
        JSONArray all=new JSONArray().put(report);
        for(int i=0;i<Math.min(4,old.length());i++)all.put(old.getString(i));
        Cipher cipher=Cipher.getInstance("AES/GCM/NoPadding");
        cipher.init(Cipher.ENCRYPT_MODE,key);
        byte[] iv=cipher.getIV();
        if(iv.length!=12)throw new IOException();
        byte[] encrypted=cipher.doFinal(all.toString().getBytes(StandardCharsets.UTF_8));
        FileOutputStream out=file.startWrite();
        try{out.write(iv);out.write(encrypted);file.finishWrite(out);}
        catch(Exception e){file.failWrite(out);throw e;}
    }
    static void save(Context c,String report)throws Exception{
        append(file(c),key(true),java.text.DateFormat.getDateTimeInstance().format(new Date())+"\n"+report);
    }
    static String history(Context c)throws Exception{
        if(!file(c).getBaseFile().exists())return "Henüz rapor yok.";
        JSONArray entries=read(file(c),key(false));
        StringBuilder result=new StringBuilder();
        for(int i=0;i<entries.length();i++)result.append(entries.getString(i)).append("\n\n");
        return result.toString();
    }
}

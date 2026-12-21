package com.kisiselborsa.asistani;
import android.content.*;
import android.security.keystore.*;
import android.util.AtomicFile;
import java.io.*;
import java.security.KeyStore;
import javax.crypto.*;
import javax.crypto.spec.GCMParameterSpec;
import java.util.concurrent.Executors;
import java.util.concurrent.ExecutorService;
import org.json.JSONObject;

/** Private rotating recovery copies. Not transferable between devices. */
final class DeviceVault {
    private static final String KEY="portfolio-safety-v1";
    private static final ExecutorService worker=Executors.newSingleThreadExecutor();
    static synchronized SecretKey key(boolean create)throws Exception{
        KeyStore store=KeyStore.getInstance("AndroidKeyStore");
        store.load(null);
        if(store.containsAlias(KEY))return (SecretKey)store.getKey(KEY,null);
        if(!create)throw new IOException();
        KeyGenerator g=KeyGenerator.getInstance("AES","AndroidKeyStore");
        g.init(new KeyGenParameterSpec.Builder(KEY,KeyProperties.PURPOSE_ENCRYPT|KeyProperties.PURPOSE_DECRYPT)
              .setBlockModes(KeyProperties.BLOCK_MODE_GCM).setEncryptionPaddings(KeyProperties.ENCRYPTION_PADDING_NONE).build());
        return g.generateKey();
    }
    private static AtomicFile slot(Context c,int i){return new AtomicFile(new File(c.getNoBackupFilesDir(),"book-"+i));}
    static synchronized String read(Context c,int i)throws Exception{
        byte[] data=slot(c,i).readFully();
        Cipher cipher=Cipher.getInstance("AES/GCM/NoPadding");
        cipher.init(Cipher.DECRYPT_MODE,key(false),new GCMParameterSpec(128,data,0,12));
        return new String(cipher.doFinal(data,12,data.length-12),"UTF-8");
    }
    static void schedule(Context ctx,String json){
        Context c=ctx.getApplicationContext();
        worker.execute(()->{
            try{protect(c,json);}catch(Exception ex){c.getSharedPreferences("recovery",0).edit().putBoolean("error",true).apply();}
        });
    }
    static synchronized void protect(Context c,String json)throws Exception{
            SharedPreferences state=c.getSharedPreferences("recovery",0);
            {
                int i=(state.getInt("slot",-1)+1)%5;
                synchronized(DeviceVault.class){
                    Cipher cipher=Cipher.getInstance("AES/GCM/NoPadding");
                    cipher.init(Cipher.ENCRYPT_MODE,key(true));
                    byte[] bytes=cipher.doFinal(json.getBytes("UTF-8"));
                    if(bytes.length>BackupBox.LIMIT || cipher.getIV().length!=12)throw new IOException();
                    AtomicFile file=slot(c,i);
                    FileOutputStream out=file.startWrite();
                    try{out.write(cipher.getIV());out.write(bytes);file.finishWrite(out);}
                    catch(Exception e){file.failWrite(out);throw e;}
                    if(!json.equals(read(c,i)))throw new IOException();
                    state.edit().putInt("slot",i).putLong("time"+i,System.currentTimeMillis()).remove("error").apply();
                }
            }
    }
}

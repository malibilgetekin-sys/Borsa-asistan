package com.kisiselborsa.asistani;

import android.app.job.*;
import android.content.*;
import android.os.*;
import android.util.Base64;
import javax.crypto.*;
import javax.crypto.spec.GCMParameterSpec;
import java.util.*;
import java.util.concurrent.*;
import org.json.*;
import java.io.IOException;

public class AutoSync extends JobService {
    private static final int ID=19001;
    private static final ExecutorService worker=Executors.newSingleThreadExecutor();
    static SharedPreferences prefs(Context c){return c.getSharedPreferences("auto-sync",0);}
    static String status(Context c){return prefs(c).getString("status","Otomatik eşitleme kapalı.");}
    static void disable(Context c){
        pending=null;
        prefs(c).edit().clear().apply();
        c.getSystemService(JobScheduler.class).cancel(ID);
    }
    static void enable(Context c,String url,String token,String password,int ticks)throws Exception{
        ScanClient.endpoint(url);
        if(token.length()<32||password.length()<12||password.equals(token)||Build.VERSION.SDK_INT<26)throw new IOException();
        JSONObject data=new JSONObject().put("host",url).put("token",token).put("pwd",password).put("ticks",ticks);
        Cipher cipher=Cipher.getInstance("AES/GCM/NoPadding");
        cipher.init(Cipher.ENCRYPT_MODE,DeviceVault.key(true));
        cipher.updateAAD("sync-v1".getBytes("UTF-8"));
        String sealed=encode(cipher.getIV())+"."+encode(cipher.doFinal(data.toString().getBytes("UTF-8")));
        JobInfo job=new JobInfo.Builder(ID,new ComponentName(c,AutoSync.class)).setPersisted(true)
            .setRequiredNetworkType(JobInfo.NETWORK_TYPE_ANY).setPeriodic(900000L).build();
        if(c.getSystemService(JobScheduler.class).schedule(job)!=JobScheduler.RESULT_SUCCESS)throw new IOException();
        prefs(c).edit().putString("sealed",sealed).putString("status","İlk denetim bekleniyor.").apply();
        request(c);
    }
    static String encode(byte[] x){return Base64.encodeToString(x,Base64.NO_WRAP);}
    static byte[] decode(String x){return Base64.decode(x,Base64.NO_WRAP);}
    static void request(Context c){
        Context app=c.getApplicationContext();
        if(prefs(app).contains("sealed"))worker.execute(()->runSync(app));
    }
    @Override public boolean onStartJob(JobParameters p){
        worker.execute(()->{runSync(this);jobFinished(p,false);});
        return true;
    }
    @Override public boolean onStopJob(JobParameters p){return true;}
    static JSONObject book(SharedPreferences p)throws Exception{
        Map<String,?> all=p.getAll();
        JSONObject b=new JSONObject().put("schema",2)
            .put("items",new JSONArray(p.getString("items","[]"))).put("history",new JSONArray(p.getString("history","[]")));
        for(String k:new String[]{"buyFeeRate","sellFeeRate"})if(all.containsKey(k)||b.getJSONArray("items").length()>0)b.put(k,(double)p.getFloat(k,.0009f));
        if(all.containsKey("cash"))b.put("cash",Double.parseDouble(p.getString("cash","")));
        return SyncPolicy.clean(b);
    }
    static JSONObject exchange(JSONObject cfg,JSONObject payload)throws Exception{
        return new JSONObject(ScanClient.privateCall(cfg.getString("host"),cfg.getString("token"),"sync",payload.toString()));
    }
    static final class Clash {
        final String localHash,revision,config,description,review;
        Clash(String hash,String rev,String sealed,JSONObject left,JSONObject right,String preview)throws Exception{
            review=preview;
            localHash=hash;revision=rev;config=sealed;
            description="Bir sürümü bütün olarak seçin. İki kopya şifreli cihaz yedeğine alınacak.\n\nTelefon\n"
                 +describe(left)+"\n\nSunucu\n"+describe(right);
        }
        static String describe(JSONObject doc)throws Exception{
            StringBuilder text=new StringBuilder();
            JSONArray stocks=doc.getJSONArray("items");
            for(int i=0;i<stocks.length();i++){
                JSONObject stock=stocks.getJSONObject(i);
                text.append(stock.getString("code")).append(" · ").append(stock.getLong("lot"))
                    .append(" lot × ").append(stock.getDouble("cost")).append(" TL\n");
            }
            return text+Journal.overview(doc);
        }
    }
    static volatile Clash pending;
    static void resolve(Context c,Clash shown,boolean local){
        Context app=c.getApplicationContext();
        worker.execute(()->runSync(app,shown,local,false));
    }
    static void reconcile(Context c,Clash shown){
        Context app=c.getApplicationContext();
        worker.execute(()->runSync(app,shown,false,true));
    }
    static void runSync(Context c){runSync(c,null,false,false);}
    private static void runSync(Context c,Clash choice,boolean useLocal,boolean reconcile){

        SharedPreferences state=prefs(c),p=c.getSharedPreferences("portfolio",0);
        String sealed=state.getString("sealed",null);
        if(sealed==null)return;
        try{
            String[] parts=sealed.split("[.]");
            Cipher cipher=Cipher.getInstance("AES/GCM/NoPadding");
            cipher.init(Cipher.DECRYPT_MODE,DeviceVault.key(false),new GCMParameterSpec(128,decode(parts[0])));
            cipher.updateAAD("sync-v1".getBytes("UTF-8"));
            JSONObject cfg=new JSONObject(new String(cipher.doFinal(decode(parts[1])),"UTF-8"));
            String scope="sync:"+SyncPolicy.digest(cfg.getString("host").getBytes("UTF-8"));
            String base=p.getString(scope,""),old=p.getString(scope+"hash","");
            JSONObject local=book(p);
            String raw=local.toString(),hash=SyncPolicy.digest(raw.getBytes("UTF-8"));
            JSONObject remote=exchange(cfg,new JSONObject().put("op","read"));
            String rev=remote.getString("revision");
            boolean empty=local.getJSONArray("items").length()==0&&local.getJSONArray("history").length()==0&&!local.has("cash")&&!local.has("buyFeeRate")&&!local.has("sellFeeRate");
            String mode=SyncPolicy.direction(base,rev,old,hash,empty);
            if(!sealed.equals(state.getString("sealed",null)))return;
            if(choice!=null&&(choice!=pending||!choice.config.equals(sealed)||!choice.localHash.equals(hash)
                  ||!choice.revision.equals(rev)||!mode.equals("conflict"))){
                pending=null;
                state.edit().putString("status","Kayıtlar değişti. Güncel kopyaları yeniden karşılaştırın.").apply();
                return;
            }
            if(!mode.equals("conflict"))pending=null;
            if(mode.equals("send")&&empty)return;
            String password=cfg.getString("pwd");
            if(mode.equals("send")){
                if(!ShareCatalog.checkRows(MainActivity.catalog(c),local.getJSONArray("items"),System.currentTimeMillis()).isEmpty())throw new IOException();
                byte[] enc=BackupBox.process(raw.getBytes("UTF-8"),password.toCharArray(),true);
                if(enc.length>160000)throw new IOException();
                JSONObject req=new JSONObject().put("op","store").put("base",base).put("data",encode(enc))
                    .put("watch",Companion.request(local,cfg.getInt("ticks")));
                remote=exchange(cfg,req);rev=remote.getString("revision");
                if(!SyncPolicy.digest(enc).equals(rev))throw new IOException();
            }
            if(mode.equals("same")){state.edit().putString("status","Eşit · "+new Date()).apply();return;}
            byte[] bytes=decode(remote.getString("data"));
            if(!SyncPolicy.digest(bytes).equals(rev))throw new IOException();
            JSONObject incoming=SyncPolicy.clean(new JSONObject(new String(BackupBox.process(bytes,password.toCharArray(),false),"UTF-8")));
            if(!ShareCatalog.checkRows(MainActivity.catalog(c),incoming.getJSONArray("items"),System.currentTimeMillis()).isEmpty())throw new IOException();
            if(mode.equals("conflict")&&!raw.equals(incoming.toString())){
                JSONObject merged;
                if(choice!=null){
                    DeviceVault.protect(c,raw);
                    DeviceVault.protect(c,incoming.toString());
                    if(reconcile){
                        merged=SyncPolicy.reviewTrades(new JSONObject(p.getString(scope+"groups","{}")),local,incoming);
                        if(!Clash.describe(merged).equals(choice.review))throw new IOException();
                    }else merged=useLocal?local:incoming;
                }else try{
                    merged=SyncPolicy.merge(new JSONObject(p.getString(scope+"groups","{}")),local,incoming);
                }catch(Exception conflict){
                    if(sealed.equals(state.getString("sealed",null))){
                        String preview=null;
                        try{preview=Clash.describe(SyncPolicy.reviewTrades(new JSONObject(p.getString(scope+"groups","{}")),local,incoming));}
                        catch(Exception ambiguous){ /* Preserve the conflict. */ }
                        pending=new Clash(hash,rev,sealed,local,incoming,preview);
                    }
                    state.edit().putString("status","Çakışma. İki sürüm korundu, otomatik yazma durdu.").apply();
                    return;
                }
                if(!raw.equals(book(p).toString())||!sealed.equals(state.getString("sealed",null)))return;
                if(!ShareCatalog.checkRows(MainActivity.catalog(c),merged.getJSONArray("items"),System.currentTimeMillis()).isEmpty())throw new IOException();
                byte[] blob=BackupBox.process(merged.toString().getBytes("UTF-8"),password.toCharArray(),true);
                if(blob.length>160000)throw new IOException();
                JSONObject result=exchange(cfg,new JSONObject().put("op","store").put("base",rev)
                    .put("data",encode(blob)).put("watch",Companion.request(merged,cfg.getInt("ticks"))));
                rev=result.getString("revision");
                if(!SyncPolicy.digest(blob).equals(rev))throw new IOException();
                pending=null;
                incoming=merged;
                mode="receive";
            }
            final JSONObject accepted=incoming;
            String next=accepted.toString();
            if(!raw.equals(next)&&!mode.equals("receive")){
                state.edit().putString("status","Çakışma. İki sürüm korundu, otomatik yazma durdu.").apply();return;
            }
            final String revision=rev,checksum=SyncPolicy.digest(next.getBytes("UTF-8"));
            if(!empty&&!next.equals(raw))DeviceVault.protect(c,raw);
            FutureTask<Void> commit=new FutureTask<>(()->{
                if(!sealed.equals(state.getString("sealed",null)))return null;
                if(!raw.equals(book(p).toString()))throw new IOException();
                SharedPreferences.Editor e=p.edit().putString(scope,revision).putString(scope+"hash",checksum).putString(scope+"groups",SyncPolicy.fingerprints(accepted).toString());
                if(!next.equals(raw)){

                    e.putString("items",accepted.getJSONArray("items").toString()).putString("history",accepted.getJSONArray("history").toString());
                    for(String k:new String[]{"buyFeeRate","sellFeeRate"})e.putFloat(k,(float)accepted.getDouble(k));
                    if(accepted.has("cash"))e.putString("cash",Double.toString(accepted.getDouble("cash")));else e.remove("cash");
                }
                if(!next.equals(raw))e.putLong("remoteChange",System.currentTimeMillis());
                if(!e.commit())throw new IOException();
                if(!next.equals(raw))DeviceVault.schedule(c,next);
                state.edit().putString("status","Eşitlendi · "+new Date()).apply();
                return null;
            });
            new Handler(Looper.getMainLooper()).post(commit);
            commit.get();
        }catch(Exception e){
            if(sealed.equals(state.getString("sealed",null)))state.edit().putString("status","Eşitleme bekliyor. Bağlantı, kasa anahtarı, parola ve komisyonları kontrol edin.").apply();
        }
    }
}

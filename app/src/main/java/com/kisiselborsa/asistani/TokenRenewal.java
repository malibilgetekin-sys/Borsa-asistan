package com.kisiselborsa.asistani;

import android.app.job.*;
import android.content.*;
import javax.crypto.Cipher;
import javax.crypto.spec.GCMParameterSpec;
import org.json.JSONObject;
import com.google.firebase.messaging.FirebaseMessaging;
import com.google.android.gms.tasks.Tasks;
import java.util.concurrent.TimeUnit;

public class TokenRenewal extends JobService {
    static String seal(String host,String key)throws Exception{
        Cipher c=Cipher.getInstance("AES/GCM/NoPadding");
        c.init(Cipher.ENCRYPT_MODE,DeviceVault.key(true));
        c.updateAAD("pair-v1".getBytes("UTF-8"));
        byte[] data=new JSONObject().put("host",host).put("key",key).toString().getBytes("UTF-8");
        return AutoSync.encode(c.getIV())+"."+AutoSync.encode(c.doFinal(data));
    }
    static void request(Context ctx){
        SharedPreferences p=ctx.getSharedPreferences("push",0);
        if(p.getBoolean("renew",false)&&p.contains("renewKey")){
            ctx.getSystemService(JobScheduler.class).schedule(new JobInfo.Builder(19002,new ComponentName(ctx,TokenRenewal.class))
                .setRequiredNetworkType(JobInfo.NETWORK_TYPE_ANY).setPersisted(true)
                .setBackoffCriteria(60000,JobInfo.BACKOFF_POLICY_EXPONENTIAL).build());
        }
    }
    @Override public boolean onStartJob(JobParameters params){
        new Thread(()->{
            boolean retry=false;
            synchronized(getApplication()){
                try{
                    SharedPreferences p=getSharedPreferences("push",0);
                    if(p.contains("renewKey")&&p.getBoolean("renew",false)){
                        String[] parts=p.getString("renewKey","").split("[.]");
                        Cipher c=Cipher.getInstance("AES/GCM/NoPadding");
                        c.init(Cipher.DECRYPT_MODE,DeviceVault.key(false),new GCMParameterSpec(128,AutoSync.decode(parts[0])));
                        c.updateAAD("pair-v1".getBytes("UTF-8"));
                        JSONObject auth=new JSONObject(new String(c.doFinal(AutoSync.decode(parts[1])),"UTF-8"));
                        String token=Tasks.await(FirebaseMessaging.getInstance().getToken(),30,TimeUnit.SECONDS);
                        JSONObject body=new JSONObject().put("previous",p.getString("registered","")).put("token",token)
                            .put("project",new JSONObject(p.getString("options","")).getString("project")).put("package",getPackageName());
                        if(!new JSONObject(ScanClient.pair(auth.getString("host"),auth.getString("key"),"renew",body.toString())).getBoolean("registered"))throw new java.io.IOException();
                        p.edit().putString("registered",token).remove("renew").apply();
                    }
                }catch(Exception e){retry=true;}
            }
            jobFinished(params,retry);
        }).start();
        return true;
    }
    @Override public boolean onStopJob(JobParameters params){return true;}
}

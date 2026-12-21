package com.kisiselborsa.asistani;

import android.app.*;
import android.content.SharedPreferences;
import android.os.Build;
import com.google.firebase.*;
import com.google.firebase.messaging.FirebaseMessaging;
import com.google.android.gms.tasks.Tasks;
import java.util.concurrent.TimeUnit;
import org.json.JSONObject;

public class PushApp extends Application {
    private SharedPreferences prefs;
    @Override public void onCreate(){
        super.onCreate();
        prefs=getSharedPreferences("push",MODE_PRIVATE);
        if(Build.VERSION.SDK_INT>=26){
            getSystemService(NotificationManager.class).createNotificationChannel(
                new NotificationChannel("position","Pozisyon uyarıları",NotificationManager.IMPORTANCE_HIGH));
        }
        if(prefs.contains("options")){
            try{init(new JSONObject(prefs.getString("options","")));}
            catch(Exception invalid){/* Keep registration settings for a subsequent retry. */}
        }
    }
    private void init(JSONObject c) throws Exception {
        FirebaseOptions opts=new FirebaseOptions.Builder().setApplicationId(c.getString("app"))
            .setApiKey(c.getString("key")).setProjectId(c.getString("project"))
            .setGcmSenderId(c.getString("sender")).build();
        if(FirebaseApp.getApps(this).isEmpty()) FirebaseApp.initializeApp(this,opts);
        else if(!opts.equals(FirebaseApp.getInstance().getOptions())) throw new IllegalStateException();
    }
    synchronized void pair(String host,String secret,boolean renew) throws Exception {
        String sealed=renew?TokenRenewal.seal(host,secret):null;
        JSONObject c=new JSONObject(ScanClient.pair(host,secret,"config","{}"));
        if(c.has("package") && !getPackageName().equals(c.getString("package")))throw new IllegalStateException();
        init(c);
        String token=Tasks.await(FirebaseMessaging.getInstance().getToken(),30,TimeUnit.SECONDS);
        String body=new JSONObject().put("package",getPackageName()).put("project",c.getString("project")).put("token",token).toString();
        if(!new JSONObject(ScanClient.pair(host,secret,"register",body)).getBoolean("registered"))
            throw new IllegalStateException();
        prefs.edit().putString("renewKey",sealed).putString("options",c.toString()).putString("registered",token).remove("renew").apply();
    }
}

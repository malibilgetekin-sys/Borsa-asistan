package com.kisiselborsa.asistani;

import android.app.*;
import org.json.*;
import android.content.SharedPreferences;
import android.os.Build;
import android.content.Intent;
import android.content.pm.PackageManager;
import com.google.firebase.messaging.*;

public class AlertService extends FirebaseMessagingService {
    @Override public void onNewToken(String token){
        String previous=getSharedPreferences("push",MODE_PRIVATE).getString("registered",null);
        if(previous!=null && !previous.equals(token)){
            getSharedPreferences("push",MODE_PRIVATE).edit().putBoolean("renew",true).apply();
            if(getSharedPreferences("push",0).contains("renewKey")){TokenRenewal.request(this);return;}
            show("Bildirimler için sunucuyla yeniden eşleştirin.",null);
        }
    }
    @Override public void onMessageReceived(RemoteMessage message){
        long sent=message.getSentTime();
        if(sent>0 && message.getTtl()>0 && System.currentTimeMillis()-sent>1000L*message.getTtl())return;
        if(message.getNotification()!=null) show(message.getNotification().getBody(),message.getMessageId());
    }
    private void show(String text,String id){
        if(text==null || text.trim().isEmpty())return;
        SharedPreferences prefs=getSharedPreferences("alerts",MODE_PRIVATE);
        try{
            JSONArray log=new JSONArray(prefs.getString("recent","[]"));
            for(int i=0;i<log.length();i++)if(id!=null && id.equals(log.getJSONObject(i).optString("id")))return;
            log.put(new JSONObject().put("id",id).put("body",text).put("time",System.currentTimeMillis()));
            while(log.length()>100)log.remove(0);
            prefs.edit().putString("recent",log.toString()).apply();
        }catch(JSONException invalid){/* Delivery can proceed even if history is unreadable. */}
        if(Build.VERSION.SDK_INT>=33 && checkSelfPermission(android.Manifest.permission.POST_NOTIFICATIONS)
                !=PackageManager.PERMISSION_GRANTED) return;
        Notification.Builder b=Build.VERSION.SDK_INT>=26?new Notification.Builder(this,"position"):new Notification.Builder(this);
        PendingIntent open=PendingIntent.getActivity(this,0,new Intent(this,MainActivity.class).setAction("bist.alerts"),PendingIntent.FLAG_IMMUTABLE);
        getSystemService(NotificationManager.class).notify((int)System.currentTimeMillis(),b.setSmallIcon(R.drawable.mark)
            .setContentTitle("BIST Asistanı").setContentText(text).setContentIntent(open)
            .setVisibility(Notification.VISIBILITY_PRIVATE).setAutoCancel(true).build());
    }
}

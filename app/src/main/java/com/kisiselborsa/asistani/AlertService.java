package com.kisiselborsa.asistani;

import android.app.*;
import android.os.Build;
import android.content.Intent;
import android.content.pm.PackageManager;
import com.google.firebase.messaging.*;

public class AlertService extends FirebaseMessagingService {
    @Override public void onNewToken(String token){
        String previous=getSharedPreferences("push",MODE_PRIVATE).getString("registered",null);
        if(previous!=null && !previous.equals(token)) show("Bildirimler için sunucuyla yeniden eşleştirin.");
    }
    @Override public void onMessageReceived(RemoteMessage message){
        if(message.getNotification()!=null) show(message.getNotification().getBody());
    }
    private void show(String text){
        if(Build.VERSION.SDK_INT>=33 && checkSelfPermission(android.Manifest.permission.POST_NOTIFICATIONS)
                !=PackageManager.PERMISSION_GRANTED) return;
        Notification.Builder b=Build.VERSION.SDK_INT>=26?new Notification.Builder(this,"position"):new Notification.Builder(this);
        PendingIntent open=PendingIntent.getActivity(this,0,new Intent(this,MainActivity.class),PendingIntent.FLAG_IMMUTABLE);
        getSystemService(NotificationManager.class).notify((int)System.currentTimeMillis(),b.setSmallIcon(R.drawable.mark)
            .setContentTitle("BIST Asistanı").setContentText(text).setContentIntent(open)
            .setVisibility(Notification.VISIBILITY_PRIVATE).setAutoCancel(true).build());
    }
}

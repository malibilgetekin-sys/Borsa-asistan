package com.kisiselborsa.asistani;

import android.accessibilityservice.AccessibilityService;
import android.app.KeyguardManager;
import android.content.*;
import android.content.pm.*;
import android.os.*;
import android.view.accessibility.*;
import java.util.*;

/** Same-process, user-armed preview. No ADB, gestures, screenshots, storage or network. */
public final class ForInvestReader extends AccessibilityService {
    private static final String APP="foreks.android";
    private static ForInvestReader connected;
    private final Handler timer=new Handler(Looper.getMainLooper());
    private final Runnable expire=this::clear;
    private final BroadcastReceiver off=new BroadcastReceiver(){
        public void onReceive(Context context, Intent intent){ clear(); }
    };
    private Set<String> symbols;
    private long deadline, installedAt, observed;
    private int remaining;
    private String result;

    private void clear(){
        timer.removeCallbacks(expire);
        symbols=null;
        result=null;
        deadline=0;
    }

    @Override protected void onServiceConnected(){
        if(connected==this)return;
        registerReceiver(off,new IntentFilter(Intent.ACTION_SCREEN_OFF));
        connected=this;
    }
    @Override public void onInterrupt(){ clear(); }
    @Override public void onDestroy(){
        clear();
        if(connected==this){
            connected=null;
            unregisterReceiver(off);
        }
        super.onDestroy();
    }
    static boolean enabled(){return connected!=null;}
    static void stop(){if(connected!=null)connected.clear();}

    private boolean unlocked(){
        return getSystemService(PowerManager.class).isInteractive()
            && !getSystemService(KeyguardManager.class).isKeyguardLocked()
            && !getSystemService(KeyguardManager.class).isDeviceLocked();
    }

    private long installation() throws PackageManager.NameNotFoundException {
        PackageManager pm=getPackageManager();
        String source=Build.VERSION.SDK_INT>=30 ? pm.getInstallSourceInfo(APP).getInstallingPackageName()
                                              : pm.getInstallerPackageName(APP);
        if(!"com.android.vending".equals(source)) throw new SecurityException();
        return pm.getPackageInfo(APP,0).lastUpdateTime;
    }

    static boolean start(Set<String> allowed){
        ForInvestReader r=connected;
        if(r==null)return false;
        r.clear();
        try {
            if(allowed.isEmpty()||!r.unlocked())return false;
            r.installedAt=r.installation();
            r.symbols=new HashSet<>(allowed);
            r.deadline=SystemClock.elapsedRealtime()+60000;
            r.timer.postDelayed(r.expire,60000);
            return true;
        }catch(Exception unavailable){r.clear();return false;}
    }

    static String finish(){
        ForInvestReader r=connected;
        String missing="Güncel ve tekil ekran okuması yok. Analize veri aktarılmadı.";
        if(r==null)return missing;
        try {
            long now=SystemClock.elapsedRealtime();
            if(r.result!=null && now<r.deadline && now-r.observed<5000 && r.unlocked()
                && r.installation()==r.installedAt) return r.result;
            return missing;
        }catch(Exception unavailable){return missing;}
        finally{r.clear();}
    }

    private String visit(AccessibilityNodeInfo node, VisibleQuote quote, int depth){
        if(node==null || --remaining<0 || depth>32 || !APP.contentEquals(
            String.valueOf(node.getPackageName())) || node.isPassword() || node.isEditable()
            || (Build.VERSION.SDK_INT>=34 && node.isAccessibilityDataSensitive()))
            throw new SecurityException();
        if(!node.isVisibleToUser())return "";
        String text=Objects.toString(node.getText(),"").trim();
        quote.inspect(text);
        quote.inspect(Objects.toString(node.getContentDescription(),""));
        int count=node.getChildCount();
        String first="";
        for(int i=0;i<count;i++){
            AccessibilityNodeInfo child=node.getChild(i);
            try{
                String value=visit(child,quote,depth+1);
                if(i==0)first=value;
                else if(count==2 && !value.isEmpty())quote.pair(first,value);
            }finally{if(child!=null)child.recycle();}
        }
        return count==0 ? text : "";
    }

    @Override public void onAccessibilityEvent(AccessibilityEvent event){
        if(symbols==null)return;
        result=null;
        try {
            if(!unlocked() || SystemClock.elapsedRealtime()>=deadline || event.isPassword()
                || !APP.equals(Objects.toString(event.getPackageName(),""))
                || installation()!=installedAt){clear();return;}
            AccessibilityNodeInfo root=getRootInActiveWindow();
            if(root==null)return;
            try {
                if(root.getWindowId()!=event.getWindowId())return;
                remaining=350;
                VisibleQuote quote=new VisibleQuote();
                visit(root,quote,0);
                if(unlocked() && root.refresh() && root.isVisibleToUser()){
                    result=quote.preview(symbols);
                    observed=SystemClock.elapsedRealtime();
                }
            }finally{root.recycle();}
        }catch(Exception unsafe){clear();}
    }
}

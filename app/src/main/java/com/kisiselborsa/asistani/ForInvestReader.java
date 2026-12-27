package com.kisiselborsa.asistani;

import android.accessibilityservice.AccessibilityService;
import android.app.KeyguardManager;
import android.content.*;
import android.content.pm.*;
import android.os.*;
import android.view.accessibility.*;
import java.util.*;

/** Same-process, user-armed preview. No ADB, coordinate gestures, screenshots, storage or network. */
public final class ForInvestReader extends AccessibilityService {
    private static final String APP="foreks.android";
    private static ForInvestReader connected;
    private final Handler timer=new Handler(Looper.getMainLooper());
    private final Runnable expire=this::clear;
    private final BroadcastReceiver off=new BroadcastReceiver(){
        public void onReceive(Context context, Intent intent){ clear(); }
    };
    private Set<String> symbols;
    private long deadline, installedAt;
    private int remaining;

    private String first,target,error,transition;
    private long clicked;
    private int levels;
    private final Map<String,String> history=new LinkedHashMap<>();

    private void clear(){
        timer.removeCallbacks(expire);
        symbols=null;

        deadline=0;
        history.clear();
        first=target=error=transition=null;
        clicked=0;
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

    static boolean start(Set<String> allowed,String first,String target,int levels){
        ForInvestReader r=connected;
        if(r==null)return false;
        r.clear();
        try {
            if(allowed.isEmpty()||!r.unlocked())return false;
            if(!DepthScreen.supported(levels) || (!first.isEmpty() && !allowed.contains(first))
                || (!target.isEmpty() && (first.isEmpty()||first.equals(target)||!allowed.contains(target))))return false;
            r.first=first;
            r.target=target;
            r.levels=levels;
            r.transition=target.isEmpty()?"Kapalı":"İlk detay ve güvenli izleme listesi bekleniyor";
            r.error="ForInvest ekran olayı alınmadı.";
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
            if(r.symbols==null&&r.error!=null)return r.error;
            if(r.symbols!=null && now<r.deadline && r.unlocked() && r.installation()==r.installedAt){
                StringBuilder report=new StringBuilder("TEST · Geçmiş ekran örnekleri, canlılığı doğrulanmadı.\nGeçiş · "+r.transition+"\nSon durum · "+r.error);
                for(String sample:r.history.values())report.append("\n\n").append(sample);
                return report.toString();
            }
            return missing;
        }catch(Exception unavailable){return missing;}
        finally{r.clear();}
    }

    private String visit(AccessibilityNodeInfo node, TrialPage page, int depth){
        if(node==null || --remaining<0 || depth>32 || !APP.contentEquals(
            String.valueOf(node.getPackageName())) || node.isPassword() || node.isEditable()
            || (Build.VERSION.SDK_INT>=34 && node.isAccessibilityDataSensitive()))
            throw new SecurityException();
        if(!node.isVisibleToUser())return "";
        String text=Objects.toString(node.getText(),"").trim();
        page.text(text);
        page.quote.inspect(Objects.toString(node.getContentDescription(),""));
        int count=node.getChildCount();
        String[] row=count>=2&&count<=4?new String[count]:null;
        for(int i=0;i<count;i++){
            AccessibilityNodeInfo child=node.getChild(i);
            try{
                String value=visit(child,page,depth+1);
                if(row!=null)row[i]=value;
            }finally{if(child!=null)child.recycle();}
        }
        if(row!=null && !Arrays.asList(row).contains(""))page.row(row);
        return count==0 ? text : "";
    }

    @Override public void onAccessibilityEvent(AccessibilityEvent event){
        if(symbols==null)return;

        try {
            if(!unlocked() || SystemClock.elapsedRealtime()>=deadline || event.isPassword()
                || !APP.equals(Objects.toString(event.getPackageName(),""))
                || installation()!=installedAt){clear();return;}
            AccessibilityNodeInfo root=getRootInActiveWindow();
            if(root==null){error="Ekran ağacı alınamadı.";return;}
            try {
                if(root.getWindowId()!=event.getWindowId())return;
                remaining=350;
                TrialPage page=new TrialPage();
                visit(root,page,0);
                if(!unlocked() || SystemClock.elapsedRealtime()>=deadline){clear();return;}
                if(!page.safe()){error="Hassas, gecikmeli veya tekrarlı alan. Sayfa atlandı.";if(!target.isEmpty()&&clicked==0){clicked=-1;transition="Güvenlik nedeniyle iptal edildi.";}return;}
                if(!root.refresh() || !root.isVisibleToUser()){error="Pencere değişti.";return;}
                error="Tekil Hisse/Sembol etiketi bulunamadı veya kod farklı.";
                String code=page.fields.get("Hisse");
                if(code!=null && symbols.contains(code)&&page.detail(code)){
                    long now=SystemClock.elapsedRealtime();
                    for(Map.Entry<String,String> item:page.report(code,levels).entrySet()){
                        String part=item.getValue();
                        String key=code+"/"+item.getKey();
                        if(!history.containsKey(key)||!(part.contains("okunamadı")||part.contains("tutarsız")))
                            history.put(key,code+" · "+((now+60000-deadline)/1000)+". sn · "+part.trim());
                    }
                    error="Hisse eşleşti. Alanları aşağıdan kontrol edin.";
                    if(code.equals(target)&&clicked>0){
                        transition="Tıklama sonrası "+target+" görüldü · "+(now-clicked)+" ms";
                        clicked=-1;
                    }
                }else if(!target.isEmpty()&&clicked==0&&history.containsKey(first+"/Fiyat")
                    &&page.watch(first,target))switchOnce(root);
            }finally{root.recycle();}
        }catch(Exception unsafe){clear();error="Güvenli okuma durdu. Hassas veya erişilemeyen ekran.";}
    }

    private void switchOnce(AccessibilityNodeInfo root){
        transition="Tekil, tıklanabilir izleme satırı yok.";
        List<AccessibilityNodeInfo> nodes=root.findAccessibilityNodeInfosByText(target);
        try{
            if(nodes.size()!=1)return;
            AccessibilityNodeInfo n=nodes.get(0);
            if(!n.refresh() || !n.isVisibleToUser() || !n.isEnabled() || !n.isClickable()
                || n.isEditable() || n.isPassword() || !target.equals(String.valueOf(n.getText()))
                || !APP.equals(String.valueOf(n.getPackageName())) || n.getWindowId()!=root.getWindowId()
                || !"android.widget.TextView".equals(String.valueOf(n.getClassName()))
                || n.getChildCount()!=0 || !unlocked() || SystemClock.elapsedRealtime()>=deadline)return;
            clicked=SystemClock.elapsedRealtime();
            transition=n.performAction(AccessibilityNodeInfo.ACTION_CLICK)
                ?"Tek tıklama gönderildi. Hedef doğrulanmadı.":"Tıklama reddedildi.";
            if(transition.startsWith("Tıklama"))clicked=-1;
        }finally{for(AccessibilityNodeInfo n:nodes)n.recycle();}
    }
}

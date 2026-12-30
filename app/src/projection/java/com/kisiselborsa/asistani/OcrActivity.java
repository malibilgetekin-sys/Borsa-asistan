package com.kisiselborsa.asistani;

import android.app.Activity;
import android.content.Intent;
import android.media.projection.MediaProjectionManager;
import android.os.*;
import android.view.WindowManager;
import android.widget.*;
import java.util.Locale;

public final class OcrActivity extends Activity {
    private TextView result;
    private String codes;
    private final Handler ui=new Handler(Looper.getMainLooper());
    private final Runnable update=new Runnable(){
        public void run(){
            result.setText(ScreenSession.report);
            ui.postDelayed(this,1000);
        }
    };
    @Override protected void onCreate(Bundle state){
        super.onCreate(state);
        getWindow().addFlags(WindowManager.LayoutParams.FLAG_SECURE);
        ScrollView scroll=new ScrollView(this);
        LinearLayout form=new LinearLayout(this);
        int pad=Math.round(16*getResources().getDisplayMetrics().density);
        form.setPadding(pad,pad,pad,pad);
        if(Build.VERSION.SDK_INT>=30){
            scroll.setOnApplyWindowInsetsListener((view,insets)->{
                android.graphics.Insets edges=insets.getInsets(android.view.WindowInsets.Type.systemBars()
                    |android.view.WindowInsets.Type.displayCutout()|android.view.WindowInsets.Type.ime());
                view.setPadding(edges.left,edges.top,edges.right,edges.bottom);
                return insets;
            });
        }
        form.setOrientation(LinearLayout.VERTICAL);
        scroll.addView(form);
        TextView tip=new TextView(this);
        tip.setText("ForInvest · yerel OCR testi (60 saniye)\n\nÖnce ForInvest’e giriş yapıp izinli fiyat ekranını açın. Android seçiminde yalnızca ForInvest uygulamasını paylaşın. Tek uygulama seçeneği yoksa iptal edin. Android seçilen uygulamanın kimliğini bize bildirmez.\n\nGörüntüler cihazda işlenir. Giriş, emir veya hesap sayfalarını açmayın. Hisse ve sekmeleri kendiniz değiştirin. Kilit, sistemin durdurma düğmesi veya aşağıdaki düğme okumayı sonlandırır. Gecikmeli veriler yalnızca test içindir. Son 5 rapor cihazda şifreli tutulur. Görüntüler kaydedilmez.");
        form.addView(tip);
        EditText input=new EditText(this);
        input.setHint("Bir veya iki kod · EFOR KTLEV");
        input.setSaveEnabled(false);
        form.addView(input);
        Button start=new Button(this);
        start.setText("Tek uygulama paylaşımını seç");
        form.addView(start);
        Button end=new Button(this);
        end.setText("Paylaşımı durdur");
        end.setOnClickListener(v->stopService(new Intent(this,ScreenSession.class)));
        form.addView(end);
        Button history=new Button(this);
        history.setText("Test geçmişi · son 5 oturum");
        history.setOnClickListener(v->{
            history.setEnabled(false);
            OcrArchive.io.execute(()->{
                String value;
                try{value=OcrArchive.history(getApplicationContext());}
                catch(Exception e){value="Şifreli raporlar okunamadı.";}
                String saved=value;
                ui.post(()->{
                    history.setEnabled(true);
                    if(isFinishing()||isDestroyed())return;
                    android.app.AlertDialog dialog=new android.app.AlertDialog.Builder(this)
                        .setTitle("Yerel OCR testleri").setMessage(saved).setPositiveButton("Kapat",null).create();
                    dialog.getWindow().addFlags(WindowManager.LayoutParams.FLAG_SECURE);
                    dialog.show();
                });
            });
        });
        form.addView(history);
        result=new TextView(this);
        result.setSaveEnabled(false);
        form.addView(result);
        setContentView(scroll);
        start.setOnClickListener(v->{
            if(Build.VERSION.SDK_INT<34){input.setError("Tek uygulama paylaşımı için güncel Android gerekir.");return;}
            if(ScreenSession.running){input.setError("Önce açık oturumu durdurun.");return;}
            String s=input.getText().toString().trim().toUpperCase(Locale.ROOT).replaceAll("[, ]+"," ");
            if(!s.matches("[A-Z0-9]{2,12}( [A-Z0-9]{2,12})?")){input.setError("Hisse kodunu kontrol edin.");return;}
            codes=s;
            try{
                getPackageManager().getPackageInfo("foreks.android",0);
                if(!"com.android.vending".equals(getPackageManager().getInstallSourceInfo("foreks.android").getInstallingPackageName()))
                    throw new SecurityException();
                startActivityForResult(getSystemService(MediaProjectionManager.class).createScreenCaptureIntent(),71);
            }catch(Exception e){input.setError("ForInvest Play kurulumu veya paylaşım desteği doğrulanamadı.");}
        });
    }
    @Override protected void onActivityResult(int request,int code,Intent data){
        super.onActivityResult(request,code,data);
        if(request!=71)return;
        if(code!=RESULT_OK||data==null||codes==null){ScreenSession.report="İzin alınamadı. Oturum açılmadı.";return;}
        try{
            startForegroundService(new Intent(this,ScreenSession.class).putExtra("grant",data)
                .putExtra("codes",codes).putExtra("levels",getIntent().getIntExtra("levels",10)));
        }catch(RuntimeException e){ScreenSession.report="Android paylaşım hizmetini başlatamadı.";}
        codes=null;
    }
    @Override protected void onResume(){super.onResume();ui.post(update);}
    @Override protected void onPause(){ui.removeCallbacks(update);super.onPause();}
}

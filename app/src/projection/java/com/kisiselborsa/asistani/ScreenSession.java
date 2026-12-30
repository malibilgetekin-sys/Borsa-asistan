package com.kisiselborsa.asistani;

import android.app.*;
import android.content.*;
import android.content.pm.ServiceInfo;
import android.graphics.*;
import android.graphics.drawable.Icon;
import android.hardware.display.*;
import android.media.Image;
import android.media.ImageReader;
import android.media.projection.*;
import android.os.*;
import android.view.WindowManager;
import com.google.mlkit.vision.common.InputImage;
import com.google.mlkit.vision.text.*;
import com.google.mlkit.vision.text.latin.TextRecognizerOptions;
import java.util.*;

public final class ScreenSession extends Service {
    static boolean running;
    static String report="Oturum yok.";
    private final Handler ui=new Handler(Looper.getMainLooper());
    private final OcrReport summary=new OcrReport();
    private final Set<String> symbols=new LinkedHashSet<>();
    private MediaProjection projection;
    private VirtualDisplay display;
    private ImageReader reader;
    private TextRecognizer ocr;
    private long started,last;
    private int levels;
    private java.nio.ByteBuffer pixels;
    private boolean busy,closed,registered,visible=true;
    private final BroadcastReceiver lock=new BroadcastReceiver(){
        public void onReceive(Context c,Intent i){end("Ekran kapandı.",true);}
    };
    private final MediaProjection.Callback callback=new MediaProjection.Callback(){
        public void onStop(){end("Android paylaşımı durdurdu.",!open());}
        public void onCapturedContentVisibilityChanged(boolean shown){visible=shown;}
    };
    @Override public IBinder onBind(Intent i){return null;}
    private boolean open(){
        return getSystemService(PowerManager.class).isInteractive() &&
            !getSystemService(KeyguardManager.class).isKeyguardLocked();
    }
    @Override public int onStartCommand(Intent i,int flags,int id){
        if(running && i!=null && "stop".equals(i.getAction()))end("Kullanıcı durdurdu.",!open());
        if(running||closed)return START_NOT_STICKY;
        try{
            NotificationManager nm=getSystemService(NotificationManager.class);
            nm.createNotificationChannel(new NotificationChannel("screen_trial","Ekran okuma testi",NotificationManager.IMPORTANCE_LOW));
            PendingIntent stop=PendingIntent.getService(this,0,new Intent(this,ScreenSession.class).setAction("stop"),
                PendingIntent.FLAG_IMMUTABLE);
            Notification note=new Notification.Builder(this,"screen_trial")
                .setSmallIcon(android.R.drawable.ic_menu_view).setContentTitle("BIST · OCR paylaşımı")
                .setContentText("En fazla 60 saniye · yalnızca yerel test").setOngoing(true)
                .addAction(new Notification.Action.Builder((Icon)null,"Durdur",stop).build()).build();
            startForeground(795,note,ServiceInfo.FOREGROUND_SERVICE_TYPE_MEDIA_PROJECTION);
            if(i==null||i.getAction()!=null||!open())throw new SecurityException();
            running=true;
            started=SystemClock.elapsedRealtime();
            levels=i.getIntExtra("levels",10);
            symbols.addAll(Arrays.asList(i.getStringExtra("codes").split(" ")));
            Intent grant=i.getParcelableExtra("grant",Intent.class);
            projection=getSystemService(MediaProjectionManager.class).getMediaProjection(Activity.RESULT_OK,grant);
            projection.registerCallback(callback,ui);
            registerReceiver(lock,new IntentFilter(Intent.ACTION_SCREEN_OFF),RECEIVER_NOT_EXPORTED);
            registered=true;
            ocr=TextRecognition.getClient(TextRecognizerOptions.DEFAULT_OPTIONS);
            Rect rect=getSystemService(WindowManager.class).getMaximumWindowMetrics().getBounds();
            double scale=Math.min(1,3200.0/Math.max(rect.width(),rect.height()));
            int w=(int)(rect.width()*scale),h=(int)(rect.height()*scale);
            reader=ImageReader.newInstance(w,h,PixelFormat.RGBA_8888,2);
            reader.setOnImageAvailableListener(this::capture,ui);
            display=projection.createVirtualDisplay("BIST OCR",w,h,getResources().getDisplayMetrics().densityDpi,
                DisplayManager.VIRTUAL_DISPLAY_FLAG_AUTO_MIRROR,reader.getSurface(),null,ui);
            if(display==null)throw new IllegalStateException();
            report="Paylaşım açık. Görünür fiyat ekranı bekleniyor.";
            ui.postDelayed(()->end("60 saniye doldu.",false),60000);
        }catch(RuntimeException e){end("Oturum başlatılamadı.",true);}
        return START_NOT_STICKY;
    }
    private void capture(ImageReader source){
        if(closed)return;
        try(Image image=source.acquireLatestImage()){
            long now=SystemClock.elapsedRealtime();
            if(!open()||now-started>=60000){end("Oturum sona erdi.",!open());return;}
            if(image==null||busy||!visible||now-last<1200)return;
            last=now;
            Image.Plane p=image.getPlanes()[0];
            if(p.getPixelStride()!=4)throw new IllegalStateException();
            int width=image.getWidth(),height=image.getHeight();
            java.nio.ByteBuffer buffer=p.getBuffer();
            if(pixels==null)pixels=java.nio.ByteBuffer.allocateDirect(width*height*4);
            pixels.clear();
            for(int y=0;y<height;y++){
                int offset=y*p.getRowStride();
                buffer.limit(offset+width*4).position(offset);
                pixels.put(buffer);
            }
            pixels.flip();
            Bitmap bmp=Bitmap.createBitmap(width,height,Bitmap.Config.ARGB_8888);
            bmp.copyPixelsFromBuffer(pixels);
            pixels.clear();
            busy=true;
            ocr.process(InputImage.fromBitmap(bmp,0)).addOnCompleteListener(task->{
                try{
                    if(closed)return;
                    if(!open()){end("Ekran kilitlendi.",true);return;}
                    if(!task.isSuccessful()){end("OCR çalıştırılamadı.",false);return;}
                    if(visible && SystemClock.elapsedRealtime()-started<60000)read(task.getResult(),now,width,height);
                }catch(RuntimeException e){summary.error("O10 OCR biçimi çözülemedi.");status("Kare atlandı.");}
                finally{busy=false;bmp.recycle();}
            });
        }catch(RuntimeException e){end("Kare alınamadı.",false);}
    }
    private void read(Text text,long time,int width,int height){
        List<OcrRows.Word> words=new ArrayList<>();
        for(Text.TextBlock block:text.getTextBlocks())for(Text.Line line:block.getLines())
            for(Text.Element e:line.getElements()){
                Rect b=e.getBoundingBox();
                if(b!=null&&b.height()>0)words.add(new OcrRows.Word(e.getText(),b.left,b.centerY(),b.height()));
            }
        TrialPage page=new TrialPage();
        for(String line:text.getText().split("\n"))OcrRows.inspect(page,line);
        if(!page.quote.sensitive()&&!page.quote.oversized()){
            if(words.size()>450){end("OCR kelime sınırı aşıldı. Okuma durdu.",true);return;}
            summary.quality(width,height,words);
            page=OcrRows.parse(words,symbols,height);
            for(String line:text.getText().split("\n"))OcrRows.inspect(page,line);
        }
        if(!summary.accept(page,symbols,levels,(time-started)/1000)){
            end(page.quote.sensitive()?"Hassas ekran eşleşti. Okuma durdu. Örnekler silindi.":"OCR metin sınırı aşıldı. Okuma durdu.",true);
            return;
        }
        status(page.quote.delayed()?"GECİKMELİ · Test sürüyor.":"Güncellik doğrulanmadı. Test sürüyor.");
    }
    private void status(String message){report=summary.render(symbols,message);}
    private void end(String message,boolean discard){
        if(closed)return;
        closed=true;
        if(discard)summary.discard();
        status(message);
        ui.removeCallbacksAndMessages(null);
        pixels=null;
        if(registered)unregisterReceiver(lock);
        if(display!=null)display.release();
        if(reader!=null)reader.close();
        if(projection!=null){projection.unregisterCallback(callback);projection.stop();}
        if(ocr!=null)ocr.close();
        running=false;
        stopForeground(STOP_FOREGROUND_REMOVE);
        stopSelf();
        summary.discard();
        long id=++generation;
        expire(id);
        if(started!=0){
            String safeReport=report;
            Context context=getApplicationContext();
            OcrArchive.io.execute(()->{
                try{OcrArchive.save(context,safeReport);}
                catch(Exception e){ui.post(()->{
                    if(!running&&generation==id)report+="\nRapor şifreli geçmişe kaydedilemedi.";
                });}
            });
        }
    }
    private static void expire(long id){
        new Handler(Looper.getMainLooper()).postDelayed(()->{
            if(!running && generation==id)report="Önizleme kapandı. Kayıtlar için test geçmişini açın.";
        },120000);
    }
    private static long generation;
    @Override public void onDestroy(){end("Kullanıcı durdurdu.",!open());super.onDestroy();}
    @Override public void onTaskRemoved(Intent i){end("Uygulama kapatıldı.",true);}
}

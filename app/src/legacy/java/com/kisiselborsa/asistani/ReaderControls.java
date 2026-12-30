package com.kisiselborsa.asistani;

import android.app.*;
import android.os.*;
import android.graphics.Typeface;
import android.view.*;
import android.widget.*;
import android.text.InputType;
import android.content.*;
import org.json.*;
import java.util.*;
import java.net.*;
import java.io.*;
import java.util.concurrent.*;

final class ReaderControls {
    static void add(MainActivity host,LinearLayout f,Spinner depth,TextView result){
        f.addView(host.button("ForInvest · yerel okuma",()->{
            ++host.depthSession;
            LinearLayout choice=new LinearLayout(host);
            choice.setOrientation(LinearLayout.VERTICAL);
            EditText source=host.field("İlk kod (ör. EFOR)",InputType.TYPE_CLASS_TEXT);
            EditText target=host.field("İkinci kod (yalnızca geçiş testi)",InputType.TYPE_CLASS_TEXT);
            CheckBox automatic=new CheckBox(host);
            automatic.setText("İzleme listesinde ikinci hisseye bir kez dokun");
            choice.addView(source);choice.addView(target);choice.addView(automatic);
            new AlertDialog.Builder(host).setTitle("ForInvest · cihaz testi").setView(choice)
                .setMessage(host.getString(R.string.reader_scope)+"\n\n60 saniye içinde ilk detayı açın. Geçiş için listeye dönün. Süre dolmadan testi bitirin.")
                .setNegativeButton("Vazgeç",null)
                .setPositiveButton(ForInvestReader.enabled()?"Kabul et ve başlat":"Kabul et ve ayarları aç",(d,w)->{
                    if(!ForInvestReader.enabled()){
                        try{host.startActivity(new Intent(android.provider.Settings.ACTION_ACCESSIBILITY_SETTINGS));}
                        catch(ActivityNotFoundException e){result.setText("Erişilebilirlik ayarları açılamadı.");}
                        return;
                    }
                    java.util.Set<String> allowed=new java.util.HashSet<>();
                    String a=source.getText().toString().trim().toUpperCase(Locale.ROOT);
                    String b=automatic.isChecked()?target.getText().toString().trim().toUpperCase(Locale.ROOT):"";
                    if(!a.matches("[A-Z0-9]{2,12}") || (automatic.isChecked()&&
                        (!b.matches("[A-Z0-9]{2,12}")||a.equals(b)))){
                        result.setText("İlk kodu girin. Geçiş için iki farklı kod gerekir.");return;
                    }
                    allowed.add(a);
                    if(!b.isEmpty())allowed.add(b);
                    result.setText(ForInvestReader.start(allowed,a,b,10+5*depth.getSelectedItemPosition())
                        ?"Test başladı. ForInvest’e geçin. Kilitlemek okumayı durdurur."
                        :"Başlatılamadı. Play kurulumunu ve erişilebilirlik iznini kontrol edin.");
                }).show();
        }));
        f.addView(host.button("Okumayı bitir ve sonucu göster",()->{++host.depthSession;result.setText(ForInvestReader.finish());}));
    }
    static void stop(){ForInvestReader.stop();}
}

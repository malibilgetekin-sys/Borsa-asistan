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
        f.addView(host.button("ForInvest · ekran okuma testi",()->{
            ++host.depthSession;
            host.startActivity(new Intent(host,OcrActivity.class).putExtra("levels",10+5*depth.getSelectedItemPosition()));
        }));
    }
    static void stop(){}
}

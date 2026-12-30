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

public class MainActivity extends Activity {
    private final String PREF="portfolio", KEY="items";
    private JSONArray items;
    private LinearLayout list;
    private int page=0;
    private static final int PAGE_SIZE=12;
    private String filter="";
    private TextView summary, dataStatus;
    private EditText code, lot, cost, price;
    private final ExecutorService executor = Executors.newSingleThreadExecutor();
    private final ExecutorService network=Executors.newSingleThreadExecutor();
    private volatile boolean updatingQuotes;
    private final Handler main = new Handler(Looper.getMainLooper());
    private int dp(float v){ return (int)(v*getResources().getDisplayMetrics().density); }

    public void onCreate(Bundle b){
        super.onCreate(b);
        getWindow().setStatusBarColor(0xFF124B38);
        getWindow().setNavigationBarColor(0xFF124B38);
        if(!load()){
            setContentView(text("Portföy okunamadı. Kayıtlar korunuyor. Uygulama verilerini silmeyin.",16,true));
            return;
        }
        if(!getSharedPreferences("recovery",0).contains("slot") && items.length()>0)snapshotBook();
        draw();
        if(b==null && "bist.alerts".equals(getIntent().getAction()))alertHistory();
    }
    private boolean load(){
        try { items=new JSONArray(getSharedPreferences(PREF,0).getString(KEY,"[]")); }
        catch(Exception e){return false;}
        return true;
    }
    private void snapshotBook(){
        try{DeviceVault.schedule(this,localBook().toString());AutoSync.request(this);}catch(Exception e){notice("Otomatik yedek alınamadı.");}
    }
    private void save(){
        getSharedPreferences(PREF,0).edit().putString(KEY,items.toString()).apply();snapshotBook();
    }
    private TextView text(String s,int size,boolean bold){
        TextView t=new TextView(this); t.setText(s); t.setTextSize(size);
        if(bold)t.setTypeface(null,Typeface.BOLD);
        t.setTextColor(0xFF18231F); t.setPadding(0,dp(6),0,dp(6)); return t;
    }
    Button button(String label, Runnable action){
        Button b=new Button(this); b.setText(label);
        b.setOnClickListener(v->action.run()); return b;
    }
    private void draw(){
        ScrollView scroll=new ScrollView(this);
        LinearLayout root=new LinearLayout(this); root.setOrientation(LinearLayout.VERTICAL);
        if(Build.VERSION.SDK_INT>=30){
            scroll.setOnApplyWindowInsetsListener((view,insets)->{
                android.graphics.Insets edges=insets.getInsets(WindowInsets.Type.systemBars()|WindowInsets.Type.displayCutout());
                view.setPadding(edges.left,edges.top,edges.right,edges.bottom);
                return insets;
            });
        }
        root.setPadding(dp(18),dp(18),dp(18),dp(24));
        root.setBackgroundColor(0xFFF5F7F6); scroll.addView(root);
        root.addView(text("Mehmet Ali BIST Intelligence",24,true));
        root.addView(text("Portföy ve gecikmeli piyasa verisi · 2.2 · Kural tabanlı analiz",14,false));
        summary=text("",16,true); summary.setPadding(dp(12),dp(12),dp(12),dp(12));
        summary.setBackgroundColor(0xFFE2EEE8); root.addView(summary);
        dataStatus=text(buildSavedDataStatus(),13,false);
        root.addView(dataStatus);
        root.addView(button("Portföy asistanı · stop ve maliyet",this::assistant));
        root.addView(text("Yeni kayıt için işlem geçmişini, başlangıç bakiyesi için hisse eklemeyi kullanın.",14,false));
        if(canImport()){
            root.addView(button("Telefondan toplu aktarım",this::pasteBook));
            root.addView(button("Şifreli yedekten geri yükle",()->backupDialog(false)));
        }
        root.addView(button("İşlem geçmişi ve nakit",this::journalDialog));
        root.addView(button("Şifreli portföy yedeği al",()->backupDialog(true)));
        root.addView(button("Otomatik yedekler ve sunucu",this::vaultMenu));
        if(getPackageName().endsWith(".migration") && canImport()){
            root.addView(text("Ayrı geçiş uygulaması · Eski uygulama korunur. Bildirimler yeniden eşleştirilmelidir.",14,true));
            root.addView(button("Yerel portföy kopyasını aç",()->startActivityForResult(
                new Intent(Intent.ACTION_OPEN_DOCUMENT).addCategory(Intent.CATEGORY_OPENABLE).setType("*/*"),610)));
        }
        root.addView(button("Bildirim geçmişi ve izinler",this::alertHistory));
        root.addView(button("Telefon bildirimlerini eşleştir",this::pairDialog));
        root.addView(button("Piyasa taraması · deneysel",this::scanDialog));
        root.addView(button("Portföy derinliği · otomatik geçiş",this::depthDialog));
        root.addView(button("Risk ve lot hesabı",this::riskDialog));
        root.addView(button("Finansal tablo hesaplayıcısı",this::financialDialog));
        root.addView(button("Portföy fiyatlarını internetten güncelle", this::updateAllQuotes));
        root.addView(text("Komisyon ayarları (oranı yüzde olarak gir)",16,true));
        EditText buyFee=field("Alış komisyonu % (ör. 0,09)",InputType.TYPE_CLASS_NUMBER|InputType.TYPE_NUMBER_FLAG_DECIMAL);
        EditText sellFee=field("Satış komisyonu % (ör. 0,09)",InputType.TYPE_CLASS_NUMBER|InputType.TYPE_NUMBER_FLAG_DECIMAL);
        float savedBuy=getSharedPreferences(PREF,0).getFloat("buyFeeRate",0.0009f);
        float savedSell=getSharedPreferences(PREF,0).getFloat("sellFeeRate",0.0009f);
        buyFee.setText(String.format(Locale.US,"%.4f",savedBuy*100));
        sellFee.setText(String.format(Locale.US,"%.4f",savedSell*100));
        root.addView(text("Alış ve satış yüzdesi · 0.09 veya 0,09 = 10.000 TL için 9 TL",14,false));
        root.addView(buyFee); root.addView(sellFee);
        root.addView(button("İkisini de %0,090 yap",()->{buyFee.setText("0,09");sellFee.setText("0,09");}));
        root.addView(button("Komisyon oranlarını kaydet",()->{
            try{
                double br=PhoneRules.fee(buyFee.getText().toString());
                double sr=PhoneRules.fee(sellFee.getText().toString());
                if(br<0||sr<0||br>0.1||sr>0.1)throw new Exception();
                getSharedPreferences(PREF,0).edit().putFloat("buyFeeRate",(float)br).putFloat("sellFeeRate",(float)sr).apply();
                snapshotBook(); refresh(); Toast.makeText(this,String.format(new Locale("tr","TR"),"Alış %%%.3f · Satış %%%.3f",br*100,sr*100),Toast.LENGTH_SHORT).show();
            }catch(Exception ex){Toast.makeText(this,"Komisyon oranını yüzde olarak kontrol et.",Toast.LENGTH_LONG).show();}
        }));
        root.addView(text("Hisse ekle / güncelle (aynı hisseye yeni lot girersen ağırlıklı ortalama maliyet hesaplanır)",18,true));
        AutoCompleteTextView pick=new AutoCompleteTextView(this);
        code=pick;pick.setHint("Pay kodu veya şirket adı");pick.setSingleLine(true);
        catalogStatus=text("",14,false);
        root.addView(catalogStatus);
        updateCatalogPicker(pick);
        root.addView(button("Pay kataloğunu yenile",()->scanDialog(true)));
        root.addView(button("Doğrulama bekleyen taslaklar",this::drafts));
        code.setRawInputType(InputType.TYPE_CLASS_TEXT | InputType.TYPE_TEXT_FLAG_CAP_CHARACTERS | InputType.TYPE_TEXT_FLAG_NO_SUGGESTIONS);
        code.setShowSoftInputOnFocus(true);
        lot=field("Lot adedi", InputType.TYPE_CLASS_NUMBER | InputType.TYPE_NUMBER_FLAG_DECIMAL);
        cost=field("Birim maliyet (TL)", InputType.TYPE_CLASS_NUMBER | InputType.TYPE_NUMBER_FLAG_DECIMAL);
        price=field("Güncel fiyat (TL) — istersen elle gir", InputType.TYPE_CLASS_NUMBER | InputType.TYPE_NUMBER_FLAG_DECIMAL);
        root.addView(code); root.addView(lot); root.addView(cost); root.addView(price);
        root.addView(button("Portföye kaydet", this::addItem));
        root.addView(text("Portföyüm",19,true));
        EditText search=field("Hisse koduna göre filtrele",InputType.TYPE_CLASS_TEXT|InputType.TYPE_TEXT_FLAG_CAP_CHARACTERS);
        root.addView(search);
        root.addView(button("Filtreyi uygula",()->{
            page=0; filter=search.getText().toString().trim().toUpperCase(Locale.ROOT); refresh();
        }));
        list=new LinearLayout(this); list.setOrientation(LinearLayout.VERTICAL); root.addView(list);
        root.addView(text("Veri notu: Ücretsiz kaynak üzerinden yaklaşık/gecikmeli fiyat denenir. Veri her zaman bulunmayabilir veya gecikebilir; emir kararı için aracı kurum ekranını kontrol et. Tarama kapsamı sunucudaki sembol listesine bağlıdır.",13,false));
        setContentView(scroll);
    }
    EditText field(String hint, int inputType){
        EditText e=new EditText(this); e.setSingleLine(true); e.setHint(hint);
        if((inputType & InputType.TYPE_MASK_CLASS)==InputType.TYPE_CLASS_NUMBER && (inputType & InputType.TYPE_NUMBER_FLAG_DECIMAL)!=0){
            // Do not let a locale-specific DigitsKeyListener strip pasted separators.
            e.setInputType(InputType.TYPE_CLASS_TEXT|InputType.TYPE_TEXT_FLAG_NO_SUGGESTIONS);
            e.setRawInputType(inputType);
        }else e.setInputType(inputType); e.setFocusableInTouchMode(true); return e;
    }
    private double number(String s){
        double n=Double.parseDouble(s.trim().replace(",","."));
        if(!Numbers.finite(n) || Math.abs(n)>1e12) throw new IllegalArgumentException();
        return n;
    }
    static JSONObject catalog(Context c){
        try{return new JSONObject(c.getSharedPreferences("verified-catalog",0).getString("data","{}"));}
        catch(Exception e){return new JSONObject();}
    }
    private TextView catalogStatus;
    private void updateCatalogPicker(AutoCompleteTextView pick){
        JSONObject master=catalog(this),shares=master.optJSONObject("shares");
        ArrayList<String> names=new ArrayList<>();
        if(shares!=null){
            Iterator<String> it=shares.keys();
            while(it.hasNext()){
                String id=it.next();
                if(ShareCatalog.check(master,id,System.currentTimeMillis()).isEmpty())
                    names.add(id+" · "+shares.optJSONObject(id).optString("name"));
            }
        }
        Collections.sort(names);
        pick.setThreshold(1);
        pick.setAdapter(new ArrayAdapter<String>(this,android.R.layout.simple_dropdown_item_1line,names));
        pick.setOnItemClickListener((parent,v,pos,id)->pick.setText(parent.getItemAtPosition(pos).toString().split(" ")[0],false));
        catalogStatus.setText(names.isEmpty()?ShareCatalog.issue(master,System.currentTimeMillis()):"Doğrulanmış aktif pay · "+names.size());
    }
    private void drafts(){
        String[] ids=getSharedPreferences("pending-shares",0).getAll().keySet().toArray(new String[0]);
        if(ids.length==0){notice("Bekleyen kayıt yok.");return;}
        new AlertDialog.Builder(this).setTitle("Taslak seç · portföye dahil değil").setItems(ids,(dialog,index)->{
            String id=ids[index];
            executor.execute(()->{
                try{
                    JSONObject d=DeviceVault.pending(this,id);
                    main.post(()->{
                        if(isDestroyed()||isFinishing())return;
                        code.setText(id);lot.setText(d.optString("lot"));cost.setText(d.optString("cost"));
                        price.setText("");
                        notice("Taslak açıldı. Kodu ve tutarları kontrol ederek kaydedin.");
                    });
                }catch(Exception e){main.post(()->notice("Taslak açılamadı."));}
            });
        }).show();
    }
    private void pending(String id)throws Exception{
        JSONObject draft=new JSONObject().put("code",id).put("lot",lot.getText().toString()).put("cost",cost.getText().toString());
        boolean exists=getSharedPreferences("pending-shares",0).contains(id);
        new AlertDialog.Builder(this).setTitle(id+" · Doğrulama bekliyor")
            .setMessage(ShareCatalog.issue(catalog(this),System.currentTimeMillis())+
                "\nKatalog yenilenene kadar lot ve maliyeti yalnız bu cihazda tutabilirsiniz. Fiyat saklanmaz. Taslak analize ve portföye girmez.")
            .setPositiveButton("Kataloğu yenile",(d,w)->scanDialog(true))
            .setNeutralButton(exists?"Taslağı güncelle":"Taslağı sakla",(d,w)->executor.execute(()->{
                try{DeviceVault.stage(this,draft);main.post(()->notice("Taslak saklandı. Portföy değişmedi."));}
                catch(Exception e){main.post(()->notice("Taslak saklanamadı."));}
            })).setNegativeButton("Vazgeç",null).show();
    }
    private void storeCatalog(JSONObject data,String origin)throws Exception{
        long now=System.currentTimeMillis();
        if(!ShareCatalog.valid(data,now)||catalog(this).optLong("as_of_ms",0)>data.getLong("as_of_ms"))
            throw new IOException("C04");
        if(!getSharedPreferences("verified-catalog",0).edit().putString("data",data.toString()).commit())throw new IOException();
        getSharedPreferences("connection",0).edit().putString("origin",origin).apply();
        main.post(()->{if(!isDestroyed()&&!isFinishing()&&code instanceof AutoCompleteTextView)
            updateCatalogPicker((AutoCompleteTextView)code);});
    }
    private boolean allowed(String code){
        String reason=ShareCatalog.check(catalog(this),code,System.currentTimeMillis());
        if(!reason.isEmpty())notice(reason);
        return reason.isEmpty();
    }
    private boolean allowedRows(JSONArray rows){
        try{
            String reason=ShareCatalog.checkRows(catalog(this),rows,System.currentTimeMillis());
            if(!reason.isEmpty())notice(reason);
            return reason.isEmpty();
        }catch(Exception e){notice(ShareCatalog.MISSING);return false;}
    }
    private void addItem(){
        if(updatingQuotes){Toast.makeText(this,"Fiyat güncellemesi bitince portföyü değiştirebilirsin.",Toast.LENGTH_SHORT).show();return;}
        try {
            String c=code.getText().toString().trim().toUpperCase(Locale.ROOT);

            double l=number(lot.getText().toString()), co=number(cost.getText().toString());
            String ps=price.getText().toString().trim();
            double p=ps.isEmpty()?0:number(ps);
            if(c.isEmpty()||!c.matches("[A-Z0-9.]{3,12}")||l<=0||l!=Math.rint(l)||co<=0||p<0)throw new Exception();
            if(!c.matches("[A-Z][A-Z0-9]{2,11}"))throw new IllegalArgumentException();
            if(!ShareCatalog.issue(catalog(this),System.currentTimeMillis()).isEmpty()){pending(c);return;}
            if(!allowed(c))return;
            JSONObject o=new JSONObject(); o.put("code",c);o.put("lot",l);o.put("cost",co);o.put("price",p);
            o.put("quoteStatus",p>0?"manual_unverified":"awaiting_quote");
            o.put("priceSource",p>0?"manual":"none");
            int found=-1;
            for(int i=0;i<items.length();i++)if(items.getJSONObject(i).getString("code").equals(c))found=i;
            if(found>=0){
                JSONObject old=items.getJSONObject(found);
                double oldLot=old.optDouble("lot",0), oldCost=old.optDouble("cost",0);
                double totalLot=oldLot+l;
                double weightedCost=PortfolioMath.average(oldLot,oldCost,l,co);
                o.put("lot",totalLot);
                o.put("cost",weightedCost);
                double oldPrice=old.optDouble("price",0);
                o.put("price",p>0?p:oldPrice);
                if(p<=0){
                    o.put("quoteStatus",old.optString("quoteStatus",oldPrice>0?"manual_unverified":"awaiting_quote"));
                    o.put("priceSource",old.optString("priceSource",oldPrice>0?"manual":"none"));
                }
                if(p<=0){
                    for(String k:new String[]{"quotedCode","metrics","asOf","quoteEpochSeconds","change","sma20","rsi14","macd","macdSignal","macdHistogram","support","resistance"})
                        if(old.has(k))o.put(k,old.opt(k));
                }
                if(old.has("charges"))o.put("charges",old.getDouble("charges")+l*co*getSharedPreferences(PREF,0).getFloat("buyFeeRate",0.0009f));
                items.put(found,o);
            } else items.put(o);
            save(); getSharedPreferences("pending-shares",0).edit().remove(c).apply(); code.setText("");lot.setText("");cost.setText("");price.setText("");refresh();
        }catch(Exception e){Toast.makeText(this,"Hisse kodu, lot, maliyet ve fiyat bilgilerini kontrol et. Fiyatı boş bırakabilirsin.",Toast.LENGTH_LONG).show();}
    }
    private void updateAllQuotes(){
        if(updatingQuotes)return;
        if(items.length()==0){Toast.makeText(this,"Önce portföye hisse ekle.",Toast.LENGTH_SHORT).show();return;}
        final JSONObject masterForRefresh=catalog(this);
        final String startingBook=items.toString();
        final JSONArray snapshot;
        try { snapshot=new JSONArray(items.toString()); }
        catch(JSONException ex){dataStatus.setText(R.string.read_error);return;}
        updatingQuotes=true;
        dataStatus.setText(R.string.loading);
        refresh();
        executor.execute(()->{
            long deadline=System.nanoTime()+TimeUnit.SECONDS.toNanos(90);
            int ok=0, fail=0;
            for(int i=0;i<snapshot.length();i++){
                if(Thread.currentThread().isInterrupted()) return;
                if(System.nanoTime()>deadline){
                    fail+=snapshot.length()-i;
                    for(int j=i;j<snapshot.length();j++)try{snapshot.getJSONObject(j).put("quoteStatus","unavailable");}
                        catch(JSONException ignored){}
                    break;
                }
                try{
                    JSONObject item=snapshot.getJSONObject(i);
                    if(!ShareCatalog.check(masterForRefresh,item.getString("code"),System.currentTimeMillis()).isEmpty()){item.put("quoteStatus","unverified_symbol");continue;}
                    Quote q=fetchQuote(item.getString("code"));
                    item.put("price",q.price).put("quotedCode",item.getString("code"));
                    item.put("quoteStatus","delayed_verified");
                    item.put("priceSource","Yahoo Finance chart");
                    item.put("asOf",q.asOf);
                    item.put("quoteEpochSeconds",q.quoteEpochSeconds);
                    item.put("metrics",q.metrics);
                    item.put("change",q.changePercent);
                    item.put("sma20",q.sma20);
                    item.put("rsi14",q.rsi14);
                    if(Numbers.finite(q.macd)){item.put("macd",q.macd);item.put("macdSignal",q.macdSignal);item.put("macdHistogram",q.macdHistogram);}else{item.remove("macd");item.remove("macdSignal");item.remove("macdHistogram");}
                    item.put("support",q.support);
                    item.put("resistance",q.resistance);
                    ok++;
                }catch(Exception e){
                    fail++;
                    try{
                        JSONObject failed=snapshot.getJSONObject(i);
                        failed.put("quoteStatus","unavailable");
                        for(String k:new String[]{"change","sma20","rsi14","macd","macdSignal","macdHistogram","support","resistance"}) failed.remove(k);
                    }catch(Exception ignored){}
                }
            }

            final int good=ok, bad=fail;
            main.post(()->{
                if(isDestroyed() || isFinishing()) return;
                if(!startingBook.equals(items.toString()) || !startingBook.equals(getSharedPreferences(PREF,0).getString(KEY,""))){
                    updatingQuotes=false;notice("Portföy değişti. Güncellemeyi tekrarlayın.");refresh();return;
                }
                items=snapshot;
                try{
                    JSONObject b=localBook();
                    if(Performance.archive(b,System.currentTimeMillis()))getSharedPreferences(PREF,0).edit().putString("history",b.getJSONArray("history").toString()).putString(KEY,items.toString()).apply();
                }catch(Exception ignored){notice("Kapanış arşive eklenemedi.");}
                save();
                updatingQuotes=false;
                refresh();
                dataStatus.setText(getString(R.string.result,
                    new java.text.SimpleDateFormat("dd.MM.yyyy HH:mm",new Locale("tr","TR")).format(new Date()),good,bad));
                Toast.makeText(this,good+" güncellendi · "+bad+" başarısız",Toast.LENGTH_LONG).show();
            });
        });
    }
    private static class Quote {
        String metrics;
        double price, changePercent, sma20, rsi14, macd, macdSignal, macdHistogram, support, resistance;
        String asOf;
        long quoteEpochSeconds;
    }
    private static double barValue(JSONObject bars,String key,int index,int size){
        JSONArray values=bars.optJSONArray(key);
        return values!=null && values.length()==size ? values.optDouble(index) : Double.NaN;
    }
    private Quote fetchQuote(String symbol) throws Exception {
        String ticker=URLEncoder.encode(symbol.toUpperCase(Locale.ROOT)+".IS","UTF-8");
        long period2=System.currentTimeMillis()/1000L, period1=period2-185L*24*60*60;
        URL url=new URL("https://query1.finance.yahoo.com/v8/finance/chart/"+ticker+
                "?period1="+period1+"&period2="+period2+"&interval=1d");
        HttpURLConnection con=(HttpURLConnection)url.openConnection();
        con.setRequestMethod("GET"); con.setConnectTimeout(12000); con.setReadTimeout(12000);
        con.setRequestProperty("User-Agent","Mozilla/5.0 (Android) BorsaAsistani/2.0");
        con.setRequestProperty("Accept","application/json");
        try{
            int status=con.getResponseCode();
            InputStream in=status>=200&&status<300?con.getInputStream():con.getErrorStream();
            if(in==null)throw new IOException("HTTP "+status);
            ByteArrayOutputStream out=new ByteArrayOutputStream();
            byte[] buf=new byte[4096]; int n; while((n=in.read(buf))!=-1){
                if(out.size()+n>2000000) throw new IOException("Yanıt çok büyük");
                out.write(buf,0,n);
            }
            String body=new String(out.toByteArray(),"UTF-8");
            if(status<200||status>=300)throw new IOException("Veri sağlayıcı HTTP "+status);
            JSONObject chart=new JSONObject(body).getJSONObject("chart");
            if(chart.isNull("result"))throw new IOException("Hisse verisi bulunamadı");
            JSONObject result=chart.getJSONArray("result").getJSONObject(0);
            JSONObject meta=result.getJSONObject("meta");
            if(!PhoneRules.same(symbol,meta.optString("symbol")) ||
                    !"TRY".equals(meta.optString("currency"))) throw new IOException("Sembol veya para birimi farklı");
            JSONObject bars=result.getJSONObject("indicators").getJSONArray("quote").getJSONObject(0);
            JSONArray closes=bars.getJSONArray("close");
            JSONArray ts=result.optJSONArray("timestamp");
            if(ts==null || ts.length()==0) throw new IOException("Mum tarihleri bulunamadı");
            // Yalnızca İstanbul takviminde bugünden önceki günlük mumları kullan.
            // Seans sürerken oluşan gün içi mum, kapanış gibi RSI/MACD hesabına girmez.
            ArrayList<Double> vals=new ArrayList<>();
            long lastCompletedTimestamp=-1L;
            ArrayList<Long> times=new ArrayList<>();
            ArrayList<Double> opens=new ArrayList<>();
            ArrayList<Double> highs=new ArrayList<>(), lows=new ArrayList<>(), volumes=new ArrayList<>();
            if(ts.length()!=closes.length()) throw new IOException("Mum dizileri uyumsuz");
            long previous=0;
            for(int i=0;i<ts.length();i++){
                long stamp=ts.getLong(i);
                if(stamp<=previous || stamp>period2) throw new IOException("Mum sırası geçersiz");
                previous=stamp;
                if(!MarketDataRules.isCompletedDailyCandle(stamp,period2*1000)) continue;
                double close=closes.optDouble(i);
                if(!Numbers.finite(close)||close<=0) throw new IOException("Eksik kapanış");
                lastCompletedTimestamp=stamp;
                vals.add(close);
                times.add(stamp*1000L);
                opens.add(barValue(bars,"open",i,ts.length()));
                highs.add(barValue(bars,"high",i,ts.length()));
                lows.add(barValue(bars,"low",i,ts.length()));
                volumes.add(barValue(bars,"volume",i,ts.length()));
            }
            if(vals.size()<2 || !MarketDataRules.isFreshCompletedDailyCandle(lastCompletedTimestamp,period2*1000))
                throw new IOException("Güncel kapanış yok");
            Quote q=new Quote();
            q.price=vals.get(vals.size()-1);
            q.metrics=PhoneRules.study(vals)+"\n"+TechnicalIndicators.summary(highs,lows,vals,volumes);
            try {
                SharedPreferences prefs=getSharedPreferences(PREF,0);
                BacktestEngine.Config cfg=new BacktestEngine.Config();
                cfg.compound=true;
                if(prefs.contains("buyFeeRate")) cfg.buyPercent=prefs.getFloat("buyFeeRate",0.0009f)*100.0;
                if(prefs.contains("sellFeeRate")) cfg.sellPercent=prefs.getFloat("sellFeeRate",0.0009f)*100.0;
                BacktestEngine.Result r=BreakoutStudy.run(times,opens,highs,lows,vals,volumes,cfg,0);
                q.metrics+="\n"+BreakoutStudy.describe(r,times.size(),cfg);
                if(times.size()>=40){
                    BacktestEngine.Result holdout=BreakoutStudy.run(times,opens,highs,lows,vals,volumes,cfg,times.size()*7/10);
                    q.metrics+="\nSon %30 (ayrı): "+BreakoutStudy.score(holdout);
                    q.metrics+="\n"+BreakoutStudy.nextSession(opens,highs,vals,volumes,cfg,times.size()*7/10);
                }
                if(!r.trades.isEmpty()){
                    cfg.slippagePercent*=2;
                    BacktestEngine.Result stress=BreakoutStudy.run(times,opens,highs,lows,vals,volumes,cfg,0);
                    q.metrics+=String.format(Locale.US,"\nİki kat kayma ile getiri %+.2f%%",100*stress.netPnl/stress.initialCash);
                }
            } catch(IllegalArgumentException missing){
                q.metrics+="\nGeçmiş test için yeterli ve tutarlı mum yok.";
            }
            double prev=vals.size()>1?vals.get(vals.size()-2):q.price;
            q.changePercent=prev==0?0:(q.price-prev)/prev*100.0;
            int start=Math.max(0,vals.size()-20); double lo=Double.MAX_VALUE, hi=-Double.MAX_VALUE;
            for(int i=start;i<vals.size();i++){double v=vals.get(i);lo=Math.min(lo,v);hi=Math.max(hi,v);}
            double sma=TechnicalIndicators.sma(vals,20); q.sma20=Numbers.finite(sma)?sma:-1; q.support=lo; q.resistance=hi;
            double rsi=TechnicalIndicators.rsi(vals,14); q.rsi14=Numbers.finite(rsi)?rsi:-1;
            double[] m=TechnicalIndicators.macd(vals); q.macd=m[0]; q.macdSignal=m[1]; q.macdHistogram=m[2];
            java.text.SimpleDateFormat asOfFmt=new java.text.SimpleDateFormat("dd.MM.yyyy",new Locale("tr","TR"));
            asOfFmt.setTimeZone(java.util.TimeZone.getTimeZone("Europe/Istanbul"));
            q.asOf=asOfFmt.format(new Date(lastCompletedTimestamp*1000L));
            q.quoteEpochSeconds=lastCompletedTimestamp;
            if(!Numbers.finite(q.price)||q.price<=0)throw new IOException("Geçersiz kapanış fiyatı");
            return q;
        }finally{con.disconnect();}
    }
    private double calculateRsi(ArrayList<Double> a){
        return TechnicalIndicators.rsi(a,14);
    }
    private JSONObject displayCatalog;
    private boolean isCurrentVerifiedQuote(JSONObject o){
        if(o==null || !ShareCatalog.check(displayCatalog,o.optString("code"),System.currentTimeMillis()).isEmpty() || !o.optString("code").equals(o.optString("quotedCode")) || !"delayed_verified".equals(o.optString("quoteStatus",""))) return false;
        long stamp=o.optLong("quoteEpochSeconds",0L);
        return stamp>0L && MarketDataRules.isFreshCompletedDailyCandle(stamp,System.currentTimeMillis());
    }
    private String buildSavedDataStatus(){
        int verified=0, manual=0, stale=0;
        for(int i=0;i<items.length();i++){
            JSONObject o=items.optJSONObject(i); if(o==null)continue;
            String st=o.optString("quoteStatus","manual_unverified");
            if(isCurrentVerifiedQuote(o))verified++;
            else if("unavailable".equals(st) || "delayed_verified".equals(st))stale++;
            else manual++;
        }
        return "Kayıtlı fiyat durumu: "+verified+" gecikmeli kaynaktan doğrulanmış, "+manual+" manuel/bekleyen, "+stale+" güncellemesi başarısız. Eski fiyatlar güncel olmayabilir.";
    }
    private void refresh(){
        displayCatalog=catalog(this);
        if(list==null)return;
        list.removeAllViews();
        int total=0,matched=0;
        for(int j=0;j<items.length();j++){
            JSONObject item=items.optJSONObject(j);
            if(item!=null && item.optString("code").contains(filter)) total++;
        }
        int pages=Math.max(1,(total+PAGE_SIZE-1)/PAGE_SIZE);
        page=Math.min(page,pages-1);
        LinearLayout nav=new LinearLayout(this);
        if(page>0) nav.addView(button("Önceki",()->{page--;refresh();}));
        nav.addView(text("  "+total+" hisse · "+(page+1)+"/"+pages+"  ",14,true));
        if(page+1<pages) nav.addView(button("Sonraki",()->{page++;refresh();}));
        list.addView(nav);
        SharedPreferences fees=getSharedPreferences(PREF,0);
        double basisCharges=0;
        double buyFeeRate=fees.getFloat("buyFeeRate",0.0009f);
        double sellFeeRate=fees.getFloat("sellFeeRate",0.0009f);
        double verifiedValue=0, verifiedBasis=0, unverifiedBasis=0, unverifiedLots=0;
        for(int i=0;i<items.length();i++){
            try{
                final int ix=i; JSONObject o=items.getJSONObject(i);
                double l=o.getDouble("lot"),c=o.getDouble("cost"),p=o.optDouble("price",0),v=l*p,b=l*c;
                String quoteStatus=o.optString("quoteStatus","manual_unverified");
                boolean verified=isCurrentVerifiedQuote(o) && p>0 && Numbers.finite(v) && b>0 && Numbers.finite(b);
                double paid=o.optDouble("charges",b*buyFeeRate);
                if(verified){ basisCharges+=paid; verifiedValue+=v; verifiedBasis+=b; }
                else { unverifiedBasis+=b; unverifiedLots+=l; }
                if(!o.optString("code").contains(filter)) continue;
                int index=matched++;
                if(index<page*PAGE_SIZE || index>=(page+1)*PAGE_SIZE) continue;
                LinearLayout card=new LinearLayout(this);card.setOrientation(LinearLayout.VERTICAL);
                card.setPadding(dp(10),dp(8),dp(10),dp(8));card.setBackgroundColor(0xFFFFFFFF);
                card.addView(text(o.getString("code")+" · "+String.format(Locale.US,"%.0f lot",l),16,true));
                String restriction=ShareCatalog.check(displayCatalog,o.getString("code"),System.currentTimeMillis());
                if(!restriction.isEmpty())card.addView(text(restriction+" · tarihsel kayıt",14,false));
                else card.addView(text(displayCatalog.getJSONObject("shares").getJSONObject(o.getString("code")).getString("name"),14,false));
                if(c>0) card.addView(text(String.format(Locale.US,"Komisyonlu başabaş ≈ %.4f TL",PortfolioMath.breakEven(c,paid/b,sellFeeRate)),14,true));
                String priceLabel=verified?String.format(Locale.US,"%.2f TL",p):
                        (p>0?String.format(Locale.US,"%.2f TL (doğrulanmamış)",p):"Henüz fiyat yok");
                if(verified){
                    double grossPL=v-b;
                    double estimatedNetPL=(v-(v*sellFeeRate))-(b+paid);
                    double plPct=b>0?(grossPL/b)*100.0:0;
                    card.addView(text(String.format(Locale.US,"Ort. maliyet %.2f TL | Son kapanış %.2f TL\nBrüt K/Z: %+.2f TL (%+.2f%%)\nKomisyon tahmini sonrası net K/Z: %+.2f TL",c,p,grossPL,plPct,estimatedNetPL),14,false));
                }else{
                    card.addView(text(String.format(Locale.US,"Ort. maliyet %.2f TL | Fiyat: %s\nK/Z hesaplanmadı — güvenilir ve güncel fiyat doğrulanmadı.",c,priceLabel),14,false));
                }
                String quoteLabel;
                if(verified) quoteLabel="Kaynak: Yahoo Finance · son tamamlanmış günlük kapanış (gecikmeli)";
                else if("delayed_verified".equals(quoteStatus)) quoteLabel="UYARI: Kayıtlı fiyatın tarihi eski veya doğrulanamıyor; yeniden güncelle. K/Z hesabına katılmıyor.";
                else if("unavailable".equals(quoteStatus)) quoteLabel="UYARI: Son fiyat güncellemesi başarısız; kayıtlı fiyat eski olabilir ve göstergeler geçersiz sayılır.";
                else if("manual_unverified".equals(quoteStatus)) quoteLabel="UYARI: Manuel fiyat · internetten doğrulanmadı; K/Z hesabına katılmaz.";
                else quoteLabel="Fiyat bekliyor · internetten henüz doğrulanmadı.";
                card.addView(text(quoteLabel,12,false));
                if(verified && o.has("rsi14")){
                    double rsi=o.optDouble("rsi14",-1);
                    String rsiText=rsi<0?"RSI(14): Yetersiz veri":String.format(Locale.US,"RSI(14): %.1f",rsi);
                    double sma=o.optDouble("sma20",-1);
                    String smaText=sma<0?"SMA20: Yetersiz veri":String.format(Locale.US,"SMA20: %.2f",sma);
                    String macdText=o.has("macd")?String.format(Locale.US,"MACD: %.3f | Sinyal: %.3f | Histogram: %+.3f",o.optDouble("macd"),o.optDouble("macdSignal"),o.optDouble("macdHistogram")):"MACD: Yetersiz veri";
                    card.addView(text(String.format(Locale.US,"Günlük değişim: %+.2f%% | %s\n%s | Son en fazla 20 kapanış min.: %.2f / maks.: %.2f\n%s",o.optDouble("change"),rsiText,smaText,o.optDouble("support"),o.optDouble("resistance"),macdText),13,false));
                    if(o.has("metrics")){
                        String report=o.getString("metrics");
                        card.addView(button("Model ve teknik ayrıntılar",()->{LinearLayout details=column();details.addView(text(report,14,false));showForm("Geçmiş kapanış analizi",details);}));
                    }
                    card.addView(text("Son günlük veri tarihi: "+o.optString("asOf","") ,12,false));
                }
                Button del=new Button(this);del.setText(R.string.delete_item);
                card.addView(button("Maliyet düşürme senaryosu",()->averageDialog(o)));
                del.setEnabled(!updatingQuotes);
                del.setOnClickListener(vw->{if(updatingQuotes)return;
                    new AlertDialog.Builder(this).setMessage(o.optString("code")+" portföyden silinsin mi?")
                        .setNegativeButton("Vazgeç",null)
                        .setPositiveButton("Sil",(dialog,which)->{
                            if(!updatingQuotes){items.remove(ix);save();refresh();}
                        }).show();});card.addView(del);
                list.addView(card);
            }catch(Exception ignored){}
        }
        if(verifiedBasis==0){
            summary.setText(items.length()==0?"Portföy boş":"Güncel kapanış yok · değer ve K/Z hesaplanmadı");
            return;
        }
        double pl=verifiedValue-verifiedBasis;
        double netPL=(verifiedValue-(verifiedValue*sellFeeRate))-(verifiedBasis+basisCharges);
        if(verifiedBasis<=0)summary.setText("Güncel değer ve net sonuç için doğrulanmış fiyat bekleniyor.\nKayıtlı maliyet "+String.format(Locale.US,"%.2f TL",unverifiedBasis));
        else summary.setText(String.format(Locale.US,
                "Doğrulanmış gecikmeli fiyatlı portföy değeri: %.2f TL\nDoğrulanmış hisselerin maliyeti: %.2f TL\nBrüt K/Z: %+.2f TL\nKomisyon tahmini sonrası net K/Z: %+.2f TL\n\nFiyatı doğrulanmamış / güncellemesi başarısız: %.0f lot · %.2f TL maliyet (toplama dahil değil)",
                verifiedValue,verifiedBasis,pl,netPL,unverifiedLots,unverifiedBasis));
    }
    private void notice(String s){Toast.makeText(this,s,Toast.LENGTH_LONG).show();}
    private LinearLayout column(){
        LinearLayout f=new LinearLayout(this);f.setOrientation(LinearLayout.VERTICAL);
        f.setPadding(dp(16),dp(8),dp(16),dp(8));return f;
    }
    private JSONObject localBook() throws JSONException{
        SharedPreferences p=getSharedPreferences(PREF,0);
        JSONObject book=new JSONObject().put("schema",2).put("items",new JSONArray(items.toString()))
            .put("history",new JSONArray(p.getString("history","[]")));
        for(String key:new String[]{"buyFeeRate","sellFeeRate"})if(p.contains(key)||items.length()>0)book.put(key,(double)p.getFloat(key,.0009f));
        if(p.contains("cash"))book.put("cash",Double.parseDouble(p.getString("cash","")));
        return book;
    }
    private void storeBook(JSONObject book) throws JSONException{
        if(updatingQuotes)throw new IllegalStateException();
        SharedPreferences.Editor e=getSharedPreferences(PREF,0).edit();
        JSONArray rows=book.getJSONArray("items");
        e.putString(KEY,rows.toString()).putString("history",book.getJSONArray("history").toString());
        for(String key:new String[]{"buyFeeRate","sellFeeRate"})if(book.has(key))e.putFloat(key,(float)book.getDouble(key));
        if(book.has("cash"))e.putString("cash",Double.toString(book.getDouble("cash")));
        if(!e.commit())throw new IllegalStateException();
        items=rows;snapshotBook();recreate();
    }
    private void previewBook(JSONObject doc) throws JSONException{
        if(!canImport()){notice("Aktarım yalnızca boş portföye yapılır.");return;}
        JSONArray rows=doc.getJSONArray("items");
        if(!allowedRows(rows))return;
        StringBuilder b=new StringBuilder(Journal.overview(doc));
        for(int i=0;i<rows.length();i++){
            JSONObject row=rows.getJSONObject(i);
            b.append("\n").append(row.getString("code")).append(" · ").append(row.getLong("lot"))
                .append(" lot × ").append(row.getDouble("cost")).append(" TL");
        }
        TextView details=text(b.toString(),15,false);
        ScrollView scroll=new ScrollView(this);scroll.addView(details);
        new AlertDialog.Builder(this).setTitle(rows.length()+" kayıt · eski listeyle karşılaştırın")
            .setView(scroll).setNegativeButton("Vazgeç",null).setPositiveButton("Kontrol ettim, aktar",(d,w)->{
                try{if(canImport()&&allowedRows(doc.getJSONArray("items")))storeBook(doc);else notice("Dolu portföy değiştirilemez.");}
                catch(Exception ex){notice("Kayıt doğrulanamadı. Eski uygulamayı silmeyin.");}
            }).show();
    }
    private void pasteBook(){
        LinearLayout f=column();
        f.addView(text("Eski uygulamayı açık tutun. Her satıra kod, lot ve komisyonsuz birim maliyet yazın. Örnek biçim ABC 100 12,50. Eski uygulamadan otomatik okuma yapılmaz.",15,false));
        EditText input=new EditText(this);input.setMinLines(5);input.setSingleLine(false);input.setSaveEnabled(false);
        f.addView(input);
        f.addView(button("Listeyi denetle",()->{
            try{previewBook(Journal.paste(input.getText().toString()).put("history",new JSONArray()));}
            catch(Exception e){notice("Satırları kontrol edin. Aynı kod iki kez girilemez.");}
        }));
        showForm("Telefondan toplu aktarım",f);
    }
    private void journalDialog(){
        LinearLayout f=column();
        Spinner type=new Spinner(this);
        type.setAdapter(new ArrayAdapter<String>(this,android.R.layout.simple_spinner_dropdown_item,
            new String[]{"Alış","Satış","Temettü","Nakit bakiyesi","Bakiye düzeltmesi","Para yatırma","Para çekme","Ekstre değeri"}));
        f.addView(text("Yalnız gerçekleşmiş hareketler. Emir gönderilmez. Nakit için sadece tutarı girin. Düzeltme lot ve ortalamayı değiştirir. Vergi ve diğer masrafları toplam TL girin.",14,false));
        f.addView(button("Portföy ve hareketleri CSV olarak kaydet",()->{
            new AlertDialog.Builder(this).setTitle("Şifresiz kişisel dosya")
                .setMessage("CSV lot, maliyet ve işlem geçmişi içerir. Güvenli bir konum seçin.")
                .setNegativeButton("Vazgeç",null).setPositiveButton("Kaydet",(dialog,which)->{
                    try{startActivityForResult(new Intent(Intent.ACTION_CREATE_DOCUMENT).addCategory(Intent.CATEGORY_OPENABLE)
                        .setType("text/csv").putExtra(Intent.EXTRA_TITLE,"BIST-portfoy.csv"),614);}
                    catch(Exception e){notice("Dosya seçici açılamadı.");}
                }).show();
        }));
        f.addView(type);
        EditText symbol=field("Hisse",InputType.TYPE_CLASS_TEXT|InputType.TYPE_TEXT_FLAG_CAP_CHARACTERS);
        EditText quantity=field("Lot",InputType.TYPE_CLASS_NUMBER);
        int numeric=InputType.TYPE_CLASS_NUMBER|InputType.TYPE_NUMBER_FLAG_DECIMAL;
        EditText unit=field("Birim fiyat, hisse başı temettü veya nakit TL",numeric);
        EditText extra=field("Ek masraf ve vergi TL",numeric);
        f.addView(symbol);f.addView(quantity);f.addView(unit);f.addView(extra);
        EditText tax=field("Temettü stopajı % · belgenizdeki oran, isteğe bağlı",numeric);
        f.addView(tax);
        f.addView(button("Hareketi incele",()->{
            try{
                String kind=type.getSelectedItem().toString();
                boolean cash=kind.equals("Nakit bakiyesi")||kind.startsWith("Para ")||kind.equals("Ekstre değeri");
                if(!cash&&!allowed(symbol.getText().toString()))return;
                if(cash && (symbol.length()+quantity.length()+extra.length()>0))throw new IllegalArgumentException();
                JSONObject before=localBook();
                double levy=tax.length()==0?0:Journal.withholding(kind,Long.parseLong(quantity.getText().toString()),number(unit.getText().toString()),number(tax.getText().toString()));
                JSONObject after=Journal.apply(before,UUID.randomUUID().toString(),kind,
                    symbol.getText().toString().trim().toUpperCase(Locale.ROOT),cash?0:Long.parseLong(quantity.getText().toString()),
                    number(unit.getText().toString()),(extra.length()==0?0:number(extra.getText().toString()))+levy,System.currentTimeMillis());
                if(levy>0){JSONArray h=after.getJSONArray("history");h.getJSONObject(h.length()-1).put("withholding",levy);}
                new AlertDialog.Builder(this).setTitle("Gerçekleştiğini onaylıyor musunuz?")
                    .setMessage(Journal.overview(after).split("\n\n",3)[0]+"\n"+Journal.overview(after).split("\n\n",3)[1])
                    .setNegativeButton("İptal",null).setPositiveButton("Kaydet",(d,w)->{
                        try{
                            if(!before.toString().equals(localBook().toString()))throw new IllegalStateException();
                            storeBook(after);
                        }catch(Exception invalid){notice("Portföy değişti veya yazılamadı. Kayıtları kontrol edin.");}
                    }).show();
            }catch(Exception ex){notice("Kod, lot, tutar ve kullanılabilir bakiyeyi kontrol edin.");}
        }));
        try{f.addView(text(Performance.report(localBook())+"\nEkstre için nakit dahil toplam değeri girin. Tarih kayıt anıdır. Para hareketlerini ayrıca kaydedin.",15,false));f.addView(text(Journal.overview(localBook()),15,false));}catch(Exception e){notice("Geçmiş okunamadı.");}
        f.addView(button("Ekstreyle doğruladığım sermaye işlemi",()->{
            LinearLayout panel=new LinearLayout(this);panel.setOrientation(LinearLayout.VERTICAL);
            Spinner action=new Spinner(this);
            action.setAdapter(new ArrayAdapter<String>(this,android.R.layout.simple_spinner_dropdown_item,new String[]{"Bedelsiz","Bedelli","Bölünme","Birleşme","Kod değişimi"}));
            panel.addView(action);
            EditText ref=field("Benzersiz olay no · kişisel bilgi girmeyin",1),src=field("Önceki kod",1),dst=field("Son kod",1),qty=field("Son toplam lot",2),debit=field("Bedelli için ödenen toplam TL",numeric);
            for(EditText input:new EditText[]{ref,src,dst,qty,debit})panel.addView(input);
            new AlertDialog.Builder(this).setTitle("Kesirsiz, tek hisse dönüşümü").setView(panel).setNegativeButton("İptal",null).setPositiveButton("İncele",(x,y)->{
                try{
                    if(!allowed(dst.getText().toString()))return;
                    JSONObject before=localBook(),after=Capital.apply(before,ref.getText().toString().trim(),action.getSelectedItem().toString(),
                        src.getText().toString().trim().toUpperCase(Locale.ROOT),dst.getText().toString().trim().toUpperCase(Locale.ROOT),
                        Long.parseLong(qty.getText().toString()),debit.length()==0?0:number(debit.getText().toString()),System.currentTimeMillis());
                    new AlertDialog.Builder(this).setTitle("Ekstre ve duyuruyla doğruladınız mı?")
                        .setMessage(Journal.overview(after).split("\n\n",3)[1]+"\nOtomatik resmî kontrol yok.").setNegativeButton("İptal",null)
                        .setPositiveButton("Doğruladım, kaydet",(a,b)->{
                            try{
                                if(!before.toString().equals(localBook().toString()))throw new IllegalStateException();
                                storeBook(after);
                            }catch(Exception e){notice("Portföy değişti veya kayıt yapılamadı.");}
                        }).show();
                }catch(Exception e){notice("Olay no, bakiye, kod ve lotları kontrol edin. Mükerrer olaylar engellenir.");}
            }).show();
        }));
        f.addView(button("Ekstre · çoklu dönüşüm ve kesir ödemesi",()->{
            LinearLayout panel=column();
            panel.addView(text("Yalnız tamamlanmış, ek ödeme gerektirmeyen dönüşümler. Her yeni pay için ayrı satırda kod, tam lot, komisyonsuz toplam maliyet ve aktarılan gider girin. Kesir varsa net ödemeyi ve kesrin gider dahil maliyetini belgeden girin.",14,false));
            EditText ref=field("Olay numarası",1),src=field("Eski kod",1),lines=new EditText(this),
                fraction=field("Kesir · yoksa 0",numeric),net=field("Net kesir ödemesi TL · yoksa 0",numeric),
                basis=field("Kesir maliyeti TL · yoksa 0",numeric);
            lines.setHint("Kod   lot   toplam maliyet   gider");lines.setMinLines(2);
            for(EditText e:new EditText[]{ref,src,lines,fraction,net,basis})panel.addView(e);
            panel.addView(button("Dağılımı denetle",()->{
                try{
                    JSONObject before=localBook(),after=Capital.allocations(before,ref.getText().toString().trim(),
                        src.getText().toString().trim().toUpperCase(Locale.ROOT),lines.getText().toString(),
                        number(fraction.getText().toString()),number(net.getText().toString()),number(basis.getText().toString()),System.currentTimeMillis());
                    JSONArray h=after.getJSONArray("history"),parts=h.getJSONObject(h.length()-1).getJSONArray("parts");
                    if(!allowedRows(parts))return;
                    new AlertDialog.Builder(this).setTitle("Dönüşüm ekstreyle eşleşiyor mu?")
                        .setMessage(lines.getText()+"\nNet nakit girişi "+net.getText()+" TL")
                        .setNegativeButton("İptal",null).setPositiveButton("Doğruladım, kaydet",(d,w)->{
                            try{
                                if(!before.toString().equals(localBook().toString())||!allowedRows(parts))return;
                                storeBook(after);
                            }catch(Exception e){notice("Kayıt yapılamadı.");}
                        }).show();
                }catch(Exception e){notice("Dönüşüm tutarsız. Toplam maliyeti, kodları ve kesir belgesini kontrol edin.");}
            }));
            showForm("Ekstre dağılımı",panel);
        }));
        showForm("İşlem geçmişi ve nakit",f);
    }
    private void assistant(){
        LinearLayout f=column();
        f.addView(text("Risk, stop veya maliyet hakkında sorun. Güncel olmayan öneriler gösterilmez. İzlemeyi başlatırsanız kod, lot, maliyet, komisyon ve nakit HTTPS ile kendi sunucunuza iletilir. Kasa etkin 1.9 sunucusunda izleme süre sınırı olmadan saklanır. Eşitlemeyi yedekler bölümünden açın.",14,false));
        EditText host=field("HTTPS sunucu",1),key=field("Kasa anahtarı",129),ask=field("Neden beklemeliyim?",1);
        host.setText(getSharedPreferences("connection",0).getString("origin",""));key.setSaveEnabled(false);
        f.addView(host);f.addView(key);f.addView(ask);
        Spinner spinner=new Spinner(this);
        spinner.setAdapter(new ArrayAdapter<String>(this,android.R.layout.simple_spinner_dropdown_item,new String[]{"3 kademe","4 kademe","5 kademe","6 kademe"}));
        spinner.setSelection(getSharedPreferences("connection",0).getInt("ticks",3)-3);
        f.addView(spinner);
        TextView answer=text("",15,false);
        CheckBox polling=new CheckBox(this); polling.setText("Bu ekran açıkken 3 saniyede bir yenile");
        f.addView(polling);
        final Button[] reader=new Button[1];
        final JSONObject[] last={new JSONObject(),new JSONObject()};
        Runnable explain=()->{
            try{answer.setText(Companion.answer(localBook(),last[0],ask.getText().toString(),System.currentTimeMillis())+Companion.outside(last[1],System.currentTimeMillis()));}
            catch(Exception e){answer.setText("Kayıtlar okunamadı.");}
        };
        f.addView(button("Telefondaki kayıtları yorumla",explain));
        TextView model=text("",14,false);
        f.addView(button("Sunucudaki yerel modele sor",()->{
            String origin=host.getText().toString().trim(),secret=key.getText().toString(),question=ask.getText().toString().trim();
            if(question.isEmpty()||secret.length()<32){notice("Soru ve kasa erişimi gerekli.");return;}
            model.setText("Kayıtlar inceleniyor…");
            network.execute(()->{
                try{
                    JSONObject response=new JSONObject(ScanClient.privateCall(origin,secret,"assistant",new JSONObject().put("question",question).toString()));
                    String result=response.getString("text");
                    main.post(()->model.setText(result));
                }catch(Exception e){main.post(()->{model.setText("Model bağlantısı yok. Yerel kurallar kullanılıyor.");explain.run();});}
            });
        }));
        f.addView(model);
        EditText alertCode=field("İzlenen payın kodu",1),level=field("Alarm fiyatı TL",InputType.TYPE_CLASS_NUMBER|InputType.TYPE_NUMBER_FLAG_DECIMAL);
        f.addView(alertCode);f.addView(level);
        Spinner side=new Spinner(this);
        side.setAdapter(new ArrayAdapter<String>(this,android.R.layout.simple_spinner_dropdown_item,new String[]{"Eşikte veya üzerinde","Eşikte veya altında","Alarmı sil"}));
        f.addView(side);
        f.addView(button("Fiyat alarmını güncelle",()->{
            String origin=host.getText().toString().trim(),secret=key.getText().toString(),symbol=alertCode.getText().toString().trim().toUpperCase(Locale.ROOT);
            int i=side.getSelectedItemPosition();
            if(i!=2&&!allowed(symbol))return;
            try{
                String body=new JSONObject().put("op","alert").put("symbol",symbol)
                    .put("direction",new String[]{"above","below","clear"}[i]).put("level",i==2?0:number(level.getText().toString())).toString();
                network.execute(()->{
                    try{
                        JSONObject result=new JSONObject(ScanClient.cost(origin,secret,body));
                        if(!result.getBoolean("saved"))throw new IOException();
                        main.post(()->notice(i==2?"Alarm silindi.":result.optBoolean("enabled")?"Alarm kaydedildi. Teslim için canlı veri ve eşleşme gerekir.":"Alarm kaydedildi. Sunucu bildirimi kapalı."));
                    }catch(Exception e){main.post(()->notice("Alarm kaydedilemedi. İzleme, kasa yetkisi ve sunucuyu kontrol edin."));}
                });
            }catch(Exception e){notice("Alarm fiyatını kontrol edin.");}
        }));
        for(String op:new String[]{"watch","read","stop"}){
            Button run=button(op.equals("watch")?"Portföyü gönder ve izlemeyi başlat":op.equals("read")?"Son durumu getir":"İzlemeyi durdur",()->{});
            f.addView(run);
            if(op.equals("read"))reader[0]=run;
            run.setOnClickListener(v->{
                String origin=host.getText().toString().trim(),secret=key.getText().toString();
                final String payload;
                try{
                    if(secret.length()<32)throw new IOException();
                    if(op.equals("watch")&&!allowedRows(items))return;
                    payload=op.equals("watch")?Companion.request(localBook(),3+spinner.getSelectedItemPosition()).toString():new JSONObject().put("op",op).toString();
                }catch(Exception e){notice("Anahtarı ve kayıtlı alış/satış komisyonlarını kontrol edin.");return;}
                if(op.equals("stop"))polling.setChecked(false);
                run.setEnabled(false);
                network.execute(()->{
                    try{
                        JSONObject data=new JSONObject(ScanClient.cost(origin,secret,payload));
                        JSONObject rows=data.getJSONObject("rows");
                        main.post(()->{
                            try{
                                if(rows.length()>0&&!Companion.matches(localBook(),data.getJSONObject("holdings"))){
                                    last[0]=new JSONObject();answer.setText("Sunucu ve telefon portföyü farklı. İzlemeyi yenileyin.");return;
                                }
                            }catch(Exception e){last[0]=new JSONObject();answer.setText("Portföy eşleşmedi.");return;}
                            if(op.equals("watch"))getSharedPreferences("connection",0).edit().putInt("ticks",3+spinner.getSelectedItemPosition()).apply();
                            last[1]=data.optJSONObject("outside");
                            last[0]=rows;explain.run();
                            if(!data.optString("summary").isEmpty())answer.append("\n"+data.optString("summary"));
                            answer.append(rows.length()==0?"\nSunucu izlemesi kapalı.":"\nİzlenen hisse "+rows.length()+" · Bildirim ayarı "+(data.optBoolean("alerts")?"açık":"kapalı"));
                            long deadline=Long.MAX_VALUE;
                            for(Iterator<String> it=rows.keys();it.hasNext();){
                                JSONObject row=rows.optJSONObject(it.next());
                                if(row!=null&&row.has("expires"))deadline=Math.min(deadline,row.optLong("expires"));
                            }
                            if(last[1]!=null)for(Iterator<String> it=last[1].keys();it.hasNext();){
                                JSONObject row=last[1].optJSONObject(it.next());
                                if(row!=null)deadline=Math.min(deadline,row.optLong("expires_ms"));
                            }
                            if(deadline<Long.MAX_VALUE)main.postDelayed(()->{if(last[0]==rows)explain.run();},Math.max(1,deadline-System.currentTimeMillis()+1));
                        });
                    }catch(Exception e){main.post(()->{polling.setChecked(false);last[1]=null;last[0]=new JSONObject();explain.run();notice("Sunucu izlemesi doğrulanamadı. Sürüm ve erişimi kontrol edin.");});}
                    finally{main.post(()->run.setEnabled(true));}
                });
            });
        }
        polling.setOnCheckedChangeListener((v,checked)->{
            if(!checked)return;
            final String address=host.getText().toString();
            final String credential=key.getText().toString();
            if(credential.length()<32){polling.setChecked(false);notice("Önce kasa anahtarını girin.");return;}
            main.post(new Runnable(){
                public void run(){
                    if(!polling.isChecked()||!polling.isAttachedToWindow()||isDestroyed()||isFinishing())return;
                    if(!address.equals(host.getText().toString())||!credential.equals(key.getText().toString())){polling.setChecked(false);return;}
                    if(polling.hasWindowFocus()&&reader[0].isEnabled())reader[0].performClick();
                    main.postDelayed(this,3000);
                }
            });
        });
        f.addView(answer);explain.run();showForm("Portföy asistanı",f);
    }
    private String rescue;
    private void vaultMenu(){
        LinearLayout f=column();
        SharedPreferences state=getSharedPreferences("recovery",0);
        f.addView(text("Son beş dolu portföy kopyası bu telefona bağlıdır. Uygulamayı silmeden önce parolalı dosyayı ayrıca saklayın. Bir kopyayı dışa aktarmak için tarihini seçin.",14,false));
        if(state.getBoolean("error",false))f.addView(text("Son otomatik yedek doğrulanamadı.",16,true));
        for(int n=0;n<5;n++){
            final int i=(state.getInt("slot",-1)+5-n)%5;
            long t=state.getLong("time"+i,0);
            if(t<=0)continue;
            f.addView(button(android.text.format.DateFormat.format("dd.MM.yyyy HH:mm:ss",t).toString(),()->network.execute(()->{
                try{
                    String copy=DeviceVault.read(this,i);
                    main.post(()->{
                        if(isDestroyed()||isFinishing()||Build.VERSION.SDK_INT<26){notice("Android 8 veya üstü gerekir.");return;}
                        rescue=copy;
                        try{startActivityForResult(new Intent(Intent.ACTION_CREATE_DOCUMENT).addCategory(Intent.CATEGORY_OPENABLE)
                            .setType("application/octet-stream").putExtra(Intent.EXTRA_TITLE,"BIST-Kurtarma.bist"),613);}
                        catch(Exception e){rescue=null;notice("Dosya seçici açılamadı.");}
                    });
                }catch(Exception e){main.post(()->notice("Kopya doğrulanamadı."));}
            })));
        }
        f.addView(text("Özel sunucu · 1.9 ve ayrı kasa yetkisi gerekir. Dosya telefonda şifrelenir. Geri yükleme yalnız boş portföye yapılır. Birleştirme yapılmaz.",14,false));
        EditText host=field("HTTPS adresi",InputType.TYPE_CLASS_TEXT);
        host.setText(getSharedPreferences("connection",0).getString("origin",""));
        EditText key=field("Kasa erişim anahtarı",129), pass=field("Yedek parolası (en az 12 karakter)",129),again=field("Gönderirken parolayı tekrarlayın",129);
        for(EditText e:new EditText[]{host,key,pass,again}){e.setSaveEnabled(false);f.addView(e);}
        TextView info=text("",14,true);f.addView(info);
        info.setText(AutoSync.status(this));
        f.addView(text("İsteğe bağlı çift yönlü eşitleme. Kasa anahtarı ve ayrı dosya parolası cihazda şifrelenir. Portföy değişiklikleri kendi HTTPS sunucunuza iletilir. Çakışmada yazma durur. Analiz için lot, nakit ve maliyet sunucuda açılır. Aşağıdaki elle yedekler ayrı tutulur.",14,false));
        f.addView(button("Otomatik eşitlemeyi etkinleştir",()->{
            try{
                if(!pass.getText().toString().equals(again.getText().toString()))throw new IOException();
                AutoSync.enable(this,host.getText().toString().trim(),key.getText().toString(),pass.getText().toString(),getSharedPreferences("connection",0).getInt("ticks",3));
                pass.setText("");again.setText("");key.setText("");info.setText(AutoSync.status(this));
            }catch(Exception e){info.setText("HTTPS adresi, kasa anahtarı ve iki kez girilen ayrı parolayı kontrol edin.");}
        }));
        f.addView(button("Eşitleme durumunu göster",()->info.setText(AutoSync.status(this))));
        f.addView(button("Çakışan kopyaları karşılaştır",()->{
            AutoSync.Clash conflict=AutoSync.pending;
            if(conflict==null){notice("Karşılaştırılacak kayıt yok. "+AutoSync.status(this));AutoSync.request(this);return;}
            ScrollView preview=new ScrollView(this);
            LinearLayout choices=new LinearLayout(this);
            choices.setOrientation(LinearLayout.VERTICAL);
            choices.addView(text(conflict.description,14,false));
            if(conflict.review!=null){
                choices.addView(text("İki taraftaki hareketler birlikte uygulanırsa\n"+conflict.review,14,false));
                choices.addView(button("İşlemleri birlikte değerlendir",()->new AlertDialog.Builder(this)
                    .setTitle("İki kaydı da doğruladınız mı?")
                    .setMessage("Her hareketi ekstrenizle karşılaştırın. Aynı işlemi iki cihazda farklı kaydettiyseniz birleştirmeyin. İki kopya yedeklenir.")
                    .setNegativeButton("İptal",null)
                    .setPositiveButton("Doğruladım, birleştir",(d,w)->AutoSync.reconcile(this,conflict)).show()));
            }
            preview.addView(choices);
            new AlertDialog.Builder(this).setTitle("Hangi sürüm korunacak?").setView(preview)
                .setNeutralButton("İptal",null)
                .setPositiveButton("Telefon",(dialog,which)->confirmResolution(conflict,true))
                .setNegativeButton("Sunucu",(dialog,which)->confirmResolution(conflict,false)).show();
        }));
        f.addView(button("Eşitlemeyi kapat ve cihaz yetkisini temizle",()->{AutoSync.disable(this);info.setText("Eşitleme kapalı. Sunucu izlemesi ayrı durdurulur.");}));
        for(boolean upload:new boolean[]{true,false}){
            Button action=button(upload?"Şifreli kopya gönder":"Sunucu kopyasını incele",()->{});
            f.addView(action);
            action.setOnClickListener(v->{
                String origin=host.getText().toString().trim(),token=key.getText().toString(),pwd=pass.getText().toString();
                final String raw;
                try{
                    ScanClient.endpoint(origin);
                    if(Build.VERSION.SDK_INT<26||token.length()<32||pwd.length()<12|| (upload&&(!pwd.equals(again.getText().toString())||items.length()==0)))throw new IOException();
                    raw=localBook().toString();
                }catch(Exception e){info.setText("Adres, anahtar, parola ve dolu kaynak portföyü kontrol edin. Android 8 gerekir.");return;}
                action.setEnabled(false);info.setText("Kasa doğrulanıyor…");
                network.execute(()->{
                    try{
                        String revision="remote:"+origin;
                        JSONObject request=new JSONObject().put("op",upload?"store":"read");
                        if(upload){
                            byte[] bytes=BackupBox.process(raw.getBytes("UTF-8"),pwd.toCharArray(),true);
                            if(bytes.length>190000)throw new IOException();
                            request.put("data",android.util.Base64.encodeToString(bytes,android.util.Base64.NO_WRAP)).put("base",state.getString(revision,""));
                        }
                        JSONObject reply=new JSONObject(ScanClient.vault(origin,token,request.toString()));
                        byte[] data=android.util.Base64.decode(reply.getString("data"),android.util.Base64.NO_WRAP);
                        String opened=new String(BackupBox.process(data,pwd.toCharArray(),false),"UTF-8");
                        if(upload&&!opened.equals(raw))throw new IOException();
                        JSONObject doc=new JSONObject(opened);
                        if(doc.getInt("schema")!=2)throw new IOException();
                        new PortfolioTransfer(new JSONObject(opened).put("schema",1).toString());
                        String summary=Journal.overview(doc);
                        state.edit().putString(revision,reply.getString("revision")).apply();
                        main.post(()->{
                            info.setText((upload?"Sunucu kopyası doğrulandı.":"Sunucudaki kopya · yerel kayıtlar korunuyor.")+"\n"+summary);
                            if(!upload&&canImport())try{
                                JSONArray rows=doc.getJSONArray("items");
                                for(int k=0;k<rows.length();k++)rows.getJSONObject(k).put("quoteStatus","awaiting_quote").put("price",0).remove("quotedCode");
                                previewBook(doc);
                            }catch(Exception e){info.setText("Kopya açılamadı.");}
                        });
                    }catch(Exception e){main.post(()->info.setText("Kasa doğrulanamadı. Sürümü, erişimi ve parolayı kontrol edin. Çakışma varsa önce sunucu kopyasını inceleyin."));}
                    finally{main.post(()->action.setEnabled(true));}
                });
            });
        }
        showForm("Kurtarma ve şifreli eşitleme",f);
    }
    private void backupDialog(boolean write){
        if(Build.VERSION.SDK_INT<26){notice("Şifreli yedek için Android 8 veya üstü gerekir.");return;}
        Intent pick=new Intent(write?Intent.ACTION_CREATE_DOCUMENT:Intent.ACTION_OPEN_DOCUMENT)
            .addCategory(Intent.CATEGORY_OPENABLE).setType(write?"application/octet-stream":"*/*");
        if(write)pick.putExtra(Intent.EXTRA_TITLE,"BIST-Portfoy.bist");
        try{startActivityForResult(pick,write?611:612);}
        catch(ActivityNotFoundException e){notice("Dosya seçici bulunamadı.");}
    }
    private void backupPassword(android.net.Uri uri,boolean write){backupPassword(uri,write,null);}
    private void backupPassword(android.net.Uri uri,boolean write,String recovery){
        LinearLayout f=column();
        f.addView(text("En az 12 karakter. Parola kurtarılamaz. Portföy, hareketler, nakit ve komisyonlar dahildir. Erişim bilgileri dahil değildir.",14,false));
        EditText pass=field("Yedek parolası",InputType.TYPE_CLASS_TEXT|InputType.TYPE_TEXT_VARIATION_PASSWORD);
        EditText again=field("Parolayı tekrarla",InputType.TYPE_CLASS_TEXT|InputType.TYPE_TEXT_VARIATION_PASSWORD);
        pass.setSaveEnabled(false);again.setSaveEnabled(false);f.addView(pass);if(write)f.addView(again);
        AlertDialog dialog=new AlertDialog.Builder(this).setTitle(write?"Şifreli yedek":"Geri yükle")
            .setView(f).setNegativeButton("İptal",null).setPositiveButton("Devam",null).show();
        dialog.getButton(AlertDialog.BUTTON_POSITIVE).setOnClickListener(v->{
            String secret=pass.getText().toString();
            if(secret.length()<12 || (write && !secret.equals(again.getText().toString()))){notice("Parolayı kontrol edin.");return;}
            final String raw;
            try{raw=write?(recovery==null?localBook().toString():recovery):"";}catch(Exception e){notice("Portföy okunamadı.");return;}
            dialog.dismiss();
            network.execute(()->{
                try{
                    if(write){
                        byte[] bytes=BackupBox.process(raw.getBytes("UTF-8"),secret.toCharArray(),true);
                        try(OutputStream stream=getContentResolver().openOutputStream(uri,"wt")){stream.write(bytes);}
                        if(!Arrays.equals(bytes,readBackup(uri))) throw new IOException();
                        main.post(()->notice("Şifreli yedek yazıldı ve doğrulandı."));
                    }else{
                        JSONObject doc=new JSONObject(new String(BackupBox.process(readBackup(uri),secret.toCharArray(),false),"UTF-8"));
                        if(doc.getInt("schema")!=2)throw new IOException();
                        if(doc.getJSONArray("items").length()>0){
                            new PortfolioTransfer(new JSONObject(doc.toString()).put("schema",1).toString());
                            for(int i=0;i<doc.getJSONArray("items").length();i++){
                                JSONObject row=doc.getJSONArray("items").getJSONObject(i);
                                row.put("quoteStatus","awaiting_quote").put("price",0).put("priceSource","none");
                            }
                        }
                        main.post(()->{if(!isDestroyed()&&!isFinishing())try{previewBook(doc);}catch(Exception e){notice("Yedek biçimi hatalı.");}});
                    }
                }catch(Exception e){main.post(()->notice("Yedek doğrulanamadı. Dosyayı ve parolayı kontrol edin."));}
            });
        });
    }
    private byte[] readBackup(android.net.Uri uri) throws IOException{
        try(InputStream in=getContentResolver().openInputStream(uri)){
            ByteArrayOutputStream out=new ByteArrayOutputStream();
            byte[] buf=new byte[8192];int n;
            while((n=in.read(buf))!=-1){
                if(out.size()+n>BackupBox.LIMIT)throw new IOException();
                out.write(buf,0,n);
            }
            return out.toByteArray();
        }
    }
    private boolean canImport(){
        return items!=null && items.length()==0 && !updatingQuotes &&
                getSharedPreferences(PREF,0).getAll().isEmpty();
    }

    @Override protected void onActivityResult(int request,int result,Intent selected){
        super.onActivityResult(request,result,selected);
        if(request==614){
            if(result!=RESULT_OK||selected==null||selected.getData()==null)return;
            try{
                JSONObject book=localBook();
                executor.execute(()->{
                    try(OutputStream out=getContentResolver().openOutputStream(selected.getData(),"wt")){
                        out.write(LedgerCsv.render(book).getBytes("UTF-8"));
                    }catch(Exception e){main.post(()->notice("CSV yazılamadı."));return;}
                    main.post(()->notice("CSV kaydedildi."));
                });
            }catch(Exception e){notice("Kayıtlar okunamadı.");}
            return;
        }
        if(request==613){String copy=rescue;rescue=null;if(copy!=null&&result==RESULT_OK&&selected!=null&&selected.getData()!=null)backupPassword(selected.getData(),true,copy);return;}
        if((request==611||request==612) && result==RESULT_OK && selected!=null && selected.getData()!=null){
            backupPassword(selected.getData(),request==611);return;
        }
        if(request!=610 || result!=RESULT_OK || selected==null || selected.getData()==null ||
                !getPackageName().endsWith(".migration") || !canImport()) return;
        executor.execute(()->{
            try(InputStream in=getContentResolver().openInputStream(selected.getData())){
                ByteArrayOutputStream out=new ByteArrayOutputStream();
                byte[] chunk=new byte[4096];
                int count;
                while((count=in.read(chunk))!=-1){
                    if(out.size()+count>4194304) throw new IOException();
                    out.write(chunk,0,count);
                }
                PortfolioTransfer copy=new PortfolioTransfer(out.toString("UTF-8"));
                main.post(()->{
                    if(isFinishing() || isDestroyed() || !canImport()) return;
                    new AlertDialog.Builder(this).setTitle("Portföy aktarımı")
                        .setMessage(copy.items.length()+" hisse ve varsa komisyon oranları bu boş uygulamaya aktarılsın mı?")
                        .setNegativeButton("Vazgeç",null)
                        .setPositiveButton("Aktar",(d,w)->{
                            if(!canImport()||!allowedRows(copy.items)) return;
                            SharedPreferences.Editor edit=getSharedPreferences(PREF,0).edit().putString(KEY,copy.items.toString());
                            if(copy.buy!=null) edit.putFloat("buyFeeRate",copy.buy);
                            if(copy.sell!=null) edit.putFloat("sellFeeRate",copy.sell);
                            if(edit.commit()) recreate();
                            else Toast.makeText(this,"Yazma doğrulanamadı. Eski uygulamayı koruyun.",Toast.LENGTH_LONG).show();
                        }).show();
                });
            }catch(Exception invalid){
                main.post(()->Toast.makeText(this,"Geçersiz kopya. Aktarım yapılmadı.",Toast.LENGTH_LONG).show());
            }
        });
    }
    private final SharedPreferences.OnSharedPreferenceChangeListener remoteListener=(p,k)->{
        if("remoteChange".equals(k)&&!isDestroyed()&&!isFinishing())recreate();
    };
    @Override protected void onPause(){
        depthSession++;
        getSharedPreferences(PREF,0).unregisterOnSharedPreferenceChangeListener(remoteListener);
        super.onPause();
    }
    @Override protected void onResume(){
        super.onResume();
        getSharedPreferences(PREF,0).registerOnSharedPreferenceChangeListener(remoteListener);
        if(items!=null&&!updatingQuotes&&load())AutoSync.request(this);
        if(dataStatus!=null && !updatingQuotes){refresh();dataStatus.setText(buildSavedDataStatus());}
    }
    @Override protected void onDestroy(){super.onDestroy();network.shutdownNow();executor.shutdownNow();}
    private void alertHistory(){
        LinearLayout f=column();
        NotificationManager manager=getSystemService(NotificationManager.class);
        boolean blocked=Build.VERSION.SDK_INT>=24 && !manager.areNotificationsEnabled();
        if(Build.VERSION.SDK_INT>=26){
            NotificationChannel channel=manager.getNotificationChannel("position");
            blocked|=channel!=null && channel.getImportance()==NotificationManager.IMPORTANCE_NONE;
        }
        boolean battery=getSystemService(PowerManager.class).isIgnoringBatteryOptimizations(getPackageName());
        f.addView(text((blocked?"Bildirimler engelli":Build.VERSION.SDK_INT<24?"Bildirim iznini kontrol edin":"Bildirimler açık")+
            (battery?" · Pil kısıtlaması dışında":" · Pil optimizasyonu etkin"),15,true));
        if(getSharedPreferences("push",0).getBoolean("renew",false))
            f.addView(text("Cihaz belirteci değişti. Lütfen yeniden eşleştirin.",15,true));
        f.addView(button("Uygulama ayarlarını aç",()->{
            try{startActivity(new Intent(android.provider.Settings.ACTION_APPLICATION_DETAILS_SETTINGS,
                android.net.Uri.parse("package:"+getPackageName())));}catch(ActivityNotFoundException e){notice("Ayarlar açılamadı.");}
        }));
        f.addView(text("Yalnız uygulamanın aldığı bildirimler. Arka planda doğrudan Android tarafından gösterilenler listelenmeyebilir.",14,false));
        try{
            JSONArray log=new JSONArray(getSharedPreferences("alerts",0).getString("recent","[]"));
            java.text.SimpleDateFormat df=new java.text.SimpleDateFormat("dd.MM.yyyy HH:mm",Locale.US);
            df.setTimeZone(TimeZone.getTimeZone("Europe/Istanbul"));
            for(int i=log.length()-1;i>=0;i--){
                JSONObject row=log.getJSONObject(i);
                f.addView(text(df.format(new Date(row.getLong("time")))+" · "+row.getString("body"),14,false));
            }
        }catch(JSONException e){notice("Bildirim geçmişi okunamadı.");}
        showForm("Bildirimler · İstanbul saati",f);
    }
    private void pairDialog(){
        if(Build.VERSION.SDK_INT>=33 && checkSelfPermission(android.Manifest.permission.POST_NOTIFICATIONS)
                !=android.content.pm.PackageManager.PERMISSION_GRANTED){
            requestPermissions(new String[]{android.Manifest.permission.POST_NOTIFICATIONS},42);
            return;
        }
        LinearLayout form=new LinearLayout(this);
        form.setOrientation(LinearLayout.VERTICAL);
        form.addView(text("Yalnızca kendi HTTPS sunucunuzu kullanın. Eşleştirme bu sunucudaki önceki telefonu değiştirir.",14,false));
        EditText host=field("https://sunucu",InputType.TYPE_CLASS_TEXT|InputType.TYPE_TEXT_VARIATION_URI);
        host.setText(getSharedPreferences("connection",0).getString("origin",""));
        EditText secret=field("Eşleştirme anahtarı",InputType.TYPE_CLASS_TEXT|InputType.TYPE_TEXT_VARIATION_PASSWORD);
        secret.setSaveEnabled(false);
        form.addView(host); form.addView(secret);
        CheckBox renew=new CheckBox(this);renew.setText("Bildirim kaydını otomatik yenile · eşleştirme anahtarını cihazda şifreli tut");form.addView(renew);
        Button pair=new Button(this); pair.setText(R.string.pair);
        TextView result=text("",14,true);
        pair.setOnClickListener(v->{
            String url=host.getText().toString().trim(), key=secret.getText().toString();
            final boolean automatic=renew.isChecked();
            secret.setText(""); pair.setEnabled(false); result.setText(R.string.waiting);
            network.execute(()->{
                try{
                    ((PushApp)getApplication()).pair(url,key,automatic);
                    getSharedPreferences("connection",0).edit().putString("origin",url).apply();
                    main.post(()->result.setText(R.string.paired));
                }catch(Exception failure){
                    main.post(()->{result.setText(R.string.pair_error);pair.setEnabled(true);});
                }
            });
        });
        form.addView(pair); form.addView(result);
        showForm("Firebase bildirimleri",form);
    }

    @Override public void onRequestPermissionsResult(int code,String[] permissions,int[] results){
        super.onRequestPermissionsResult(code,permissions,results);
        if(code==42 && results.length>0 && results[0]==android.content.pm.PackageManager.PERMISSION_GRANTED) pairDialog();
    }

    private void averageDialog(JSONObject holding){
        LinearLayout form=new LinearLayout(this);
        form.setOrientation(LinearLayout.VERTICAL);
        form.addView(text("Manuel senaryo · Portföy değişmez. Daha düşük ortalama, daha fazla sermayeyi riske atar.",14,false));
        EditText[] inputs=new EditText[3];
        String[] hints={"Ek alış fiyatı","Hedef ortalama (komisyonsuz)","Azami ek bütçe (TL)"};
        for(int i=0;i<3;i++){
            inputs[i]=field(hints[i],InputType.TYPE_CLASS_NUMBER|InputType.TYPE_NUMBER_FLAG_DECIMAL);
            form.addView(inputs[i]);
        }
        TextView result=text("",15,true);
        form.addView(button("Gereken lotu hesapla",()->{
            try {
                SharedPreferences prefs=getSharedPreferences(PREF,0);
                result.setText(PortfolioMath.scenario(holding.optDouble("lot"),holding.optDouble("cost"),
                    number(inputs[0].getText().toString()),number(inputs[1].getText().toString()),
                    number(inputs[2].getText().toString()),prefs.getFloat("buyFeeRate",0.0009f),prefs.getFloat("sellFeeRate",0.0009f)));
            }catch(IllegalArgumentException|ArithmeticException invalid){result.setText(R.string.average_error);}
        }));
        form.addView(result);
        showForm(holding.optString("code")+" · Maliyet",form);
    }

    int depthSession;
    private void depthDialog(){
        LinearLayout f=new LinearLayout(this);
        f.setOrientation(LinearLayout.VERTICAL);
        EditText host=field("HTTPS sunucusu",InputType.TYPE_CLASS_TEXT|InputType.TYPE_TEXT_VARIATION_URI);
        host.setText(getSharedPreferences("connection",0).getString("origin",""));
        EditText key=field("İstemci anahtarı",InputType.TYPE_CLASS_TEXT|InputType.TYPE_TEXT_VARIATION_PASSWORD);
        key.setSaveEnabled(false);
        Spinner depth=new Spinner(this);
        depth.setAdapter(new ArrayAdapter<String>(this,android.R.layout.simple_spinner_dropdown_item,new String[]{"10 kademe","15 kademe","20 kademe","25 kademe"}));
        TextView result=text("Portföy sırasıyla gösterilir. Yalnız uygulama içi görünüm.",14,false);
        f.addView(host);f.addView(key);f.addView(depth);
        f.addView(button("Döngüyü başlat",()->{
            ArrayList<String> codes=new ArrayList<>();
            for(int i=0;i<items.length();i++){
                String s=items.optJSONObject(i).optString("code").replaceFirst("[.]IS$","");
                if(s.matches("[A-Z0-9.]{2,20}")&&!codes.contains(s))codes.add(s);
            }
            if(codes.isEmpty()||key.length()==0){result.setText("Portföy ve istemci anahtarı gerekli.");return;}
            int session=++depthSession;
            String origin=host.getText().toString().trim(),token=key.getText().toString();
            key.setText("");
            new Runnable(){
                int index;
                public void run(){
                    if(session!=depthSession||!f.isShown())return;
                    String code=codes.get(index++%codes.size());
                    int n=10+5*depth.getSelectedItemPosition();
                    result.setText(code+" · Veri bekleniyor");
                    network.execute(()->{
                        String value;
                        try{
                            JSONObject response=new JSONObject(ScanClient.load(origin,token,"market/"+code));
                            value=DepthScreen.read(response,code,n,System.currentTimeMillis());
                        }catch(Exception error){value=code+" · Güncel derinlik doğrulanamadı.";}
                        String display=value;
                        main.post(()->{
                            if(session!=depthSession||!f.isShown())return;
                            result.setText(display);
                            main.postDelayed(this,5000);
                        });
                    });
                }
            }.run();
        }));
        f.addView(button("Durdur",()->{depthSession++;ReaderControls.stop();result.setText("Döngü durdu.");}));
        ReaderControls.add(this,f,depth,result);
        f.addView(result);
        ScrollView scroll=new ScrollView(this);scroll.addView(f);
        AlertDialog dialog=new AlertDialog.Builder(this).setTitle("Portföy derinliği").setView(scroll).setNegativeButton("Kapat",null).create();
        dialog.setOnDismissListener(d->{depthSession++;ReaderControls.stop();});
        dialog.show();
    }
    private void scanDialog(){scanDialog(false);}
    private void scanDialog(boolean onlyCatalog){
        LinearLayout form=new LinearLayout(this);
        form.setOrientation(LinearLayout.VERTICAL);
        EditText host=field("https://sunucu",InputType.TYPE_CLASS_TEXT|InputType.TYPE_TEXT_VARIATION_URI);
        host.setText(getSharedPreferences("connection",0).getString("origin",""));
        EditText secret=field("İstemci erişim anahtarı",InputType.TYPE_CLASS_TEXT|InputType.TYPE_TEXT_VARIATION_PASSWORD);
        secret.setSaveEnabled(false);
        form.addView(host);
        form.addView(secret);
        TextView view=text("Yalnızca kendi HTTPS sunucunuzu kullanın. Anahtar kaydedilmez.",14,false);
        Spinner mode=new Spinner(this);
        mode.setAdapter(new ArrayAdapter<String>(this,android.R.layout.simple_spinner_dropdown_item,
                new String[]{"Baskı ve dönüşler","Tarama geçmişi","Hisse araştırması","Derinlik ve işlemler","Portföy dışı inceleme","Veri ve bağlantı durumu","Resmî pay kataloğunu güncelle"}));
        form.addView(mode);
        if(onlyCatalog)mode.setSelection(6);
        EditText ticker=field("Hisse kodu (araştırma veya derinlik)",InputType.TYPE_CLASS_TEXT|InputType.TYPE_TEXT_FLAG_CAP_CHARACTERS);
        form.addView(ticker);
        Button fetch=new Button(this);
        fetch.setText(R.string.query);
        fetch.setOnClickListener(v->{
            String origin=host.getText().toString().trim(), token=secret.getText().toString();
            int selected=mode.getSelectedItemPosition();
            String symbol=ticker.getText().toString().trim().toUpperCase(Locale.ROOT);
            if((selected==2||selected==3) && !symbol.matches("[A-Z0-9.]{2,20}")){
                ticker.setError("Hisse kodu gerekli");
                return;
            }
            String path=new String[]{"scan/experimental","scan/history","research/"+symbol,"market/"+symbol,"opportunities","status","catalog"}[selected];
            Set<String> holdings=new HashSet<>();
            for(int i=0;i<items.length();i++) holdings.add(items.optJSONObject(i).optString("code").replaceFirst("[.]IS$",""));
            secret.setText("");
            fetch.setEnabled(false);
            view.setText(R.string.waiting);
            network.execute(()->{
                try {
                    JSONObject data=new JSONObject(ScanClient.load(origin,token,path));
                    if(selected==6){
                        storeCatalog(data,origin);
                        main.post(()->view.setText("Katalog doğrulandı. Kapatıp mevcut formdan kaydedin."));
                        return;
                    }
                    if(!ShareCatalog.issue(catalog(this),System.currentTimeMillis()).isEmpty()){
                        try{storeCatalog(new JSONObject(ScanClient.load(origin,token,"catalog")),origin);}
                        catch(Exception ignored){main.post(()->catalogStatus.setText("C05 · Katalog alınamadı. Önceki kayıt korundu."));}
                    }
                    getSharedPreferences("connection",0).edit().putString("origin",origin).apply();
                    String body=selected==4?ResearchView.outside(data,holdings):ResearchView.render(selected,symbol,data);
                    main.post(()->view.setText(body));
                } catch(Exception e){
                    String msg="HTTP 503".equals(e.getMessage())?"C06 · Sunucuda doğrulanmış, güncel pay listesi yok.":
                        "HTTP 404".equals(e.getMessage())?"C07 · Sunucu katalog yolunu desteklemiyor.":
                        "HTTP 401".equals(e.getMessage())?"C08 · İstemci yetkisi reddedildi.":
                        "C04".equals(e.getMessage())?"C04 · Geçersiz veya eski katalog reddedildi.":
                        "C05 · HTTPS adresi, bağlantı veya anahtar doğrulanamadı.";
                    main.post(()->view.setText(selected==6?msg:getString(R.string.scan_error)));
                } finally {main.post(()->fetch.setEnabled(true));}
            });
        });
        form.addView(fetch);
        form.addView(view);
        showForm("Piyasa taraması",form);
    }

    private void showForm(String title, LinearLayout form){
        ScrollView scroll=new ScrollView(this);
        scroll.addView(form);
        new AlertDialog.Builder(this).setTitle(title).setView(scroll).setNegativeButton("Kapat",null).show();
    }

    private void financialDialog(){
        LinearLayout form=new LinearLayout(this);
        form.setOrientation(LinearLayout.VERTICAL);
        form.addView(text("Aynı dönem ve aynı para birimiyle girin. Veriler kaydedilmez.",14,false));
        String[] labels={"Kısa vadeli borç","Uzun vadeli borç","Nakit ve benzerleri","Faaliyet nakit akışı","Yatırım harcaması (pozitif)","Net kâr / zarar"};
        EditText[] fields=new EditText[labels.length];
        for(int i=0;i<labels.length;i++){
            fields[i]=field(labels[i],InputType.TYPE_CLASS_NUMBER|InputType.TYPE_NUMBER_FLAG_DECIMAL|InputType.TYPE_NUMBER_FLAG_SIGNED);
            form.addView(fields[i]);
        }
        TextView view=text("",15,true);
        form.addView(button("Hesapla",()->{
            try{
                double[] values=new double[fields.length];
                for(int i=0;i<fields.length;i++){
                    values[i]=number(fields[i].getText().toString());
                    if((i<3||i==4)&&values[i]<0) throw new IllegalArgumentException();
                }
                FinancialAnalysisEngine.Input x=new FinancialAnalysisEngine.Input();
                x.shortTermDebt=values[0]; x.longTermDebt=values[1]; x.cashAndEquivalents=values[2];
                x.operatingCashFlow=values[3]; x.capex=values[4]; x.netIncome=values[5];
                FinancialAnalysisEngine.Result result=FinancialAnalysisEngine.analyze(x);
                view.setText(getString(R.string.financial,result.netDebt,result.freeCashFlow,
                    result.cashFlowAndProfitDiverge?"\nKâr ve faaliyet nakit akışı ayrışıyor.":""));
            }catch(Exception e){view.setText(R.string.invalid);}
        }));
        form.addView(view);
        showForm("Finansal tablo hesaplayıcısı",form);
    }
    private void riskDialog(){
        LinearLayout form=new LinearLayout(this);
        form.setOrientation(LinearLayout.VERTICAL);
        form.addView(text("Manuel senaryo · Kayıtlı komisyonlar uygulanır. Açılış boşluğu veya likidite eksikliği zararı artırabilir.",14,false));
        String[] labels={"Kullanılabilir nakit (TL)","Risk bütçesi (TL)","Alış fiyatı","Stop","Hedef","Her yönde kayma (%)"};
        EditText[] fields=new EditText[labels.length];
        for(int i=0;i<fields.length;i++){
            fields[i]=field(labels[i],InputType.TYPE_CLASS_NUMBER|InputType.TYPE_NUMBER_FLAG_DECIMAL);
            form.addView(fields[i]);
        }
        TextView view=text("",15,true);
        form.addView(button("Senaryoyu hesapla",()->{
            try{
                double[] x=new double[fields.length];
                for(int i=0;i<x.length;i++) x[i]=number(fields[i].getText().toString());
                SharedPreferences pref=getSharedPreferences(PREF,0);
                RiskPlan r=new RiskPlan(x[0],x[1],x[2],x[3],x[4],
                    pref.getFloat("buyFeeRate",0.0009f),pref.getFloat("sellFeeRate",0.0009f),x[5]/100);
                if(r.lots==0) view.setText(R.string.no_lot);
                else view.setText(getString(R.string.risk_plan,r.lots,r.requiredCash,r.risk,r.reward,r.ratio));
            }catch(IllegalArgumentException ex){view.setText(R.string.invalid_plan);}
        }));
        form.addView(view);
        showForm("Risk ve lot hesabı",form);
    }
    private void confirmResolution(AutoSync.Clash conflict,boolean local){
        new AlertDialog.Builder(this).setTitle(local?"Telefon kopyası iki tarafta kullanılsın mı?":"Sunucu kopyası iki tarafta kullanılsın mı?")
            .setMessage("Diğer kopyadaki farklı işlemler etkin portföyden çıkar. Cihaz yedekleri dönüşümlüdür. Bağımsız şifreli yedeğinizi de saklayın.")
            .setNegativeButton("Vazgeç",null)
            .setPositiveButton("Seçimi uygula",(d,w)->{
                AutoSync.resolve(this,conflict,local);
                notice("Sürümler yeniden denetleniyor. Eşitleme durumundan sonucu kontrol edin.");
            }).show();
    }
}

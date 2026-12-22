package com.kisiselborsa.asistani;

import org.json.*;
import java.text.SimpleDateFormat;
import java.util.*;

/** Read-only rendering of server snapshots. No price is copied to the portfolio. */
public final class ResearchView {
    private static String date(long stamp){
        SimpleDateFormat format=new SimpleDateFormat("dd.MM.yyyy HH:mm:ss",Locale.US);
        format.setTimeZone(TimeZone.getTimeZone("Europe/Istanbul"));
        return format.format(new Date(stamp));
    }

    private static String amount(double value){
        if(!Numbers.finite(value)) throw new IllegalArgumentException();
        return String.format(new Locale("tr","TR"),"%,.2f",value);
    }

    public static String outside(JSONObject data, Set<String> holdings) throws JSONException {
        JSONObject coverage=data.getJSONObject("coverage");
        StringBuilder b=new StringBuilder("Portföy dışı · inceleme listesi, işlem sinyali değildir\n");
        b.append(date(data.getLong("observed_ms"))).append(" · Evren ").append(data.getInt("universe_size"))
            .append("\nFinansal ").append(coverage.getInt("financial")).append(" · Takas ").append(coverage.getInt("custody"))
            .append(" · KAP ").append(coverage.getInt("kap")).append(" · Birleşik ").append(coverage.getInt("combined"));
        for(String key:new String[]{"up","down","research"}){
            JSONArray rows=key.equals("research")?data.getJSONArray(key):data.getJSONObject("live").getJSONArray(key);
            b.append(key.equals("research")?"\n\nNakit marjı sırasıyla araştırma":key.equals("up")?"\n\nYükseliş adayları":"\n\nDüşüş adayları");
            int shown=0;
            for(int i=0;i<rows.length() && shown<5;i++){
                JSONObject row=rows.getJSONObject(i);
                String code=row.getString("symbol");
                if(holdings.contains(code)) continue;
                shown++;
                b.append("\n").append(code);
                if(key.equals("research")){
                    b.append(" · nakit marjı %").append(amount(row.getDouble("cash_margin")))
                     .append(" · takası artan kurum ").append(row.getInt("increased")).append("/").append(row.getInt("matched"));
                    if(!row.isNull("kap_ms")) b.append(" · KAP var");
                }
            }
            if(shown==0) b.append(" · yeterli aday yok");
        }
        return b.toString();
    }

    public static String render(int mode,String symbol,JSONObject data) throws JSONException {
        StringBuilder b=new StringBuilder("Deneysel kayıt · İstanbul saati · canlı veri doğrulanmadı\n");
        if(mode==5) {
            String conn=data.getString("connection"), session=data.getString("session");
            JSONObject r=data.getJSONObject("research");
            b.append(date(data.getLong("observed_ms"))).append("\nVeri bağlantısı · ")
                .append("CONNECTED".equals(conn)?"Bağlı":"DISCONNECTED".equals(conn)?"Koptu":
                    "TIMEOUT".equals(conn)?"Zaman aşımı":"AWAITING".equals(conn)?"Bildirim bekleniyor":"Yapılandırılmadı")
                .append("\nSeans · ").append("CLOSED".equals(session)?"Kapalı":"OPEN".equals(session)?"Açık":
                    "HALTED".equals(session)?"Durduruldu":"Bilinmiyor")
                .append("\nEvren · ").append(data.getBoolean("universe_valid")?String.valueOf(data.getInt("universe_size")):"Doğrulanamadı")
                .append("\nGüncel kayıt sayıları\nFiyat ").append(data.getInt("fresh_quotes"))
                .append(" · Derinlik ").append(data.getInt("fresh_books")).append(" · AKDE ").append(data.getInt("fresh_akde"))
                .append("\n\nAraştırma aktarımı · ").append(r.optBoolean("export_ok")?"Çalışıyor":"Doğrulanmadı")
                .append("\nFinansal ").append(r.optInt("financial")).append(" · Takas ").append(r.optInt("custody"))
                .append("\nMetadata bekleyen ").append(r.optInt("metadata_pending")).append(" · Reddedilen ").append(r.optInt("rejected"));
            if(!r.isNull("financial_missing"))b.append("\nFinansal eksik ").append(r.getInt("financial_missing"))
                .append(" · Finansal ret ").append(r.getInt("financial_rejected"));
            JSONObject fields=r.optJSONObject("metadata_fields");
            if(fields!=null)b.append("\nEksik veya uyumsuz alanlar\nSektör ").append(fields.optInt("sector"))
                .append(" · Para birimi ").append(fields.optInt("currency")).append(" · Ölçek ").append(fields.optInt("unit"))
                .append(" · Dönem ").append(fields.optInt("calendar_ytd"));
            JSONObject pending=r.optJSONObject("pending_fields");
            if(pending!=null){
                ArrayList<String> codes=new ArrayList<>();
                Iterator<String> keys=pending.keys();
                while(keys.hasNext())codes.add(keys.next());
                Collections.sort(codes);
                for(String code:codes)b.append("\n").append(code).append(" · ").append(pending.getJSONArray(code).join(", ")
                    .replace("\"","").replace("unit","ölçek").replace("sector","sektör").replace("currency","para birimi")
                    .replace("calendar_ytd","dönem").replace("format","biçim"));
            }
            b.append("\nKural tabanlı motor · bağlı yapay zekâ modeli yok");
            return b.append("\n\nBildirim cihazı · ").append(data.optBoolean("device_registered")?"Kayıt mevcut, teslim doğrulanmadı":"Kayıt doğrulanmadı").toString();
        }
        if(mode==0) {
            scan(data,b);
            JSONArray changes=data.getJSONArray("reversals");
            for(int i=0;i<changes.length();i++){
                JSONObject row=changes.getJSONObject(i);
                b.append("\n").append(row.getString("symbol")).append(" · baskı dönüşü ")
                        .append("UP".equals(row.getString("direction"))?"↑":"↓");
            }
        } else if(mode==1){
            JSONArray history=data.getJSONArray("samples");
            if(history.length()==0) b.append("Kayıtlı tarama yok.");
            for(int i=history.length()-1;i>=0;i--) scan(history.getJSONObject(i),b);
        } else if(mode==2){
            if(!symbol.equals(data.getString("symbol"))) throw new JSONException("symbol");
            long now=System.currentTimeMillis();
            boolean verified=data.optBoolean("provider_verified",false) && data.optLong("expires_ms",0)>=now
                && data.optLong("evidence_ms",Long.MAX_VALUE)<=now;
            if(verified)b.append(data.getString("source")).append(" · ").append(date(data.getLong("evidence_ms")))
                .append(" · ").append(amount(data.getDouble("price"))).append(" TL\nGeçerlilik ")
                .append(date(data.getLong("expires_ms"))).append(" · İptal koşulu ").append(data.getString("cancel_if")).append("\n");
            b.append(symbol).append(" · ").append(verified?data.getString("status"):"BEKLE")
                .append("\n").append(verified?data.getString("reason"):data.optBoolean("pending_review")?"Pozisyon için işlem teyidi bekleniyor.":"Doğrulanmış veri yetersiz.");
            JSONObject memory=data.optJSONObject("broker_archive");
            if(memory!=null && "ARCHIVE".equals(memory.optString("status"))){
                b.append("\nKurum arşivi · ").append(memory.getString("source")).append(" · ").append(date(memory.getLong("as_of_ms")))
                 .append("\n5 dk yön isabeti ").append(memory.getInt("tested")==0?"ölçülmedi":memory.getInt("hits")+"/"+memory.getInt("tested"))
                 .append(" · Sonucu eksik gözlem ").append(memory.getInt("missing"));
                JSONArray past=memory.getJSONArray("recent");
                if(past.length()>0)b.append("\nGeçmiş yön tahmini ve sonraki fiyat değişimi (işlem getirisi değil)");
                for(int i=past.length()-1;i>=0;i--){
                    JSONObject row=past.getJSONObject(i);
                    b.append("\n").append(date(row.getLong("time"))).append(row.getInt("direction")>0?" ↑ ":" ↓ ").append("%").append(amount(row.getDouble("change")));
                }
            }
            JSONObject activity=data.optJSONObject("broker_behavior");
            if(activity!=null && activity.getLong("ts")<=now && now<activity.getLong("expires")){
                b.append("\nKurum davranışı · ").append(activity.getString("source")).append(" · ").append(date(activity.getLong("ts")));
                b.append("\n5 dk yön isabeti · ").append(activity.getInt("tested")==0?"henüz ölçülmedi":
                    activity.getInt("hits")+"/"+activity.getInt("tested"));
                if(activity.getBoolean("usable"))b.append(activity.getInt("forecast")>0?" · Yukarı eğilim":" · Aşağı eğilim");
                else b.append(" · Teyit yetersiz");
                JSONArray leaders=activity.getJSONArray("leaders");
                for(int i=0;i<leaders.length();i++){
                    JSONObject r=leaders.getJSONObject(i);
                    b.append("\n").append(r.getString("code")).append(" · Alış ").append(r.getDouble("buy"))
                     .append(" · Satış ").append(r.getDouble("sell")).append(" · Net ").append(r.getDouble("net"))
                     .append(" lot · Pay %").append(amount(r.getDouble("share_pct")));
                    if(r.has("buy_vwap_try"))b.append(" · Ortalama alış ").append(amount(r.getDouble("buy_vwap_try"))).append(" TL");
                    if(r.has("buy_vwap_5m_try"))b.append(" · 5 dk ağırlıklı alış ").append(amount(r.getDouble("buy_vwap_5m_try"))).append(" TL");
                    if(r.has("mean_signed_move_pct"))b.append(" · Yön ayarlı ortalama değişim %").append(amount(r.getDouble("mean_signed_move_pct")));
                    if(r.has("samples"))b.append(" · 5 dk yön uyumu ").append(r.getInt("aligned")).append("/").append(r.getInt("samples"));
                    if(r.getBoolean("turn"))b.append(" · Yön değişti");
                    if(r.optBoolean("alternating"))b.append(" · Düzenli yön salınımı");
                    if(r.getBoolean("repeat"))b.append(" · Tekrarlanan net miktar");
                }
                JSONArray pairs=activity.getJSONArray("pairs");
                for(int i=0;i<pairs.length();i++){
                    JSONObject pair=pairs.getJSONObject(i);
                    b.append("\n").append(pair.getString("a")).append(" / ").append(pair.getString("b"))
                     .append(" · Korelasyon ").append(pair.getDouble("r")).append(" · ").append(pair.getInt("samples")).append(" örnek");
                }
                b.append("\n").append(activity.getString("caution"));
            }
            JSONObject snap=data.optJSONObject("forinvest_snapshot");
            if(snap!=null && "UNVERIFIED".equals(snap.optString("status")))
                b.append("\nForInvest arşivi · gecikme bilinmiyor · ").append(date(snap.getLong("exchange_ts_ms")))
                 .append("\nSon fiyat ").append(amount(snap.getDouble("last"))).append(" · Hacim ").append(amount(snap.getDouble("volume")));
            JSONObject flow=data.optJSONObject("active_flow");
            if(flow!=null && "UNVERIFIED".equals(flow.optString("status"))){
                b.append("\nAktif işlemler · ").append(flow.getInt("minutes")).append(" dk · ").append(flow.getString("unit"))
                 .append(" · ").append(date(flow.getLong("exchange_ts_ms")))
                 .append("\nAlış ").append(amount(flow.getDouble("buy"))).append(" · Satış ").append(amount(flow.getDouble("sell")))
                 .append(" · Net ").append(amount(flow.getDouble("net")))
                 .append("\nGecikme doğrulanmadı. Bu özet kademe veya AKDE sağlamaz. Sinyale katılmadı.");
            }
            if(data.has("unverified_statement")) b.append("\nFinansal rapor doğrulama bekliyor. Puanlamaya alınmadı.");
            JSONObject reentry=data.optJSONObject("reentry");
            if(verified && reentry!=null && reentry.optBoolean("eligible"))
                b.append("\nYeniden giriş incelemesi · net getiri/risk ").append(amount(reentry.getDouble("reward_risk")));
            if(verified && data.has("gross_reward_risk")){
                b.append("\nOlumlu ölçüt ").append(data.getInt("positive_factors")).append("/5 · Risk ").append(data.getString("risk")).append(" · Brüt getiri/risk ")
                    .append(amount(data.getDouble("gross_reward_risk"))).append("\nSenaryo stop / hedef ")
                    .append(amount(data.getDouble("scenario_stop"))).append(" / ").append(amount(data.getDouble("scenario_target")));
            }
            JSONObject t=data.optJSONObject("candles"), f=data.optJSONObject("financial");
            if(t!=null){
                b.append("\n\n").append(t.getString("source")).append(" · ").append(date(t.getLong("as_of")))
                    .append("\nSMA20 ").append(amount(t.getDouble("sma20"))).append(" · ATR14 ").append(amount(t.getDouble("atr")))
                    .append("\nDestek / direnç ").append(amount(t.getDouble("support"))).append(" / ").append(amount(t.getDouble("resistance")))
                    .append("\nMomentum %").append(amount(t.getDouble("momentum"))).append(" · Hacim ").append(amount(t.getDouble("volume_ratio"))).append("×");
                if(t.getBoolean("failed_breakout")) b.append("\nKırılım kapanışta korunmadı.");
                if(t.getBoolean("bottom_reversal")) b.append("\nHacimli destek dönüşü.");
            } else b.append("\nGüncel mum serisi yok.");
            if(f!=null){
                b.append("\n\n").append(f.getString("sector")).append(" · ").append(f.getString("source"))
                    .append("\nDönem ").append(date(f.getLong("period_ms"))).append("\nNet borç (TL) ").append(amount(f.getDouble("net_debt")))
                    .append("\nSerbest nakit (TL) ").append(amount(f.getDouble("free_cash")))
                    .append("\nNet marj %").append(amount(f.getDouble("margin")));
                if(f.has("sector_pct"))b.append("\n").append(f.getString("sector_label")).append(" %").append(amount(f.getDouble("sector_pct")));
                if(f.has("sector_median"))b.append(" · sektör medyanı %").append(amount(f.getDouble("sector_median"))).append(" · fark ").append(amount(f.getDouble("sector_gap"))).append(" puan");
                if(f.optJSONArray("sector_missing")!=null && f.getJSONArray("sector_missing").length()>0)b.append("\nSektör ölçütü için veri eksik.");
                if(f.optBoolean("cash_divergence")) b.append("\nKâra rağmen faaliyet nakit akışı negatif.");
                if(f.has("growth_pct")) b.append("\nHasılat değişimi %").append(amount(f.getDouble("growth_pct")));
                if(f.has("valuation_ms"))b.append("\nDeğerleme ").append(date(f.getLong("valuation_ms")));
                if(f.has("price_book"))b.append("\nPD/DD ").append(amount(f.getDouble("price_book")));
                if(f.has("price_earnings"))b.append("\nF/K ").append(amount(f.getDouble("price_earnings")));
                if(f.has("ev_ebitda"))b.append("\nFD/FAVÖK ").append(amount(f.getDouble("ev_ebitda")));
                if(f.has("net_debt_equity")) b.append("\nNet borç / özkaynak ").append(amount(f.getDouble("net_debt_equity")));
                if(f.has("margin_gap")) b.append("\nMarj farkı ").append(amount(f.getDouble("margin_gap"))).append(" puan");
                if(f.has("median_margin")) b.append(" · sektör medyanı %").append(amount(f.getDouble("median_margin")));
            } else b.append("\nUygun finansal tablo yok.");
            for(String kind:new String[]{"AKD","AKDE","MKK"}){
                JSONObject row=data.optJSONObject(kind);
                if(row==null) continue;
                b.append("\n\n").append(kind).append(" · ").append(row.getString("source")).append(" · ").append(date(row.getLong("available_ms")));
                JSONArray list=row.getJSONArray("entries");
                for(int i=0;i<list.length();i++){
                    JSONArray pair=list.getJSONArray(i);
                    b.append("\n").append(pair.getString(0)).append("  ").append(amount(pair.getDouble(1))).append(" lot");
                }
            }
            JSONObject custody=data.optJSONObject("custody");
            if(custody!=null){
                b.append("\n\nTarihsel takas · ").append(custody.getString("source"))
                    .append("\n").append(date(custody.getLong("start_ms"))).append(" → ").append(date(custody.getLong("end_ms")))
                    .append("\nOrtak kurum sayısı ").append(custody.getInt("matched")).append(" · saklama miktarı değişimi");
                JSONArray changes=custody.getJSONArray("changes");
                for(int j=0;j<changes.length();j++){
                    JSONArray row=changes.getJSONArray(j);
                    b.append("\n").append(row.getString(0)).append("  ").append(amount(row.getDouble(1)));
                }
            }
            JSONArray events=data.getJSONArray("events");
            for(int i=0;i<events.length();i++){
                JSONObject e=events.getJSONObject(i);
                b.append("\n\n").append(e.getString("kind")).append(" · ").append(e.getString("source"))
                    .append(" · ").append(date(e.getLong("available_ms"))).append("\n").append(e.getString("title"));
                if(e.has("surprise")) b.append("\nAçıklanan − beklenti: ").append(amount(e.getDouble("surprise"))).append(" ").append(e.getString("unit"));
                if(e.has("amount_try")){
                    String stage=e.getString("stage");
                    b.append("\n").append(stage.equals("signed")?"İmzalandı":stage.equals("bid")?"Teklif":stage.equals("award")?"İhale sonucu":stage.equals("cancelled")?"İptal":"Revizyon")
                        .append(" · ").append(amount(e.getDouble("amount_try"))).append(" TL");
                }
                if(e.has("contract_to_revenue_pct")) b.append("\nSözleşme / yıllık hasılat %").append(amount(e.getDouble("contract_to_revenue_pct"))).append(" · gelir tahmini değildir");
                JSONArray topics=e.optJSONArray("topics");
                if(topics!=null && topics.length()>0) b.append("\nKonu · ").append(topics.join(", ").replace("\"",""));
            }
            JSONArray plans=data.optJSONArray("plans");
            if(plans!=null) for(int i=0;i<plans.length();i++){
                JSONObject plan=plans.getJSONObject(i);
                b.append("\nİzleme planı · stop ").append(plan.getString("stop")).append(" · hedef ").append(plan.getString("target"));
                if(plan.getLong("updated_ms")>0) b.append(" · son kontrol ").append(date(plan.getLong("updated_ms")));
                else b.append(" · henüz kontrol edilmedi");
            }
            JSONArray alerts=data.optJSONArray("alerts");
            if(alerts!=null) for(int i=0;i<alerts.length();i++){
                JSONObject e=alerts.getJSONObject(i);
                b.append("\n").append(date(e.getLong("ts"))).append(" · ").append(e.getString("state"));
            }
        } else {
            JSONObject quote=data.optJSONObject("quote");
            if(quote!=null && symbol.equals(quote.getString("symbol"))){
                b.append("Hacim ").append(amount(quote.getDouble("volume"))).append(" · ").append(quote.getString("source"))
                    .append(" · ").append(date(quote.getLong("exchange_ts_ms"))).append("\n");
            }
            JSONObject dist=data.optJSONObject("akde");
            if(dist!=null && symbol.equals(dist.getString("symbol"))){
                b.append("AKDE · net lot · ").append(date(dist.getLong("exchange_ts_ms")));
                JSONArray active=dist.optJSONArray("leaders");
                if(active!=null && active.length()>0){
                    b.append("\nYüksek hacim · alış / satış lotu · doğrulanmamış görüntü");
                    for(int j=0;j<active.length();j++){
                        JSONObject item=active.getJSONObject(j);
                        b.append("\n").append(item.getString("code")).append(" ").append(amount(item.getDouble("buy"))).append(" / ").append(amount(item.getDouble("sell")));
                    }
                    b.append("\nNet lot sırası");
                }
                JSONArray net=dist.getJSONArray("net");
                for(int j=0;j<Math.min(10,net.length());j++){
                    JSONArray row=net.getJSONArray(j);
                    b.append("\n").append(row.getString(0)).append("  ").append(amount(row.getDouble(1)));
                }
                b.append("\n");
            } else b.append("Eşzamanlı AKDE yok.\n");
            JSONObject book=data.optJSONObject("order_book");
            if(book==null) return b.append("Güncel derinlik yok.").toString();
            if(!symbol.equals(book.getString("symbol"))) throw new JSONException("symbol");
            String source=book.getString("source");
            b.append(symbol).append(" · ").append(source).append(" · ").append(date(book.getLong("exchange_ts_ms")));
            b.append("\nLot · Alış  |  Satış · Lot");
            int count=DepthScreen.check(book,data.optInt("depth_levels",25));
            for(int i=0;i<count;i++){
                JSONObject bid=book.getJSONArray("bids").getJSONObject(i),ask=book.getJSONArray("asks").getJSONObject(i);
                b.append("\n").append(bid.getDouble("quantity")).append(" · ").append(amount(bid.getDouble("price")))
                    .append(" | ").append(amount(ask.getDouble("price"))).append(" · ").append(ask.getDouble("quantity"));
            }
            JSONArray trades=data.getJSONArray("recent_trades");
            b.append("\n\nSon işlemler");
            for(int i=trades.length()-1;i>=0;i--){
                JSONObject trade=trades.getJSONObject(i);
                if(!source.equals(trade.getString("source")) || !symbol.equals(trade.getString("symbol"))) continue;
                b.append("\n").append(date(trade.getLong("exchange_ts_ms"))).append(" · ")
                    .append(amount(trade.getDouble("price"))).append(" × ").append(trade.getDouble("quantity"));
            }
        }
        return b.toString();
    }

    private static void scan(JSONObject data,StringBuilder b) throws JSONException {
        b.append("\n").append(date(data.getLong("observed_ms"))).append(" · Yeterli veri ")
            .append(data.getInt("covered")).append("/").append(data.getInt("universe_size"));
        JSONObject candidates=data.optJSONObject("candidates");
        if(candidates!=null){
            for(String key:new String[]{"up","down"}){
                JSONArray list=candidates.getJSONArray(key);
                if(list.length()>0) b.append(key.equals("up")?"\nYükseliş incelemesi":"\nDüşüş incelemesi");
                for(int i=0;i<list.length();i++) b.append(" · ").append(list.getJSONObject(i).getString("symbol"));
            }
        }
        if(data.has("missing_quotes")) b.append(" · Eksik fiyat ").append(data.getInt("missing_quotes"));
        for(String side:new String[]{"buy_pressure","sell_pressure"}){
            JSONArray rows=data.getJSONArray(side);
            b.append(side.equals("buy_pressure")?"\nAlıcı baskısı":"\nSatıcı baskısı");
            if(rows.length()==0) b.append(" · aday yok");
            for(int i=0;i<Math.min(5,rows.length());i++){
                JSONObject row=rows.getJSONObject(i);
                b.append("\n").append(row.getString("symbol")).append("   ").append(amount(row.getDouble("pressure_score")));
            }
        }
        b.append("\n");
    }
}

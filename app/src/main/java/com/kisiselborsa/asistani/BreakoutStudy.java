package com.kisiselborsa.asistani;

import java.util.*;

/** Research only. Requires a close above the prior highs and volume confirmation. */
public final class BreakoutStudy {
    private BreakoutStudy() {}
    public static BacktestEngine.Result run(List<Long> time, List<Double> open,
            List<Double> high, List<Double> low, List<Double> close, List<Double> volume) {
        BacktestEngine.Config config=new BacktestEngine.Config();
        config.compound=true;
        return run(time,open,high,low,close,volume,config,0);
    }

    public static BacktestEngine.Result run(List<Long> time, List<Double> open,
            List<Double> high, List<Double> low, List<Double> close, List<Double> volume,
            BacktestEngine.Config config,int firstSignal) {
        int n=time.size();
        if(n<22 || open.size()!=n || high.size()!=n || low.size()!=n || close.size()!=n || volume.size()!=n)
            throw new IllegalArgumentException();
        List<BacktestEngine.Bar> bars=new ArrayList<>();
        for(int i=0;i<n;i++){
            double v=volume.get(i);
            if(!Numbers.finite(v)||v<=0) throw new IllegalArgumentException();
            boolean signal=i>=firstSignal && breakout(i,high,close,volume);
            bars.add(new BacktestEngine.Bar(time.get(i),open.get(i),high.get(i),low.get(i),close.get(i),signal));
        }
        return BacktestEngine.run(bars,config);
    }

    private static boolean breakout(int i,List<Double> high,List<Double> close,List<Double> volume){
        return i>=20 && close.get(i)>Collections.max(high.subList(i-20,i))
                && volume.get(i)>TechnicalIndicators.averageVolume(volume.subList(i-20,i),20);
    }

    /** Count every signal, including those skipped while already holding a position.
     * Evaluate only after the complete OHLC series has passed run() validation. */
    public static String nextSession(List<Double> open,List<Double> high,List<Double> close,List<Double> volume,
                              BacktestEngine.Config cfg,int start){
        int hits=0,signals=0,positive=0,count=0;
        for(int i=Math.max(start,20);i+1<close.size();i++){
            double cost=open.get(i+1)*(1+cfg.slippagePercent/100)*(1+cfg.buyFee()/100);
            double proceeds=close.get(i+1)*(1-cfg.slippagePercent/100)*(1-cfg.sellFee()/100);
            count++;
            if(proceeds>cost) positive++;
            if(breakout(i,high,close,volume)){
                signals++;
                if(proceeds>cost) hits++;
            }
        }
        if(signals==0) return "Ertesi seans için ölçülebilir sinyal yok";
        return String.format(Locale.US,"Ertesi seans net pozitif: sinyaller %d/%d · tüm günler %d/%d",hits,signals,positive,count);
    }

    public static String score(BacktestEngine.Result r){
        int hits=0,n=0;
        for(BacktestEngine.Trade t:r.trades){
            if(t.exitReason.equals("Test sonu kapanışı")) continue;
            n++;
            if(t.netPnl>0) hits++;
        }
        if(n==0) return "Sonuçlanan işlem yok";
        double p=(double)hits/n,z=1.96,d=1+z*z/n;
        double middle=(p+z*z/(2*n))/d;
        double width=z*Math.sqrt(p*(1-p)/n+z*z/(4*n*n))/d;
        return String.format(Locale.US,"Net kazançlı %d/%d · Wilson %%95 aralığı %.1f–%.1f%%",
                hits,n,100*Math.max(0,middle-width),100*Math.min(1,middle+width));
    }

    public static String describe(BacktestEngine.Result r,int count){
        return describe(r,count,new BacktestEngine.Config());
    }

    public static String describe(BacktestEngine.Result r,int count,BacktestEngine.Config cfg){
        if(r.trades.isEmpty()) return count+" mum · hacim teyitli 20 günlük kırılım testi için işlem oluşmadı.";
        return String.format(Locale.US,
                "%d mum · 20 günlük zirve üzerinde kapanış ve ortalama üstü hacim · %d işlem\n"+
                "Bileşik getiri %+.2f%% · azami düşüş %.2f%%\n"+
                "Simülasyon: 100.000 TL, risk %%1, pozisyon ≤ %%50, stop %%3, hedef %%6, alış/satış komisyonu %.3f%%/%.3f%% ve kayma %.3f%%. Gerçek işlem sonucu değildir.",
                count,r.trades.size(),100*r.netPnl/r.initialCash,r.maxDrawdownPercent,cfg.buyFee(),cfg.sellFee(),cfg.slippagePercent)+"\n"+score(r);
    }
}

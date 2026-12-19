package com.kisiselborsa.asistani;

import java.util.*;

/** Research only. Requires a close above the prior highs and volume confirmation. */
public final class BreakoutStudy {
    private BreakoutStudy() {}
    public static BacktestEngine.Result run(List<Long> time, List<Double> open,
            List<Double> high, List<Double> low, List<Double> close, List<Double> volume) {
        int n=time.size();
        if(n<22 || open.size()!=n || high.size()!=n || low.size()!=n || close.size()!=n || volume.size()!=n)
            throw new IllegalArgumentException();
        List<BacktestEngine.Bar> bars=new ArrayList<>();
        for(int i=0;i<n;i++){
            double v=volume.get(i);
            if(!Numbers.finite(v)||v<=0) throw new IllegalArgumentException();
            boolean signal=i>=20 && close.get(i)>Collections.max(high.subList(i-20,i))
                    && v>TechnicalIndicators.averageVolume(volume.subList(i-20,i),20);
            bars.add(new BacktestEngine.Bar(time.get(i),open.get(i),high.get(i),low.get(i),close.get(i),signal));
        }
        BacktestEngine.Config config=new BacktestEngine.Config();
        config.compound=true;
        return BacktestEngine.run(bars,config);
    }

    public static String describe(BacktestEngine.Result r,int count){
        if(r.trades.isEmpty()) return count+" mum · hacim teyitli 20 günlük kırılım testi için işlem oluşmadı.";
        return String.format(Locale.US,
                "%d mum · 20 günlük zirve üzerinde kapanış ve ortalama üstü hacim · %d işlem\n"+
                "Bileşik getiri %+.2f%% · azami düşüş %.2f%%\n"+
                "Simülasyon: 100.000 TL, risk %%1, pozisyon ≤ %%50, stop %%3, hedef %%6, her yönde komisyon %%0,10 ve kayma %%0,05. Gerçek işlem sonucu değildir.",
                count,r.trades.size(),100*r.netPnl/r.initialCash,r.maxDrawdownPercent);
    }
}

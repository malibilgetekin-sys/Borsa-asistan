package com.kisiselborsa.asistani;

/**
 * Deterministic long-side candidate filter. This is a research/paper-trading
 * component, not a prediction or an order generator. All market inputs must
 * refer to the same completed candle/session and carry a verified timestamp.
 */
public final class TradeDecisionEngine {
    private TradeDecisionEngine() {}

    public static final class Input {
        public double price, sma20, sma50, rsi14, macd, macdSignal;
        public double atr14, averageDailyTurnoverTl, spreadPercent;
        public double currentVolume, averageVolume20;
        public double resistance;
        public long quoteAgeMinutes;
        public boolean verified, sameSession, tradingHalted, limitLocked;
    }

    public static final class Config {
        public double maxQuoteAgeMinutes = 20;
        public double minAverageDailyTurnoverTl = 10_000_000;
        public double maxSpreadPercent = 0.80;
        public double minRiskReward = 1.50;
        public double stopAtrMultiple = 1.50;
        public double targetAtrMultiple = 2.50;
        public int candidateScore = 70;
        public double riskBudgetTl = 1_000;
        public double maxPositionValueTl = 50_000;
    }

    public static final class Result {
        public final boolean eligible;
        public final int score;
        public final String reason;
        public final double entry, stop, target, riskReward;
        public final long suggestedLots;
        Result(boolean ok, int score, String reason, double entry,
               double stop, double target, double rr, long lots) {
            this.eligible=ok; this.score=score; this.reason=reason;
            this.entry=entry; this.stop=stop; this.target=target;
            this.riskReward=rr; this.suggestedLots=lots;
        }
    }

    public static Result evaluate(Input x, Config c) {
        if (x == null || c == null) return reject("Eksik değerlendirme girdisi");
        double[] settings={c.maxQuoteAgeMinutes,c.minAverageDailyTurnoverTl,c.maxSpreadPercent,
                c.minRiskReward,c.stopAtrMultiple,c.targetAtrMultiple,c.riskBudgetTl,c.maxPositionValueTl};
        for (double setting: settings) if (!Numbers.finite(setting) || setting < 0)
            return reject("Geçersiz strateji ayarı");
        if (c.stopAtrMultiple <= 0 || c.targetAtrMultiple <= 0 || c.riskBudgetTl <= 0
                || c.maxPositionValueTl <= 0 || c.candidateScore < 0 || c.candidateScore > 100)
            return reject("Geçersiz risk veya puan ayarı");
        if (!x.verified) return reject("Fiyat doğrulanmamış");
        if (!x.sameSession) return reject("Veriler aynı seans/veri anına ait değil");
        if (x.tradingHalted || x.limitLocked) return reject("İşlem durdurulmuş veya tavan/taban kilidi var");
        double[] vals={x.price,x.sma20,x.sma50,x.rsi14,x.macd,x.macdSignal,x.atr14,
                x.averageDailyTurnoverTl,x.spreadPercent,x.currentVolume,x.averageVolume20,x.resistance};
        for (double v: vals) if (!Numbers.finite(v)) return reject("Eksik veya geçersiz gösterge/veri");
        if (x.price<=0 || x.atr14<=0 || x.averageVolume20<=0 || x.currentVolume<0
                || x.resistance<0 || x.averageDailyTurnoverTl<0)
            return reject("Geçersiz fiyat, ATR veya hacim");
        if (x.quoteAgeMinutes<0 || x.quoteAgeMinutes>c.maxQuoteAgeMinutes)
            return reject("Piyasa verisi güncel değil");
        if (x.averageDailyTurnoverTl<c.minAverageDailyTurnoverTl)
            return reject("Likidite filtresini geçemedi");
        if (x.spreadPercent<0 || x.spreadPercent>c.maxSpreadPercent)
            return reject("Alış-satış makası yüksek");

        double stop=x.price-c.stopAtrMultiple*x.atr14;
        double target=x.price+c.targetAtrMultiple*x.atr14;
        if (stop<=0) return reject("Oynaklığa göre stop seviyesi geçersiz");
        double risk=x.price-stop, reward=target-x.price;
        double rr=reward/risk;
        if (!Numbers.finite(rr) || rr<c.minRiskReward) return reject("Risk/getiri filtresini geçemedi");

        int score=0;
        if (x.price>x.sma20) score+=20;
        if (x.sma20>x.sma50) score+=15;
        if (x.rsi14>=50 && x.rsi14<=68) score+=15;
        if (x.macd>x.macdSignal && x.macd>0) score+=20;
        double volumeRatio=x.currentVolume/x.averageVolume20;
        if (volumeRatio>=1.5) score+=15;
        if (x.resistance>0 && x.price>x.resistance) score+=15;

        long lotsByRisk=(long)Math.floor(c.riskBudgetTl/risk);
        long lotsByValue=(long)Math.floor(c.maxPositionValueTl/x.price);
        long lots=Math.max(0,Math.min(lotsByRisk,lotsByValue));
        boolean eligible=score>=c.candidateScore && lots>0;
        String reason=eligible ? "Filtreleri geçti; sanal işlem/test adayı" :
                (score<c.candidateScore ? "Fırsat puanı eşik altında" : "Risk bütçesiyle alınabilecek lot yok");
        return new Result(eligible,score,reason,x.price,stop,target,rr,lots);
    }

    private static Result reject(String why) {
        return new Result(false,0,why,Double.NaN,Double.NaN,Double.NaN,Double.NaN,0);
    }
}

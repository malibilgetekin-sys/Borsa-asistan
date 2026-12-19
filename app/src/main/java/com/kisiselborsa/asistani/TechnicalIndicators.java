package com.kisiselborsa.asistani;

import java.util.List;
import java.util.ArrayList;

/** Pure calculations over chronological daily closing prices. */
public final class TechnicalIndicators {
    private TechnicalIndicators() {}

    public static double sma(List<Double> values, int period) {
        if (values == null || period <= 0 || values.size() < period) return Double.NaN;
        double sum = 0;
        for (int i = values.size() - period; i < values.size(); i++) {
            double v = values.get(i);
            if (!Numbers.finite(v)) return Double.NaN;
            sum += v;
        }
        return sum / period;
    }

    /** Wilder RSI; requires period + 1 finite closes. */
    public static double rsi(List<Double> values, int period) {
        if (values == null || period <= 0 || values.size() < period + 1) return Double.NaN;
        double gain = 0, loss = 0;
        for (int i = 0; i < values.size(); i++) {
            if (values.get(i) == null || !Numbers.finite(values.get(i))) return Double.NaN;
        }
        for (int i = 1; i <= period; i++) {
            double d = values.get(i) - values.get(i - 1);
            if (d > 0) gain += d; else loss -= d;
        }
        double avgGain = gain / period, avgLoss = loss / period;
        for (int i = period + 1; i < values.size(); i++) {
            double d = values.get(i) - values.get(i - 1);
            avgGain = (avgGain * (period - 1) + Math.max(d, 0)) / period;
            avgLoss = (avgLoss * (period - 1) + Math.max(-d, 0)) / period;
        }
        if (avgLoss == 0) return avgGain == 0 ? 50.0 : 100.0;
        double rs = avgGain / avgLoss;
        return 100.0 - (100.0 / (1.0 + rs));
    }

    /**
     * Conventional SMA-seeded MACD(12,26,9). Requires 34 finite closes so the
     * signal EMA can be seeded from nine actual MACD observations.
     */
    public static double[] macd(List<Double> values) {
        if (values == null || values.size() < 34)
            return new double[]{Double.NaN, Double.NaN, Double.NaN};
        for (Double value : values) {
            if (value == null || !Numbers.finite(value))
                return new double[]{Double.NaN, Double.NaN, Double.NaN};
        }
        final int fast = 12, slow = 26, signalPeriod = 9;
        double fastEma = average(values, 0, fast);
        double slowEma = average(values, 0, slow);
        double fastK = 2.0 / (fast + 1.0);
        double slowK = 2.0 / (slow + 1.0);
        ArrayList<Double> macdValues = new ArrayList<>();
        // Seed both EMAs with their period SMA, then advance to the 26th close.
        for (int i = fast; i < slow; i++)
            fastEma += (values.get(i) - fastEma) * fastK;
        macdValues.add(fastEma - slowEma);
        // Continue both EMA streams through every later completed close.
        for (int i = slow; i < values.size(); i++) {
            fastEma += (values.get(i) - fastEma) * fastK;
            slowEma += (values.get(i) - slowEma) * slowK;
            macdValues.add(fastEma - slowEma);
        }
        if (macdValues.size() < signalPeriod)
            return new double[]{Double.NaN, Double.NaN, Double.NaN};
        double signal = 0;
        for (int i = 0; i < signalPeriod; i++) signal += macdValues.get(i);
        signal /= signalPeriod;
        double signalK = 2.0 / (signalPeriod + 1.0);
        for (int i = signalPeriod; i < macdValues.size(); i++)
            signal += (macdValues.get(i) - signal) * signalK;
        double line = macdValues.get(macdValues.size() - 1);
        return new double[]{line, signal, line - signal};
    }

    /** Wilder ATR over chronological OHLC arrays; requires period true ranges. */
    public static double atr(List<Double> highs, List<Double> lows,
                             List<Double> closes, int period) {
        if (highs == null || lows == null || closes == null || period <= 0
                || highs.size() != lows.size() || highs.size() != closes.size()
                || highs.size() < period) return Double.NaN;
        for (int i = 0; i < highs.size(); i++) {
            double h = highs.get(i), l = lows.get(i), close = closes.get(i);
            if (!Numbers.finite(h) || !Numbers.finite(l) || !Numbers.finite(close)
                    || h < l || l <= 0 || close <= 0) return Double.NaN;
        }
        double trSum = 0;
        for (int i = 0; i < period; i++) {
            double tr = highs.get(i) - lows.get(i);
            if (i > 0) tr = Math.max(tr, Math.max(
                    Math.abs(highs.get(i) - closes.get(i - 1)),
                    Math.abs(lows.get(i) - closes.get(i - 1))));
            trSum += tr;
        }
        double value = trSum / period;
        for (int i = period; i < highs.size(); i++) {
            double tr = Math.max(highs.get(i) - lows.get(i), Math.max(
                    Math.abs(highs.get(i) - closes.get(i - 1)),
                    Math.abs(lows.get(i) - closes.get(i - 1))));
            value = (value * (period - 1) + tr) / period;
        }
        return value;
    }

    /** Average of the latest period finite non-negative volume observations. */
    public static double averageVolume(List<Double> volumes, int period) {
        if (volumes == null || period <= 0 || volumes.size() < period) return Double.NaN;
        double sum = 0;
        for (int i = volumes.size() - period; i < volumes.size(); i++) {
            double v = volumes.get(i);
            if (!Numbers.finite(v) || v < 0) return Double.NaN;
            sum += v;
        }
        return sum / period;
    }

    private static double average(List<Double> values, int start, int count) {
        double sum = 0;
        for (int i = start; i < start + count; i++) sum += values.get(i);
        return sum / count;
    }

    public static String summary(List<Double> high, List<Double> low, List<Double> close, List<Double> volume) {
        int n=close.size();
        if(n<21) return "Trend ve hacim için geçmiş yetersiz";
        double last=close.get(n-1), base=close.get(n-11);
        double current=sma(close,20), previous=sma(close.subList(0,n-1),20);
        if(!Numbers.finite(current+previous) || base<=0) return "Geçersiz kapanış";
        String trend=last>current && current>previous ? "yukarı" :
                last<current && current<previous ? "aşağı" : "karışık";
        String result=String.format(java.util.Locale.US,"SMA20 eğilimi %s · 10 günlük momentum %+.2f%%",
                trend,100*(last/base-1));
        double range=atr(high,low,close,14);
        if(Numbers.finite(range)) result+=String.format(java.util.Locale.US," · ATR14 %.2f",range);
        if(volume.size()==n){
            double avg=averageVolume(volume.subList(0,n-1),20), v=volume.get(n-1);
            if(avg>0 && v>=0 && Numbers.finite(avg+v))
                result+=String.format(java.util.Locale.US," · Hacim %.2f× (önceki 20 gün)",v/avg);
        }
        return result;
    }
}

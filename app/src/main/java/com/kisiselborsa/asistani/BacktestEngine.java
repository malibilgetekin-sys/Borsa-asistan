package com.kisiselborsa.asistani;

import java.util.ArrayList;
import java.util.Collections;
import java.util.List;

/**
 * Conservative long-only research backtester.
 * Signals are evaluated at a completed bar and entries occur no earlier than
 * the next bar open. Costs and slippage are charged on both sides.
 * This is a research utility, not a claim of future profitability.
 */
public final class BacktestEngine {
    private BacktestEngine() {}

    public static final class Bar {
        public final long epochMillis;
        public final double open, high, low, close;
        public final boolean entrySignal;
        public Bar(long t, double o, double h, double l, double c, boolean signal) {
            epochMillis=t; open=o; high=h; low=l; close=c; entrySignal=signal;
        }
    }

    public static final class Config {
        public boolean compound=false;
        public double initialCashTl=100_000;
        public double riskBudgetTl=1_000;
        public double maxPositionValueTl=50_000;
        public double stopPercent=3.0;
        public double targetPercent=6.0;
        public double commissionPercent=0.10;
        public Double buyPercent, sellPercent;
        public double buyFee(){ return buyPercent==null?commissionPercent:buyPercent; }
        public double sellFee(){ return sellPercent==null?commissionPercent:sellPercent; }
        public double slippagePercent=0.05;
    }

    public static final class Trade {
        public final long entryTime, exitTime, lots;
        public final double entryPrice, exitPrice, grossPnl, costs, netPnl;
        public final String exitReason;
        Trade(long et,long xt,long n,double ep,double xp,double gross,double cost,String why) {
            entryTime=et; exitTime=xt; lots=n; entryPrice=ep; exitPrice=xp;
            grossPnl=gross; costs=cost; netPnl=gross-cost; exitReason=why;
        }
    }

    public static final class Result {
        public final List<Trade> trades;
        public final double initialCash, finalCash, netPnl, totalCosts, winRatePercent;
        public final int wins, losses, maxConsecutiveLosses;
        public final double profitFactor, expectancyTl, averageWinTl, averageLossTl;
        public final double maxDrawdownTl, maxDrawdownPercent;
        Result(List<Trade> t,double start,double end,double costs,int wins,int losses,
               int maxConsecutiveLosses,double netWins,double netLosses,
               double maxDrawdownTl,double maxDrawdownPercent) {
            trades=Collections.unmodifiableList(new ArrayList<>(t)); initialCash=start;
            finalCash=end; netPnl=end-start; totalCosts=costs; this.wins=wins; this.losses=losses;
            winRatePercent=t.isEmpty()?0.0:(100.0*wins/t.size());
            this.maxConsecutiveLosses=maxConsecutiveLosses;
            profitFactor=netLosses==0.0?(netWins>0.0?Double.POSITIVE_INFINITY:0.0):netWins/netLosses;
            expectancyTl=t.isEmpty()?0.0:netPnl/t.size();
            averageWinTl=wins==0?0.0:netWins/wins;
            averageLossTl=losses==0?0.0:-netLosses/losses;
            this.maxDrawdownTl=maxDrawdownTl; this.maxDrawdownPercent=maxDrawdownPercent;
        }
    }

    public static Result run(List<Bar> bars, Config c) {
        validate(bars,c);
        List<Trade> trades=new ArrayList<>();
        double cash=c.initialCashTl,totalCosts=0; int wins=0,losses=0;
        double netWins=0.0,netLosses=0.0,peak=c.initialCashTl,maxDrawdown=0.0,maxDrawdownPct=0.0;
        int consecutiveLosses=0,maxConsecutiveLosses=0;
        int i=0;
        while(i<bars.size()-1) {
            Bar signalBar=bars.get(i);
            if(!signalBar.entrySignal) { i++; continue; }
            Bar entryBar=bars.get(i+1); // no same-bar/look-ahead entry
            double entry=entryBar.open*(1.0+c.slippagePercent/100.0);
            double stop=entry*(1.0-c.stopPercent/100.0);
            double target=entry*(1.0+c.targetPercent/100.0);
            double stressedStop=stop*(1.0-c.slippagePercent/100.0);
            double estimatedBuyFee=entry*c.buyFee()/100.0;
            double estimatedSellFee=stressedStop*c.sellFee()/100.0;
            double riskPerLot=(entry-stressedStop)+estimatedBuyFee+estimatedSellFee;
            double scale=c.compound?cash/c.initialCashTl:1.0;
            long byRisk=(long)Math.floor(scale*c.riskBudgetTl/riskPerLot);
            long byValue=(long)Math.floor(scale*c.maxPositionValueTl/entry);
            long byCash=(long)Math.floor(cash/(entry*(1+c.buyFee()/100.0)));
            long lots=Math.min(byRisk,Math.min(byValue,byCash));
            if(lots<=0) { i++; continue; }
            double buyNotional=lots*entry;
            double buyFee=buyNotional*c.buyFee()/100.0;
            cash-=buyNotional+buyFee; totalCosts+=buyFee;
            boolean closed=false;
            for(int j=i+1;j<bars.size();j++) {
                Bar b=bars.get(j); double rawExit=Double.NaN; String why="";
                // Gap handling first: execute at open if it has crossed a level.
                if(b.open<=stop) { rawExit=b.open; why="Stop gap"; }
                else if(b.open>=target) { rawExit=b.open; why="Target gap"; }
                else {
                    boolean stopHit=b.low<=stop, targetHit=b.high>=target;
                    // For a long position, use the bar low as a conservative
                    // intrabar mark before resolving the exit. If the stop is
                    // touched, the stop execution price (not the later low) is
                    // used because the position is assumed closed at the stop.
                    double adverseMark=stopHit?stop:b.low;
                    double stressedMark=adverseMark*(1.0-c.slippagePercent/100.0);
                    double markFee=lots*stressedMark*c.sellFee()/100.0;
                    double adverseEquity=cash+lots*stressedMark-markFee;
                    peak=Math.max(peak,adverseEquity);
                    double adverseDd=peak-adverseEquity;
                    maxDrawdown=Math.max(maxDrawdown,adverseDd);
                    if(peak>0) maxDrawdownPct=Math.max(maxDrawdownPct,100.0*adverseDd/peak);
                    if(stopHit) { rawExit=stop; why=targetHit?"Stop (same-bar ambiguity)":"Stop"; }
                    else if(targetHit) { rawExit=target; why="Target"; }
                }
                if(Numbers.finite(rawExit)) {
                    double exit=rawExit*(1.0-c.slippagePercent/100.0);
                    double sellNotional=lots*exit;
                    double sellFee=sellNotional*c.sellFee()/100.0;
                    double gross=(exit-entry)*lots;
                    double costs=buyFee+sellFee;
                    cash+=sellNotional-sellFee; totalCosts+=sellFee;
                    Trade trade=new Trade(entryBar.epochMillis,b.epochMillis,lots,entry,exit,gross,costs,why);
                    trades.add(trade);
                    if(trade.netPnl>0) { wins++; netWins+=trade.netPnl; consecutiveLosses=0; }
                    else { losses++; netLosses+=-trade.netPnl; consecutiveLosses++; maxConsecutiveLosses=Math.max(maxConsecutiveLosses,consecutiveLosses); }
                    peak=Math.max(peak,cash); double dd=peak-cash;
                    maxDrawdown=Math.max(maxDrawdown,dd);
                    if(peak>0) maxDrawdownPct=Math.max(maxDrawdownPct,100.0*dd/peak);
                    i=j; closed=true; break;
                }
                // Mark open position to market on every completed bar, including
                // estimated exit costs, so drawdown is not understated between trades.
                double estimatedExit=b.close*(1.0-c.slippagePercent/100.0);
                double markSellFee=lots*estimatedExit*c.sellFee()/100.0;
                double equity=cash+lots*estimatedExit-markSellFee;
                peak=Math.max(peak,equity);
                double dd=peak-equity;
                maxDrawdown=Math.max(maxDrawdown,dd);
                if(peak>0) maxDrawdownPct=Math.max(maxDrawdownPct,100.0*dd/peak);
            }
            if(!closed) {
                // Open positions are marked to last close and charged estimated exit costs.
                Bar last=bars.get(bars.size()-1);
                double exit=last.close*(1.0-c.slippagePercent/100.0);
                double sellNotional=lots*exit, sellFee=sellNotional*c.sellFee()/100.0;
                double gross=(exit-entry)*lots, costs=buyFee+sellFee;
                cash+=sellNotional-sellFee; totalCosts+=sellFee;
                Trade trade=new Trade(entryBar.epochMillis,last.epochMillis,lots,entry,exit,gross,costs,"Test sonu kapanışı");
                trades.add(trade);
                if(trade.netPnl>0) { wins++; netWins+=trade.netPnl; consecutiveLosses=0; }
                else { losses++; netLosses+=-trade.netPnl; consecutiveLosses++; maxConsecutiveLosses=Math.max(maxConsecutiveLosses,consecutiveLosses); }
                peak=Math.max(peak,cash); double dd=peak-cash;
                maxDrawdown=Math.max(maxDrawdown,dd);
                if(peak>0) maxDrawdownPct=Math.max(maxDrawdownPct,100.0*dd/peak);
                i=bars.size();
            }
        }
        return new Result(trades,c.initialCashTl,cash,totalCosts,wins,losses,
                maxConsecutiveLosses,netWins,netLosses,maxDrawdown,maxDrawdownPct);
    }

    private static void validate(List<Bar> bars,Config c) {
        if(bars==null||bars.size()<2||c==null) throw new IllegalArgumentException("En az iki mum ve ayar gerekli");
        double[] p={c.initialCashTl,c.riskBudgetTl,c.maxPositionValueTl,c.stopPercent,c.targetPercent,c.commissionPercent,c.buyFee(),c.sellFee(),c.slippagePercent};
        for(double v:p) if(!Numbers.finite(v)||v<0) throw new IllegalArgumentException("Geçersiz backtest ayarı");
        if(c.initialCashTl<=0||c.riskBudgetTl<=0||c.maxPositionValueTl<=0||c.stopPercent<=0||c.stopPercent>=100||c.targetPercent<=0)
            throw new IllegalArgumentException("Sermaye, risk, pozisyon, stop ve hedef geçerli pozitif değer olmalı");
        if(c.buyFee()>=100 || c.sellFee()>=100 || c.commissionPercent>=100) throw new IllegalArgumentException("Geçersiz komisyon");
        if(c.slippagePercent>=100) throw new IllegalArgumentException("Kayma oranı yüzde 100'den küçük olmalı");
        long previous=Long.MIN_VALUE;
        for(Bar b:bars) {
            if(b==null||b.epochMillis<=previous) throw new IllegalArgumentException("Mum zamanları artan ve benzersiz olmalı");
            previous=b.epochMillis;
            double[] q={b.open,b.high,b.low,b.close};
            for(double v:q) if(!Numbers.finite(v)||v<=0) throw new IllegalArgumentException("Geçersiz OHLC fiyatı");
            if(b.high<Math.max(b.open,b.close)||b.low>Math.min(b.open,b.close)||b.high<b.low)
                throw new IllegalArgumentException("Tutarsız OHLC mum verisi");
        }
    }
}

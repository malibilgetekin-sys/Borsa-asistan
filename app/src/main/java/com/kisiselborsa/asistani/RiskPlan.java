package com.kisiselborsa.asistani;

/** User-entered scenario only. Does not place orders or read a provider price. */
public final class RiskPlan {
    public final long lots;
    public final double risk, reward, ratio, requiredCash;
    public RiskPlan(double cash,double budget,double price,double stop,double target,
                    double buy,double sell,double slip){
        for(double v:new double[]{cash,budget,price,stop,target,buy,sell,slip})
            if(!Numbers.finite(v) || v<0 || v>1e12) throw new IllegalArgumentException();
        if(!(cash>=budget && budget>0 && target>price && price>stop && stop>0 &&
                buy<1 && sell<1 && slip<1)) throw new IllegalArgumentException();
        double entry=price*(1+slip)*(1+buy);
        double loss=entry-stop*(1-slip)*(1-sell);
        double gain=target*(1-slip)*(1-sell)-entry;
        if(!(loss>0 && gain>0)) throw new IllegalArgumentException();
        double size=Math.floor(Math.min(cash/entry,budget/loss));
        if(size>1e12) throw new IllegalArgumentException();
        long n=(long)size;
        if(n*loss>budget || n*entry>cash) n--;
        lots=n;
        risk=n*loss;
        reward=n*gain;
        requiredCash=n*entry;
        ratio=gain/loss;
    }
}

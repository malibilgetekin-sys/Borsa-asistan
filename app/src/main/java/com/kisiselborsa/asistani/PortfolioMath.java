package com.kisiselborsa.asistani;

public final class PortfolioMath {
    private PortfolioMath() {}
    private static void positive(double value) {
        if (!Numbers.finite(value) || value <= 0) throw new IllegalArgumentException();
    }
    public static double average(double lots, double cost, double extra, double price) {
        positive(lots); positive(cost); positive(extra); positive(price);
        double result = (lots*cost + extra*price)/(lots+extra);
        positive(result);
        return result;
    }
    public static double breakEven(double cost, double buy, double sell) {
        positive(cost);
        if (!(buy>=0 && buy<1 && sell>=0 && sell<1)) throw new IllegalArgumentException();
        double result = cost*(1+buy)/(1-sell);
        positive(result);
        return result;
    }
    public static long needed(double lots,double cost,double price,double target){
        positive(lots); positive(cost); positive(price); positive(target);
        if(lots!=Math.rint(lots) || !(price<target && target<cost)) throw new IllegalArgumentException();
        java.math.BigDecimal t=java.math.BigDecimal.valueOf(target);
        return java.math.BigDecimal.valueOf(lots)
            .multiply(java.math.BigDecimal.valueOf(cost).subtract(t))
            .divide(t.subtract(java.math.BigDecimal.valueOf(price)),0,java.math.RoundingMode.CEILING)
            .longValueExact();
    }

    public static String scenario(double lots,double cost,double price,double target,double budget,double buy,double sell){
        positive(budget);
        breakEven(cost,buy,sell);
        long required=needed(lots,cost,price,target);
        double unit=price*(1+buy);
        long affordable=(long)Math.floor(budget/unit);
        long extra=Math.min(required,affordable);
        double average=extra==0?cost:average(lots,cost,extra,price);
        return String.format(new java.util.Locale("tr","TR"),
            "Hedef için gereken ek lot %d · nakit %,.2f TL\nBütçeyle eklenebilen %d · toplam lot %.0f\nYeni ortalama %.4f · başabaş %.4f TL\nEk sermaye %,.2f TL · toplam maliyet (alış komisyonlu) %,.2f TL",
            required,required*unit,extra,lots+extra,average,breakEven(average,buy,sell),
            extra*unit,(lots*cost+extra*price)*(1+buy));
    }
}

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
}

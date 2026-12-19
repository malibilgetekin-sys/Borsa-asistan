package com.kisiselborsa.asistani;

/**
 * Fundamental-analysis calculations from reported financial statements.
 * Monetary inputs must use the same currency and scale (for example, TL).
 * Optional unavailable inputs are represented by NaN; no value is inferred.
 * This class calculates ratios only and does not issue investment advice.
 */
public final class FinancialAnalysisEngine {
    private FinancialAnalysisEngine() {}

    public static final class Input {
        public double revenue = Double.NaN;
        public double priorRevenue = Double.NaN;
        public double grossProfit = Double.NaN;
        public double operatingProfit = Double.NaN;
        public double netIncome = Double.NaN;
        public double ebitda = Double.NaN;
        public double operatingCashFlow = Double.NaN;
        public double capex = Double.NaN;
        public double cashAndEquivalents = Double.NaN;
        public double shortTermDebt = Double.NaN;
        public double longTermDebt = Double.NaN;
        public double currentAssets = Double.NaN;
        public double currentLiabilities = Double.NaN;
        public double totalEquity = Double.NaN;
        public double totalAssets = Double.NaN;
        public double marketCapitalization = Double.NaN;
        public double enterpriseValue = Double.NaN;
        public double sharesOutstanding = Double.NaN;
    }

    public static final class Result {
        public final double revenueGrowthPercent;
        public final double grossMarginPercent;
        public final double operatingMarginPercent;
        public final double netMarginPercent;
        public final double ebitdaMarginPercent;
        public final double netDebt;
        public final double currentRatio;
        public final double operatingCashFlowToNetIncome;
        public final double freeCashFlow;
        public final double returnOnEquityPercent;
        public final double returnOnAssetsPercent;
        public final double priceToEarnings;
        public final double priceToBook;
        public final double evToEbitda;
        public final double earningsPerShare;
        public final boolean hasNegativeEquity;
        public final boolean cashFlowAndProfitDiverge;

        private Result(double revenueGrowthPercent, double grossMarginPercent,
                double operatingMarginPercent, double netMarginPercent,
                double ebitdaMarginPercent, double netDebt, double currentRatio,
                double operatingCashFlowToNetIncome, double freeCashFlow,
                double returnOnEquityPercent, double returnOnAssetsPercent,
                double priceToEarnings, double priceToBook, double evToEbitda,
                double earningsPerShare, boolean hasNegativeEquity,
                boolean cashFlowAndProfitDiverge) {
            this.revenueGrowthPercent = revenueGrowthPercent;
            this.grossMarginPercent = grossMarginPercent;
            this.operatingMarginPercent = operatingMarginPercent;
            this.netMarginPercent = netMarginPercent;
            this.ebitdaMarginPercent = ebitdaMarginPercent;
            this.netDebt = netDebt;
            this.currentRatio = currentRatio;
            this.operatingCashFlowToNetIncome = operatingCashFlowToNetIncome;
            this.freeCashFlow = freeCashFlow;
            this.returnOnEquityPercent = returnOnEquityPercent;
            this.returnOnAssetsPercent = returnOnAssetsPercent;
            this.priceToEarnings = priceToEarnings;
            this.priceToBook = priceToBook;
            this.evToEbitda = evToEbitda;
            this.earningsPerShare = earningsPerShare;
            this.hasNegativeEquity = hasNegativeEquity;
            this.cashFlowAndProfitDiverge = cashFlowAndProfitDiverge;
        }
    }

    public static Result analyze(Input x) {
        if (x == null) throw new IllegalArgumentException("input is required");
        validateOptional(x.revenue, "revenue");
        validateOptional(x.priorRevenue, "priorRevenue");
        validateOptional(x.grossProfit, "grossProfit");
        validateOptional(x.operatingProfit, "operatingProfit");
        validateOptional(x.netIncome, "netIncome");
        validateOptional(x.ebitda, "ebitda");
        validateOptional(x.operatingCashFlow, "operatingCashFlow");
        validateOptional(x.capex, "capex");
        validateOptional(x.cashAndEquivalents, "cashAndEquivalents");
        validateOptional(x.shortTermDebt, "shortTermDebt");
        validateOptional(x.longTermDebt, "longTermDebt");
        validateOptional(x.currentAssets, "currentAssets");
        validateOptional(x.currentLiabilities, "currentLiabilities");
        validateOptional(x.totalEquity, "totalEquity");
        validateOptional(x.totalAssets, "totalAssets");
        validateOptional(x.marketCapitalization, "marketCapitalization");
        validateOptional(x.enterpriseValue, "enterpriseValue");
        validateOptional(x.sharesOutstanding, "sharesOutstanding");

        double netDebt = allFinite(x.shortTermDebt, x.longTermDebt, x.cashAndEquivalents)
                ? x.shortTermDebt + x.longTermDebt - x.cashAndEquivalents : Double.NaN;
        double fcf = allFinite(x.operatingCashFlow, x.capex)
                ? x.operatingCashFlow - x.capex : Double.NaN;
        double eps = allFinite(x.netIncome, x.sharesOutstanding) && x.sharesOutstanding > 0
                ? x.netIncome / x.sharesOutstanding : Double.NaN;
        double pe = allFinite(x.marketCapitalization, x.netIncome) && x.netIncome > 0
                ? x.marketCapitalization / x.netIncome : Double.NaN;
        double pb = allFinite(x.marketCapitalization, x.totalEquity) && x.totalEquity > 0
                ? x.marketCapitalization / x.totalEquity : Double.NaN;
        double evEbitda = allFinite(x.enterpriseValue, x.ebitda) && x.ebitda > 0
                ? x.enterpriseValue / x.ebitda : Double.NaN;
        boolean divergence = allFinite(x.operatingCashFlow, x.netIncome)
                && x.netIncome > 0 && x.operatingCashFlow < 0;

        return new Result(
                ratioPercent(x.revenue - x.priorRevenue, x.priorRevenue),
                ratioPercent(x.grossProfit, x.revenue),
                ratioPercent(x.operatingProfit, x.revenue),
                ratioPercent(x.netIncome, x.revenue),
                ratioPercent(x.ebitda, x.revenue),
                netDebt,
                ratio(x.currentAssets, x.currentLiabilities),
                ratio(x.operatingCashFlow, x.netIncome),
                fcf,
                ratioPercent(x.netIncome, x.totalEquity),
                ratioPercent(x.netIncome, x.totalAssets),
                pe, pb, evEbitda, eps,
                isFinite(x.totalEquity) && x.totalEquity < 0,
                divergence);
    }

    private static double ratioPercent(double numerator, double denominator) {
        return ratio(numerator, denominator) * 100.0;
    }

    private static double ratio(double numerator, double denominator) {
        return allFinite(numerator, denominator) && denominator > 0
                ? numerator / denominator : Double.NaN;
    }

    private static boolean allFinite(double... values) {
        for (double v : values) if (!isFinite(v)) return false;
        return true;
    }

    private static boolean isFinite(double v) {
        return !Double.isNaN(v) && !Double.isInfinite(v);
    }

    private static void validateOptional(double value, String name) {
        if (!Double.isNaN(value) && !isFinite(value))
            throw new IllegalArgumentException(name + " must be finite or NaN when unavailable");
    }
}

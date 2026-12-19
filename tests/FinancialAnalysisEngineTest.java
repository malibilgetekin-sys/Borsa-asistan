import com.kisiselborsa.asistani.FinancialAnalysisEngine;

public class FinancialAnalysisEngineTest {
    static void check(String name, boolean ok) {
        System.out.println((ok ? "PASS " : "FAIL ") + name);
        if (!ok) throw new AssertionError(name);
    }
    static boolean close(double a, double b) { return Math.abs(a-b) < 1e-9; }
    static FinancialAnalysisEngine.Input sample() {
        FinancialAnalysisEngine.Input x = new FinancialAnalysisEngine.Input();
        x.revenue=1200; x.priorRevenue=1000; x.grossProfit=360;
        x.operatingProfit=180; x.netIncome=120; x.ebitda=240;
        x.operatingCashFlow=150; x.capex=50; x.cashAndEquivalents=100;
        x.shortTermDebt=180; x.longTermDebt=220; x.currentAssets=500;
        x.currentLiabilities=250; x.totalEquity=600; x.totalAssets=1400;
        x.marketCapitalization=1800; x.enterpriseValue=2100; x.sharesOutstanding=60;
        return x;
    }
    public static void main(String[] args) {
        FinancialAnalysisEngine.Input x=sample();
        FinancialAnalysisEngine.Result r=FinancialAnalysisEngine.analyze(x);
        check("revenue growth",close(r.revenueGrowthPercent,20));
        check("gross margin",close(r.grossMarginPercent,30));
        check("operating margin",close(r.operatingMarginPercent,15));
        check("net margin",close(r.netMarginPercent,10));
        check("EBITDA margin",close(r.ebitdaMarginPercent,20));
        check("net debt",close(r.netDebt,300));
        check("current ratio",close(r.currentRatio,2));
        check("free cash flow",close(r.freeCashFlow,100));
        check("cash flow to net income",close(r.operatingCashFlowToNetIncome,1.25));
        check("return on equity",close(r.returnOnEquityPercent,20));
        check("return on assets",close(r.returnOnAssetsPercent,120.0/1400*100));
        check("P/E",close(r.priceToEarnings,15));
        check("P/B",close(r.priceToBook,3));
        check("EV/EBITDA",close(r.evToEbitda,8.75));
        check("EPS",close(r.earningsPerShare,2));
        x.netIncome=-10;
        r=FinancialAnalysisEngine.analyze(x);
        check("negative earnings do not produce misleading P/E",Double.isNaN(r.priceToEarnings));
        x=sample(); x.totalEquity=-5;
        r=FinancialAnalysisEngine.analyze(x);
        check("negative equity is flagged and P/B omitted",r.hasNegativeEquity && Double.isNaN(r.priceToBook));
        x=sample(); x.operatingCashFlow=-1;
        r=FinancialAnalysisEngine.analyze(x);
        check("negative operating cash flow despite profit is flagged",r.cashFlowAndProfitDiverge);
        x=sample(); x.currentLiabilities=0;
        r=FinancialAnalysisEngine.analyze(x);
        check("zero denominator yields unavailable ratio",Double.isNaN(r.currentRatio));
        x=sample(); x.marketCapitalization=Double.NaN;
        r=FinancialAnalysisEngine.analyze(x);
        check("missing market cap does not get invented",Double.isNaN(r.priceToEarnings) && Double.isNaN(r.priceToBook));
        x=sample(); x.revenue=Double.POSITIVE_INFINITY;
        boolean rejected=false;
        try { FinancialAnalysisEngine.analyze(x); } catch (IllegalArgumentException expected) { rejected=true; }
        check("infinite financial input rejected",rejected);
    }
}

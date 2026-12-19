import com.kisiselborsa.asistani.MarketDataContract;
import java.util.*;

public class MarketDataContractTest {
    private static int passed = 0;
    private static void check(String name, boolean condition) {
        if (!condition) throw new AssertionError(name);
        passed++; System.out.println("PASS " + name);
    }
    private static List<MarketDataContract.DepthLevel> levels(boolean bid) {
        List<MarketDataContract.DepthLevel> out = new ArrayList<>();
        for (int i=1;i<=25;i++) out.add(new MarketDataContract.DepthLevel(i, bid ? 100-i*.1 : 100+i*.1, 1000+i));
        return out;
    }
    public static void main(String[] args) {
        long now=1_800_000_000_000L;
        MarketDataContract.Quote live = new MarketDataContract.Quote("thyao",100,99.9,100.1,500000,now-1000,MarketDataContract.Status.LIVE);
        check("symbol normalized", live.symbol.equals("THYAO"));
        check("fresh live quote accepted", MarketDataContract.validQuote(live,now,5000));
        check("delayed quote rejected for live trading", !MarketDataContract.validQuote(new MarketDataContract.Quote("THYAO",100,99,101,100,now,MarketDataContract.Status.DELAYED),now,5000));
        check("stale quote rejected", !MarketDataContract.validQuote(new MarketDataContract.Quote("THYAO",100,99,101,100,now-6000,MarketDataContract.Status.LIVE),now,5000));
        check("future quote rejected", !MarketDataContract.validQuote(new MarketDataContract.Quote("THYAO",100,99,101,100,now+1,MarketDataContract.Status.LIVE),now,5000));
        check("crossed best bid ask rejected", !MarketDataContract.validQuote(new MarketDataContract.Quote("THYAO",100,101,100,100,now,MarketDataContract.Status.LIVE),now,5000));
        check("zero price rejected", !MarketDataContract.validQuote(new MarketDataContract.Quote("THYAO",0,0,0,100,now,MarketDataContract.Status.LIVE),now,5000));
        MarketDataContract.OrderBook book=new MarketDataContract.OrderBook("THYAO",levels(true),levels(false),now,MarketDataContract.Status.LIVE);
        check("25-level order book accepted", MarketDataContract.validOrderBook(book,now,5000,25));
        check("insufficient depth rejected", !MarketDataContract.validOrderBook(book,now,5000,26));
        check("stale order book rejected", !MarketDataContract.validOrderBook(new MarketDataContract.OrderBook("THYAO",levels(true),levels(false),now-6000,MarketDataContract.Status.LIVE),now,5000,25));
        List<MarketDataContract.DepthLevel> badBids=levels(true); badBids.set(1,new MarketDataContract.DepthLevel(2,101,100));
        check("unsorted bid book rejected", !MarketDataContract.validOrderBook(new MarketDataContract.OrderBook("THYAO",badBids,levels(false),now,MarketDataContract.Status.LIVE),now,5000,25));
        MarketDataContract.TradePrint known=new MarketDataContract.TradePrint("THYAO",100,50,now,MarketDataContract.AggressorSide.BUY);
        check("valid trade print accepted", MarketDataContract.validTrade(known,now,5000));
        MarketDataContract.TradePrint unknown=new MarketDataContract.TradePrint("THYAO",100,50,now,MarketDataContract.AggressorSide.UNKNOWN);
        check("unknown aggressor side remains unknown", MarketDataContract.validTrade(unknown,now,5000) && unknown.aggressorSide==MarketDataContract.AggressorSide.UNKNOWN);
        check("invalid symbol rejected", rejectsSymbol("bad symbol"));
        System.out.println("MarketDataContractTest: " + passed + " passed");
    }
    private static boolean rejectsSymbol(String s) { try { MarketDataContract.normalizeSymbol(s); return false; } catch (IllegalArgumentException e) { return true; } }
}

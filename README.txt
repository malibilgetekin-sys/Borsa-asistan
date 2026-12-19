KİŞİSEL BORSA ASİSTANIM ANDROID — v1.5 ENTEGRASYON HAZIRLIK DALİ

Bu paket, v1.3'ün portföy ve gecikmeli günlük veri prototipini güvenli veri işleme yönünde iyileştiren geliştirme dalıdır. Bu henüz tamamlanmış BIST tarama ürünü veya yayıma hazır APK değildir.

MEVCUT TEMEL İŞLEVLER
- Portföy hissesi ekleme, lot ve ağırlıklı ortalama maliyet
- Alış ve satış komisyon oranlarını ayrı saklama
- Yahoo Finance chart uç noktası üzerinden gecikmeli günlük kapanış verisi denemesi
- Gecikmeli doğrulanmış fiyatı manuel/bekleyen/başarısız fiyattan ayırma
- RSI(14), SMA20, MACD(12,26,9) ve son 20 kapanış aralığı

BU GELİŞTİRME DALINDA YAPILAN DÜZELTMELER
- Tamamlanmamış gün içi günlük mum teknik gösterge ve kapanış fiyatı hesabına alınmaz; İstanbul saat dilimi kullanılır.
- 10 takvim günden eski son kapanış verisi reddedilir. Böylece sağlayıcıdan gelen eski veri güncelmiş gibi sunulmaz.
- Fiyat güncellemesi başarısız olursa eski teknik göstergeler ve günlük değişim geçersiz kılınır.
- Kayıtlı fiyatın yaşı her ekran yenilemesinde yeniden kontrol edilir. Eski veya tarihi doğrulanamayan fiyat portföy değerine ve K/Z hesabına katılmaz.
- Fiyat güncellemesi sırasında portföy ekleme/silme işlemleri engellenerek arka plan ve arayüz iş parçacığı arasındaki yarış koşulu azaltılır.
- MACD hesaplaması SMA ile başlatılan EMA12/EMA26 ve dokuz MACD gözlemiyle başlatılan sinyal EMA9 yöntemine göre yeniden düzenlendi.
- RSI ve MACD hesapları NaN/sonsuz giriş verisini reddeder.
- Wilder ATR(14) hesaplayıcısı eklendi; OHLC dizisi uzunlukları, fiyat sırası ve sonlu değerler doğrulanır.
- 20 dönemlik ortalama hacim hesaplayıcısı eklendi; negatif veya sonlu olmayan hacim reddedilir.
- Yeni `TradeDecisionEngine` saf Java modülü eklendi: doğrulanmış/güncel veri, aynı seans, likidite, spread, işlem durdurma/tavan-tabana kilit, trend, RSI, MACD ve hacim koşullarını filtreler.
- Aday için ATR tabanlı örnek stop/hedef ve risk bütçesi/azami pozisyon değeriyle lot büyüklüğü hesaplar. Bu modül henüz Android ekranına, canlı veri sağlayıcısına veya tüm BIST tarayıcısına bağlanmamıştır; yalnızca araştırma/sanal işlem altyapısıdır.
- `BacktestEngine` işlem başına net sonuçları, kazanma oranını, net kâr faktörünü, işlem başına beklentiyi, ortalama kazanç/kayıp tutarlarını, açık pozisyonların kapanış fiyatına göre tahmini değerini de içeren maksimum düşüşü ve arka arkaya kayıp sayısını raporlar.
- Backtest motorunda giriş sinyali tamamlanmış mumda oluşur ve işlem en erken sonraki mum açılışında başlar; iki yönlü komisyon/kayma, açılış boşluğu ve aynı mumda stop-hedef belirsizliği muhafazakâr ele alınır. Açık pozisyonun her mumundaki olumsuz en düşük fiyat da tahmini çıkış maliyetleriyle birlikte maksimum düşüş hesabına katılır.
- Backtest yalnızca tek pozisyonlu, uzun yönlü araştırma prototipidir. Temettü, bedelsiz/bedelli sermaye işlemleri, vergi, devre kesici mikro-yapısı, kısmi gerçekleşme, emir kuyruğu ve gerçek piyasa etkisi tam modellenmez. Bu nedenle sonuçlar gerçek işlem performansı veya gelecek getiri vaadi değildir.

OTOMATİK TESTLER
`tests/` klasöründeki altı saf Java test sınıfı, Android SDK gerektirmeden şu şekilde çalıştırılabilir:

javac -d out app/src/main/java/com/kisiselborsa/asistani/TechnicalIndicators.java app/src/main/java/com/kisiselborsa/asistani/MarketDataRules.java app/src/main/java/com/kisiselborsa/asistani/TradeDecisionEngine.java app/src/main/java/com/kisiselborsa/asistani/BacktestEngine.java FinancialAnalysisEngine.java tests/IndicatorSmokeTest.java tests/MarketDataRulesTest.java tests/TradeDecisionEngineTest.java tests/BacktestEngineTest.java tests/FinancialAnalysisEngineTest.java tests/MarketDataContractTest.java
java -cp out IndicatorSmokeTest
java -cp out MarketDataRulesTest
java -cp out TradeDecisionEngineTest
java -cp out BacktestEngineTest
java -cp out FinancialAnalysisEngineTest
java -cp out MarketDataContractTest

Son yeniden çalıştırmada 89 bağımsız saf Java kontrolü geçti (indikatörler 14, piyasa veri kuralları 7, strateji/risk filtresi 16, backtest 17, finansal analiz 21, canlı veri sözleşmesi 14). Backtest testlerinde açık pozisyonun kapanış ve mum içi olumsuz en düşük fiyatına göre düşüş ölçümü ile geçersiz stop oranlarının reddi kontrol edilir. Backtest testleri sentetik OHLC mumları kullanır; gerçek BIST geçmiş verisi üzerinde strateji başarısı ölçülmüş değildir. Bunlar yalnızca hesaplama ve filtre testleridir; Android uygulama derlemesi, gerçek piyasa sağlayıcısı entegrasyonu veya cihaz bildirimi testi değildir.

ÖNEMLİ SINIRLAMALAR
- Yahoo Finance resmî/lisanslı BIST gerçek zamanlı veri akışı değildir; veri gecikebilir, eksik olabilir veya engellenebilir.
- Bu uygulama tüm BIST hisselerini taramaz; yalnızca portföye eklenen sembolleri günceller.
- Arka plan sunucu taraması, FCM push bildirimi, sinyal geçmişi, backtest motoru ve otomatik emir yoktur.
- API anahtarı APK içine konmamalı; ücretli sağlayıcı anahtarı backend tarafında tutulmalıdır.
- Teknik göstergeler tek başına alım/satım önerisi değildir.

DERLEME VE YAYIN DURUMU
- Android Gradle Plugin 8.6.1, Gradle 8.7, Java 17, compileSdk 35, minSdk 23.
- GitHub Actions workflow: .github/workflows/android-build.yml
- Bu geliştirme dalı için henüz APK derlemesi veya fiziksel cihaz testi yapılmadı. Kaynak kodun GitHub Actions üzerinde derlenmesi ve uygulamanın telefonda denenmesi gerekir.

FİNANSAL TABLO ANALİZİ — YENİ ARAŞTIRMA MODÜLÜ
- `FinancialAnalysisEngine` bildirilen finansal tablo kalemlerinden ciro büyümesi, brüt/faaliyet/net/FAVÖK marjı, net borç, cari oran, faaliyet nakdi/net kâr, serbest nakit akışı, ROE, ROA, F/K, PD/DD, FD/FAVÖK ve hisse başına kâr hesaplar.
- Eksik alanlar NaN olarak bırakılır; sıfır/negatif payda durumunda oran üretilmez. Negatif özkaynak ve net kâr pozitifken negatif faaliyet nakdi ayrıca işaretlenir.
- Bu modül henüz KAP finansal raporlarına veya canlı piyasa değerlerine bağlanmamıştır. Verilerin dönem, para birimi, ölçek, konsolidasyon ve enflasyon muhasebesi uyumu entegrasyon katmanında doğrulanmadan karşılaştırma yapılmamalıdır.
- Yeni 18 saf Java testi eklenmiştir; toplam test sayısı 75'dir. Bunlar sentetik girdilerle formül ve sınır davranışını kontrol eder, şirket analizi veya yatırım performansı kanıtı değildir.


LİSANSLI VERİ ENTEGRASYONU — v1.5 HAZIRLIK
- `MarketDataContract` sağlayıcıdan bağımsız veri sözleşmesini tanımlar: fiyat, en iyi alış/satış, hacim, zaman damgası, 25 seviyeye kadar emir defteri ve gerçekleşen işlem kayıtları.
- `MarketDataProvider` gerçek veri sağlayıcısı adaptörünün uygulaması gereken bağlantı, abonelik, fiyat, emir defteri ve işlem akışı arayüzünü tanımlar.
- Canlı trade için yalnızca `LIVE` statülü, taze, zaman damgası geçerli ve fiyat/derinlik kontrollerinden geçen veri kabul edilir. Gecikmeli, eski, gelecek zamanlı, çapraz veya bozuk emir defteri verisi reddedilir.
- Gerçekleşen işlem yönü sağlayıcıdan gelmiyorsa `UNKNOWN` olarak kalır; emir defterinden veya yalnızca fiyat hareketinden kesin alış/satış yönü uydurulmaz.
- 25 kademe doğrulaması, iki tarafın da en az 25 seviye içermesini, kademe sıralamasını, pozitif miktar/fiyatı ve zaman tazeliğini kontrol eder.
- Bu aşama gerçek Matriks bağlantısı değildir. Matriks Analist/Mobil SDK/Stream Server ürünlerinin teknik dokümanı, kimlik doğrulama tokenı, protobuf şemaları, test yetkisi ve lisans kapsamı sağlanmadan sağlayıcı adaptörü çalışır kabul edilmez.
- Matriks'in resmî ürün sayfalarında Mobil SDK'nın mobil uygulamalara backend entegrasyonu ve piyasa listeleri, derinlik, emir defteri, aracı kurum dağılımı, takas, kademe analizi, haber ve ekonomik takvim modüllerini kapsadığı belirtilir. Stream Server ayrı bir gerçek zamanlı ham veri ve gerçekleşen işlem servisidir. Nihai satın alma ürünü, mevcut Android + backend mimarisiyle uyumluluk ve lisans hakkı doğrulanarak seçilecektir.
- API tokenları Android APK içine, Git deposuna veya loglara yazılmaz. Sunucu tarafında gizli değişken/secret store ile tutulur. Ham piyasa verisi lisans izin vermedikçe yeniden dağıtılmaz.
- Yeni test sınıfı `MarketDataContractTest`: 14 kontrol. Tüm saf Java testleri `javac -Xlint:all -Werror` ile derlenmiş ve toplam 89/89 kontrol geçmiştir.
- Bu testler veri sözleşmesinin yerel doğrulamasıdır; Matriks test sunucusuna bağlantı, lisans, canlı piyasa doğruluğu, Android APK derlemesi veya fiziksel telefon testi değildir.


SUNUCU VERİ GEÇİDİ — YENİ
- `backend/server.py` bağımlılıksız, kimlik doğrulamalı HTTP veri geçididir. Sağlayıcı adaptöründen normalize edilmiş fiyat, 25 kademe emir defteri ve işlem olaylarını alır.
- Yalnızca LIVE ve en fazla 3 saniye yaşındaki veriyi kabul eder; eski, gecikmeli, gelecek zamanlı, çapraz fiyat/defter ve eksik derinliği reddeder.
- `CLIENT_API_TOKEN` ve `INGEST_API_TOKEN` ayrı ve zorunludur; tokenlar APK'ya veya Git deposuna konulmaz.
- `backend/test_server.py` 10 doğrulama testi içerir. `python3 -m unittest -v test_server.py` ile çalıştırılır.
- Bu geçit Matriks'e bağlanmış değildir. Gerçek bağlantı için Matriks Analist JWT/CRM erişimi, Discovery/Topach yetkisi, protobuf şemaları ve lisanslı production endpoint gereklidir.
- Backend şu anda bellekte tutar; production için veritabanı, TLS, secret manager, rate limit, izleme, yedekleme ve yük testleri gerekir.

MATRİKS ÜRÜN KARARI
- Birincil teknik hedef Matriks Analist REST + MQTT servisleridir.
- Mobil SDK, Matriks'in mobil uygulama/backend entegrasyonu için sunduğu alternatif kurumsal çözümdür; lisans ve teslim modeli uygunluğu ayrıca değerlendirilmelidir.
- Stream Server ayrı bir TCP ham veri ürünüdür; Analist API ile aynı ürün kabul edilmemelidir.
- Ayrıntılı entegrasyon mimarisi ve satın alma lisans kontrol listesi `MATRIKS_INTEGRATION_PLAN.md` içindedir.

TEST DURUMU
- Saf Java testleri `javac -Xlint:all -Werror` ile yeniden derlendi; 89/89 geçti.
- Backend veri geçidi doğrulama testleri Python unittest ile 10/10 geçti.
- Toplam 99 otomatik mantık/doğrulama testi geçti. Bunlar Matriks bağlantısı, Android APK derlemesi veya canlı piyasa testi değildir.

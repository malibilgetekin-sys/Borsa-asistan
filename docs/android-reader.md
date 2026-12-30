# Android ekran gözlemcisi • geliştirme prototipi

Bu yol üretimde kapalıdır. Mevcut sağlayıcıyı değiştirmez. Emir, giriş, parola, OTP, erişilebilirlik servisi veya uzaktaki ADB portu kullanılmaz. İzinli boş yerel Android emülatörü gerekir. Korumalı içerik okunmaz. Android erişilebilirlik servisi geniş kalıcı yetki gerektirdiği için kurulmadı. UIAutomator ile kartlar bir kerede okunur. Animasyonlu detay ekranında UIAutomator boş döndüğünden yalnız sembol başlığı Tesseract ile yerel doğrulanır. Genel fiyat OCR'si güvenilir sayılmaz.

## Gerçek uygulama ölçümü

[StockTicker 4.1.011](https://github.com/premnirmal/StockTicker/releases/tag/4.1.011) geliştiricisinin ücretsiz app-dev-debug.apk dosyası, SHA-256 fcabc3599a38d8aab728fd2b953463f6238b924fc7ddbd01333fb5e6b5959176. Android API 28 x86_64, 720×1280, 320 dpi, 2 sanal CPU, 2 GiB RAM, TCG, KVM yok. Geliştirme makinesinde 4 CPU kota ve 32 GiB sınır vardı. Üretim Ubuntu kapasitesi ölçülmedi. Önyükleme 155,124 s. İlk açılışta Android ve uygulama yanıt vermeme uyarıları verdi. Boş test cihazında bekleme ve tanıtım pencereleri bir kez elle kapatıldı.

- Paket ve işlem doğrulaması sonrasında beş kart tek çağrıda 3,636 s. Beşinde de $0.00. Uygulamada finance.yahoo.com için UnknownHostException. Canlı kabul sıfır.
- MSFT ayrıntısına geçiş, OCR başlık kontrolü ve geri komutu 22,702 s. Sonraki ekran okuması başarısız oldu. Sınırlı bekleme düzeltmesi sonrası AAPL ayrı denemede 37,723 s. Tek kesintisiz döngü ölçümü yok. Aramada geliştirme sürümünün inceleme penceresi görüldü, işlem durdu.
- Bu ölçümler BIST verisi veya 576 hissenin canlı tarama hızı değildir. Üç saniye güncellik gerektiren işlem sinyalleri için uygunluk gösterilemedi.
- Yerel ortamda adb, Python, Pillow ve Tesseract ile uygulama açık ve ilk kullanım ekranları kapalıyken geliştirme komutu `python3 deploy/android_probe.py emulator-5580`. Yalnız boş ve ayrılmış test cihazında. Telefon desteği yok. Test emülatörü ölçüm sonunda kapatıldı.

## Sunucu sınırı

backend/android_reader.py içindeki run_gateway, yalnız ayrı süreçte ANDROID_SCREEN kaynağı ve doğrulanmış katalog ile çağrılabilir. Gerçek kullanım için izinli uygulamaya özel read(symbol) sürücüsü, denetlenmiş alan eşlemesi, bağımsız doğrulanmış anlık referans ve açık seans/sağlık beslemesi gerekir. cells yalnız kaynak kimliği tekil görünen hücreler içindir. Borsa zamanı cihaz saatinden türetilmez. AKD anlık AKDE'ye çevrilmez. StockTicker sürücüsü sinyal yayımlamaz. Onaylı gerçek BIST ekranı, tam otomatik arama, oturum yenileme ve sürekli canlı bağlantı henüz yoktur.

Yedi yerel test, sentetik 576 sembol sırası, bozuk değerler, kademe seçenekleri, ekran/oturum sınırları, tekrarlar, bağlantı kesintisi ve bellek içi sunucu girişini kapsar. Gerçek kaynak üzerinden kurum öğrenmesi, maliyet, stop, Gemini veya bildirim zinciri sınanmadı. Gemini paylaşım izni genişletilmedi. Kritik stop için sürekli lisanslı akış korunmalıdır.

## 7daa81c sonrası izleme düzeltmesi

Katalog aynı kaldığında 30 saniyelik kontrol artık sürücüyü kapatıp uygulamayı yeniden başlatmıyor. Okuma sürerken katalog değişirse sonuç bırakılır ve eski akış geçersizleştirilir. Durdurma sırasında dönen ekran yayımlanmaz. CONFIRMED_REVISIT aynı sembol için iki doğrulanmış aktarım arasındaki monoton saat farkını saniye olarak bildirir. Telefon teslim süresi veya eş zamanlı piyasa kapsamı değildir.

test_android_reader.Android içindeki test_slow_screen_and_catalog, test_stop_during_read ve test_expiry_and_reconnect yerel kontrollü ortamda geçti. İlk testteki 31 saniye yapay saat ilerlemesidir. Yeni saha ölçümü yok.

ForInvest mobil inceleme adayıdır. Önceki OAuth erişimi mobil oturum ve otomatik okuma hakkını kanıtlamaz. Bu ortamın ağ geçidi ForInvest, Matriks, iDeal ve Google Play sayfalarına CONNECT 403 döndürdü. Deneme kapsamı, otomasyon izni ve gerçek alanlar doğrulanamadı. Gerçek Ubuntu sunucusuna yetkili bağlantı yok. Geliştirme ortamında /dev/kvm ve VMX/SVM görünmüyor. Üretim donanımı hakkında bu sonuçtan hüküm çıkarılamaz. Canlı geçiş kapalı kalır.

## ForInvest için kontrollü uyarlama (03a08e7 sonrası)

Yayımlanan izinlerle bulut kabuğundan Google uçlarına HTTP yanıtı alındı. Google Play destekli Android 28 sanal cihazında Play açıldı ancak Google sunucusuyla iletişim hatası verdi. Cihaz günlüğünde play.googleapis.com için UnknownHostException görüldü. ADB çevrimdışı kaldı. [ForInvest](https://play.google.com/store/apps/details?id=foreks.android) kurulamadı.

backend/android_ui.py içindeki ForInvest sürücüsü Play yükleyicisini, önceden güvenilen APK bileşen özetlerini, ekran sahipliğini ve oturum durumunu kontrol eder. Yalnızca görünür listedeki tekil sembol satırını seçer. Gerçek sürümün dosya özetleri ve ekran alanları henüz doğrulanmadığı için canlı kullanım kapalıdır. Giriş ve doğrulama kullanıcıya aittir. Yetkili oturum, izinli otomasyon ve bağımsız fiyat doğrulaması gerekir.

test_forinvest_ui ve test_android_reader.Android.test_device kapsamında altı kontrollü test geçti. Sentetik ekranlar gerçek alan kapsamı, fiyat doğruluğu, tarama hızı veya bildirim gecikmesini kanıtlamaz.

## Aynı telefonda Android 16 yerel önizlemesi

Emülatör sürücüsünden bağımsız ForInvestReader, BIST uygulaması arka plandayken yalnızca ön plandaki foreks.android erişilebilirlik olaylarına bakar. Android ayarındaki hizmet izni tek başına okumayı başlatmaz. Sağlayıcının izin verdiği durumda Portföy derinliği → ForInvest · yerel okuma üzerinden izin verin. ForInvest oturumunu kendiniz açın. Asistandan okumayı başlatıp ForInvest hisse detayına geçin. Son okunabilir olaydan itibaren beş saniye içinde geri dönüp Okumayı bitir ve sonucu göster seçeneğini kullanın. Durdur, pencereyi kapatma, ekran kapanması ve 60 saniyelik süre sonu oturumu temizler. Sistem ayarlarından hizmeti kapatabilirsiniz.

Yalnızca geçerli katalogdaki portföy sembolleri kabul edilir. Hisse, Son Fiyat, Alış, Satış ve Hacim (Lot) için ikili etiket/değer düğümleri beklenir. Bu yapı sentetik kabul örneğidir, gerçek ForInvest arayüzü henüz gözlemlenmedi. Play yükleyici kaydı ve güncelleme zamanı kontrolü imza veya ekran şeması doğrulaması sağlamaz. Okunan metin cihazda işlenir, kalıcı kayıt ve dışarıya aktarım yapılmaz. Erişilebilirlik ağacında sunulmayan veya hassas içerik için ekran görüntüsü, OCR veya kilit aşma yolu kullanılmaz.

Hizmet hisselere dokunmaz ve kimlik bilgisi girmez. ForInvest arka planda, ekran kapalı veya kilitliyken bu yöntemden sürekli veri beklenmemelidir. Ekran zaman damgası, lisans, uygulama sürümü, bağımsız kaynak ve alanlar doğrulanmadan ScreenGate, stop, Gemini veya diğer motorlara bağlanmaz. Kademe, kurum ve işlem verileri fiziksel cihazda doğrulanmadı.

### ForInvest test APK’sı (sürüm kodu 17)

Bu testte önceki beş saniyelik önizleme yerine tek oturum içinde 60 saniyelik geçici rapor kullanılır. Portföy ve katalog değiştirilmez. Girilen iki test kodu yalnızca yerel karşılaştırma içindir. Katalog doğrulaması veya canlı fiyat onayı sayılmaz. Sadece izinli piyasa ekranlarını kullanın.

Portföy derinliği → ForInvest · yerel okuma. İlk kodu yazın. İsteğe bağlı tek geçiş için ikinci kodu yazıp kutuyu işaretleyin. İlk hisse detayını açın. Erişilebilen kademe, AKD ve AKDE ekranlarına geçin. Geçiş testi için iki kodu da gösteren İzleme Listem, İzleme Listesi veya Favorilerim ekranına dönün. İlk detay eşleşmişse yalnızca ikinci kodun tekil, doğrudan tıklanabilir metin düğümüne bir kez basılır. Hedef kendiliğinden açılmazsa elle açmayın. Süre dolmadan asistana dönüp Okumayı bitir ve sonucu göster düğmesine basın. Zaman, ekran olayı gözlem anıdır. Kullanıcının arada yaptığı manuel geçişler ölçümü geçersiz kılabilir.

Deneysel düzen, Hisse veya Sembol etiketini ve aynı kapsayıcıdaki değer çiftlerini bekler. Kademe başlığı Alış Lot / Alış / Satış / Satış Lot, kurum başlığı Kurum / Alış / Satış olarak sınanır. AKD ve AKDE birlikte görünüyorsa kurum türü tahmin edilmez. Kısmi satırlar, bilinmeyen biçimler, güvenlik nedeniyle atlanan ekranlar ve hata mesajları test bulgusudur. Fiziksel cihazda doğrulanmamıştır.

## Android 16 için MediaProjection cihaz denemesi

`gradle -PbistMigration=true -Pprojection :app:assembleRelease` ile üretilen sürüm kodu 19, önceki testin paketini ve imza kimliğini kullanır. Orijinal APK ve eski okuyucu ayrı tutulur. Bu derlemede erişilebilirlik hizmeti yoktur. Google ML Kit Latin 16.0.1 modeli pakettedir. Ekran kareleri sunucuya veya Gemini'ye aktarılmaz. SDK kullanım tanılaması ve mevcut uygulamanın ağ özellikleri ayrı konulardır.

1. Sağlayıcı izin veriyorsa Play'den yüklü ForInvest'te önceden oturum açıp piyasa detayını gösterin. Giriş, hesap ve emir ekranlarını paylaşmayın.
2. Asistanda Portföy derinliği → kademe seçimi → ForInvest · ekran okuma testi. Sunucu anahtarı gerekmez. Bir veya iki kod yazın. Android seçicisinde yalnız ForInvest'i paylaşın. Tüm ekran seçiliyse iptal edin. Kaynak paketini MediaProjection otomatik doğrulayamaz.
3. 60 saniyede fiyat, derinlik, AKD ve AKDE sekmelerini elle açın. Sonuç için asistana dönüp paylaşımı durdurun. Aynı oturumda farklı zamanlarda okunan örneklerin zamanları oturum başlangıcına göredir. Her örnek tek kareden gelir. Rapor oturumdan sonra yaklaşık iki dakika bellekte kalır. Ekran kapandığında yakalama sürmez.
4. Başlık ve rakamları kaynak ekranla karşılaştırın. Etiketler, Türkçe sayı biçimi ve satır hizası uyuşmazsa eksik sonuç çıkabilir. Korumalı içerik boş dönebilir. Oturum onayı tekrar kullanılamaz. MediaProjection başka uygulamaya dokunma yetkisi vermez. Doğrulanmış ForInvest sembol bağlantısı yoktur. Otomatik geçiş yapılmaz.

Kapsam yalnız ekran okuma denemesidir. OCR, piyasa zamanını ve canlılığı doğrulamaz. Sinyal, stop, bildirim, portföy, Gemini ve kalıcı kayıt akışına girmez. OcrRowsTest sentetik sözcük konumları ve etiketler kullanır. Cihazdaki görüntü tanıma, hız, izinler, Play Protect ve gerçek piyasa doğruluğu sınanmamıştır.

Teknik referanslar
- https://developer.android.com/media/grow/media-projection
- https://developer.android.com/reference/android/media/projection/MediaProjection
- https://developers.google.com/ml-kit/vision/text-recognition/v2/android

### OCR sürüm kodu 20 · beyaz ekran düzeltmesi

19'da OcrActivity.onCreate, ScrollView içindeki formu pencereye eklemiyordu. API 36 Robolectric testinde android.R.id.content altında beklenen 1 yerine 0 görünümle hata yeniden üretildi. setContentView(scroll) eklendi. Sistem çubukları, kamera kesiti ve klavye için iç boşluk uygulanıyor. ML Kit okuyucusu ScreenSession.onStartCommand içinde paylaşım izninden sonra açılır.

Robolectric 4.16.1, API 36, test JVM 21 ile OcrActivityTest içindeki iki test geçti. İlk açılış, FLAG_SECURE, hatalı giriş, Activity yeniden oluşturma, izin iptali ve Play yükleyicisi simüle edildiğinde sistem paylaşım isteğinin gönderilmesi kontrol edildi. Test komutu JDK 21 ile `gradle -PbistMigration=true -Pprojection :app:testDebugUnitTest --tests '*OcrActivityTest'`. Gerçek izin penceresi, ekran yakalama ve OCR doğruluğu cihazda doğrulanmadı.

### Sürüm kodu 21 · KTLEV durma nedenleri ve test geçmişi

20'de ScreenSession.read, VisibleQuote.blocked() doğru olduğunda tek mesajla duruyordu. VisibleQuote.inspect hassas kelime, gecikme ve uzun metin için aynı bayrağı ayarlıyordu. VisibleQuote.pair tekrarlanan etiketler için de o bayrağı ayarlıyordu. Onuncu kareye özel bir durdurma kuralı yoktu. Telefonda hangi ifadenin eşleştiğini eski mesajdan çıkarmak mümkün değildir.

21'de yalnızca MediaProjection test raporu gecikme işaretli kareleri gösterebilir. Geleneksel önizleme ve ekranın genel doğrulaması bu kareleri reddetmeye devam eder. Gecikme ibaresinin görülmemesi canlılık kanıtı sayılmaz. Hassas ekran eşleşmesi, gecikme ibaresinden önce kontrol edilir ve oturum örnekleri bırakılır. Yalnız durma tanısı kalır. Tekrarlanan veya uyuşmayan alanlar ayrıştırma hatası olarak sayılır. Gecikme sayısı yakalama gecikmesi ölçümü değildir. Ayrıştırma hatası sayısı hatalı alanlardan dolayı kare sayısından fazla olabilir.

Fiyat, hacim, kademe, AKD ve AKDE satırları kendi son okunabilen karelerinin oturum içi saniyesini taşır. Bu süre borsa zamanı değildir. Farklı anların sonuçları tek piyasa kaydı olarak kullanılmaz. Hacim için lot cinsinden tam sayı beklenir. Alan yoksa sıfır gösterilmez. Tabloların eksik kademeleri tamamlanmaz. Test raporu portföye, analize, alarm motoruna, Gemini'ye ve sunucuya iletilmez.

Raporlar için ekran okuma testinde “Test geçmişi · son 5 oturum” seçilir. Geçmiş ayrı Android Keystore anahtarıyla AES-GCM kullanılarak uygulamanın yedekleme dışı alanına yazılır. Ham ekran görüntüsü veya tüm OCR metni saklanmaz. Oturum sonunda son beş rapor tutulur. Uygulamayı kaldırmak veya verileri silmek bu geçmişi kaybettirir. Ekran kilidi ve hassas ekran korumaları geçerlidir.

### Sürüm kodu 22 · OCR ve katalog tanısı

Gerçek 21 raporunda dokuz ayrıştırma hatası, son hatada eksik etiket, bir hassas ekran duruşu ve sıfır gecikme eşleşmesi vardı. Bu bilgi tek tek karelerin içeriğini veya tetikleyici kelimeyi belirlemeye yetmez. Başarılı sembol tanıma veya güncellik kanıtı değildir.

OCR üst bölgedeki ilk altı satırda tam kod başlığı, BIST: öneki, .E ve .IS gösterimini tanır. Başka kodu benzeterek düzeltmez. Aynı satırda birden fazla etiketli değeri ve Türkçe binlik ayraçlarını ayırır. Görüntünün uzun kenarı en fazla 3200 pikseldir. Kalite göstergesi metin yüksekliğinin ortancasıdır, doğruluk yüzdesi değildir. Ham ekran, eşleşen özel ifade ve tam OCR metni rapora yazılmaz. S01 giriş/doğrulama, S02 hesap/portföy, S03 emir ekranı işaretidir. Hassas eşleşmede oturum durur ve örnekler silinir. O01 uzun metin, O02 metin yok, O03 başlık yok, O04 farklı kod, O05 belirsiz/tekrar, O06 makas, O07 fiyat biçimi, O08 hacim, O09 alan bulunamadı, O10 ayrıştırma istisnası. Q00 okunabilir sözcük yok, Q01 küçük yazı. Rapor sayımları görüntünün doğruluğunu garanti etmez.

C01 cihazda katalog yok, C02 kaynak/tarih hatası, C03 süresi dolmuş, C04 geçersiz/eski yanıt, C05 bağlantı, C06 sunucu listesi kullanılamıyor, C07 katalog yolu yok, C08 yetki reddedildi. Başarılı piyasa tarama sorgusunda eksik/süresi geçmiş liste aynı HTTPS sunucusundan aynı istemci yetkisiyle istenir. Anahtar diske yazılmaz. Manuel yenileme giriş formunu silmez. Sunucuda /v1/catalog için güncel ve eksiksiz, SHA-256 sabitlenmiş resmî pay kataloğu gerekir. Mobil istemci kaynak, tarih, kod, ISIN ve işlem durumunu denetler. Taslaklar yalnız cihazda tutulur, aktif portföye girmez. Kodun kendisi yerel taslak dizininde görünür, lot ve maliyet Android Keystore anahtarıyla şifrelenir. Fiyat kaydedilmez. Geçerli katalogla taslağı açıp kontrol ederek kaydetmek gerekir. Otomatik lot eklemesi yapılmaz.

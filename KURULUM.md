# Mehmet Ali BIST Intelligence · 1.4-dev

Sürekli sunucu, sembol listesi ve Firebase için [işletim kılavuzuna](deploy/README.md) bakın.

Geliştirme tabanı kullanıcının yüklediği ZIP dosyasıdır. SHA-256 değeri
`c972c8a4a2494dcf4aa55ca3ba909c2fd559c9167268e6a97bf6d45f07fca191`.
README.txt ve MATRIKS belgeleri bu yüklemedeki tarihsel notlardır.
Depodaki kök kaynaklar ve bu kılavuz günceldir. ZIP içinden çalışıyorsanız
önce BorsaAsistaniAndroid dizinine geçin.

## Derleme

JDK 17, Gradle 8.7, Android SDK platform 35 ve build-tools 34.0.0,
Python 3.11+ ve Bash kullanın. ANDROID_HOME ve JAVA_HOME ayarlı olmalı.

```bash
bash check.sh
gradle assembleDebug lintDebug
"$ANDROID_HOME/build-tools/34.0.0/apksigner" verify app/build/outputs/apk/debug/app-debug.apk
```

GitHub Actions doğrudan kök dizini derler. ZIP dosyası teslim anındaki kopyadır.
Debug APK geliştirme içindir. İmza anahtarı farklı eski sürümün üzerine
kurulmayabilir. Uygulamayı silmek yerel portföyü de siler.

## Sunucu

Standart Python kütüphanesi yeterlidir. Tek kullanıcı için yerel başlangıç
örneği aşağıda. Her başlatmada yeni, birbirinden bağımsız anahtar üretir.
Kalıcı kullanımda iki değeri sunucunun gizli değer yöneticisinden sağlayın.
Uygulama .env dosyasını otomatik okumaz.

```bash
cd backend
umask 077
export CLIENT_API_TOKEN="$(python3 -c 'import secrets; print(secrets.token_urlsafe(32))')"
export INGEST_API_TOKEN="$(python3 -c 'import secrets; print(secrets.token_urlsafe(32))')"
export HOST=127.0.0.1 PORT=8080
python3 -B server.py
```

Yerel sağlık denetimi için aynı makinede `curl -fsS http://127.0.0.1:8080/health`
çalıştırın. Telefon için güvenilir sertifikalı HTTPS ters vekili kurun.
Sadece /v1/ okuma yollarını açın. /internal/ yollarını özel ağda tutun.
Yetkilendirme başlıklarını günlüklere kaydetmeyin. İstek hızını ve süresini
sınırlayın. Android tarama paneline yalnızca güvenilir HTTPS kök adresini ve
CLIENT_API_TOKEN değerini girin. Anahtarı cihazda saklamaz. Her sorgu elle
başlatılır. İstemci erişimi Authorization Bearer başlığını kullanır.

Lisans izin verdiğinde BIST_SYMBOLS değişkenine sağlayıcının güncel, virgülle
ayrılmış sembol listesini verin. SCAN_INTERVAL_SECONDS pozitif tamsayı olursa
son 60 tarama bellekte tutulur. Varsayılan 0 ile arka plan taraması kapalıdır.
GET /v1/scan/history geçmişi, /v1/scan/experimental anlık deneysel baskı ve
dönüşleri, /v1/status bağlantı durumunu verir. covered uygun veri penceresi
olan sembol sayısıdır. Eksik veri veya sıfır kapsama işlem gerekçesi olamaz.
Sağlayıcı adaptörü henüz yoktur. Sunucu tek başına veri toplamaz. Kimlikli
giriş için backend/server.py doğrulayıcıları ve test_gateway_http_e2e.py
yerel sözleşmeyi gösterir. Bunlar Matriks uç noktaları değildir.

## İsteğe bağlı telefon bildirimi

Telegram kullanan ayrı işçi varsayılan olarak devre dışıdır. Kullanıcı kendi
botunu ve özel sohbetini yapılandırmalı, mesajların Telegram üzerinden
iletilmesine karar vermelidir. POSITION_DB çalışan PositionState dosyasının
yolu, TELEGRAM_BOT_TOKEN ve TELEGRAM_CHAT_ID sunucuda gizli ayarlar olmalıdır.
backend içinde tek örnek olarak `python3 -B notify.py` çalıştırılır.
İşçi sembol, fiyat ve miktar göndermeden son 60 saniyedeki geçerli yeni
stop, yakın stop ve hedef olayını iletir. Ağ kesilirse teslim garantisi
yoktur. Onay ile kayıt arasındaki çökme tekrar gönderime yol açabilir.
Bu kanal Firebase seçeneğinden ayrıdır. Telefon testi yapılmadı.
Sunucu varsayılan olarak pozisyon üretmez. Lisanslı adaptör onaylı seans,
ATR ve fiyat adımlarıyla PositionPipeline bağlamını sağlamalıdır.
PositionState bağlantısını oluşturulduğu iş parçacığında kullanın.
Üretim bildirimi için bu bağlantı ve gerçek uçtan uca deneme gereklidir.

## Veri ve lisans sınırları

Android fiyat güncellemesi Yahoo Finance geçmiş günlük mumlarını kullanır.
İstanbul takviminde önceki hafta içi günün kapanışını arar. Resmî tatillerde uygun kayıt bulunmayabilir.
Bu eşik en son borsa seansını doğrulamaz. Gösterilen tarihi kontrol edin.
Komisyonlar tüm pozisyonlara aynı oranda uygulanan tahmindir. Başabaş
fiyatı kademe yuvarlaması, vergi ve kayma içermez. Geçmiş test tek hisse,
uzun yön, yaklaşık 120 takvim günü verisi ve varsayımsal işlem maliyetleriyle
çalışır. Şirket işlemleri ve likidite etkisi modellenmez. Teknik sıralama
gelecek getiriyi veya emirlerin yanıltıcı olma niyetini kanıtlamaz.

Resmî doğrulama için https://analistdocs.matriksdata.com/ ve
https://www.matriksdata.com/ üzerinden Matriks'ten yazılı teklif isteyin.
Analist API, Mobil SDK veya Stream Server seçeneklerinden hangisinin kişisel
sunucuda otomatik analiz ve özel telefona türetilmiş bildirim için izinli
olduğunu yazılı teyit edin. Tüm BIST Pay sembolleri, gecikmesiz fiyat/hacim,
25 seviye, işlem kimliği ve taraf bilgisi, AKDE, AKD, MKK takas, tarihsel
OHLCV, seans ve kademe tabloları, kota, saklama ve test erişimini ayrı ayrı
sorun. Yetkili şema, örnek mesaj, test hesabı ve sözleşme olmadan paket
adı veya canlı erişim doğrulanmış değildir. KAP, EKAP, haber ve sektör
verisi için kaynak ve yeniden kullanım izinleri ayrıca incelenmelidir.
Otomatik emir yolu yoktur.

## Araştırma ve alarm bağlantısı

`bash check.sh` Java görüntüleme testleri için Maven Central üzerinden SHA-256
doğrulamalı org.json 20240303 getirir. Çevrimdışı çalışmada JSON_TEST_JAR
aynı JAR dosyasının tam yolunu göstermelidir. Android uygulaması sistemdeki
JSON sınıflarını kullanır. Test kütüphanesi APK'ya eklenmez.

Android tarama paneli dört okuma işlemini destekler. Tarama ve geçmiş için
sembol gerekmez. Hisse araştırması ile derinlik için BIST kodunu girin.
Telefon yalnızca sorgulanan kodu gönderir. Yerel portföyü sunucuya aktarmaz.
Görüntülenen değerler sorgu anına aittir, sürekli güncellenmez.

### Veri kabulü

Aşağıdaki yollar bizim sunucumuzun iç sözleşmesidir. Sağlayıcının resmî
protokolüyle eşleştirme lisans ve teknik belge sonrası yapılmalıdır.

* POST /internal/v1/research, INGEST_API_TOKEN ile tek bir JSON nesnesi
  kabul eder. Ortak alanlar symbol, source, kind ve UTC milisaniye cinsinden
  available_ms değeridir. İstemci GET /v1/research/{symbol} kullanır.
* financial için sector, period_ms (karşılaştırılabilir dönem sonu), currency
  (TRY), revenue, income, equity, debt, cash, operating_cash ve pozitif
  harcama olarak capex girilir. Tutarları TL'ye ve aynı raporlama süresine
  dönüştürmek adaptöre aittir. Medyan en az üç başka şirket gerektirir.
* candles için bars dizisinde artan tarihle 35–500 kapanmış günlük mum
  bulunur. Sıra kapanış zamanı (ms), açılış, yüksek, düşük, kapanış ve hacimdir.
  context içinde continuous, session, multiplier ve eksiksiz sıralı fiyat
  levels dizisi bulunur. HTTP içeriği kendi kendini doğrulayamaz.
* AKD ve AKDE için entries içinde kurum adı ve net lot çiftleri, MKK için
  kurum adı ve negatif olmayan saklama lotu çiftleri beklenir. En büyük
  on mutlak değer saklanır. KAP, EKAP, NEWS ve ECONOMY başlıkları için
  event_id ile title kullanılır. Konu etiketi başlıktaki sözcüklerle
  eşleşir. Duygu veya hisse etkisi tahmini yapılmaz.
* POST /internal/v1/depth-parts tek anlık görüntünün parçalarını bir dizide
  kabul eder. Her parçada symbol, source, status, session, snapshot_id,
  exchange_ts_ms, sıfır tabanlı offset, bids ve asks gerekir. Aynı kimlik,
  kaynak ve zaman damgasında toplam 25 kesintisiz kademe zorunludur.
  Artımlı güncelleme mesajları doğrudan gönderilmez.
* Araştırma kayıtları bellektedir. Lisans koşullarına göre saklama ve erişim
  politikasını ayrıca belirleyin. Kullanım izni olmayan veri göndermeyin.

### Yerel pozisyon yönetimi

Sunucuda ayrı, yalnızca işletici tarafından okunabilen bir SQLite yolu
POSITION_DB ile belirlenir. backend dizininde `python3 -B plans.py`
standart girdiden bir JSON nesnesi okur. Anahtar veya portföy bilgilerini
depoya yazmayın. action alanı add olduğunda id, symbol, stop, high (izlenen
en yüksek fiyat) ve target gereklidir. Planı elinizdeki gerçek pozisyona
göre girin. Otomatik emir yoktur. Alarm, gerçekleşmiş satış sayılmaz.

Gerçek satıştan sonra confirm_exit işlemi id, ts (gerçekleşme ms), price,
target, stop, lots, buy ve sell ister. Komisyonlar oran olarak girilir.
Yeniden giriş incelemesi yalnızca teyit sonrası 24 saat içinde, uygun
dönüş ve maliyet verisi varsa yapılır. Kısmi satışlar desteklenmez.

AnalysisService.verify varsayılan olarak devre dışıdır. Güvenilir sunucu
adaptörü pozisyon için fiyat ve bağlamı, araştırmada ayrıca raporu, iki
defter örneğini ve işlemleri kaynağından doğrulamalıdır. Sağlayıcı bağlı
değilken pozisyon takibi yeni alarm üretmez. Tarama baskıları deneysel kalır.
Adaylar ve işlem sınıfları yalnız doğrulanmış kanıt yolunda hesaplanır.
İki derinlik örneği arasında en az 250 ms ve tutarlı baskı aranır.
Bu kural emir sahibinin niyetini kanıtlamaz. Olumlu ölçüt sayısı
olasılık değildir. Stop ve hedef için brüt senaryo iki ve dört ATR
uzaklıktaki uygun kademeleri kullanır. Android risk hesaplayıcısı ayrıca
kullanıcı tarafından girilen kaymayı ve komisyonları hesaba katar.

## Ek analiz alanları

Finansal tablolarda months değeri 3, 6, 9 veya 12 olabilir. Önceki yılın aynı
süresindeki hasılat prior_revenue olarak verilebilir. Farklı uzunluktaki
dönemlerin marjları karşılaştırılmaz. Süresi bildirilmeyen kayıtlar yalnızca
birbirleriyle karşılaştırılır. Kaynak, tarih, raporlama kapsamı ve birimler
adaptörde doğrulanmalıdır. KAP ve EKAP kayıtlarında amount_try ile stage
birlikte kullanılır. Aşamalar bid, award, signed, cancelled ve revision olarak
ayrılır. Yalnız signed için açıklama tarihinde bilinen yıllık hasılata oran
hesaplanır. Revizyonlar ayrı olay kimliğiyle korunur. ECONOMY için actual,
consensus ve unit açıklanan değer ile beklenti arasındaki farkı verir.
Beklenti anketinin açıklamadan önce hazır olduğunu sağlayıcı teyit etmelidir.

Kırılım testinde kayıtlı alış ve satış oranları ayrı uygulanır. Kayıt yoksa
yön başına yüzde 0,10, fiyat kayması için yüzde 0,05 kullanılır. Sonuçlar
son fiyat güncellemesi sırasındaki ayarları yansıtır. Komisyonu değiştirdikten
sonra yeniden güncelleyin. En az 40 mum varsa son yüzde 30 ayrıca ölçülür.
Net kazançlı işlem oranının Wilson aralığı test sonu zorunlu kapanışını
dışarıda bırakır. Ertesi seans testi bütün ölçülebilir kırılımlarda sonraki
açılışta alıp kapanışta satmayı ve aynı dönemdeki tüm günleri karşılaştırır.
Bu metrikler bağımsız yatırım başarısı garantisi sağlamaz. Yeniden giriş
incelemesi iki yönde yüzde 0,05 kayma varsayar.

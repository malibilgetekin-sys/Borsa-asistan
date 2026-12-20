# BIST 576 · tek paket

Bu paket ayrı bir sunucu kurulumunu, Android kaynaklarını ve testleri içerir.
Telefon için ara APK içermez. Eski /opt/bist, /opt/bist-engine, ForInvest
yenileme zamanlayıcısı ve mevcut hizmetler otomatik değiştirilmez. Bu
belgedeki ayarlar yan kurulum içindir. Önceki deploy/README.md dosyasındaki
/opt yolları eski dağıtıma aittir. O dizinlerin üzerine kopyalamayın.

## Kurulum

Linux ve Python 3.11 veya üstü gerekir. ZIP'i ayrı dizine açın. İçindeki
BorsaAsistaniAndroid dizininden normal hizmet kullanıcısıyla çalıştırın.

```bash
python3 kur.py install
```

Kurucu sunucu testlerini, yerel HTTP sağlık kontrolünü ve veritabanı açılışını
sınar. Varsayılan kök ~/.bist576 olup BIST_HOME ile boş bir özel dizin seçilebilir.
Yeni erişim anahtarlarını yalnız kullanıcıya açık current/data/settings.json
içinde üretir. Anahtarları dışarıya göndermeyin. Yan hizmet yalnız 127.0.0.1
adresinde varsayılan 18081 portunu kullanır. Portu kullanımdaki bir hizmetle
paylaşmayın. Üretim hizmetine otomatik geçiş veya otomatik emir yoktur.

## Veri hazırlığı

1. Yetkili kaynaktan alınan güncel listeyi current/data/universe.json dosyasına
   koyun veya settings.json içindeki BIST_UNIVERSE_FILE değerini mevcut dosyanın
   mutlak yoluna ayarlayın. JSON alanları as_of_ms, expires_ms, count ve symbols
   olmalıdır. Tarihler UTC milisaniye, count sayısal 576, symbols 576 benzersiz
   büyük harfli kod dizisidir. Farklı sayı, eski dosya veya eksik kodda başlatma
   durur. Bu sayı lisans veya eksiksiz borsa kapsamı kanıtı değildir.
2. Tüm settings.json değerleri metin olmalıdır. ForInvest için yalnız bir
   yöntem seçin. FI_CACHE mevcut research_raw dizinine salt okunur erişim
   sağlar. Dosya biçimleri KOD.financial.json, KOD.takas.json ve isteğe bağlı
   kap.json (ForInvest haber dizisi). Mevcut poller'ın tek günlük takas
   dosyalarından farklı tarihler süreç belleğinde birikir. Yeniden başlatmalarda
   geçmişi tutmak için çok günlük kaynak veya saklama izni gerekir.
   FI_TOKEN_FILE ise erişim yetkisi olan mevcut tokens.json dosyasının mutlak
   yoludur. Yalnız access_token okunur. Mevcut yenileme mekanizması korunur.
   Başka sürecin ortamı okunmaz. Yeni anahtarlar Git'e veya ZIP'e eklenmez.
3. FI_METADATA mutlak yolundaki JSON dosyasında her kod için doğrulanmış
   sector, currency (TRY), unit (sayısal 1) ve calendar_ytd (true) bulunmalı.
   Bu biçim yalnız TL, tam birim ve takvim yılı birikimli tablolar içindir.
   Sektör veya hesap kalemleri belirsizse tablo kullanılmaz. Bankalar ve
   farklı bilanço formatları için kalem eşlemesi ayrıca doğrulanmalıdır.
4. FI_BATCH varsayılan 5, FI_INTERVAL varsayılan 120 saniyedir. Kota
   ve izinleri sağlayıcı ile doğrulayın. 576 kod için 116 tur gerekir.
   Canlı fiyat taraması ayrı çalışır. Araştırma verileri anlık fiyat değildir.
5. Sunucuyu aynı kullanıcı ve BIST_HOME ile başlatın.

```bash
python3 kur.py run
```

Yeni hizmete ayrı bir HTTPS adı tahsis edin. deploy/Caddyfile bir şablondur.
Yeni ad için kopyasında 8080 yerine 18081 kullanın. Çalışan sitenin
yapılandırmasını değiştirmeyin. /v1/status içindeki research sayaçlarını,
scanner durumunu ve /v1/opportunities kapsam sayılarını kontrol edin.
Üretimden önce telefon ve gerçek veri akışıyla doğrulama yapın.

## Analiz ve bildirim

ForInvest MCP için yalnız financialStatements, brokerActivity ve news çağrıları
desteklenir. Haberler son 50 kayıttır. Tam KAP arşivi garantisi yoktur.
Takas hesaplaması en fazla 260 tarih saklar. Sağlayıcıdan son 20 gün ve
ilk 10 kurum istenir. Görünmeyen kurumlara sıfır atanmaz. Takas verisi
AKDE veya canlı MKK akışı sayılmaz. Portföy dışı araştırma ekranı pozitif
özkaynak, net marj ve serbest nakit akışı ile karşılaştırılabilir takas
kayıtlarını arar. KAP ve kurum değişimleri inceleme bağlamıdır. Filtre
telefonda uygulanır. Sıralama gelecekteki getiri tahmini değildir.

25 kademe ve fiyat için KURULUM.md iç sözleşmesini kullanın. Özel ağdaki
POST /internal/v1/akde, symbol, source, status (LIVE), exchange_ts_ms ve
entries (kurum kodu, alış lotu, satış lotu üçlüleri) bekler. Kaynak aynı
değilse veya fiyat, defter ve AKDE zamanları arası fark bir saniyeyi aşarsa
AKDE birleştirilmez. Hacim fiyat kaydından gelir. İstemci anlık görüntü
ister. Gerçek gecikme lisanslı veriyle ölçülmelidir. Kayıt göndererek
AnalysisService.verify denetimi geçilemez. Lisanslı doğrulayıcı olmadan
dinamik alarm ve canlı öneri kapalıdır.

Bildirim sağlayıcısı ayarları deploy/README.md içinde açıklanmıştır. FCM
için sanal ortama backend/requirements-fcm.txt bağımlılıklarını yükleyin.
Yan kurulumda aynı settings.json içinde PUSH_CHANNEL=fcm ve ilgili FCM
ayarlarını kullanın. POSITION_DB ve FCM_DEVICE_FILE için kurucunun
varsayılanlarını koruyun. Eşleştirme sonrası ikinci süreç olarak aynı
sanal ortamda python3 kur.py notify çalıştırın. Gerçek pozisyonlar yalnız
yerel ve yetkili plans.py girdisiyle açılır. Android portföyü kendiliğinden
sunucuya kopyalanmaz. Birden fazla hizmet aynı cihazı kaydetmemelidir.

## Yedekleme ve kurtarma

```bash
python3 kur.py backup
python3 kur.py restore YEDEK_ADI
python3 kur.py extract YEDEK_ADI BOS_YENI_DIZIN
```

Yedek adı backup çıktısında görünür. Managed yedekler sunucu kodu, yerel
ayarlar ve SQLite pozisyonlarını kapsar. Telefon verisi, dışarıdaki kaynaklar
ve kimlik dosyaları ayrı tutulur. Yedekler şifrelenmemiştir. Yalnız sahibi
okuyabilir. Güvenli ve şifreli bir kopyayı ayrı ortamda tutun. SHA-256 kontrolü
bozulmayı yakalar, kötü niyetli değişikliklere karşı dijital imza değildir.

Yedek çalışma sırasında alınabilir. Güncelleme ve geri yükleme için yalnız
yan kurulumun run ve notify süreçlerini durdurun. Kurucu mevcut sürümü
yedekler. Başarısız doğrulamada önceki bağlantıya döner. Yeni sürümü
başlattıktan sonra ortaya çıkan sorunlar için restore kullanın. Daha yeni
işlem kayıtlarını geri yükleme öncesinde ayrıca saklayın.

Eski hizmetlerin yetkili işletmecisi, gerektiğinde python3 kur.py archive
komutuna /opt/bist/backend, /opt/bist-engine, /var/lib/bist veya /etc/bist
yollarından birini vererek ayrı bir salt okunur kopya alabilir. Harici
yedekler yalnız extract ile yeni dizine açılır. Sembolik bağlantılar ve
sanal ortamlar kopyalanmaz. Birden fazla dosyanın aynı zamana ait olması
gerekiyorsa sunucunun kendi tutarlı disk yedeğini de alın.

## Piyasa kapalıyken

```bash
python3 kur.py test
python3 deploy/install_test.py
bash check.sh
gradle assembleDebug lintDebug
```

Java 17, Gradle 8.7, SDK 35 ve ilk bağımlılık indirmeleri için ağ erişimi
gerekir. Cihaz kurulumu ve gerçek bildirim ayrıca denenmelidir.

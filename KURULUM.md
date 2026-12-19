# Mehmet Ali BIST Intelligence · 1.4-dev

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
Bu kanal uygulama içi FCM değildir. Telefon testi yapılmadı.
Sunucu varsayılan olarak pozisyon üretmez. Lisanslı adaptör onaylı seans,
ATR ve fiyat adımlarıyla PositionPipeline bağlamını sağlamalıdır.
PositionState bağlantısını oluşturulduğu iş parçacığında kullanın.
Üretim bildirimi için bu bağlantı ve gerçek uçtan uca deneme gereklidir.

## Veri ve lisans sınırları

Android fiyat güncellemesi Yahoo Finance geçmiş günlük mumlarını kullanır.
İstanbul takviminde bugünü dışlar. Son kapanış 10 günden eskiyse reddeder.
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

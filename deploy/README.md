# Sürekli çalışma kılavuzu

Bu kurulum tek kullanıcı ve tek sunucu içindir. Canlı veri adaptörü eklenmeden
üretim sinyali veya pozisyon bildirimi oluşmaz. Yerel ağ geçidi ve bildirim
işçisi ayrı süreçlerdir. Kaynaklar GitHub'daki geliştirme dalında bulunur.

## Kurulum

1. Python 3.11 veya üzeri ve systemd kullanan bir Linux sunucuda oturum açamayan
   bir bist hizmet kullanıcısı ve grubu oluşturun. Kaynakları /opt/bist altında
   salt okunur tutun. Uygulama çalışma dizini /opt/bist/backend olmalıdır.
2. FCM için aşağıdaki sanal ortamı kurun. Servisler root olarak çalışmaz.
3. /etc/bist altında iki ayrı, yalnızca root tarafından okunabilir ortam
   dosyası hazırlayın. Dosyalarda değişken adlarını ve değerlerini KEY=value
   şeklinde yazın. Gizli değerleri komut geçmişine veya Git'e eklemeyin.
4. Servis dosyalarını /etc/systemd/system altına kopyalayın. Aşağıdaki
   başlangıç komutlarını kimlik ve veri kullanma izinleri hazırken uygulayın.

```bash
cd /opt/bist
python3 -m venv /opt/bist/venv
/opt/bist/venv/bin/pip install -r backend/requirements-fcm.txt
systemctl daemon-reload
systemctl enable --now bist-gateway.service
curl -fsS http://127.0.0.1:8080/health
```

gateway.env içinde HOST=127.0.0.1, PORT=8080, POSITION_DB=/var/lib/bist/positions.db,
CLIENT_API_TOKEN ve INGEST_API_TOKEN gerekir. İki farklı, rastgele üretilen
en az 32 karakterli anahtar kullanın. Örnek üretim aracı Python secrets.token_urlsafe(32).
Sunucunun saatini NTP ile eşitleyin. İşletim sistemi kesintisinde yeniden
başlatma için systemd kullanın. Beş dakikada bir kimlikli /v1/status üzerinden
scanner.last_success_ms, consecutive_errors ve akış durumunu izleyin.
Sağlık yanıtı yalnız HTTP sürecini doğrular. Süreçlerin başlaması güncel piyasa
verisi geldiğini göstermez. Özel ağdaki 8080 portunu internete açmayın.

Caddy 2 için BIST_HOSTNAME değerini DNS'te bu sunucuya yönelen gerçek alan adı
olarak ayarlayın. Caddyfile dosyasını Caddy hizmetine tanıtın. Dış erişimi
443 ve sertifika doğrulaması için gereken yollarla sınırlayın. Üst katmanda
istek hızı sınırı uygulayın. Gövde, erişim anahtarı ve sembol içeren günlükleri
kaydetmeyin. Ters vekil /internal yollarını dışarıya açmaz.

## Sembol listesi ve akış

SCAN_INTERVAL_SECONDS pozitif bir tamsayıdır. BIST_UNIVERSE_FILE ile lisanslı
kaynaktan üretilen JSON dosyasının mutlak yolunu verin. Alanlar as_of_ms,
expires_ms (UTC milisaniye), count ve tekil büyük harfli kodların symbols
dizisidir. Aynı dizinde geçici dosyayı tamamen yazıp atomik olarak değiştirin.
Listeyi oluşturan adaptör kapsamı ve referans tarihini sağlayıcıya göre
doğrulamalıdır. Sayım tek başına tüm BIST kapsamını kanıtlamaz.
Geçersiz veya süresi bitmiş dosya taramayı durdurur. Dosya kullanılmazsa
BIST_SYMBOLS manuel listesinin eksiksiz olduğu varsayılmaz.

server.run_adapter yerel Python bağlantı sınırıdır. Sağlayıcı adaptörünün
connect, subscribe, read, close metotları süre sınırlı olmalıdır. read çıktısı
yerel ardışık sıra numarası ve (iç yol, normalleştirilmiş kayıt) çiftidir.
Bu, Matriks mesaj formatı değildir. Resmî şemaya göre sıralama kaybını tespit
etmek, kopmada hata yükseltmek, yeni anlık görüntü istemek, seans saatlerini
ve tam fiyat adımlarını doğrulamak adaptörün sorumluluğudur. Toplu abonelik
sınırı sözleşmedeki değerden alınır. Bağlantı kopunca anlık veriler silinir.
Yeniden deneme aralığı 1 ile 60 saniye arasında artar. Canlı sağlayıcıyı
doğrulayan bir uygulama henüz yoktur. verify için sabit doğru döndürmeyin.

## Firebase

Android paket adı com.kisiselborsa.asistani olan Firebase uygulamasını kaydedin.
FCM HTTP v1 hizmetini etkinleştirin. Android istemci anahtarını uygulamanın
paket ve imza sertifikasıyla kısıtlayın. Sunucu hizmet kimliğine yalnız gönderim
için gereken izni verin. Uygulama varsayılan kimlik bilgileri (ADC) tercih
edilir. Dosya gerekiyorsa /etc/bist altında yalnız bildirim işçisinin okuyacağı
dosyaya GOOGLE_APPLICATION_CREDENTIALS ile başvurun. Özel anahtarı APK'ya
veya gateway.env içine koymayın.

* gateway.env için FCM_PROJECT_ID, FCM_APP_ID, FCM_SENDER_ID, FCM_ANDROID_KEY,
  FCM_DEVICE_FILE=/var/lib/bist/device.token ve diğer anahtarlardan farklı
  en az 32 rastgele karakterden oluşan PAIR_TOKEN tanımlayın.
* notify.env için PUSH_CHANNEL=fcm, FCM_PROJECT_ID ve aynı FCM_DEVICE_FILE
  ve POSITION_DB yollarını tanımlayın. Bir pozisyon veritabanında tek işçi
  çalıştırın. Telegram alternatifi için ana kılavuzu kullanın.
* Sunucuyu yeniden başlatın. Telefonda bildirim iznini verin ve eşleştirme
  ekranında kendi HTTPS adresinizi ve PAIR_TOKEN değerini kullanın. Eşleştirme
  bu sunucudaki tek cihaz kaydını değiştirir. Android yapılandırması ve kayıt
  belirteci cihazın özel uygulama alanında saklanır. Eşleştirme anahtarı saklanmaz.
  İşlemden sonra PAIR_TOKEN değerini sunucudan kaldırıp ağ geçidini yeniden
  başlatın. Cihaz belirteci değişirse geçici yeni anahtarla tekrar eşleştirin.
* systemctl enable --now bist-notify.service komutuyla işçiyi etkinleştirin.
  Android bildirim izni, Google Play hizmetleri ve arka plan kısıtlamalarını
  kontrol edin. İşçi FCM kabul yanıtını kaydeder. Bu yanıt cihaz teslim
  makbuzu değildir. Gönderim ve kayıt arasında çökme olursa tekrar gönderilebilir.
  FCM iletisi 15 saniye ömürlüdür. Güncellenmeyen yakın stop uyarısı 3 saniye,
  diğer terminal kayıtları 60 saniye sonra gönderimden düşer.

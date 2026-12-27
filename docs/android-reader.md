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

# Android imza sürekliliği

Push ve PR derlemelerinde debug APK dağıtılmaz. Çalıştırıcıda üretilen geçici imzalar güncelleme kimliği olarak kullanılamaz. Orijinal sertifikaya ait özel anahtar veya mevcut imzalama hizmeti gereklidir. İmza sertifikası özel anahtarın yerine geçmez. Google Play App Signing kullanılıyorsa aynı dağıtım kanalı üzerinden uyumlu imzayla güncelleyin.

Güvenilir depo yöneticisi, telefondan alınan eski APK için apksigner verify --print-certs ve aapt dump badging çıktılarından BIST_INSTALLED_CERT_SHA256, BIST_INSTALLED_VERSION_CODE ve BIST_INSTALLED_APP_ID değişkenlerini doğrulayıp tanımlar. Özel anahtar malzemesi yalnız güvenli imzalama ortamında tutulmalıdır. Bu iş akışında kullanılan GitHub Actions sırları BIST_ANDROID_KEYSTORE_B64, BIST_ANDROID_STORE_PASSWORD, BIST_ANDROID_KEY_PASSWORD ve BIST_ANDROID_KEY_ALIAS adlarını taşır. Bunlar koda, rapora veya sohbet mesajına konmaz.

Yalnız develop/bist-intelligence dalındaki denetlenmiş kod için elle başlatılan publish_verified çalıştırması imzalı paketi yayımlar. Keystore yoksa, tek sertifika doğrulanamazsa, uygulama kimliği farklıysa veya sürüm kodu daha büyük değilse yayın durur. Eski anahtar bulunamadığında yeni bir anahtarı uyumlu saymayın. Ayrı, boş geçiş uygulaması -PbistMigration=true ile derlenebilir. Normal güncellemeden farklı paket adına sahiptir.

## 1.7 ayrı sürümü

com.kisiselborsa.asistani.migration için paket imzalama anahtarı kaynak ağacı dışındadır. GitHub çalıştırıcısı bu anahtarı almaz. Dağıtım adayı ayrı ortamda imzalanır. Actions, deploy/migration.sha256 dosyasındaki açık sertifika özetini ve deploy/verify_migration.py ile APK v2, paket, sürüm ve hizalamayı sınar. Önceki kimliğin isteğe bağlı elle imzalama yolu ayrıdır. Yeni sürümler için bu anahtarın güvenli, uzun süreli saklanması zorunludur. Özel anahtar ve parola teslimat arşivine girmez.

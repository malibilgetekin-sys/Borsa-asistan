# BIST Asistanı • kurulu APK’yı okuma

Bu paket APK yüklemez. Sunucuyla bağlantı kurmaz, telefondaki uygulamayı kaldırmaz ve ayarlarını değiştirmez.

Önceden kurduğunuz orijinal APK elinizdeyse yalnız o dosyayı paylaşmanız yeterli. Yoksa bilgisayarda Python 3.9+ ve [Android SDK Platform Tools](https://developer.android.com/tools/releases/platform-tools) gerekir. ADB bilgisayarın komut arama yolunda bulunmalı. Kendi telefonunuzda USB hata ayıklamayı geçici olarak açın ve yalnız kendi bilgisayarınıza yetki verin. Birden çok cihaz bağlamayın.

1. ZIP'i bulutla eşitlenmeyen yerel bir klasöre çıkarın.
2. Windows'ta Python başlatıcısı yüklüyse APK-AL.cmd dosyasını açın. Linux veya macOS'ta bu klasörde python3 phone_export.py çalıştırın.
3. Oluşan BIST-kurulu-base.apk yalnız kurulu uygulamanın paketidir. Portföy ve uygulama ayarları okunmaz. Karşılaştırma için yalnız APK gerekir. Karşılaştırma bitince USB hata ayıklamayı kapatın. Kurulu APK içinde gizli bilgilerin elle gömüldüğünü biliyorsanız APK paylaşmayın.
4. Alternatif olarak Android SDK Build Tools kuruluysa apk_check.py içindeki inspect işlevi APK'nın sertifika SHA-256 ve sürüm kodunu denetler. Bu bilgiler tek başına imza oluşturmaz.

## Yalnız anahtara ulaşılamazsa isteğe bağlı portföy yedeği

Kendi cihazınızdaki uygulama debug olarak derlenmişse ve Android izin veriyorsa python3 phone_export.py --portfoy komutu yalnız hisse kodlarını, lotları, maliyetleri ve kayıtlı komisyon oranlarını yerel JSON dosyasına kopyalar. Windows'ta python3 yerine py -3 kullanılabilir. Bu seçenek varsayılan olarak çalışmaz. Dosya şifresizdir. Özel ve şifreli bir yerel diskte saklayın. JSON dosyasını, şifreleri, anahtarı, keystore dosyasını veya tokenları paylaşmayın. Erişim reddedilirse durun. Uygulamayı silmeyin veya sıfırlamayın.

Ayrı geçiş sürümü yalnız boş hedefe aktarım için tasarlandı. Aynı uygulama kimliğini kullanan bir güncelleme değildir. Eski uygulama yerinde kalır. Eski fiyatlar, bildirim kayıtları ve erişim anahtarları taşınmaz. Bildirimler için yeniden eşleştirme gerekir. Bu pakette kurulum APK'sı yoktur. Telefon üzerindeki aktarım henüz sınanmadı.

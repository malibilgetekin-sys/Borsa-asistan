# ForInvest testi ve Google Play inceleme hazırlığı

17ae0c5 içindeki GitHub APK'sı için Play Protect engeli bildirildi. Aynı kurulumu tekrarlamayın. Aşağıdaki açıklamalar geliştirici incelemesi içindir. Play onayı, yükleme veya cihaz testi yapılmadı.

## Google Play Protect incelemesine sunulacak bilgiler

- Paket com.kisiselborsa.asistani.migration, engellenen sürüm kodu 17
- Engellenen APK SHA-256 dbe75231d81888422ab5ec1d54139f06b056901eb308bfb0c0f9c6011239af7a
- Sertifika SHA-256 f44f2cecc7024db97dcec059c89306cb222a18be62f1081f87d7b1ed01428329
- [İnceleme başvurusu](https://support.google.com/googleplay/android-developer/contact/protectappeals)

İnceleme metni taslağı

Android 16 üzerinde tarayıcıdan indirilen kişisel BIST uygulamamızda hassas verilere erişim uyarısı alındı. Sınıflandırmanın ve gerekli düzeltmelerin incelenmesini rica ediyoruz. Uygulama engelli kullanıcılar için bir erişilebilirlik aracı değildir. İsteğe bağlı cihaz testi, foreks.android uygulamasında kullanıcı tarafından açılan hisse detaylarındaki görünür metinleri Android AccessibilityService ile yerel olarak işler. Fiyat, hacim, kademe ve kurum satırları cihazdaki geçici raporda gösterilir. Rapor sunucuya, Gemini'ye veya üçüncü taraflara gönderilmez. Test 60 saniye ile sınırlıdır. Operatör iki sembolü seçer ve ayrı onay verirse belirli liste koşullarında ikinci sembole tek ACTION_CLICK denenir. Emir gönderilmez. Kimlik bilgisi girilmez. Portföy özellikleri bu hizmet olmadan kullanılabilir.

## Google Play dahili test hazırlığı

distribution/BIST-ForInvest-Play-Test.aab sürüm kodu 18. Telefona kurulmaz. Açıklama ve onay metni güncellendi. Hizmet ve tıklama açıkça beyan edilmelidir. Kişisel hesapla ilgili erişim bilgilerini, hassas ekran görüntülerini veya özel anahtarı paylaşmayın.

1. Yetkili mevcut Play Console hesabında aynı paket kaydını ve imzalama sertifikasını kontrol edin. İlk yayında mevcut anahtarın korunması için yalnız Play App Signing'in resmî anahtar aktarma sürecini kullanın. Farklı uygulama imzası seçmeyin. Yükleme sertifikası ve dağıtılan APK sertifikası farklı olabilir. Eski anahtar aktarımı ayrıca yetkilendirilmeden yapılmamalıdır.
2. Uygulama içeriğinde erişilebilirlik, finansal özellikler, kullanıcı verileri ve gizlilik açıklamalarını gerçek kullanımla eşleştirin. Yukarıdaki taslak yalnızca ekran okuyucu içindir. Gerekiyorsa izin ekranı, asistanın erişilebilirlik olmadan çalışması, testin başlatılması ve sonlandırılması için kişisel veri içermeyen gerçek cihaz videosu sağlayın. Sağlayıcı izinleri ve Google incelemesi doğrulanmadan cihaz testini başlatmayın.
3. [Dahili test](https://support.google.com/googleplay/android-developer/answer/9845334) kanalına AAB yükleyin. Yalnızca yetkili test hesabını ekleyin. Google izin verdiğinde Play katılım bağlantısını kullanın. İç uygulama paylaşımı farklı imza kullanabileceğinden bu akış için seçilmedi.
4. Kaldırılmış uygulamanın yerel verileri otomatik dönmeyebilir. Boş portföyde Şifreli yedekten geri yükle menüsünden BIST-Portfoy.bist seçin. Parolayı yalnız uygulamaya girin. Önizleme sonrası lot, maliyet, işlem geçmişi, komisyon ve nakdi kontrol edin. Eşitlemeyi bundan sonra açın.

# BIST INTELLIGENCE — Bütünleşik geliştirme, denetim ve nihai kabul talimatı

## 1. Amaç
2.1 kaynak kodundan ilerle. Önceki tüm talimatları ve teslimat raporlarını bu belgeyle birlikte esas al; bunu kalıcı ana gereksinim ve kabul belgesi olarak depoya kaydet. Amaç manuel hesaplayıcı değil, tüm BIST'i sürekli izleyen, portföyü bilen, otomatik analiz ve güncellenen öneriler üreten Türkçe kişisel yapay zekâ asistanıdır. Otomatik emir verme; son karar kullanıcıya aittir. Yeni talimat beklemeden tüm uygulanabilir eksikleri araştır, düzelt ve test et. Ara sürüm kurdurma.

## 2. Mevcut sistemi koru
Gerçek Android 16 cihazda 1.7, Ubuntu sunucuda 1.6 kurulu. Paket kimliği `com.kisiselborsa.asistani.migration`, imza, portföy, lot, maliyet, komisyon, işlem geçmişi, ayarlar, şifreli yedekler, Firebase yapılandırması, ForInvest OAuth ve 22 MCP aracının yetkili kapsamı, KAP köprüsü, finansal/takas/tarihsel arşivler, dört zamanlayıcı ve bist-gateway, bist-notify, bist-engine, bist-api servisleri korunsun. Doğrudan yükseltme ve geri dönüşü test et. Mevcut uygulamayı sildirme; gerçek sunucuya yetkisiz müdahale etme.

## 3. Zorunlu hisse doğrulaması
MainActivity.java addItem(), Journal.java, PortfolioTransfer.java, cost_cycle.py ve tüm giriş noktalarını denetle. Sembol biçimi değil, güncel doğrulanmış resmî BIST pay kataloğunda üyelik ve işlem durumu kontrol edilsin. Katalogda olmayan ABCD, ZZZZZ, 12345 gibi test sembollerini reddet; “BIST'te böyle bir hisse bulunamadı” göster ve portföyü değiştirme. Küçük harfi normalize et, arama/otomatik tamamlama ve şirket unvanı göster. Yanlış kodu başka hisseye dönüştürme. Yeni halka arz, resmî kod değişikliği, işlemden çıkarılma ve geçici durdurmayı ayır. Katalog yoksa yeni doğrulanmamış kaydı reddet ve doğrulama yapılamadığını bildir. Tarihsel kayıtları silme; mevcut doğrulanmamış kayıtları canlı önerilerden ayır. Android, işlem kaydı, aktarım, eşitleme, API, alarm ve analizde ortak doğrulama uygula. THYOL/TEHOL ve SARA/SARAE eşdeğerliğini resmî kanıt olmadan kabul etme. 576 sayısını kalıcı evren sınırı yapma.

## 4. Gerçek zamanlı veri
Tüm BIST, gecikmesiz fiyat ve hacim, iki tarafta eşit sayıda gerçek 10, 15, 20 veya 25 kademe (fiyat ve miktar), canlı AKDE/AKD, kurum alış/satış/net, takas, gerçekleşen işlemler, emir defteri değişimleri, sağlayıcı destekliyorsa emir ekleme/iptal/miktar değişimi, tarihsel dakika/saat/gün, KAP, haber, finansal tablo, endeks ve sektör verileri zorunlu. Matriks PD2+ veya eşdeğer lisanslı sağlayıcıyı resmî protokole göre entegre et; REST/MQTT/WebSocket/JWT/Protobuf yalnızca belgelenen şekilde. ForInvest verilerini karar motorunda kullan, gerçek kapsam ve gecikmeyi doğrula. Bekleyen 36 metadata kaydını tahminsiz tamamla. Yahoo kapanışını canlı gösterme.

## 5. Veri doğruluğu
Kaynak, sembol, zaman, güncellik, lisans ve doğrulama durumunu sakla. Eski/eksik veri, yanlış sembol, tekrar, sıra numarası, bağlantı/abonelik kaybı, sağlayıcı çelişkisi, eksik kurum, negatif miktar, seans dışı fiyat ve yanlış fiyat adımını denetle. Otomatik yeniden bağlan ve gerekirse defteri yeniden oluştur. Güvenilir veri yoksa önerileri iptal et ve bildir. Canlı, gecikmeli, tarihsel ve sentetik verileri ayır.

## 6. Teknik analiz
RSI, MACD, hareketli ortalamalar, trend yönü/gücü, destek/direnç, ATR/volatilite, hacim, VWAP, fiyat-hacim uyumsuzluğu, kırılım/sahte kırılım, alış-satış baskısı, likidite/makas, kurum ve emir defteri dengesi, endeks/sektöre göre güç. Tek göstergeye dayanma. Gün içi trade, kısa/orta vade ve trend takibini ayır. Komisyon, fiyat kayması, gerçekleşmeme riski, tavan/taban, devre kesici, tek fiyat, açılış/kapanış ve özel kısıtları hesaba kat.

## 7. Aktif portföy
Portföy öncelikli; her hisse için güncel durum, al/sat/bekle fikri, risk, dinamik stop, hedef, kâr alma, yeniden alış, trend değişimi, maliyet düşürme ve lot artırma fırsatı, gerekçe ve geçerlilik koşulu üret. Örnek mesajlar: “Satış baskısı arttı, stop güncellendi”, “13,38 üzerinde tutunma olumlu”, “Alımlar güçlendi, satış fikri iptal edildi”. Örnek fiyatları sabitleme. Telefon açılmadan sunucu analiz etsin.

## 8. Dinamik stop
Fiyat, hacim, trend, defter ve kurum verisine göre güncelle. Varsayılan 3 gerçek fiyat kademesi önceden uyar; 3–6 ayarlanabilir. Resmî fiyat adımlarını kullan, yüzdeyle karıştırma. Eski/yeni stop ve gerekçeyi kaydet; stop altına sıçramada kritik alarm. Stop gerçekleşme garantisi değildir. Gerekçesiz gevşetme ve tekrar alarmı engelle. Hedef/kâr alma da dinamik olsun.

## 9. Otomatik maliyet düşürme ve lot artırma
Manuel hesaplayıcıyla sınırlama. Otomatik satış ve geri alış bölgeleri, satılacak/alınacak lot, ek sermayeli/sermayesiz senaryo, ayrı komisyonlar, kayma, net nakit, yeni lot, lot farkı, muhasebesel ortalama maliyet, gerçekleşmiş kâr/zarar, efektif maliyet, net avantaj ve risk hesapla. Örneğin 9,20 satış–8,90 geri alış yalnızca örnektir. Kullanıcıdan sürekli fiyat/lot isteme. Geri alış kaçırma riskini değerlendir. Öneriyi gerçekleşmiş işlem sayma; kullanıcı doğrulaması ve kısmi gerçekleşme üzerinden güncelle. Koşul değişince iptal/güncelle; fırsat yoksa bekle. Manuel hesaplayıcı yardımcı kalabilir.

## 10. Portföy dışı fırsat
Tüm güncel BIST evrenini tara. Kod/unvan, alış bölgesi, hedef, stop, risk/getiri, pozisyon büyüklüğü, maliyet, gerekçe, veri zamanı, geçerlilik ve risk göster. Kalite/risk sıralaması, nakit, yoğunlaşma ve sektör riski. Geçersizleşen fırsatı bildir; zorla sinyal üretme.

## 11. Gerçek Türkçe üretken AI
Kural motoru tek başına yeterli değil. Doğal Türkçe sohbet: fırsatlar, portföy riski, stop değişimi, satış bekletme, maliyet/lot, kurum/hacim ve geçmiş öneri başarısı. Portföy, nakit, maliyet, geçmiş ve güncel veri bağlamını kullan. explain.py kanıt seçme sınırını geliştir. Başarısız Qwen3 0.6B'yi etkinleştirme; daha güçlü Türkçe modelleri güvenilir kaynaklardan karşılaştır, kapasite ölçmeden kurma. RAM/CPU/disk/yanıt/doğruluk raporla. Model veri uydurmasın; hesaplar deterministik motorlardan gelsin. Model yokken temel motor sürsün. Onaysız ücretli API yok.

## 12. Hafıza ve başarı
256 kayıt sınırını uzun dönem ihtiyacına göre geliştir. Al/sat/bekle, stop/hedef, maliyet senaryosu, iptal, gerekçe, o anki veri, sonraki hareket ve doğrulanmış işlemleri kalıcı sakla. Farklı zaman aralıklarında başarı/başarısızlık ölç. Gelecek veri sızıntısı, hayatta kalma yanlılığı, komisyon, kayma ve gerçekleşme koşullarını denetle. Teorik başarıyı gerçek getiriden ayır.

## 13. Muhasebe
Portföy ekle/düzenle/sil, alış/satış; toplam değer/maliyet/nakit, lot, ortalama, günlük ve gerçekleşmiş/gerçekleşmemiş net kâr/zarar, başabaş, yüzde getiri, günlük/haftalık/aylık/toplam performans, para akışından arındırılmış getiri, temettü/nakit hareketi. Ayrı alış/satış komisyonu varsayılan %0,09, değiştirilebilir; 0.09, 0,09, 0.0900 aynı oran. Ondalık hassasiyet ve yuvarlama; mükerrer/geçersiz işlem ve yetkisiz negatif bakiye engeli. Geçmişi sessiz değiştirme. Telefon kapalıyken otomatik tarihsel değerleme; portföy ve işlem CSV dışa aktarımı.

## 14. Sermaye işlemleri ve finansal analiz
Bedelli/bedelsiz, bölünme/ters bölünme, temettü, birleşme, kesirli hak, çoklu dönüşüm ve sembol değişimi. Resmî veri veya kullanıcı onaylı ekstre olmadan uygulama. F/K, PD/DD, FD/FAVÖK, borç, nakit akışı, kârlılık, büyüme, dönem kıyasları, enflasyon muhasebesi, sektör medyanları; banka/sigorta/holding/sanayiye özgü ölçütler. KAP/haber bağlamsal etki, kaynak/zaman/doğrulama, tekrar engeli. Vergiyi tahminle sabitleme.

## 15. Kesintisiz 7/24
Telefon bağımsız sunucu; 8 saat sınırı yok. Yeniden başlatmada portföy/nakit, stop/hedef, öneri, satış-geri alış senaryosu, geçmiş, bekleyen bildirim ve özel alarmları kurtar. Seans öncesi/içi/sonrası özet; resmî takvim, tatil, yarım gün ve özel durumlar. Piyasa kapalıyken eski veri canlı değil. Telefon açılınca hâlâ geçerli bildirimleri teslim et.

## 16. Bildirimler
Gerçek Firebase push; arka plan, kilitli/ekran kapalı cihaz testi. Al/sat/bekle, erken/kritik stop, stop değişimi, hedef/kâr alma, yeniden alış, maliyet/lot, dış fırsat, hacim, kurum, KAP/haber, iptal, veri kesintisi, arıza, seans özeti ve özel fiyat alarmı. Türkçe kısa mesajda hisse/fiyat/gerekçe/risk/veri zamanı; dokununca ilgili ekran. Kritik öncelik, tekrar ve süresi geçmiş mesaj engeli, token yenileme, eşleştirme ve yeniden deneme. Yerel kuyruk gerçek teslim değildir.

## 17. Eşitleme ve yedek
Şifreli otomatik çift yönlü Android-sunucu eşitleme; manuel gönderim zorunlu değil. Otomatik yerel ve şifreli sunucu yedeği, parolalı aktarım, geri yükleme, sürüm geçmişi, tekrar engeli, çakışma tespiti, uyumlu değişiklik birleştirme, aynı hisse karmaşık çakışmasında kullanıcı kontrollü uzlaştırma. Tahminle birleştirme yok. Android arka plan sınırlarını dikkate al; veri kaybı senaryolarını test et.

## 18. Android arayüzü
Sade, hızlı, Türkçe. Ana ekranda değer/net kâr-zarar/nakit/risk/stop/öneri/maliyet fırsatı/dış fırsat/bağlantı. Hisse ayrıntısında 10/15/20/25 çift taraflı kademe kademe, kurum, hacim, grafik, teknik ve finansal analiz. Ayrı AI sohbeti, öneri geçmişi ve performans grafikleri. Kolay arama, işlem, alarm ve komisyon ayarı. Gereksiz manuel giriş yok. Çalışmayan özelliği çalışıyor gösterme; canlı/gecikmeli/çevrimdışı/doğrulanmamış durumları ayır.

## 19. Güvenlik ve sağlık
HTTPS, kimlik doğrulama, yetkilendirme, erişim sınırı. OAuth/Firebase/SSH/imza sırlarını kod/APK/açık loga koyma. Bağımsız şifreli kalıcı imza yedeği. Otomatik sağlık kontrolü: dört servis, zamanlayıcılar, OAuth, KAP, Matriks, motor, model, Firebase, DB, CPU/RAM/disk, veri güncelliği, kuyruk, sertifika/token. Ana sunucu tamamen durursa bağımsız ikinci ortamdan alarm. Kurulmamış gözlemciyi aktif gösterme; model_connected ve provider_verified gerçek durumu yansıtsın.

## 20. Performans ve dayanıklılık
1.9/2.0/2.1'i aynı donanım/veri/yük/süre ile karşılaştır; 2.1 gecikme darboğazlarını gider. Tüm BIST 10/15/20/25 çift taraflı kademe eşzamanlı yük, portföy kritik stop önceliği. Ortalama/en kötü/p95/p99 tarama, veri işleme ve bildirim gecikmesi, CPU/RAM/disk, sızıntı, bağlantı, veri kaybı, kuyruk ölç. Gerçek en az 24 saat testi; hızlandırılmış testi gerçek sayma. Gerçek kapasite ölçülmeden garanti verme.

## 21. 2.1 açıkları
Sekiz açığı ayrı kapat: aynı hisse karmaşık çakışma uzlaştırma; telefon kapalı tarihsel değerleme; kesirli/çoklu sermaye işlemleri; uzun vadeli başarı ve grafik; tüm veri türlerinde çapraz doğrulama; haber bağlamı ve tüm sektörler; yoğun yük gecikmesi; gerçek 24+ saat dayanıklılık. Ayrıca geçersiz sembol, gerçek üretken model, uzun hafıza ve önceki kısmi işlevleri denetle. Listeyle sınırlı kalma.

## 22. Uçtan uca kabul testleri
Geçerli/geçersiz hisse; aktarım/API reddi; yanlış kod dönüşümü engeli; katalog yokluğu; komisyon, lot/nakit/maliyet/kâr; otomatik satış-geri alış; ek sermayeli/sermayesiz lot artışı; satış sonrası güçlenme; kısmi gerçekleşme; 3 kademe erken alarm; dinamik stop ve stop altına sıçrama; dış fırsat/iptal; özel alarm; tüm BIST; 10/15/20/25 çift taraflı kademe; AKDE/AKD/hacim; finansal/takas verisinin karar etkisi; veri kesintisi/eski sinyal iptali; sağlayıcı çelişkisi; yeniden başlatma/kurtarma; telefon kapalı takip; gerçek Firebase; otomatik eşitleme/çakışma; şifreli yedek/geri yükleme; Android 1.7 ve Ubuntu 1.6 doğrudan geçiş; hatalı güncellemede geri dönüş; yetkisiz API; AI veri uydurmama ve Türkçe model kabulü; uzun dayanıklılık. Olumsuz ve sınır senaryoları dahil. Gerçek cihaz/sunucu/lisans gerektiren testleri ayır. Testleri geçsin diye daraltma.

## 23. Kurulum
Codex'in yapabileceği işi kullanıcıya yaptırma. Yetkili erişimde kapasite/bağımlılık, yedek, güncelleme, servis, OAuth, Firebase, sağlayıcı, sağlık ve geri dönüşü otomatikleştir. Yetkisiz erişim veya kısıt aşma yok. Erişim yoksa tek güvenli komut bloğu hazırla. Önce salt okunur gerçek durum kontrolü. Ara komut, ara APK veya dosya adı değiştirme yok.

## 24. Bağımsız denetim
Kaynak, Android, API, motor, DB, servis, zamanlayıcı, güvenlik, test ve kurulum dosyalarını ayrı aşamada denetle. Her gereksinim için numara, istek, dosya/fonksiyon, durum, test adı/sonucu, gerçek/emülatör/sentetik ayrımı, kalan hata ve dış bağımlılık tablosu. Buton veya taklit altyapı tamamlanma değildir. Uygulanabilir hataları düzelt, ilgili ve tüm regresyon testlerini yeniden çalıştır.

## 25. Teslimat ve durma koşulu
Dış erişimsiz yapılabilecek zorunlu işleri bitirmeden nihai teslim deme. Ortam/süre/kullanım sınırı varsa ilerlemeyi kaydet ve aynı belgeden devam et. İmzalı APK, BIST-Android-APK.zip, BIST-Server-576.zip, güncel kaynak ve GitHub Actions'ın beklediği doğru adlı kaynak ZIP, BIST-Test-Sonuclari.zip, bağımsız izleme paketi, bütünleşik ZIP, denetim/test raporu, SHA-256, değişiklik listesi, telefon kullanım, sunucu kurulum/geri dönüş, Matriks/ForInvest entegrasyon ve model kabul kılavuzları hazırla. Dosya adı değiştirtme. develop/bist-intelligence dalı; main korunsun. Bütünlük doğrula. Durumları ayır: tamamlandı ve doğrulandı, kontrollü test, sentetik test, kısmi, başarısız, dış erişim bekliyor. Matriks lisansı, SSH, Firebase, model erişimi, resmî katalog ve güvenli bağımsız depolama gibi dış engelleri yazılım eksiklerinden ayır. Yalnız zorunlu kullanıcı işlemlerini en sonda tek listede ver. Otomatik emir, onaysız ücretli hizmet ve mevcut portföy/sunucuya zarar yok.

**Yeni talimat beklemeden tüm uygulanabilir eksikleri araştır, düzelt, test et ve tek bütünleşik teslimat hazırla. Amaç yeni sürüm numarası değil, doğrulanmış çalışan sistemdir.**

### Kalıcı kabul eki · Aracı kurum davranışı

BofA dahil kurumları sabit bir listeyle sınırlamadan yüksek hacimli kurumları belirle. Net alış ve satış, işlem yoğunluğu, belgeye dayalı alış maliyeti tahmini, yön değişimi, tekrarlar, korelasyon ve sonraki fiyat hareketlerini izle. Şifreli geçmişten zaman sıralı öğren, öngörü doğruluğunu ölç. Portföy, fırsat tarama, dinamik stop, maliyet senaryoları ve erken uyarılar kurum kanıtını kullansın. Toplam aktif akışı kurum dağılımı sayma. Eksik veriyi tamamlama. Düzenli işlemi kesin robot faaliyeti olarak tanımlama. Uygulama ve kabul sınırları KURUM-ANALIZI.md içindedir.

### Gemini 3.1 Flash-Lite geliştirme kabulü

Finansal doğruluk koşulları ve üç saniyelik üst sınır korunur. Zaman aşımında model çıktısı kullanılmaz. Doğrulanmış yerel motor güvenli çalışıp bağımsız stop ve erken uyarılar devam ediyorsa sistem kabulü sağlanır. Bu durum Gemini başarısı sayılmaz. Hatalı finansal yanıt kabul edilmez. 2ce1d75 itibarıyla kayıtlı 27/28, ayrı tekrar ve zaman aşımı izolasyonu bu geliştirme kabulünün dayanağıdır. İzin yalnızca kontrollü sentetik geliştirme ortamını kapsar.

### Kalıcı kabul eki · Otonom Android birincil veri kaynağı (7daa81c sonrası)

Önceki gereksinimler ve kabul koşulları korunur. Hedef birincil kaynak, kullanıcının telefonundan bağımsız Ubuntu üzerinde çalışan, sağlayıcının izin verdiği oturum açma ve ekran geçişlerini otomatik gerçekleştiren Android sistemidir. Mevcut prototipi koru. Gerçek BIST uygulamasını ücretsiz erişim veya izinli denemeyle doğrula. Ubuntu sanallaştırmasını, donanım hızlandırmasını, bağlantıyı ve kapasiteyi ölç, darboğazları gider.

Güncel BIST evreninde canlı fiyat, hacim, çift taraflı 10/15/20/25 kademe, AKD, AKDE ve gerçekleşen işlemleri otomatik oku. Portföye ve kritik stoplara öncelik ver. Gerçek doğruluğu, tarama hızını, tekrar ziyaret süresini ve telefona ulaşan alarmın gecikmesini ölç. Sıralı tarama eş zamanlı takip sayılmaz. Doğrulanmış kayıtları mevcut Gemini paylaşım sınırlarıyla, kurum öğrenmesi, dinamik stop, erken uyarı, maliyet düşürme, lot artırma ve fırsat motorlarıyla bütünleştir. Kesintisiz çalışmayı ve kilitli gerçek telefona bildirimi doğrula.

Kısıtlamaları aşma. Portföyü, geçmişi ve çalışan sistemi koru. Otomatik emir veya onaysız masraf yok. Gereksiz araştırma, test tekrarı, yeni özellik veya ara sürüm yok. Yetki dahilindeki işleri tamamla, zorunlu kullanıcı işlemlerini tek listede bildir. Gerçek kabul sağlanınca nihai APK ve sunucu paketini hazırla.

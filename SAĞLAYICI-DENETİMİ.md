# Veri erişimi ve model kabulü

Matriks Analist belgelerine, VakıfBank ve Vakıf Yatırım sayfalarına bu ortamdan erişilemedi. Ağ geçidi HTTP 403 verdi. Bu sonuç banka API’sinin bulunmadığını göstermez. Güncel fiyat veya abonelik kapsamı doğrulanmadı.

| Yöntem | Maliyet | Gecikme ve doğruluk | Kapsam |
|---|---|---|---|
| [Matriks Analist](https://analistdocs.matriksdata.com/) | Yazılı teklif gerekli | Gerçek akış ölçülmedi | Tüm paylar, 25+25, hacim, AKDE ve AKD için ayrı veri ve sunucuda gösterimsiz kullanım yetkisi teyit edilmeli |
| [TradeOnline](https://www.vakifbank.com.tr/) | Veri aktarımı ve koşulları belirsiz | Ölçüm yok | [Vakıf Yatırım](https://www.vakifyatirim.com.tr/) resmî API veya izinli dışa aktarım sağlamadan bağlantı kurulmadı |
| Yerel Tesseract | Bulut çağrısı yok | Tek sentetik satır yaklaşık 184 ms, 25 satır reddedildi | Yalnız görünen miktar ve fiyat çiftleri. Kümülatif hacim, gerçekleşen işlemler veya kurum kimliği çıkarılamaz |

Sunucu için backend/server.py main(decoder) yalnız kurulum yöneticisinin sağladığı salt okunur çözücüyle kullanılabilir. Bu iç Python arayüzüdür. BIST_SHARE_CATALOG, BIST_SHARE_SHA256, BIST_FEED_SOURCE, BIST_SUBSCRIPTION_LIMIT ve BIST_SUBSCRIPTION_BATCH doğrulanmış olmalıdır. Sağlayıcının oturum açma, token yenileme, sıra kaybında tam görüntü, protobuf alanları, erişim izinleri ve sınırlı okuma süresi çözücüde doğrulanmalıdır. Limit yetmezse kısmi evreni tam göstermez. Aktif resmî çözücü yok.

OCR deneyi yalnız izinli, kırpılmış PNG ile yerelde çalışır. Soldan sağa alış lotu, alış fiyatı, satış fiyatı, satış lotu bekler. Kimlik veya hesap içeren görüntü kullanmayın. Korunan ekranlara erişim, arka planda yakalama veya görsel bulut servisi yok. Görsel model aynı eksik kareden kayıp emirleri doğrulayamaz. Sonuçlar sinyal motoruna gönderilmez. Sentetik deneyi tekrarlamak için Pillow ve Tesseract bulunan ortamda OMP_THREAD_LIMIT=1 python3 deploy/ocr_benchmark.py çalıştırılır.

Yerel model deneyi deploy/model_accept.py ile yalnız açıkça belirtilen, önceden kurulmuş Ollama etiketlerinde çalışır. Model indirmez. Altı Türkçe kanıt seçimi deneyi tam üretken dil kabulü sağlamaz. BIST_LOCAL_OLLAMA tam adı ve BIST_MODEL_SHA256 yerel model özeti eşleşmeden uygulama model yanıtı kullanmaz. Küçük başarısız model devre dışıdır. Model bulunmadığı için kaynak tüketimi ve Türkçe doğruluğu ölçülmedi.

## Değişken derinlik ve erişim denetimi

BIST_DEPTH sunucu başlangıcında 10, 15, 20 veya 25 olabilir. Eski kurulumlarda varsayılan 25 korunur. Seçilen sayı her iki tarafta eksiksiz gelmelidir. Daha kısa akışa kendiliğinden geçilmez. Telefon daha küçük bir görünüm seçebilir. Sunucudan fazla kademe isteyen görünüm eksikliği bildirir. Telefon ayarı sağlayıcı aboneliğini değiştirmez.

Portföy derinliği ekranı yalnız açıkken kendi HTTPS ağ geçidindeki hisseler arasında dönüş yapar. Yanıttan sonra beş saniye bekler. Tek istek sıralı çalışır. Kapatma veya arka plana geçiş döngüyü geçersiz kılar. Bu yöntem sağlayıcı ekranlarını kontrol etmez. İzinli Android görüntü yakalama için MediaProjection oturumu, foreground service ve kullanıcı izni gerekir. FLAG_SECURE koruması aşılmaz. Üçüncü taraf ekranlarında işlem düğmelerine otomatik dokunulmaz.

### ForInvest

Kodun mcp.forinvest.com/mcp için bildirdiği MCP sürümü 2025-03-26. Client.inventory yalnız tools/list sayfalarını okur, reklamı yapılan araçları çağırmaz. Sayısal şema kısıtlarını listeler. 32 sayfa ve araç başına 256 alan yerel güvenlik sınırlarıdır. Gerçek hesapta çalıştırılmadı. Şema sınırı dakikalık kota veya veri lisansı göstermez.

| Araç | İstemcinin gönderdiği parametreler |
|---|---|
| news | general, KAP ve isteğe bağlı FRKS, last 50 |
| financialStatements | all, bir kod, limit 1 |
| brokerActivity | last 20, Amount, limit 10, bir kod |

FI_BATCH varsayılan 5, doğrudan istemci üst sınırı 576. Bekleme varsayılan 120 saniye, alt sınır 30 saniye. Yanıt üst sınırı 8 MiB ve bağlantı zaman aşımı 30 saniye. Varsayılan doğrudan mod her çevrimde 11 veya FRKS ile 12 araç çağrısı yapabilir. 576 sembolü bir kez gezmek en az 116 grup gerektirir. Bu yol anlık hacim, derinlik ve AKDE için doğrulanmış değildir. Gerçek zamanlayıcı ayarları ve hesap kotası bilinmiyor.

### Alternatifler

ForInvest, Matriks, Midas ve iDeal resmî bağlantıları bu ağdan doğrulanamadı. Her biri için sırasıyla izinli veri API’si, sağlayıcının desteklediği dışa aktarım ve kullanım izni verilmiş kırpılmış ekran görüntüsü değerlendirilebilir. Otomatik yakalama veya yeniden dağıtım izni varsayılmamalıdır. Görsel çıkarım sıra kaybını ve görünmeyen işlemleri telafi edemez.

Yerel Türkçe adayları arasında Qwen3 4B ve Gemma 3 4B çok dilli modeller, daha düşük kaynak için Qwen3 1.7B bulunuyor. Gemma görsel girdi deneyleri için ayrıca değerlendirilebilir. Ağırlıklar, lisans koşulları, üretim makinesi kapasitesi ve Türkçe kabulü doğrulanmadan seçim yapılmadı.

### Deneyler

deploy/load_test.py dört seçenekte 576 sentetik pay ve seçenek başına 18432 olayla geçti. deploy/ocr_benchmark.py testinde ikinci okuma ile 10, 15, 20 satır beklenen fiyat ve lotlarla eşleşti. 25 satır güven kontrolünden geçmedi. Bu deneme yerel Tesseract ve Pillow kullanır. Android cihaz OCR testi değildir.

## ForInvest fiyat ve aktif işlem özeti

Kullanıcının ChatGPT kanalında EFOR ve KTLEV ile başarılı denemesi sunucu OAuth kapsamını doğrulamaz. Geliştirme ortamında ForInvest MCP bağlantısı sağlanmadı. Sunucuya yükleme yapılmadı.

Önceki üç araçlık listeye marketData ve supplyDemandLastMinutes için salt okunur çağrı izni eklendi. backend/fi_export.py özel dışa aktarma işçisi varsayılan olarak yeni ağ çağrısı yapmaz. Mevcut market.json korunur. İsteğe bağlı research_raw/flow.json aynı özel dizinde result dizisi içerir. Ham yanıtları veya erişim bilgilerini ağ geçidine göndermeyin.

Gerçek araç sözleşmesi doğrulanınca yöneticinin özel dizininde flow-profile.json kullanılabilir. Aşağıdaki adlar uygulama ayarlarıdır. Sağlayıcı argümanları oldukları varsayılmamalıdır.

- symbols bir defada yetkilendirilmiş kodların listesi.
- Her araç adı altındaki symbol_argument gerçek araç şemasındaki sembol alanı, arguments diğer doğrulanmış parametreler.
- fields altındaki symbol, timestamp, buy, sell değerleri yanıtın gerçek sütun adları. unit yalnız LOT veya TRY, minutes doğrulanmış pencerenin uzunluğu. Bir sembol için tek satır, zaman dilimli ISO tarih ve negatif olmayan sayılar beklenir. Çoklu zaman dilimi satırları otomatik toplanmaz.
- marketData için mevcut Code, DateTime, Last ve TotalVolume izdüşümü korunur. Hacmin lot veya parasal değer olduğu doğrulanmadan birim atanmaz.

Yalnız özel işçide FI_PAIRED_READ=1 ve mevcut FI_TOKEN_FILE tanımlandığında her aktarımda araç keşfi ve en fazla iki veri çağrısı çalışır. Önceden kota, lisans, takvim ve maliyet teyidi gerekir. Yeni abonelik açılmaz. Hata halinde bu turdaki eşleşme kullanılamaz. HTTP 429 aynı turda tekrar denenmez. Dış zamanlayıcı Retry-After süresini gözetmelidir. OAuth yenileme mevcut yetkili servise aittir.

Yetkili /v1/status yanıtında research.flow_metrics altında istek süresi, istenen ve dönen adetler, eşleşme sayısı, varsa şema üst sınırı ve sayısal kota başlıkları bulunur. En eski kayıt yaşı ağ gecikmesi değildir. /v1/research/{kod} içindeki active_flow net değeri alış eksi satış, dengesizlik yüzdesi 100 × net / toplamdır. Toplam sıfırken oran tanımsızdır. Zaman farkı bir saniyeyi aşarsa birlikte yorumlanmaz. Bu özet emir defteri, AKDE, AKD, Matriks IQ veya gecikmesiz yayın kanıtı sağlamaz. Sinyal ve stop üretiminden ayrıdır.

### Kontrollü performans

deploy/fi_capacity.py ile yüz tekrarlı sentetik, bellekte eşleştirme testi. Ağ ve sunucu kotası ölçülmedi.

| Kod sayısı | Medyan ms | p95 ms |
|---:|---:|---:|
|2|0,0107|0,2258|
|10|0,0421|0,9350|
|50|0,2257|2,1710|
|100|0,5385|4,0805|
|576|5,8458|11,1734|

Model bağlantı göstergesi son 60 saniyede kurulu model özetiyle doğrulanmış bir kanıt seçimini ifade eder. Sürekli erişim garantisi vermez. Bildirim testi eski gönderim onayının güncellenen kritik alarmı silmemesini sınar. Gerçek Firebase teslimatı ve gerçek model yanıtı doğrulanmadı.

## TradeOnline ile ücretsiz izleme kararı

Önceki ağ erişimi bulgularına ek olarak aşağıdaki resmî mağaza kayıtlarına erişildi. Banka ve borsa web belgeleri ile mağaza ekran görselleri ağ geçidinde 403 verdi. Bu inceleme kişisel hesap yetkilerini veya ölçülmüş gecikmeyi doğrulamaz.

* [VakıfBank TradeOnline](https://play.google.com/store/apps/details?id=com.foreks.android.vakifbank&hl=tr&gl=TR) öncelikli görüntüleme kaynağıdır. Vakıf Yatırım Menkul Değerler A.Ş. açıklaması, hisse işlemlerine açık yatırım hesabıyla TradeOnline oturumu açan müşterilere ücretsiz anlık Karma Düzey 1 (Pay ve VİOP) ile tüm endeksleri bildiriyor. Sayfam üzerinden fiyat, alış/satış, hacim, derinlik, kademe analizi, takas ve kurum dağılımı ekranları ile fiyat/haber uyarıları tanıtılıyor. Ücretsiz hacmin gecikmesi, gerçekleşen işlemler, 10/15/20/25 çift taraflı derinlik, AKD ve canlı AKDE hakları ayrı ayrı doğrulanmalı. Kademe analizi emir defteri değildir. Bankanın fiyat alarmı dinamik stop yerine geçmez.
* [Vakıf Yatırım Mobil](https://play.google.com/store/apps/details?id=com.genex.mobil.vakifyatirim&hl=tr&gl=TR) kendi müşterilerine ücretsiz Karma Düzey 1 bildiriyor. Ayrı müşteri statüsü varsayılmamalı. [Midas](https://play.google.com/store/apps/details?id=com.getmidas.app&hl=tr&gl=TR) ücretsiz canlı takip bildiriyor. İki kaynakta da otomatik kullanım hakkı veya ek derinlik bu açıklamalarla kanıtlanmıyor. Yeni hesap veya paket önerilmiyor.
* ForInvest'e özel geliştirme duraklatıldı. OCR ve imzalı test paketi ca62542 kaydında korunuyor. Sunucu OAuth yetkileri mobil abonelikten bağımsız doğrulanmalı. Kurulu hizmetlerin durumu bu incelemede değiştirilmedi.

### Teknik sınırlar ve sonraki doğrulama

Android projeksiyon sürümünde manifest ve OcrActivity yalnız foreks.android kurulumunu denetliyor. Bu kontrol seçilen pencerenin kimliğini doğrulamaz. TradeOnline'ın paket adı com.foreks.android.vakifbank. Ortak ad parçası aynı ekran şemasını veya otomasyon iznini kanıtlamaz. Paket adını değiştirmek yeterli olmaz. ScreenSession kilit ve ekran kapanışında durur, oturumu 60 saniye ile sınırlar. [MediaProjection](https://developer.android.com/media/grow/media-projection) dokunma komutu sağlamaz. Banka girişi, emir ve hesap ekranları kapsam dışıdır. Sıralı ekran gezintisi eşzamanlı tarama sağlamaz.

İzinli, salt okunur makine akışı varsa backend/server.py main(decoder) ve backend/feed.py LicensedStream korunarak bağlanabilir. Sağlayıcının veri sözlüğü, otomatik analiz izni, zaman damgası, lot ve tutar birimleri, güncellik, sıra kaybı davranışı, abonelik ve hız sınırları doğrulanmadan akış açılmaz. Gecikmeli, kesilmiş veya belirsiz kayıtlarla yeni sinyal üretilmez. KAP ve finansal kayıtlar fiyat akışını ikame etmez. Gerçek zamanlı takip, tarama kapasitesi ve kilitli telefon bildirimi henüz doğrulanmadı.

### Resmî desteğe hazır soru

Mağazada belirtilen iletişim adresi tradeonline@vakifbank.com.tr. Mesaj gönderilmedi.

> Merhaba, TradeOnline ücretsiz Karma Düzey 1 kapsamında payların son fiyatı, alış/satış, işlem adedi ve TL hacmi hangi gecikmeyle sunuluyor? Gerçekleşen işlemler, 10/15/20/25 alış ve satış derinliği, AKD ve AKDE hangi kapsamda? Emir iletimi veya yeniden dağıtım olmadan yalnız kişisel analiz ve alarm için ücretsiz salt okunur API, akış, dışa aktarım veya belgelenmiş sembol/sekme bağlantısı var mı? Android'de yalnız piyasa ekranlarını cihaz içinde OCR ile otomatik okumaya ve kişisel sunucuda gösterimsiz analize izin veriliyor mu? Varsa eşzamanlı sembol, sorgu, saklama sınırları ve resmî belgeleri paylaşabilir misiniz? Herhangi bir paket aktivasyonu veya ücretli işlem talep etmiyorum.

### Kesintisiz izleme için kapasite ve erişim kararı

Mevcut ScreenSession.capture iki kare başlangıcı arasında en az 1.200 ms bekler, oturum 60 saniyede kapanır. Tek karede tek sembol varsayımıyla, sayfa açılışını ve OCR maliyetini yok saysak bile 576 sembollük çevrim en az 691,2 saniye sürer. Bu hesap cihaz ölçümü değildir. backend/server.py varsayılan güncellik sınırı 3.000 ms. Aynı anda tüm paylara ilişkin stop uyarıları için bu yöntem kullanılamaz. Kayıp güncellemeler sırasında gerçekleşen stop ihlalleri sonraki görüntüden çıkarılamaz.

Öncelik bankanın izin verdiği, kişisel Ubuntu sisteminde arka planda kullanılabilen bir veri akışıdır. Android uygulama bağlantıları ancak sağlayıcının yayımladığı salt okunur sembol ve sekme yollarıyla değerlendirilir. Telefonun ekranını açık bırakmak veri sürekliliği garantisi sağlamaz. backend/server.py içindeki main(decoder) mevcut bağlantı noktasıdır. Üretimde çalışan sunucunun sürümü ve erişim hakları ayrıca doğrulanmalıdır.

[Matriks resmî SSS](https://www.matriksdata.com/website/egitim/sikca-sorulan-sorular/veri-ve-icerik-saglayici-servisler-sss) bireysel API, XML, MQTT/socket ve REST seçeneklerini ve [satın almadan test başvurusunu](https://www.matriksdata.com/website/iletisim) doğruluyor. Ücretsiz deneme, Ubuntu uyumu ve gösterimsiz analiz hakkı garanti edilmiyor. [Stream Server](https://www.matriksdata.com/website/urunlerimiz/kurumsal-hizmet-ve-servisler/veri-ve-icerik-saglayici-servisler/stream-server) gerçekleşen işlemler ve 25 kademe sunuyor. [DB Matriks](https://www.matriksdata.com/website/urunlerimiz/kurumsal-hizmet-ve-servisler/veri-ve-icerik-saglayici-servisler/db-matriks) Windows Server ve terminal lisansı gerektirdiği için mevcut kurulumdan elendi.

Teklif istenirse kişisel gösterimsiz kullanım, bağlantı ve veri lisansları, canlı hacim, 10/15/20/25 çift taraflı kademeler, AKD ve AKDE ayrı fiyatlandırılmalı. Test öncesinde sıfır ücret, otomatik ücretli geçiş olmaması, eşzamanlı sembol limiti ve veri saklama hakkı yazılı teyit edilmeli. Teknik belgelerdeki yayın protokolü ile hesabın izinleri eşleşmeden bağlantı açılmaz.

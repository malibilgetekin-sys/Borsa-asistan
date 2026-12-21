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

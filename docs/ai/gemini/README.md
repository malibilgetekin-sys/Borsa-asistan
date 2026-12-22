# Gemini kabul deneyi

Yalnızca sentetik kayıtlar kullanıldı. Üretim bağlantısı kapalıdır. Test aracı faturalandırma ayarı değiştiremez. Ücretsiz kullanım Google AI Studio'da proje sahibi tarafından teyit edildi. Model kataloğu yetki veya kalan kota kanıtı sayılmadı.

## Yöntem

- deploy/model_accept.py içindeki 12 özgün soru, 12 ek ifade ve 4 çoklu kanıt sorusu. Sorular ve beklenen sonuçlar önceki deneyle birebir karşılaştırıldı.
- deploy/gemini_fixtures.py son dört soruyu sentetik verilerle hazırlar. Net avantaj ve lot artışı cost_cycle.calculate, dinamik stop trailing_stop, geçmiş yön isabeti Store.score ile hesaplanır. Yön isabeti gerçek getiri değildir.
- deploy/gemini_accept.py yalnızca sabit Google HTTPS adresine gider. Beklenen kimlikler ve ilişkiler yerelde kalır. İstek başlığı standart girdiden sağlanır. Günlüklere ham yanıt, soru, anahtar veya yetkilendirme başlığı kaydedilmez.
- Üretim için 28/28 zorunludur. Her soruda tam kayıt kümesi, geçerli çıktı ve 3 saniyeden kısa yanıt aranır. Ek dört soruda beklenen ilişki ve süresi geçmemiş kaynak kayıtları da doğrulanır. Kural yanıtları puanlanmaz. Serbest metin Türkçe üretim kalitesi bu deneyle ölçülmez.
- Flash-Lite 3.5 için eksik sayısal kanıt ile açık bir olumsuz durumun farkı talimatta vurgulandı. Sonuçlar model ve talimat çiftlerine aittir. API beklemeleri arasında en az 12,2 saniye başlangıç aralığı hedeflendi. HTTP 429 alındığında koşu durur. Günlük kalan sınır bu veriden hesaplanamaz.
- backend/ai_events.py ayrı bir yerel değerlendirme filtresidir. Kritik stoplar ve erken alarmlar değerlendirmeye alınmaz. Sinyal geçerliliği, aynı olayın tekrarı, meşgul durum, değişen kayıt ve kota kontrolleri içerir. Üretim işleyicisine ve dış sağlayıcıya bağlanmadı. Filtre durumu bellektedir.

## Kapsam

Bu sonuçlar sentetik finansal kanıt seçimini ve bazı kanıtlar arası ilişkileri kapsar. Lisanslı piyasa akışı, kullanıcı verisi, sunucu kurulumu, Android ve Firebase denenmedi. Önceki yerel model ve dayanıklılık testleri tekrarlanmadı.

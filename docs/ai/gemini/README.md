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

## Gerçek API sonuçları

| Aday | Doğru | Doğru ve hızlı | Ortalama | Bildirilen token | HTTP 503 |
|---|---:|---:|---:|---:|---:|
| 3.1 Flash-Lite | 27/28 | 26/28 | 1,858 sn | 5960 | 1 |
| 3.5 Flash-Lite | 24/28 | 21/28 | 1,745 sn | 7427 | 6 |

3.1 için satış tutarı bilinmediğinde boş kanıt listesi doğrulanamadı (12). Stop sorusu 4,88 saniye sürdü (1). Dört birleşik senaryo geçti. 3.5 için net avantaj (6), lot artışı (8), lot artışı ve geri alım riski (19), net avantaj ile lot artışı (27) doğrulanamadı. 3, 20, 21 ve 27 süre sınırını aştı.

Gemini 2.5 Flash ilk istekte HTTP 404 verdi. Toplam 64 istek, 56 yanıt, 7 HTTP 503, 1 HTTP 404. HTTP 429 yok. Süreler HTTP 200 sonuçlarına ait, yeniden deneme beklemeleri hariç. 503 durumunda sadece yanıt alınamayan senaryo en fazla iki defa yeniden istendi. 13.387 token kullanım metadatası toplamıdır. Kesin fatura veya kalan kota bilgisi değildir.

Karar: İki model de reddedildi. Üretim sağlayıcısı etkinleştirilmedi. Yedi çevrimdışı test geçti (deploy/test_gemini_accept.py ve backend/test_ai_events.py).

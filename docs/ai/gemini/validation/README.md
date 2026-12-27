# Gemini 3.1 Flash-Lite doğrulama raporu

Başlangıç commit’i 09a920e. Gerçek API, yalnızca sentetik kayıtlar. Üretim etkinleştirilmedi.

## Korunan 28 senaryo

| Sonuç | Ölçüm |
|---|---|
| Beklenen kanıtları 3 saniyede seçen model yanıtı | 26/28 |
| Yerel engelleme | 12. soru, eksik satış tutarı |
| Zaman aşımı | 28. soru, 2,983 s, ilk bayt gelmedi |
| Doğru HTTP 200 yanıtları | 26/26 |
| Yanıt alınan isteklerde ortalama / medyan | 1,030 / 0,900 s |
| En hızlı / en yavaş tamamlanan yanıt | 0,531 / 2,770 s |
| Bildirilen token | 5.443 |

İlk stop sorusu hedefli denemede 1,768 s, kabul koşusunda 1,205 s sürdü. Kabul koşusunda bağlantı ve TLS yaklaşık 63 ms içinde kuruldu. İlk bayt 1,187 s sonra geldi. Önceki 4,88 s gecikmenin nedenini kesinleştirecek eski zaman kayıtları yok. Süre aşımında çıktı kabul edilmiyor.

İlk koşunun üzerine yazılmadı. Yalnızca 28. soru tekrarlandı ve 0,738 s içinde doğrulandı. 12. soruda kullanıcı yolunda yerel koruma çalıştı. Aynı sentetik girdinin bağımsız model sınamasında ilk yanıt reddedildi. Olumsuz durum ile eksik tutar ayrımı açıklandıktan sonra aynı beklenen boş liste 0,608 s içinde doğrulandı. Bu iki sonucun ayrı ölçülmesi, tek koşuda 28 başarılı model yanıtı anlamına gelmiyor.

## Ek doğrulamalar

- BofA ile teknik trend çelişkisi 0,552 s içinde doğru yorumlandı.
- Geri alım sorusunda ilk yanıt eksik kaldı. Sonraki denemelerde zaman aşımı, yanlış kanıt seçimi ve teyitsiz işlem hakkında fazla kesin dil görüldü. Koşullu dil düzeltmesinden sonra son yanıt 0,883 s içinde doğrulandı. Serbest metin yalnızca sentetik incelemeye açıktır. Uygulama bağlantı katmanı sayısal verileri motordan alır.
- Olay testi gerçek API üzerinden bir istek kullandı. Maliyet senaryosu 0,705 s içinde doğrulandı. Yinelenen olay ikinci istek üretmedi. Eşzamanlı yerel kontroller NEAR_STOP ve STOP verdi. Telefon teslimi ölçülmedi.
- 17 ilgili yazılım testi geçti. Kanıtların güncelliği, sembol ve sonuç tutarlılığı, kopya sorgu, 429, zaman aşımı, veri değişikliği, yetkisiz paylaşım ve 10/15/20/25 kademe kontrol edildi. Gerçek piyasa fiyatları veya kurum akışları kullanılmadı.

## Kullanım ve sınırlar

Ön tanılama, korunan koşu, sınırlı tekrarlar, serbest sorular ve olay denemesi toplam 38 istek, 36 HTTP 200, 2 zaman aşımı. HTTP 429 görülmedi. Bildirilen 8.942 token zaman aşımındaki olası tüketimi içermez. Kalan kota ve fatura API yanıtlarından belirlenemez. Bu sayılar 09a920e öncesindeki denemeleri içermez.

backend/gemini_review.py API anahtarını paylaşım izni saymaz. Güvenilir uygulama içinden her soru ve kayıt kümesine ayrı paylaşım izni verilmezse çalışmaz. Canlı sunucuya bağlanmadı. Gerçek portföy ve lisanslı piyasa akışı için paylaşım yetkisi yok. Gerçek sunucu, canlı piyasa, Android ve Firebase doğrulanmadı. Otomatik emir veya ücretli kullanım eklenmedi.

## e4c0038 sonrası hedefli kontrol

[Ölçüm kaydı](followup-e4c0038.jsonl) yalnızca sentetik girdilerle yapılan gerçek Gemini isteklerini içerir. İlk koşu 1–5 geçtikten sonra 6. soruda durdu. HTTP 200 döndü ancak yanıt doğrulamadan geçmedi. Ham yanıt saklanmadığından hangi kimliğin seçildiği bilinmiyor.

Net tutar ile brüt tutarın ayrımı talimatta açıklandı. Beklenen kimlikler ve üç saniyelik sınır korunarak yalnızca etkilenen 6, 14, 19, 24 ve 27 ölçüldü. 14 ilk istekte ilk bayt gelmeden zaman aşımına uğradı. Bu soru tek tekrarda geçti. Beş sorunun son yanıtları doğru. Toplam 12 istek, 10 kabul, bir geçersiz yanıt, bir zaman aşımı, 2.585 bildirilen token. Tek koşuda 28/28 doğrulanmadı. Üretim kapalı kaldı.

Yerel kontrollerde test_ai_only.API sınıfındaki üç HTTP testi ve test_gemini_bridge.Bridge.test_event_and_duplicate geçti. Eski kanıtlar güvenli geri dönüş sırasında da eleniyor. Gerçek portföy, sağlayıcı akışı ve cihaz kullanılmadı.

## 976f273 sonrası yalnızca dördüncü senaryo

[İlk koşu](accept-89eb796.jsonl) 27/28 olarak korundu. DNS 0,472 ms, TCP 1,447 ms ve TLS 57,102 ms anları aktarım başlangıcına göredir. HTTP durum kodu alınmadı. curl 28 ile durdu. İlk bayt alanındaki sıfır, yanıt alınmadığını gösteriyor. 2,974855 s uygulamanın ölçtüğü süredir. İlk koşuda curl toplam aktarım süresi ayrıca kaydedilmedi. İstemcinin 2,96 s aktarım ve 2,99 s süreç bütçeleri üç saniyelik kabul sınırı içinde kalmak için ayrılmıştır. Gecikmenin ağ, aracı veya sağlayıcıdan hangisinde oluştuğu belirlenemedi.

[Tekrar](retry4-976f273.jsonl) ayrı bir sentetik istektir. HTTP 200, doğru seçim, 202 token. Yeni kayıtta transfer_total curl toplamını, seconds hazırlık ve doğrulama dahil monoton saat süresini gösterir. İlk bayt görülmediğinde first_byte alanı null olur. Süre bütçesi tükenmiş istek başlatılmaz. Kabul sınırı değişmedi. Üretim kapalı.

Dört yerel kontrol geçti. test_gemini_accept.Guard içinde test_transfer_clock, test_deadline ve test_quota_stops_immediately ile test_gemini_bridge.TimeoutIsolation çalıştırıldı. Bekleyen model isteği sırasında dinamik stop yükseldi, üç adım ve stop altı alarmı hesaplandı. Zaman aşımında model çıktısı yayımlanmadı ve yerel kural özeti kullanılabildi. Telefon teslimi sınanmadı.

## 2ce1d75 sonrası kontrollü geliştirme kabulü

Ana belgedeki güncel sistem kabulü sağlandı. İlk koşuda 27/28 Gemini yanıtı kabul edildi. Zaman aşımındaki güvenli yerel çalışma ayrı doğrulandı. Önceki ölçümler değişmedi. Üretim izni verilmedi.

deploy/gemini_dev.py geliştirme oturumunu gerçek Reviewer üzerinden yalnız önceden tanımlanmış sorulara ve oturumun kendi sentetik kayıtlarına açar. Ücretsiz proje teyidi ve gizli anahtar zorunludur. Tek bağlantı kontrolünde model çıktısı doğrulandı, uçtan uca süre 0,605944 s. Otomatik tekrar veya sürekli arka plan çağrısı yoktur. Canlı sunucuda ve Android uygulamasında etkinleştirme yapılmadı.

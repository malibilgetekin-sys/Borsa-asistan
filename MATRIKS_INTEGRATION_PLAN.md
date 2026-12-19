# Matriks entegrasyon planı — uygulama ve sunucu

## Teknik ürün seçimi

**Birincil entegrasyon hedefi: Matriks Analist REST + MQTT servisleri.**

Gerekçe: Resmî Analist dokümanı JWT ile kimlik doğrulama, Discovery ile endpoint/QoS bulma, sembol metaverisi, Topach topic keşfi, MQTT/WebSocket/TCP akışı ve Protobuf çözümlemeyi açıklıyor. REST tarafında tarihsel grafik, haber, temel analiz, ekonomik takvim, aracı kurum ve takas analizleri gibi servis başlıkları mevcut. Gerçek zamanlı BIST market verisi, gerçekleşen işlemler, derinlik, emir defteri ve haber akışı MQTT kapsamına dahil.

Resmî dokümanlar:
- https://analistdocs.matriksdata.com/
- https://www.matriksdata.com/website/urunlerimiz/kurumsal-hizmet-ve-servisler/veri-ve-icerik-saglayici-servisler

## Mobil SDK ve Stream Server ayrımı

- **Mobil SDK:** Matriks bunu mobil borsa uygulaması geliştirme ve Analist veri yayınlarına entegrasyonu kolaylaştıran backend çözümü olarak tanımlıyor. Piyasa listesi, derinlik, emir defteri, aracı kurum dağılımı, takas, kademe analizi, haber ve ekonomik takvim modülleri listeleniyor. Eğer Mobil SDK'nın lisans/teslim modeli bizim özel Android + sunucu mimarimize uygunsa, doğrudan bu seçenek değerlendirilebilir.
- **Analist API:** Belgelenmiş REST/MQTT servislerini kendi backend'imizden tüketmemizi sağlar. Bu proje için varsayılan teknik entegrasyon yolu budur.
- **Stream Server:** Ayrı bir ürün; TCP üzerinden ham veri, gerçekleşen işlemler, 25 kademe ve tarihsel bar servisleri sunar. Öncelikle terminal/Stream Server lisans mimarisi ve sunucu işletim gereksinimi doğrulanmalıdır. Analist API ile aynı ürün değildir.

## Mimari

1. Matriks Analist erişimi yalnızca backend'de bulunur.
2. Backend JWT alır; Discovery ve Topach ile güncel endpoint, topic ve QoS değerlerini keşfeder.
3. Symbols metadata ile BIST evreni senkronize edilir.
4. MQTT stream'leri yetki kapsamına göre subscribe edilir; Protobuf şemaları Matriks'in sağladığı güncel dosyalarla üretilir.
5. Fiyat, derinlik ve işlemler normalize edilip zaman damgası, kaynak ve entitlement ile saklanır.
6. Veri kalite katmanı eski, gecikmeli, gelecek zamanlı, çapraz veya eksik veriyi reddeder.
7. Scanner ve karar motoru yalnızca kalite kapısından geçen veriyi işler.
8. Android istemci lisanslı ham akışı doğrudan almaz; backend'in yetkili ve izinli uygulama verisini alır.

## API / topic hazırlığı

- Discovery endpoint'i sabitlenmeyecek; dokümandaki discovery yanıtından okunacak.
- Symbols metadata üzerinden sembol kodu ve sembol türü eşleştirilecek.
- Topach yanıtındaki QoS `rt` değilse veri gerçek zamanlı trade için kullanılmayacak.
- Derinlik topic'leri dokümandaki şemaya göre birleştirilecek; iki tarafın 25 seviyesi doğrulanacak.
- Protobuf decoder yalnızca Matriks'in bu hesaba verdiği güncel `.proto` şemalarıyla oluşturulacak.
- Alıcı/satıcı yönü yalnızca yetkili işlem akışının açıkça verdiği durumda BUY/SELL sayılacak; aksi halde UNKNOWN kalacak.

## Lisans kontrol kapısı

Üretim bağlantısı açılmadan önce sözleşme/hesap entitlement'ında şu haklar teyit edilmelidir:
- Kişisel Android uygulaması ve özel backend kullanımı.
- BIST Pay canlı fiyat ve tüm hedeflenen sembol evreni.
- 25 kademe derinlik, emir defteri ve gerçekleşen işlemler.
- İşlem yönü/alıcı-satıcı ayrıntısı gerekiyorsa bunun ayrı lisans seviyesi.
- Tarihsel 1/5/60 dakika ve günlük bar erişimi.
- Haber/KAP, temel analiz, ekonomik takvim, AKDE ve takas modüllerinin kapsamı.
- Sunucu üzerinde işleme, saklama süresi, türetilmiş sinyal gösterimi ve ham verinin uygulamaya aktarım sınırları.
- BIST gösterimli/gösterimsiz kullanım ve kullanıcı başı lisans yükümlülükleri.
- Test/production token, Discovery erişimi, MQTT endpointleri, protobuf şemaları ve sembol abonelik limitleri.

Borsa İstanbul'un resmi lisans açıklamasına göre gösterimsiz kullanım (risk yönetimi, algoritmik sistemler, yatırım analiz hizmetleri vb.) için doğrudan Borsa İstanbul veri dağıtım sözleşmesi gerekebilir. Matriks aboneliğinin bunu otomatik olarak kapsadığı varsayılmayacaktır.

## Bu pakette mevcut olanlar

- Android kaynak projesindeki sağlayıcıdan bağımsız `MarketDataContract` ve `MarketDataProvider` sınırı.
- `backend/` altında kimlik doğrulamalı, bağımlılıksız HTTP veri geçidi.
- Geçit yalnızca LIVE, taze ve doğrulanmış fiyat/25 kademe/işlem olaylarını kabul eder.
- Gerçek Matriks bağlantısı, token, Protobuf decoder veya production endpoint bu pakette YOKTUR.

## Üretim öncesi yapılacaklar

- Matriks test hesabı, JWT/CRM erişimi, Discovery/Topach entitlement'ı ve güncel protobuf şemaları.
- Gerçek MQTT adapter ve reconnect/backoff/heartbeat/resubscribe.
- Kalıcı veritabanı, sembol master senkronizasyonu, kurumsal aksiyon düzeltmeleri.
- TLS reverse proxy, secret manager, rate limit, audit ve monitoring.
- Tüm BIST sembol evreni için abonelik/kota/load testleri.
- Android API istemcisi, push bildirim (FCM) ve cihaz testleri.
- KAP/finansal rapor, EKAP, makro veri ve haber sağlayıcılarının ayrı kaynak/lisans entegrasyonları.
- Geçmiş veride walk-forward test, paper trading ve üretim öncesi kabul testi.

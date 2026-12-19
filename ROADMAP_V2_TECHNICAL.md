# Borsa Asistanı v2 — Teknik Kapsam ve Kabul Planı

## Mevcut v1.3 denetim sonucu

- Tek Activity içinde UI, kalıcı veri, HTTP isteği, fiyat ayrıştırma ve hesaplama bir arada.
- Fiyat kaynağı Yahoo Finance chart endpoint; resmi/lisanslı gerçek zamanlı BIST akışı değil.
- Yalnızca portföye eklenen semboller güncelleniyor; BIST evren taraması yok.
- Hisse kodu kontrolü yalnızca karakter/uzunluk regex'i; sembolün BIST'te listeli olduğunu doğrulamıyor.
- Önceki sürümde fiyat alınamayan kayıtta `price=0` iken kart -%100 zarar gösterebiliyordu. **Geliştirme dalında düzeltildi:** doğrulanmamış fiyat için K/Z hesaplanmıyor.
- Önceki sürümde güncelleme başarısızlığında eski göstergeler ekranda kalabiliyordu. **Geliştirme dalında düzeltildi:** RSI/SMA/MACD ve günlük değişim yalnızca son başarılı gecikmeli fiyat kaydı doğrulanmışsa gösteriliyor; başarısız güncellemede K/Z de hesaplanmıyor.
- `updateAllQuotes()` portföy JSONArray'ini arka plan thread'inde değiştiriyor; UI thread ile eşzamanlama ve yarış koşulu riski var.
- Bildirim izni, bildirim kanalı, FCM, WorkManager/AlarmManager, sunucu tarafı izleme yok.
- API anahtarını doğrudan APK içine koymak güvenli değil; ücretli veri sağlayıcısı anahtarı sunucu tarafında tutulmalı.
- Projede otomatik test altyapısı yok; Android Gradle/SDK bu çalışma ortamında kurulu değil.

## Veri sağlayıcı değerlendirmesi (19.12.2026 kontrolü)

### İlk entegrasyon adayı: istfin API

Resmi dokümantasyonda şu REST uçları tanımlı:
- `GET /v1/symbols`: sembol evreni ve arama/filtreleme.
- `GET /v1/quotes`: tek istekte en fazla 100 sembol.
- `GET /v1/market/movers`: yükselen/düşen/hacim liderleri.
- `GET /v1/bars/{symbol}`: geçmiş OHLCV.
- `GET /v1/me`: plan/entitlement ve kota bilgisi.

Dokümantasyona göre Temel plan 15 dakika gecikmeli; Canlı planda fiyat ve endeks canlı, hacim her iki planda da 15 dakika gecikmeli. Yayınlanan fiyatlar: Temel 399 TL/ay, Canlı 1.299 TL/ay (KDV dahil; satın alma öncesi tekrar teyit edilmeli). Lisanslı veri ve kişisel kullanım/ekip içi kullanım beyanları ayrıca sözleşmeden doğrulanmalı.

Matriks Data teknik olarak REST ve MQTT/stream, tarihsel veri ve alarm içerikleri sunuyor; ancak fiyat teklifi kapsam, canlı/gecikmeli veri ve lisans koşullarına göre belirleniyor. API test erişimi için iletişim kurulabiliyor. İkinci aday olarak tutulmalı.

## Güvenli mimari hedefi

1. Android istemci: portföy, ekranlar, alarm tercihleri, bildirim alma.
2. Backend API: sağlayıcı anahtarını güvenli ortam değişkeninde tutar; Android'e anahtar göndermez.
3. Market-data adapter: sağlayıcıyı tek arayüz arkasında soyutlar; sembol listesi, quote, OHLCV, movers ve kota/asOf bilgisini taşır.
4. Scanner: BIST evrenini sayfalama/kota sınırlarına göre tarar; eksik veya eski veriyle sinyal üretmez.
5. Indicator engine: RSI, MACD, SMA/EMA, ATR, hacim ortalaması, destek/direnç; tüm hesaplar testli ve tarih damgalı.
6. Signal engine: puan, yön, koşullar, giriş bölgesi, hedef/stop ve risk/getiri; sinyal nedeni ve veri zamanı görünür. İlk sürümde emir göndermez.
7. Alert engine: fiyat/indikatör/sinyal koşulları, tekrar engelleme, sessiz saatler, eşik başına tekilleştirme.
8. Push: Firebase Cloud Messaging ile uygulama kapalıyken de bildirim; Android 13+ bildirim izni ve token yenileme yönetimi.
9. History/backtest: her sinyalin üretildiği anki veri ve kural sürümü saklanır; hedef/stop/sonuç sonradan değiştirilmez.

## Güvenlik ve veri ilkeleri

- API anahtarı APK, Git deposu, ekran görüntüsü veya kullanıcıya açık log içine yazılmaz.
- Ham sağlayıcı verisi üçüncü kişilere yeniden dağıtılmaz; lisans kapsamı teyit edilir.
- Her fiyat için `source`, `asOf`, `delayClass`, `marketSession`, `status` saklanır.
- `null`, stale, unavailable ve manual fiyatlar sıfır fiyat sayılmaz; K/Z hesaplanmaz.
- Hatalı/eksik veriyle sinyal üretilmez; sinyal ekranında veri tazeliği gösterilir.
- Kullanıcı emirleri otomatik iletilmez.

## Kabul testleri

- Geçerli/geçersiz sembol evreni eşleşmesi.
- 0/null fiyat, HTTP hata, kota aşımı, timeout, eski veri, eksik mum senaryoları.
- Portföy ağırlıklı maliyet, alış/satış komisyonu, kısmi satış ve yuvarlama.
- RSI, MACD, SMA/EMA, ATR ve hacim göstergeleri için bilinen referans diziler.
- BIST evreninin sayfalama ve istek limitleri içinde tam taranması.
- Sinyal tekrarlarının engellenmesi, hedef/stop sırası, gap ve seans dışı davranışları.
- Android uygulama kapalı/telefon yeniden başladı/ağ yok/bildirim izni yok senaryoları.
- Backend kapalı, sağlayıcı kesintisi, API anahtarı iptali ve 429 kota davranışı.
- Android release/debug derlemesi, APK kurulumu, uygulama yükseltmesi ve yerel portföy verisi migrasyonu.

## Yayın kapısı

Tek APK ancak Android ve backend entegrasyon testleri tamamlandıktan, gerçek sağlayıcı test erişimiyle doğrulandıktan ve bildirimler fiziksel telefonda uygulama kapalıyken denendikten sonra çıkarılır. Test edilemeyen özellik tamamlandı olarak sunulmaz.


## Kâr odaklı strateji ilkeleri (tasarım gereksinimi; henüz çalışan sinyal motoru değildir)

- Amaç en çok işlem yapmak değil, komisyon, kayma ve olası gecikme sonrası pozitif beklenen değeri olan işlemleri seçmektir.
- Sinyal puanı tek başına alım emri anlamına gelmez; veri tazeliği, likidite, spread, hacim teyidi, trend rejimi ve risk/getiri oranı birlikte değerlendirilir.
- Her işlemde giriş, geçersizlik koşulu, stop, hedef(ler), pozisyon büyüklüğü ve TL bazında azami risk açıkça gösterilir.
- ATR/oynaklık temelli stop ve pozisyon boyutu; sabit yüzde stopa göre öncelikli değerlendirilir. Gap riskinde stop fiyatından gerçekleşme garantisi verilmez.
- Düşük likidite, aşırı spread, tavan/taban kilidi, seans dışı veri, eksik mum, kurumsal aksiyon ve sağlayıcı kesintisinde sinyal engellenir veya uyarı verilir.
- Backtest; işlem maliyeti, kayma, veri sızıntısı (look-ahead), hayatta kalma yanlılığı ve farklı piyasa dönemlerini dikkate almadan başarı iddiası üretmez.
- Her strateji önce geçmiş veri dışında ayrılmış doğrulama döneminde ve ardından sanal/paper işlemde denenir. Kazanç garantisi veya kesin tahmin dili kullanılmaz.


## 19.12.2026 geliştirme dalı ek denetimi

- Günlük mum filtresi `MarketDataRules` sınıfına ayrıldı ve İstanbul saat dilimine göre bugünün (henüz tamamlanmamış olabilecek) mumu teknik gösterge hesabına alınmıyor.
- Son tamamlanmış mum 10 takvim gününden eskiyse fiyat güncellemesi reddediliyor; sağlayıcının çok eski verisi güncel fiyatmış gibi sunulmuyor. 10 günlük eşik hafta sonu/resmî tatil toleransı için seçilmiş koruyucu bir sınırdır; veri sağlayıcı sözleşmesi ve işlem takvimiyle yeniden değerlendirilecektir.
- Güncelleme başarısız olursa önceki RSI, SMA, MACD, günlük değişim ve destek/direnç alanları kayıttan temizleniyor; önceki fiyat yalnızca doğrulanmamış/eski bilgi olarak kalıyor ve K/Z hesabına alınmıyor.
- Yeni bağımsız Java testleri: günlük mumun tamamlanma kontrolü (önceki gün, aynı gün, gelecek tarih, İstanbul gece yarısı) ve tazelik kontrolü (yakın tarih, 10 günden eski, gelecek tarih).
- Bu kontroller saf Java seviyesinde çalıştırıldı. Android APK derlemesi, gerçek Yahoo yanıtı üzerinde canlı entegrasyon testi ve fiziksel cihaz testi bu değişiklikler için henüz yapılmadı.

## 19.12.2026 ek kod denetimi — veri tazeliği ve hesaplama

- Günlük kapanışın İstanbul saat diliminde bugünden önce olması zorunlu hale getirildi; bugünün tamamlanmamış mumu alınmıyor.
- Son tamamlanmış günlük mum 10 takvim gününden eskiyse fiyat güncellemesi reddediliyor.
- `quoteEpochSeconds` saklanıyor ve her ekran yenilemesinde tazelik tekrar denetleniyor. Eski v1.3 kayıtlarında zaman damgası yoksa yeniden fiyat güncellemesi yapılana kadar doğrulanmış sayılmıyor.
- Güncelleme hatasında eski göstergeler temizleniyor; kayıtlı fiyat doğrulanmamış/eski olarak kalıyor.
- Fiyat güncellemesi sırasında portföy ekleme/silme engellenerek JSONArray üzerinde eşzamanlı erişim riski azaltılıyor.
- MACD(12,26,9) SMA-seeded EMA yaklaşımına geçirildi; RSI ve MACD sonlu olmayan veri girdilerini reddediyor.
- Saf Java testleri: 10 indikatör kontrolü ve 7 günlük mum/tazelik kontrolü geçti. Android Gradle derlemesi ve cihaz testi henüz yapılmadı.


## 19.12.2026 geliştirme turu — ATR ve aday/risk motoru

- `TechnicalIndicators.atr(...)`: Wilder ATR hesaplaması eklendi; OHLC listelerinin eşit uzunlukta olması, pozitif fiyatlar ve high >= low kontrol ediliyor.
- `TechnicalIndicators.averageVolume(...)`: son N hacim değerinin ortalaması; negatif/NaN/sonsuz değerler reddediliyor.
- `TradeDecisionEngine`: yalnızca doğrulanmış, güncel ve aynı seans verisiyle aday puanlar. Likidite, spread, durdurulmuş işlem/tavan-tabana kilit, RSI, MACD, SMA20/SMA50, hacim teyidi ve direnç kırılımı birlikte değerlendirilir.
- ATR çarpanlarıyla stop/hedef, minimum risk-getiri, TL risk bütçesi ve pozisyon üst limitiyle önerilen lot sayısı hesaplanır.
- Strateji ayarlarının geçersiz/negatif olması, NaN/sonsuz gösterge, negatif hacim, bayat veri ve karışık seans zamanları reddedilir.
- Test sonucu: 37 saf Java kontrolü geçti.
- Sınırlama: Motor henüz Android arayüzüne, veri sağlayıcısına veya BIST evren tarayıcısına bağlanmadı. Varsayılan eşikler araştırma başlangıç parametreleridir; geçmiş veri ve ileriye dönük sanal işlem doğrulaması yapılmadan kârlı strateji olarak kabul edilmeyecektir.

## 19.12.2026 geliştirme turu — maliyetli geçmiş test motoru

- `BacktestEngine` saf Java araştırma bileşeni eklendi. Sinyal, tamamlanmış mumda değerlendirilir; giriş en erken sonraki mum açılışında yapılır.
- Alış ve satış komisyonu ile iki yönlü kayma hesaplanır; pozisyon lotu risk bütçesi, pozisyon tavanı ve kullanılabilir nakdin en küçüğüne göre belirlenir. Risk lot hesabı tahmini stop kaymasını ve iki taraf komisyonunu da dikkate alır.
- Stop/hedef aynı mumda ikisi de görülürse iyimser sonuç seçilmez; stop önce gerçekleşmiş kabul edilir. Açılış fiyatı stopun/ hedefin ötesinde boşlukla açılırsa çıkış daha kötü/gerçekleşebilir açılış fiyatından modellenir.
- Test dönemi sonunda açık pozisyon son kapanıştan, tahmini satış komisyonu ve kayma ile kapatılır; bunun test sonu varsayımı olduğu işlem kaydında görünür.
- Mumların OHLC tutarlılığı, pozitif fiyat, artan benzersiz zaman damgası ve geçerli maliyet/sermaye ayarları doğrulanır.
- Testler: sonraki mum girişi/hedef, komisyon etkisi, aynı mum belirsizliği, gap stop, test sonu kapama, sinyalsiz dönem, zaman sırası, bozuk OHLC ve negatif komisyon kontrolleri.
- Bu motor henüz gerçek BIST OHLCV veri setine ve gerçek strateji sinyal üretimine bağlanmadı; geçmiş performans sonucu veya kârlılık iddiası yoktur.

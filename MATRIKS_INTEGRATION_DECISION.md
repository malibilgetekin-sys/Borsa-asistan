# Matriks entegrasyon kararı — teknik ön inceleme

## Amaç
Mevcut Android uygulamasına veri gösteren bir terminal lisansı almak değil; BIST evrenini tarayan ve Android istemciye sinyal/uyarı gönderen kişisel sistem için lisanslı piyasa verisini sunucu tarafında tüketmek.

## Resmî ürün belgelerinden doğrulananlar

### Matriks Mobil SDK
Matriks'in ürün sayfası Mobil SDK'yı mobil borsa uygulaması geliştirirken Matriks Analist veri yayın servislerine entegrasyonu kolaylaştıran backend hizmeti olarak tanımlıyor. Açıklanan modüller arasında piyasa listeleri, piyasa verisi izleme, fiyat/haber alarmları, tarihsel grafik verileri, derinlik, emir defteri, aracı kurum dağılımı, takas analizi, kademe analizi, yükselen/düşen/hacimli semboller, haberler ve ekonomik takvim bulunuyor.

Resmî sayfa: https://www.matriksdata.com/website/urunlerimiz/kurumsal-hizmet-ve-servisler/mobil-sdk

### Matriks Analist API
Resmî API dokümantasyonu REST ve MQTT servislerini, JWT tabanlı kimlik doğrulamayı, servis keşfini ve MQTT/WebSocket/TCP veri akışını açıklıyor. Bazı MQTT mesajları Protocol Buffers şemalarıyla çözülüyor; proje için gerekli proto şemaları ve test/production endpoint bilgileri yetkilendirme kapsamında alınmalı.

Dokümantasyon: https://analistdocs.matriksdata.com/

### Derinlik ve gerçekleşen işlemler
Resmî dokümanlar BIST hisse derinliğinin 25 seviye için lvl2 (ilk 10) ve lvl3 (kalan 15) topiclerinin birleştirilmesiyle elde edildiğini; gerçekleşen işlem verisinin ise lisans seviyesine göre farklı ayrıntı içerdiğini belirtiyor. Alıcı/satıcı bilgisi gibi ayrıntılar ayrı lisans seviyelerine bağlı olabilir.

Derinlik: https://analistdocs.matriksdata.com/mqtt/derinlik
İşlemler: https://analistdocs.matriksdata.com/mqtt/trade

### Stream Server
Stream Server ayrı bir ürün. Resmî tanıtımında TCP soket, anlık ham veri, gerçekleşen işlemler ve 1/5/60 dakika/günlük grafik verisi anlatılıyor. Stream Server mimarisinde Matriks terminalinin sunuculuk yaptığı özel lisans yaklaşımı bulunuyor. Bu nedenle mobil uygulama projesi için ilk bakışta Mobil SDK / Matriks Analist API daha doğrudan aday; Stream Server otomatik olarak aynı ürün kabul edilmemeli.

Stream Server: https://www.matriksdata.com/website/urunlerimiz/kurumsal-hizmet-ve-servisler/veri-ve-icerik-saglayici-servisler/stream-server

## Bu projede teknik tercih
1. Android uygulaması Matriks'e doğrudan bağlanmayacak.
2. Backend servis Matriks Analist API/Mobil SDK üzerinden yetkili veriyi alacak.
3. Sağlayıcı tokenı yalnızca backend secret alanında tutulacak.
4. Backend normalleştirilmiş snapshot/olayları kendi karar motoruna aktaracak.
5. Android uygulaması yalnızca bu backend'e bağlanacak; lisansın izin vermediği ham veriyi yeniden dağıtmayacak.
6. Tüm veriler source, exchange timestamp, receive timestamp, entitlement/delay status ve symbol ile damgalanacak.
7. Eski/eksik/çapraz/gelecek zamanlı veriyle trade sinyali üretilmeyecek.

## Satın alma kapısı
Satın alma öncesi şu unsurların ürün/sözleşme üzerinde yazılı olarak mevcut olması gerekir:
- Android uygulaması + özel backend kullanım hakkı.
- BIST Pay için gerçek zamanlı market data.
- 25 kademe derinlik ve emir defteri.
- Gerçekleşen işlemler ve istenen alıcı/satıcı yön bilgisi (uygun lisans seviyesiyle).
- Tüm BIST sembol evreni ve eşzamanlı abonelik/kota sınırları.
- Tarihsel 1 dakikalık ve daha üst periyot verisi.
- Haber, ekonomik takvim, aracı kurum dağılımı ve takas kapsamının ayrı ayrı açıklanması.
- Test ve production kimlik bilgileri, güncel protobuf şemaları, endpoint keşif yöntemi.
- Veri gösterim, saklama, türetme ve yeniden dağıtım hakları; BIST lisans ücretleri.

Fiyat/ürün paket adı kamuya açık belgelerden kesinleşmiyor. Bu sebeple proje kodu sağlayıcıdan bağımsız adaptör arayüzüyle hazırlandı; satın alma kararı entegrasyon uyumluluğu ve lisans kapsamı doğrulandıktan sonra verilecek.

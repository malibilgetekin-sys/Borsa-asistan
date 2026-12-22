# Aracı kurum davranış analizi

Bu modül istatistiksel karar desteğidir. İşlem yapmaz. Kurum kodu nihai yatırımcı kimliği değildir. Eşzamanlı hareket nedensellik, koordinasyon veya algoritmik işlem ispatı sayılmaz.

## Veri ve güvenlik

İç AKDE sözleşmesindeki entries her satırda benzersiz kurum kodu, alış lotu ve satış lotu taşır. Eski net alanı korunur. İsteğe bağlı buy_try, kod başına aynı pencerenin TL cinsinden toplam alış tutarıdır. window_ms=60000 yalnız kapanmış, çakışmayan bir dakikalık pencereleri tanımlar. Bunlar uygulamanın iç alanlarıdır. Sağlayıcıya ait API alanı iddiası yoktur.

Saklama hakkı teyit edilmeden BIST_BROKER_HISTORY açılmamalı. Çalışması için değer 1, şifreli kasa, resmî aktif pay kaydı ve yetkili çözücü gerekir. Yerel çözücü verify_evidence(quote, context, distribution, 'broker_window') çağrısında kaynağı, gecikmesiz yayın hakkını, seans kimliğini, tamamlanmış tam kurum listesini, zaman ve birim tutarlılığını doğrulamalı. Mevcut diğer doğrulama çağrılarını da desteklemeli. Kümülatif toplam, takas veya supplyDemandLastMinutes tek başına yeterli değildir. Özel doğrulama başarısızsa öğrenme yapılmaz. Öğrenme için iki tarafın lot toplamları eşit, fiyat ile akış en çok bir saniye aralıklı olmalı. BofA için yalnız sağlayıcının resmî kurum kodu geçerlidir. Tahminle kod birleştirilmez.

Kasa içinde ISIN ve kaynak ayrımıyla son 120 örnek ve birikimli başarı sayımları saklanır. Kurum istatistikleri 30 gün gözlem alınmazsa sonraki güncellemede temizlenir. Yetki kaldırılırsa modülü kapatmak geçmişi kendiliğinden silmez. Şifreli kasa ve anahtarı ayrı yedekleyin. Öğrenme veritabanı tablosu broker_memory. Mevcut SnapshotStore ayrı bir son görüntü deposudur. Kalıcı SNAPSHOT_DB kullanılıyorsa bunun disk koruması ve saklama hakkı ayrıca gereklidir.

## Hesaplar

- Brüt lot alış ve satış toplamıdır. Listedeki ortalama brüt lot ve üzerindeki tüm kurumlar seçilir. Pay, bildirilen toplam iki taraflı hacim içindeki orandır. Net sıfır da olabilir.
- Alış tutarı ve miktarı mevcutsa bir ve kesintisiz beş dakikalık ağırlıklı alış fiyatı hesaplanır. Bu rakam elde kalan pozisyonun defter maliyetini göstermez. Komisyon ve eldeki eski lotlar bilinmiyor.
- Dört ardışık aynı net miktar ve altı ardışık eş büyüklükte değişen yön ayrı örüntülerdir. En yüksek brüt hacimli 10 kurum arasında son 30 gözlemden en az 10 eş zamanlı örnekle Pearson korelasyonu hesaplanır. Sabit seriler atlanır. En güçlü beş çift gösterilir.
- Sonraki beş dakikalık yön aynı seansta eşleşen fiyatla ölçülür. Bilinmeyen sonuç başarıya eklenmez. Eşit fiyat yön isabeti değildir. Pencereler birbiriyle örtüşebilir. İşlem gerçekleşmesi, nedensellik veya net getiri ölçülmez.
- Yön uyumu geçmişinin ağırlığı dakika başına 0,95 katsayısıyla azalır. Etkin ağırlığı en az 10 ve mutlak yön skoru en az 0,25 olan en az iki kurumun brüt hacim ağırlıklı oyu aranır. Birleşik mutlak skor en az 0,25 olmalıdır. Kullanım için son 30 sonuçtan en az 10 ölçüm ve en az %60 isabet gerekir. Eşikler kontrollü deney tercihleridir. Gerçek piyasa başarısı kanıtlanmamıştır.
- Çelişki fırsat listesinden çıkarır veya maliyet senaryosunu bekletir. En hacimli kurum net satışa döner ve yeterli geçmişle aşağı yön teyidi oluşursa ATR çarpanı o hesaplamada %10 azalır. Stop uzaklaştırılmaz. Kritik stop ve hedef uyarıları önceliklidir. Yön dönüşü uyarısı izlenen paylarda geçerli veri ve etkin bildirim yapılandırmasına bağlıdır.

## Kanıt

backend/test_broker_learning.py ve backend/test_gateway_http_e2e.py kontrollü kayıtlar kullanır. deploy/broker_benchmark.py 576 sentetik sembol ve sembol başına 50 kurumu iki pencerede işler. Gerçek kurum tahmin isabeti, yayın gecikmesi, telefon bildirimi veya gerçek sunucu kapasitesi bu deneylerden çıkarılamaz. Arayüz Hisse araştırması ve Derinlik ve işlemler ekranlarındadır.

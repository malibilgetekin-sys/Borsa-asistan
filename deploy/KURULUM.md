# Mevcut BIST sunucusu için güncelleme

Linux systemd, Python 3.10+ ve yerel IPv4 sağlık uç noktası gerekir. Teslim mesajındaki tek komutla arşivi doğrulayıp çalıştırın. Paket yalnızca mevcut kurulum içindir. Bilinmeyen server.py sürümünde durur.

Kurucu dört servisi denetler. İsminde bist, forinvest, research veya kap bulunan etkin zamanlayıcıları karşılaştırır. /opt/bist/backend/server.py diskte aynen kalır. Sadece bist-gateway.service içinde BindReadOnlyPaths ile /opt/bist576-releases altındaki sürüm başlatılır. Önceki ayarlar, veri dosyaları ve çalışan OAuth zamanlayıcısı değiştirilmez. Yeniden başlatma RAM verilerini boşaltır. KAP ve piyasa akışı yeniden beslenmelidir. Eksik veri sinyal sayılmaz. SCAN_INTERVAL_SECONDS tanımsızsa 2 saniye, açıkça sıfırsa periyodik tarama kapalı kalır.

Kurucu başlatma, tarama veya sağlık kontrolü hatasında önceki systemd ayarını geri koyup servisi tekrar başlatır. Güç kaybı veya SIGKILL halinde ilk kuruluma elle dönmek için yalnızca /etc/systemd/system/bist-gateway.service.d/91-bist576.conf dosyasını .conf dışı bir uzantıya taşıyıp systemctl daemon-reload ve systemctl restart bist-gateway işlemlerini yapın. Bu mekanizma sürümü geri alır. Veri tabanının zaman içinde aldığı kayıtları geri sarmaz. Android için önceki uygulama imza anahtarı farklıysa mevcut uygulamayı kaldırmayın.

## ForInvest aktarımı

Kurucu bist kullanıcısı ve yalnız bu kullanıcıya ait bist grubu bekler. /opt/bist/forinvest-test dizini root:root 0700 kalır. research_raw dizini ve dosyaları root mülkiyetinde olmalı ve grup veya diğer kullanıcılar tarafından yazılamamalıdır. Kurucu aktarımı gerçek bist hesabıyla okuma testinden geçirir. Sürüme özel bist576-export servisi 60 saniyede bir yalnızca uygun finansal tablo ve takas dosyalarını işler. Özel dizin gateway içinde gizlenir. Önceki FI_TOKEN_FILE, FI_CACHE ve FI_METADATA değişkenleri bu süreçte devre dışıdır. Kimlik bilgileri taşınmaz.

Kaynak olarak /opt/bist/forinvest-test/metadata.json veya finansal kaydın metadata alanı desteklenir. Dosya sembol anahtarlı JSON nesnesidir. Her sembolde currency (TRY), unit (1, 1000 veya 1000000), calendar_ytd (true) ve sector (doğrulanmış sektör) gereklidir. Bu değerler yalnızca sağlayıcı tarafından doğrulandığında kullanılmalıdır. Eksik veya çelişkili kayıtlarda /v1/research/{sembol} yanıtındaki unverified_statement yalnız kaynak değerlerini gösterir. Tutarların para birimi ve ölçeği belirsizdir. Bu alan puanlama, sinyal ve sektör karşılaştırmalarına girmez. Metadata sonradan tamamlandığında otomatik okunur. /v1/status içindeki research alanı kabul, ret ve bekleyen kayıt sayılarını gösterir. Aktarım beş dakikadan eskiyse bir sonraki kontrolde veriler kullanımdan çıkarılır.

## 1.6 güncellemesi ve geri yükleme

Kurucu, etkin 91-bist576.conf ayarını sürümün altında yalnızca root erişimli rollback/gateway.conf dosyasına yedekler. SHA-256 eşleşmesi olmadan geçiş yapılmaz. Önceki sürüm dizini ve servisi diskte tutulur. Başlangıç, ilk tarama, servis veya zamanlayıcı kontrolü başarısızsa bu yedek geri konur. Güç kesintisinde önceki kurulu sürüme dönmek için yöneticinin yedeğin sha256 dosyasını doğrulaması ve gateway.conf dosyasını eski 91-bist576.conf yerine geri yüklemesi gerekir. Boş yedek ilk kurulumu belirtir. Portföy veritabanı, OAuth dosyaları ve zamanlayıcılar bu sürüm yedeğine kopyalanmaz. Canlı güncelleme öncesinde sunucu sağlayıcısının şifreli disk anlık görüntüsü ayrıca önerilir.

## Veri bağlantısı ve seans

Lisanslı yerel adaptör hazırsa BIST_FEED_SOURCE ayarına adaptörün büyük harfli kimliği verilir. Bu ayar kapalıyken seans bilinmiyor olarak kalır. Yerel veri gönderim anahtarıyla /internal/v1/feed-status yoluna 10 saniyede bir source, observed_ms, connected ve session alanları gönderilir. Seans değerleri OPEN, CLOSED, HALTED veya UNKNOWN olabilir. Bu yerel protokol sağlayıcı API'si değildir. 30 saniye sessizlikte bağlantı zaman aşımına uğrar. Bu durumda seansın kapalı olduğu varsayılmaz. Bağlantı bildirimi analiz için bağımsız veri doğrulamasının yerine geçmez.

Mevcut KAP köprüsü çalışmaya devam eder. Varsa research_raw/kap.json ve frks.json dosyalarındaki result dizisinden yalnız sembole bağlı başlıklar alınır. FRKS için gerçek yanıt biçimi ve abonelik doğrulaması gereklidir. Kurucu ek ücretli sorgu açmaz. Durum görünümündeki güncel kayıtlar yalnız zaman filtresinden geçen kayıt sayılarıdır. Firebase cihaz kaydı başarılı teslim kanıtı değildir.

ForInvest marketData result dizisi research_raw/market.json içinde mevcutsa yalnızca zaman damgalı arşiv görünümünde kullanılır. Özet sorgu seans, gecikme veya canlı yayın yetkisi kanıtlamaz. Bu değerler portföy, stop veya alım satım sinyallerine aktarılmaz.

## 1.7 • isteğe bağlı sunucu geçişi

Telefon uygulaması önceki /v1 uçları ile çalışabilir. Sunucu güncellemesi durum ekranındaki sembol bazlı metadata tanısı, kaynak sayaçları, ölçek dönüşümü ve yeni tam liste desteği içindir. Mevcut geçişte yalnız ağ geçidi ve ona bağlı araştırma işçisi yeniden başlatılır. Çalışan bildirim servisi ve zamanlayıcıların dosyaları korunur. Yeniden başlatma sırasında geçici fiyatlar ve RAM geçmişi yeniden beslenmelidir.

Varsayılan beklenen 576 sayısı ilk kurulum güvenlik kontrolüdür. BIST_EXPECTED_COUNT bir ile 10000 arasında ayarlanabilir. Yetkili bir tam sembol kataloğu mevcutsa BIST_DYNAMIC_CATALOG=1 ile BIST_UNIVERSE_FILE içindeki tarihli liste her taramada yeniden okunur. Yerel JSON sözleşmesinde complete alanı true, symbols benzersiz, count tam ve as_of_ms ile expires_ms geçerli olmalıdır. Bu bayrak sağlayıcı lisansını doğrulamaz. Eksik kotasyon listesinden silinmiş sembol çıkarımı yapılmaz. Kod değişiklikleri kişisel portföyü otomatik değiştirmez.

Para birimi TRY, birim açıkça 1, 1000 veya 1000000 olarak doğrulanmış olmalıdır. Takvim yılı kümülatif dönem ve sektör zorunludur. İsteğe bağlı published_ms, inflation_adjusted ve sector_type alanları yerel doğrulanmış kayıttan gelir. Banka, sigorta ve holdingler için sırasıyla bank, insurance, holding türleri genel sanayi aday süzgecine girmez. Kaynak belge olmadan bu alanları doldurmayın.

BIST_WARN_TICKS 1–20 arasındadır. Varsayılan 3 korunur. Mevcut harici bildirim sürecindeki metin ve yapılandırma uyumu teyit edilmeden varsayılanı değiştirmeyin. Gateway’in otomatik yeniden başlatması ve günlük yazım hızı sınırlıdır. Journald saklama süresi ve diğer servislerin ayarları değiştirilmez.

## 2.0 · Özel kasa ve izleme

Mevcut 1.6 ve 1.7 kurulumunda yalnız telefon güncellemesi için sunucu değişikliği gerekmez. İsteğe bağlı --vault açılışında yalnız özel terminalde parola yöneticisinden ürettiğiniz yeni rastgele 40–100 harf ve rakamı iki kez girin. Diğer servislerin anahtarlarını kullanmayın. Özel dosya /opt/bist576-releases/private/vault.env yalnız root tarafından okunur. Yeniden kurulum ilk ayarı korur. Gönderim öncesinde HTTPS ters vekilinin /v1/vault ve /v1/cost yollarına kimlik doğrulama başlığını aktardığını ve istek gövdelerini kaydetmediğini kontrol edin. Dışarıya açık HTTP kullanmayın.

Kasa sunucuda son 10 şifreli belgeyi tutar. Güncel belge 190000 bayta kadardır. Otomatik cihaz yedekleri ayrı tutulur. İzleme seçildiğinde analiz girdileri kişisel sunucunun belleğine çözülmüş biçimde gider. Kasa ile izleme süresizdir. Güncelleme sonrası ilk kez 1.9 eşitlemesini açın. İzlemeyi kalıcı olarak durdurmak için önce eşitlemeyi kapatıp sonra izlemeyi durdurun. Deneme varsayımları satışta en çok beşte bir, hacmin binde biri ve en iyi kademenin yüzde beşidir. Ek nakit tüm pozisyonlara eşit bölünen toplam yüzde onla sınırlıdır. Her yönde binde 0,5 kayma payı bulunur. Vergi, kuyruk önceliği ve gerçekleşme garanti edilmez. Dönüş takibi bir saat ve aynı seansla sınırlıdır.

FCM_ANDROID_PACKAGE isteğe bağlı olarak com.kisiselborsa.asistani.migration olmalıdır. Eski cihaz eşleştirmesini doğrulamadan değiştirmeyin. Google yetkileri, google-auth, FCM_DEVICE_FILE ve proje bilgileri gateway ortamında ayrıca doğrulanmadan BIST_COST_PUSH=1 etkinleştirmeyin. BIST_NEWS_SOURCES yalnız doğrulanmış iç haber kaynaklarının virgülle ayrılan adları içindir. Kimlik bilgileri, sağlayıcı doğrulayıcısı ve bu iki etkinleştirme paketle gelmez. Terminal veya OAuth dosya izinlerini genişletmeyin.

## Kalıcılık

--vault için Ubuntu sistem Python ortamında python3-cryptography gerekir. Kurucu önceden denetler. Mevcut kasa anahtarını koruyun. İzleme ve son 10 eşitleme sürümü watch.sqlite içinde AES-GCM ile korunur. Güncelleme öncesi mevcut kasa veritabanları private/before-* altına tutarlı SQLite kopyası ve SHA-256 ile alınır. Bu yerel kopyalar sunucu kaybına dayanmaz. Aynı sunucunun dışındaki şifreli disk yedeğini ve kasa anahtarını ayrıca koruyun. Yükseltme geri alınırsa eski yazılım yeni veritabanına yazmaz. Elle veritabanı kurtarma için yetkili yönetici çalışan servisi durdurmalı, mevcut dosyaları korumalı, özeti doğrulanmış aynı anahtarlı kopyayı bist kullanıcısına özel olarak yerine koyup sağlık denetimini yapmalıdır.

Android 8+ eşitleme ayrı ve benzersiz bir dosya parolası kullanır. /v1/sync ve /v1/assistant yolları yalnız özel HTTPS üzerinden erişilebilir olmalıdır. Şifreli belge en fazla 160000 bayt, istek toplamı 256 KiB. Cihaz değişiklikleri hemen kuyruğa alınır. Periyodik iş en az 15 dakika aralıkla Android zamanlamasına tabidir. İlk bağlantıda dolu ve farklı iki kopya birleştirilmez. Geçerli yerel yedeği dışa aktarmadan sürümü değiştirmeyin.

BIST_LOCAL_OLLAMA varsayılan kapalıdır. Yalnız yerel ve bulut özellikleri devre dışı bırakılmış Ollama kurulumundaki önceden kurulu model adı verilebilir. İletişim 127.0.0.1:11434/api/generate ile sınırlıdır. Model yalnız kanıt seçebilir. Sayısal sonuç veya işlem önerisi oluşturmasına izin verilmez. Bu paket model indirmez. Otomatik token yenileme eşleştirmede açıkça seçilirse ayrı Android Keystore şifrelemesi kullanılır. Gerçek Firebase yetkisi ve cihaz testi gereklidir.

## Bağımsız gözlem ve takvim

backend/watchdog.py aynı makinede mevcut PORT ve CLIENT_API_TOKEN ortamıyla çağrılır. Salt okunur denetimdir. Çıkış 0 yerel servislerin, taramanın ve disk eşiğinin geçtiğini gösterir. OAuth ve bildirim teslimi ayrı kalır. Otomatik bir gözlem zamanlayıcısı kurulmaz.

BIST_CALENDAR için doğrulanmış BIST bülteninden yerel JSON üretildiğinde BIST_CALENDAR_SHA256 ile sabitleyin. source resmî HTTPS bağlantısı, issued_ms ve expires_ms geçerlilik aralığıdır. days içindeki İstanbul tarihi YYYY-MM-DD anahtarına windows ve halts dizileri bağlanır. Aralıklar gün başından dakika cinsinden ve bitiş hariçtir. windows kayıtları başlangıç, bitiş ve OPENING, OPEN, CLOSING, RESTRICTED veya HALTED durumunu içerir. Tatilde boş liste kullanılır. halts kayıtları sembol, başlangıç ve bitiş içerir. Özet doğrulaması kaynağın resmîliğini tek başına kanıtlamaz. Takvim tanımlanmazsa sağlayıcının seans durumu ayrı izlenir.

## 2.1 sağlık zamanlayıcısı

Kurulum bist-sentinel.timer birimini ağ geçidine bağlar. 45 saniye sonra başlar, dakikada bir dört birimin etkinliğini, /health yanıtını ve son başarılı taramanın beş dakikadan eski olup olmadığını denetler. Bu kontrol lisans veya FCM teslimi kanıtı sağlamaz. Dış kesinti alarmı için sunucudan bağımsız, size ait HTTPS izleyicide beklenen kalp atışını 60 saniye, kayıp eşiğini en az üç dakika olarak yapılandırın. Yalnızca yönetici tarafından okunabilen /etc/bist-sentinel.env içinde BIST_HEARTBEAT değişkenine doğrulanmış hedefi tanımlayın. Başarılı kontrolde sadece ok=true gönderilir. Adres tanımlanmadan ağ dışına bildirim gönderilmez. Başka bir makineden HTTPS kontrolü için sentinel.py ayrıca BIST_REMOTE_HEALTH adresiyle çalışabilir. Bağımsız alıcı olmadan tam makine kesintisi bildirilemez.

BIST_REFERENCE_SOURCE tanımlanırsa iç fiyat kaydında reference alanına ikinci sağlayıcının normalize fiyatı gereklidir. Kaynak ayrımı, sembol, 500 ms zaman uyumu, fiyat ve hacim eşitliği aranır. Uyumsuzluk akışı geçersizleştirir. Bu kural sadece aynı anlık görüntüye ve ölçü birimine sahip akışlarda kullanılmalıdır.

## Resmî pay ana kaydı ve emniyetli duruş

Yeni portföy kaydı için sunucu yöneticisi, resmî pay ana kaydını doğruladıktan sonra BIST_SHARE_CATALOG ile yerel dosyayı, BIST_SHARE_SHA256 ile bağımsız doğruladığı özeti tanımlar. Dosya ve özet özel işletim yapılandırmasıdır. Uygulama içinde önceden güvenilen sahte katalog yoktur. Bir SHA-256 değeri tek başına resmî kaynağı doğrulamaz.

İç JSON sözleşmesinde source resmî bülten URL'si, as_of_ms ve expires_ms UTC milisaniye, complete doğru, count satır sayısıdır. shares dizisinin her satırı code, isim için name, isin ve state alanlarını içerir. ACTIVE, IPO_PENDING, HALTED, RENAMED, DELISTED, RESTRICTED ayrı durumlardır. Otomatik sembol değişimi yapılmaz. Geçerlilik en çok yedi gündür. Borsa ve KAP alan adlarıyla sınırlı dosya için içerik doğrulaması ve zamanında yenileme işletim sorumlusunundur. Android'de kendi HTTPS sunucunuzun Piyasa taraması bölümünde Resmî pay kataloğunu güncelle seçilir. Katalog yokken eski kayıtları silmeyin. Eski kodlu portföyü canlı öneriye katmayın.

BIST_REFERENCE_SOURCE etkin olduğunda tam derinlik, gerçekleşen işlem ve anlık kurum kayıtları için de ikinci normalize kayıt gereklidir. Parçalı derinlik bu kipte doğrudan kabul edilmez. Önce iki ayrı eksiksiz defter oluşturulmalıdır. Kurum ve işlem kimlikleri ortak olmalıdır. Bu kurallar sağlayıcı protokolü tarif etmez.

Şifreli sunucu değerleme arşivi için kasa ve eşitleme gerekir. Nakit bilgisi bulunmayan, güncelliği geçmemiş doğrulanmış fiyatları eksik olan veya farklı kaynakları karıştıran portföyde değer yazılmaz. Günün son uygun ortak fiyatı saklanır. Bu, resmî kapanış değeri değildir.

# Yerel Türkçe asistan kabul kaydı

Durum kısmi. Etkin model yok. Gerçek hesap, portföy veya üretim makinesi kullanılmadı.

## Ölçüm

Geliştirme ortamı dört CPU eşdeğeri ve 32 GiB RAM kotasına sahipti. Üretim Ubuntu donanımı bilinmiyor. TinyLlama 1.1B Chat IQ2_XXS ağırlıkları Apache-2.0 bildirimiyle npm üzerindeki slaunt-model-tinyllama-1b-part1 ve part2 0.1.0 veri paketlerinden alındı. İki paketin SHA-512 bütünlüğü ve birleştirilmiş dosyanın slaunt 0.1.17 models/MODEL.json içindeki SHA-256 değeri kontrol edildi. Paket betikleri çalıştırılmadı. Ağırlıklar depoya eklenmedi.

SHA-256 `9ee11adf737960ff06123d5c4fba24d12c5b05ba460a7afa88950fbf2b61add0`

Node 24 ve node-llama-cpp 3.22.4 ile CPU üzerinde üç iş parçacığı ve 2048 bağlam kullanıldı. screen.mjs dosyasının ilk argümanı yerel GGUF yoludur. tinyllama.txt dört sentetik Türkçe soruda gerçek modelin ürettiği sonuçları içerir. Model her seferinde örnekteki 3 numarasını kopyaladı. 0/4. Disk 322591712 bayt, tepe RSS 561804 KiB, istek süreleri 5986, 6041, 5468, 5367 ms. CPU sayaçları mikrosaniye cinsindendir. Bu bir kanıt seçimi ön elemesidir. Serbest Türkçe metin kalitesi ölçülmedi. Önceki Qwen3 0.6B sonucu 1/4, tekrarlanmadı. İkisi de engelli.

Qwen3 1.7B ve 4B için Hugging Face ve Ollama erişimi HTTP 403 ile engellendi. Gemma 3 27B için yaklaşık 16 GiB ağırlık ve ayrı kullanım koşulları nedeniyle bu ortamda üretim adayı olarak deneme yapılmadı. Doğrulanmış üretim kaynağı ve süre ölçümü olmadan hiçbir donanım uygunluğu iddiası yoktur.

## Çalışma biçimi

/v1/assistant özel kasa kimlik doğrulamasını kullanır. Kayıtlı maliyet, nakit, stop değişimleri, senaryo tutarları, portföy dışı fırsatlar, kurum davranışı ve yön sonuçları ilgili soruya göre seçilir. Evren taraması motorlarda kalır. Modelin bağlamına en fazla 32 kayıt ve 5300 kanıt karakteri girer. Eksik veya geçersiz verilerden işlem önerisi oluşturulmaz. Önceden hesaplanan yön istatistikleri ve kurumların son dönem ağırlıklı tahminleri kullanılır. Dil modelinin ağırlıkları değişmez.

Yerel Ollama yalnız 127.0.0.1 üzerinde kullanılır. Üretimden önce bulut aktarımı devre dışı, yalnız yerel çalışan Ollama kurulumu ve kapasite teyidi gereklidir. deploy/model_accept.py yalnız adı verilen kurulu adayları sınar. On iki Türkçe senaryonun her birinde doğru kayıt seçimi ve üç saniyenin altında süre aranır. Tam adı BIST_LOCAL_OLLAMA, kurulu özet BIST_MODEL_SHA256 ve başarılı testin kabul değeri BIST_AI_ACCEPTED olarak eşleşmelidir. Bu yapılandırma operatör denetimindedir. Betik modeli etkinleştirmez.

Model yanıtı kontrollü Türkçe cümle başlangıçları, kanıt başvuruları ve uyarılarla sınırlıdır. Hesaplar ve piyasa ifadeleri karar motorundan gelir. Serbest metin veya yeni fiyat kabul edilmez. Bu denetim yanlış kanıt seçimini tek başına önleyemez. Yanıt hazırlanırken gözlemler değişirse yanıt iptal edilir. Model yoksa kural özeti kullanılır.

## Yazılım testleri

tests.txt yalnız yapay zekâ kapsamındaki altı testi içerir. Yerel HTTP, sentetik piyasa verisi ve taklit Ollama yanıtları kullanıldı. Gerçek üretken modelin yeni 12 soruluk kabul testini geçtiğine ilişkin kanıt yoktur. Ücretli hizmet, sürüm yayımı, imza değişikliği ve dayanıklılık testi yapılmadı.

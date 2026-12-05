# Sentetik CV değerlendirme seti

Bu altı DOCX dosyası otomatik değerlendirme ve yerel demo için tamamen kurgusal olarak üretilmiştir. Gerçek aday verisi içermez. İsimler `Demo Aday` takma adlarıdır; e-posta adresleri ayrılmış `.invalid` alan adını kullanır.

## Deneme ilanı

`job_description.md` dosyasındaki ilanı uygulamaya ekle. Altı CV'nin tümüyle korelasyon hesaplamak için kriterleri zorunlu yapma; ayrı bir denemede zorunlu filtre davranışını inceleyebilirsin.

## Kullanım

1. Altı DOCX dosyasını aynı ilana yükle ve puanlamayı bitir.
2. Sıralama CSV'sini indir.
3. İnsan referansıyla Spearman rho hesapla:

```bash
python eval/evaluate.py ranking.csv --human-csv eval/synthetic/human_ranking.csv
```

Uygulama CSV'sindeki `filename` gövdesi (ör. `SYN-001`) insan referansındaki kimlikle eşleştirilir; uygulamanın UUID'si de raporda kalır. `human_ranking.csv` küçük, açıklayıcı bir referans sıralamasıdır; nesnel doğruluk veya işe alım kalitesi ölçüsü değildir. Altı örnek istatistiksel genelleme için yetersizdir.

Set, Bilgisayar Mühendisliği ile Bilgisayar Programcılığı mezuniyetlerini farklı deneyim profilleri içinde içerir. İnsan sıralaması bölüm adlarını eşdeğer sayma kuralı değildir; diploma eşdeğerliği konusu ayrı bir taksonomi ve değerlendirme çalışması olarak açık kalır.

DOCX dosyalarını standart kütüphaneyle yeniden oluşturmak için:

```bash
python eval/synthetic/generate_cvs.py
```

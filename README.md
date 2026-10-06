# SkillCorner Analytics Cup — Defansif Yorgunluk & Değişim Zamanlaması

> **Durum:** Taslak / planlama aşaması. Henüz implementasyona başlanmadı.
>
> **Not:** Bu dosya şu an **iç planlama dokümanı**. Yarışmanın final teslim kuralına göre asıl
> `README.md` en fazla **1000 kelime + toplam 2 tablo/görsel** olmalı — implementasyona geçtiğimizde
> bu detaylı planı `docs/PLANNING.md`'ye taşıyıp kök dizindeki `README.md`'yi kısa/öz submission
> formatına çevireceğiz.

## Proje Fikri — İki Bileşen

PySport x SkillCorner Analytics Cup 2.0, Football verisi (Avustralya A-League 2024/25) ile projenin
iki ayrı ama birbirine bağlı bileşeni var. **Bileşen 1, projenin asıl ilk hedefi ve temel çıktısı**;
Bileşen 2 onun üzerine kurulan uygulama.

### Bileşen 1 — Convert: Tracking → Pose Simülasyonu (bağımsız açık kaynak araç)

> **Hedef:** Sadece 2D XY tracking verisinden (10fps), gerçek body pose verisine (25fps, 29 eklem)
> yakın bir **simüle edilmiş pose** üretebilir miyiz?

- **Neden önemli:** Body pose verisi sadece 2 maçla sınırlı ve pahalı (3.3GB/maç, SkillCorner'ın
  kendi pipeline'ı gerektiriyor). Eğer tracking'den makul bir pose yaklaşıklaması çıkarılabilirse,
  bu **genel amaçlı, başka tracking datasetlerine de (diğer ligler, hatta diğer sporlar) uygulanabilir
  bir araç** olur — "Open-source potential" kriterinin tam karşılığı.
- **Başarı ölçütü (net, öznel olmayan):** 2 pose-maçında, tracking-only girdiden üretilen simüle pose
  ile gerçek pose arasındaki hata, joint bazında SkillCorner'ın kendi `p90_mae_cm` formatıyla ölçülür.
  Bu hata, SkillCorner'ın kendi pose tahmin hatasıyla (zaten dosyada mevcut) karşılaştırılarak
  "ne kadar tutarlı" olduğumuz nicel olarak raporlanır — "tuttu/tutmadı" öznelliği yerine somut rakam.
- **Girdi/Çıktı:** Girdi = tracking (x, y, hız, ivme, komşu oyuncu/top mesafesi gibi türetilmiş
  özellikler), çıktı = 29 joint için tahmini xyz + güven skoru.
- Bu bileşenin çıktısı (simüle pose, veya en azından ondan türetilen hareket özellikleri) **Bileşen
  2'nin girdisidir.**

### Bileşen 2 — Defans Üzerinden Enerji/Yorgunluk Analizi (uygulama)

> **Hedef:** Bileşen 1'in ürettiği (simüle veya gerçek) pose/hareket sinyalinden oyuncu yorgunluğunu
> çıkar, bunu **savunma performansıyla** (pozisyonlanma, kapanma hızı, pres yoğunluğu, takım
> kompaktlığı) ilişkilendir, ve "ne zaman değişiklik yapılmalı" sorusuna veri temelli bir gösterge
> üret.

Zincir:

1. 2 gerçek pose-maçından, oyuncu hareketindeki **yorgunluk sinyalini** çıkaran özellikler bul
   (adım frekansı, duruş bozulması, hareket genliği) — bu aynı zamanda Bileşen 1'in doğrulaması.
2. Bu sinyali, Bileşen 1'in simülasyonu üzerinden **tüm 20 maça** uygula.
3. Yorgunluk proxy'sini **savunma metrikleriyle** (pressing, recovery run, takım genişlik/derinlik
   bozulması) ilişkilendirerek "yorgunluk → savunma zafiyeti" bağlantısını göster.
4. Bu bağlantıyı gerçek oyuncu değişim (substitution) zamanlarıyla karşılaştırıp bir karar destek
   sinyali öner.

## Yarışma Teması ile Uyum

Analytics Cup 2.0'da sabit track yok ("There are no fixed tracks... free to explore any question"),
ama football için önerilen tema **"Defensive Positioning"**: *"How can tracking and contextual data
help us better understand the way players and teams defend? Explore team shape, spacing, pressure,
compactness, marking, defensive decision-making..."*

Projemiz bu temaya doğrudan bağlanıyor: yorgunluk, taarruzdan çok **savunmayı** bozar (geri koşu,
pres, marking mesafesi, kapanma hızı daha hızlı düşer). "Ne zaman değişiklik yapılmalı" sorusunu,
doğrudan savunma zafiyetinin büyüdüğü an olarak çerçeveliyoruz — bu hem özgün fikrimizi koruyor hem de
önerilen temaya somut bir köprü kuruyor.

## 5 Değerlendirme Kriterine Göre Konumlandırma

Jüri her projeyi 5 kriterde %20 ağırlıkla değerlendiriyor. Planın her aşaması bunlara şöyle hizalanıyor:

| Kriter | Bu projede nasıl karşılanıyor |
|---|---|
| **Relevance (%20)** | Savunma temasına doğrudan bağlı, gerçek bir koçluk/analist sorusu: "yorgunluk savunmayı ne zaman, ne kadar bozuyor ve kim çıkarılmalı?" |
| **Methodology (%20)** | 2 maçlık pose örnekleminin sınırlı olduğu açıkça belirtiliyor; iddialar "tahmin" değil "korelasyon/gösterge" olarak çerçeveleniyor; literatür referanslı özellik mühendisliği (bkz. Kaynaklar) |
| **Originality (%20)** | Bileşen 1 (tracking→pose simülasyonu) tek başına bilinen bir açık kaynak araç değil; Bileşen 2'deki savunma-spesifik yorgunluk göstergesi kombinasyonu da özgün |
| **Communication (%20)** | Pitch oyuncu bazlı zaman serisi grafiği + saha üzerinde savunma bozulma heatmap'i (toplam 2 görsel limiti göz önünde, net 1-2 ana görselle anlatım) |
| **Open-source potential (%20)** | Bileşen 1, bağımsız kullanılabilir bir modül olarak paketlenecek (başka tracking datasetlerine uygulanabilir); `src/` altında yeniden kullanılabilir fonksiyonlar açık lisansla paylaşılacak; mevcut `kloppy`/`databallpy` ekosistemine uyumlu veri yapıları kullanılacak |

## Yarışma Kuralları — Kritik Kısıtlar

- **Sadece verilen veri:** Bu yarışma için sağlanan SkillCorner veri seti (ve önceki Analytics Cup
  verileri) dışında **hiçbir veri kullanılamaz** — başka maç/lig tracking verisi eklemek **anında
  diskalifiye** sebebi. Literatür/makale referansı almak sorun değil (bu veri değil, metodoloji).
- **Final teslim paketi (18 Aralık 2026):**
  1. ≤1 dakikalık YouTube tanıtım videosu (biz seslendiriyoruz)
  2. Public GitHub repo, açık kaynak lisans (MIT/Apache 2.0), `LICENSE.md` dahil, "out of the box"
     çalışmalı, veri hariç tüm kaynaklar repoda
  3. `README.md` ≤1000 kelime, toplam ≤2 tablo/görsel, temiz bir ortamda reprodüksiyon talimatları
- **Proprietary yazılım yasak:** Excel/Tableau/PowerBI ile üretilmiş analiz kabul edilmiyor — tamamen
  kod (Python) tabanlı kalınacak.
- **Katılım:** Bireysel veya 2 kişilik takım, tek bölge (Europe veya USA) seçilir — **henüz
  netleştirilmedi**, karar verilmeli (bölge seçimi final etkinliğine fiziksel katılım zorunluluğunu
  belirliyor: Paris 17 Şubat 2027 veya Boston 24 Şubat 2027).
- **Değerlendirme süreci/jüri:** spor, veri ve açık kaynak alanından uzmanlar.

## Veri Kaynağı

Repo: https://github.com/SkillCorner/opendata — `data/opendata/` altına klonlandı (ayrı git reposu,
ana repoda tracklenmiyor, bkz. `.gitignore`).

Body pose'un tam verisi Hugging Face'ten indirildi:
https://huggingface.co/datasets/SkillCorner/opendata-bodypose → `data/opendata/data/bodypose/raw/`.

## Veri Envanteri

### 1. Maç bazlı veri — 20 maç (`data/opendata/data/matches/{match_id}/`)

| Dosya | Boyut (maç başına) | İçerik |
|---|---|---|
| `{id}_match.json` | ~30-40KB | Kadro, oyuncu pozisyonu, **giriş/çıkış frame'leri** (`start_frame`/`end_frame`), `minutes_tip`/`minutes_otip`, sakatlık/kart bilgisi, periyot sınırları. **Substitution ground-truth burada.** |
| `{id}_tracking_extrapolated.jsonl` | ~85-98MB (~60K satır, 10fps) | Her frame'de top + tüm oyuncuların x/y konumu (metre, saha merkezi orijin), `is_detected` flag'i. |
| `{id}_dynamic_events.csv` | ~4-5MB (322 kolon) | Pas, top sahipliği, **pressing/recovery_press/counter_press** gibi savunma-ilişkili event'ler, konum + zamanlama + oyun durumu bilgisiyle. |
| `{id}_phases_of_play.csv` | ~100-130KB (44 kolon) | Hücum/savunma faz segmentasyonu, **takım genişlik/derinlik (width/length) metrikleri** — kompaktlık bozulmasını ölçmek için doğrudan kullanılabilir. |

Resmi duyuruya göre bu sette **20 maçın tam XY tracking verisi** var (10'u yeni eklendi) — ilk mailde
belirtilen "10 maç" eski bilgiydi.

### 2. Sezon toplamları (`data/opendata/data/aggregates/`) — 175 maç, ~400 oyuncu

- `aus1league_physicalaggregates_20242025.csv` (65 kolon): toplam mesafe, sprint, HSR, ivmelenme, PSV99.
- `aus1league_passingaggregates_20242025.csv` (48 kolon): pas hacmi/isabet/xPass.
- `aus1league_obraggregates_20242025.csv` (130 kolon): off-ball run tipleri ve sonuçları.

**Kısıt:** Oyuncu-sezon seviyesinde, maç-içi zaman serisi değil — sadece referans/karşılaştırma amaçlı.

### 3. Body Pose (`data/opendata/data/bodypose/`) — sadece 2 maç

- `raw/1925299.jsonl` (Brisbane Roar v Perth Glory, 2024-12-21) — 153.252 satır, 25fps
- `raw/1996435.jsonl` (Sydney FC v Adelaide United, 2025-02-01) — 144.052 satır, 25fps
- 29 eklem noktası (bkz. `src/data/pose_loading.py` → `JOINTS`), 3D xyz + `p90_mae_cm` hata payı
- Pose/tracking frame oranı doğrulandı: tam 2.5x (25fps/10fps), iki maçta da tutarlı
- Sadece **detect edilen oyuncularda** pose var; maç boyunca oyuncu-frame'lerin yaklaşık **üçte biri**
  joint içeriyor

**Kısıt:** 2 maç = 4 takım, ~44 oyuncu, 1 lig → genelleme güveni düşük. Faz 2'yi "genelleyen model"
değil "yorumlanabilir korelasyon keşfi" olarak çerçeveliyoruz.

### 4. Hazır kod ve dokümantasyon (`data/opendata/`)

- `src/data/basic_loading.py`, `src/data/pose_loading.py` — loader'lar, frame dönüşümü, `download_match`/
  `verify_download`.
- `src/features/DynamicEventsAggregator.py`, `PhasesOfPlayAggregator.py`, `pose_orientation.py`.
- `notebooks/tutorials/` — 01-05 arası tutorial setleri; `05_Body_Pose/Part1_...` başlangıç noktası.

## Kaynaklar / Kullanılacak Açık Kaynak Araçlar

Yarışma kurallarının "Resources" bölümünde önerilenlerden projemizle doğrudan ilgili olanlar:

| Araç | Kullanım yeri |
|---|---|
| [kloppy](https://kloppy.pysport.org) | Tracking/event verisini standart formata yükleme — Faz 1'de ham jsonl/csv okuma yerine değerlendirilecek |
| [databallpy](https://github.com/Alek050/databallpy) | Tracking senkronizasyonu/analizi — pose/tracking frame hizalamasını kolaylaştırabilir |
| [floodlight](https://floodlight.readthedocs.io) | Genel spor verisi analiz araçları |
| [mplsoccer](https://mplsoccer.readthedocs.io) | Saha üzerinde görselleştirme (savunma bozulma heatmap'i için) |
| [skillcornerviz](https://github.com/SkillCorner/skillcorner-viz) | SkillCorner'a özel görselleştirme |
| [ML-KULeuven](https://github.com/ML-KULeuven) | Akademik referans kod (pressing/valuing actions gibi savunma metrikleri için) |
| [Hyunsung Kim](https://github.com/pkmklee) | Trajectory/tracking araştırmaları — yorgunluk/hareket modellemesi için metodolojik referans |
| [Soccer Analytics Handbook](https://github.com/devinpleuler/analytics-handbook) | Genel primer/metodoloji referansı |
| [unravelsports](https://github.com/UnravelSports/unravelsports) | Graph neural network tabanlı tracking analizi — ileri faz için olası genişleme |
| Visual Exploratory Behaviour (US Soccer Federation) | Pose/baş yönelimi analizine metodolojik referans — Faz 2'deki pose özellik mühendisliği için doğrudan ilgili |

Not: Bunlar kütüphane/kod referansı, **veri değil** — kuralın "sadece verilen veri" şartını ihlal etmiyor.

## Bilinen Riskler / Dürüst Sınırlamalar

- **Veri azlığı (pose):** 2 maç, düşük çeşitlilik → overfitting riski yüksek, train/val ayrımı aynı
  2 maç içinde yapılmak zorunda (data leakage'a dikkat).
- **Tracking/pose hizalama:** Ayrı pipeline'lardan geliyor, küçük uyumsuzluklar olabilir.
- **"Enerji/yorgunluk" için doğrudan etiket yok:** Tüm yorgunluk tanımı bizim türettiğimiz bir
  **proxy** — sonuçlar "tahmin" değil "gösterge/öneri skoru" olarak sunulmalı.
- **Season aggregates maç-içi değil:** Sadece referans amaçlı.
- **Değişim kararı çok faktörlü:** Taktik, skor durumu, sakatlık gibi yorgunluk-dışı nedenler de var;
  model "doğru" sub zamanlarını öngörmüyor, yorgunluk-savunma ilişkisini gösteriyor.
- **Sadece verilen veriyle sınırlı kalınmalı** — disqualification riski olduğundan, hiçbir aşamada
  başka bir kaynaktan maç/tracking verisi eklenmeyecek.

## Yol Haritası (Derinleştirilmiş)

### Faz 0 — Altyapı (tamamlandı)
- [x] `data/opendata` klonlandı (20 maç: match.json, tracking, dynamic_events, phases_of_play)
- [x] Sezon aggregate CSV'leri incelendi
- [x] Body pose tam verisi (2 maç) indirildi, `data/bodypose/raw/` altına yerleştirildi, frame oranı
      (2.5x) doğrulandı
- [x] Yarışma kuralları ve önerilen tema (Defensive Positioning) incelendi, plan buna göre çerçevelendi

### Faz 1 — Ortak veri modeli ve hedef (label) tanımı
- **Girdi:** `{id}_match.json` (sub in/out frame'leri), `{id}_tracking_extrapolated.jsonl`
- **Çıktı:** Oyuncu × frame bazlı tablo: `player_id, team_id, frame, x, y, period, is_on_pitch,
  minutes_played_so_far, frames_to_substitution`
- **İşler:**
  - `match.json`'dan oyuncu saha içi/dışı frame aralıklarını çıkar
  - Tracking'den oyuncu bazlı hız/ivme (frame-to-frame diff → m/s, m/s²) hesapla
  - `kloppy`/`databallpy` ile standart format değerlendirilsin; değilse 20×90MB jsonl için
    chunked okuma / `polars` kullan (pandas tek seferde ağır kalabilir)

---

### BİLEŞEN 1: Convert (Tracking → Pose Simülasyonu)

### Faz 2a — Simülasyon modeli (2 pose-maçı üzerinde eğitim/doğrulama)
- **Girdi:** Faz 1 tablosu + `bodypose/raw/{id}.jsonl` (29 joint) — sadece 1925299 ve 1996435
- **İşler:**
  - Tracking'den türetilen özellikler (hız, ivme, hareket yönü, top/en yakın rakibe mesafe) ile
    gerçek pose joint'leri arasında bir eşleme/model kur (basit bir regresyon/interpolasyon ile
    başla, karmaşıklaştırma ihtiyaç oldukça)
  - Train/val ayrımını **aynı maç içinde zaman bazlı** yap (örn. ilk yarı train, ikinci yarı val) —
    data leakage riskine karşı
- **Çıktı:** Her tracking frame'i için simüle 29 joint tahmini + güven aralığı
- **Doğrulama:** Simüle pose ile gerçek pose arasındaki hatayı joint bazında `p90_mae_cm` formatında
  ölç, SkillCorner'ın kendi hata payıyla karşılaştır, sonucu dürüstçe raporla (iyi/kötü ayrımı
  net rakamla yapılacak, "çalışıyor" gibi öznel ifadeyle değil)

### Faz 2b — Genelleme (18 pose'suz maça uygulama)
- **Girdi:** Faz 2a modeli + kalan 18 maçın Faz 1 tablosu
- **Çıktı:** 20 maçın tamamı için simüle pose / pose-türevi hareket özellikleri
- Bu çıktı Bileşen 2'nin ana girdisidir. Faz 2a'nın doğrulama sonucuna göre, eğer simülasyon hata
  payı çok yüksekse Bileşen 2, simüle pose yerine doğrudan tracking-only özelliklere geri düşebilir
  (bu bir "plan B" olarak not edilsin, başarısızlık projeyi durdurmamalı).

---

### BİLEŞEN 2: Defans Üzerinden Enerji/Yorgunluk Analizi

### Faz 3a — Pose'dan yorgunluk göstergesi çıkarımı (2 gerçek pose-maçı, keşifsel)
- **Girdi:** `bodypose/raw/{id}.jsonl` (gerçek pose), Faz 1 tablosu
- **Olası özellikler (literatür destekli, bkz. Kaynaklar):**
  - Adım frekansı / adım uzunluğu değişimi (ayak bileği/parmak joint'leri)
  - Duruş yüksekliği / gövde açısı bozulması (omuz-kalça-diz hizası)
  - Hareket genliği / joint hız varyansı
  - Baş/üst vücut salınımı (nose/neck joint'i, "Visual Exploratory Behaviour" referansına paralel)
- **Analiz:** Within-player zaman trendi (cross-player değil — 2 maçlık veride cross-player genelleme
  daha da zayıf)
- **Çıktı:** Yorumlanabilir "pose yorgunluk skoru" — aynı zamanda Bileşen 1'in simülasyon kalitesini
  dolaylı olarak doğrulayan bir referans (simüle pose'dan aynı skor çıkarılıp gerçek skorla
  karşılaştırılabilir)

### Faz 3b — Savunma metrikleriyle ilişkilendirme ve 20 maça genelleme
- **Girdi:** Faz 2b çıktısı (20 maç simüle pose/hareket özellikleri) + Faz 3a pose skoru (2 maç,
  referans) + `dynamic_events.csv` (pressing/recovery_press/counter_press) + `phases_of_play.csv`
  (team_out_of_possession width/length)
- **İşler:**
  - 2 pose-maçında, pose yorgunluk skoru ile (a) tracking-only/simüle-pose özellikleri ve (b)
    **savunma event/faz metrikleri** arasındaki korelasyonu ölç
  - En güçlü korelasyonu veren özelliği "yorgunluk proxy'si" seç
  - Proxy'yi 20 maça uygula, oyuncu bazlı zaman serisi **"savunma yorgunluğu" eğrisi** üret
- **Çıktı:** 20 maç × oyuncu × zaman bazlı savunma-yorgunluk proxy eğrisi + limitasyon notu

### Faz 4 — Değişim (substitution) zamanlamasıyla karşılaştırma
- **Girdi:** Faz 3b eğrileri + `match.json`'dan gerçek sub zamanları
- **Analiz:** Gerçek sub anındaki skor seviyesi, benzer dakikadaki sub olmayan oyunculara göre nasıl?
  Basit eşik/anomali tabanlı öneri mantığı kurulabilir mi?
- **Çıktı:** Vaka analizleri + açık limitasyon tartışması — **"karar destek sinyali"** olarak sunulacak

---

### Faz 5 — Final teslim hazırlığı
- [ ] Bölge seçimi (Europe/Paris veya USA/Boston) — katılım kararı netleştirilmeli
- [ ] Kök `README.md`'yi ≤1000 kelime + ≤2 görsel formatına indir (bu detaylı plan `docs/PLANNING.md`'ye taşınacak)
- [ ] `LICENSE.md` ekle (MIT/Apache 2.0)
- [ ] 1 dakikalık tanıtım videosu senaryosu
- [ ] "Out of the box" çalışabilirlik testi (temiz ortamda reprodüksiyon)

## Açık Sorular

- Bölge seçimi (Europe vs USA) ne zaman netleşecek?
- Faz 3'teki "transfer" için basit korelasyon mu, hafif regresyon modeli mi kullanılacak?
- Final README'de hangi 2 görsel/tablo seçilecek (savunma heatmap + oyuncu zaman serisi öncelikli aday)?

## Kurulum Notları

- `data/opendata` kendi başına ayrı bir git reposu (nested) — ana repo bunu `.gitignore` ile hariç
  tutuyor.
- Python 3.10, pandas mevcut; `kloppy`/`databallpy`/`polars` henüz kurulmadı, Faz 1'de değerlendirilecek.

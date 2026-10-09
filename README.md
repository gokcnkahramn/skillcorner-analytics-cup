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

**Literatür taramaları (deep-research):**
- `reports/Tracking pose yorgunluk literatürü.md` — ilk tarama: motion matching/PFNN seçimi, tracking-only
  ve pose-tabanlı yorgunluk göstergeleri (Mohr/Krustrup/Bangsbo, Dijkhuis ve ark.)
- `reports/2024 pose simülasyon teknikleri.md` — 2024+ tarama: 3 teknik ailesi (diffusion/transformer,
  pseudo-label ince ayar, GP/çekirdek regresyonu) + yeni doğrulama metodolojisi (BCa blok-bootstrap,
  k=2 HKSJ meta-analiz, FID/MPJPE ötesi metrikler)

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
- **Tracking'de sistematik boşluklar var (Faz 1'de tespit edildi):** Her maçta, oyun saati akarken
  **hiçbir oyuncunun** `player_data`'da görünmediği toplam ortalama **~25 dakikalık** (18.7-33.8dk
  arası, 20 maç) boşluk var — muhtemelen uzun duruşlar (VAR, sakatlık, replay). Bu, satır bazlı
  sayımların (örn. "kaç frame sahada kaldı") oyun saatinden ~20-30 dakika sapmasına yol açıyordu;
  `minutes_played_so_far` artık frame aritmetiğiyle (oyun saati) hesaplanıyor, satır sayımıyla değil.
  Faz 2/3'teki hız/ivme özellikleri bu boşluklardan sonra NaN üretiyor — yorgunluk özelliklerinde
  uzun boşluk sonrası ilk birkaç frame'i dikkatli ele almak gerekecek.

## Yol Haritası (Derinleştirilmiş)

### Faz 0 — Altyapı (tamamlandı)
- [x] `data/opendata` klonlandı (20 maç: match.json, tracking, dynamic_events, phases_of_play)
- [x] Sezon aggregate CSV'leri incelendi
- [x] Body pose tam verisi (2 maç) indirildi, `data/bodypose/raw/` altına yerleştirildi, frame oranı
      (2.5x) doğrulandı
- [x] Yarışma kuralları ve önerilen tema (Defensive Positioning) incelendi, plan buna göre çerçevelendi

### Faz 1 — Ortak veri modeli ve hedef (label) tanımı (tamamlandı)
- [x] `src/data_loading.py`: `match.json`'dan oyuncu saha içi/dışı frame aralıklarını çıkarma
      (`playing_time.by_period` kullanılıyor — `sequences` alanı bazı maçlarda yok)
- [x] Tracking'den oyuncu bazlı hız/ivme (frame-to-frame diff → m/s, m/s²) hesaplama
- [x] 20 maçın tamamı için `data/processed/{match_id}_player_frames.parquet` üretildi (~9-13sn/maç,
      pandas yeterli oldu, polars'a gerek kalmadı)
- [x] Doğrulama: `minutes_played_so_far` ile `match.json`'daki resmi `minutes_played` karşılaştırıldı
      — 623 oyuncu-maç kaydında medyan fark 0.055dk, maksimum 2.83dk (bkz. Riskler → tracking boşlukları)
- **Çıktı tablosu kolonları:** `match_id, frame, period, timestamp, player_id, team_id, x, y,
  is_detected, ball_x, ball_y, is_on_pitch, frames_to_substitution, speed_mps, accel_mps2,
  minutes_played_so_far`

---

### BİLEŞEN 1: Convert (Tracking → Pose Simülasyonu)

### Faz 2a.1 — İlk model (v1 — sadece Motion Matching, artık "Teknik 1" olarak anılıyor)
- [x] Literatür taraması (bkz. `reports/Tracking pose yorgunluk literatürü.md`) sonucu seçilen yöntem:
      **prosedürel/faz-tabanlı özellik çıkarımı + motion matching** (deep learning değil — AMASS/
      Human3.6M ölçeğinde veri gerektiren yöntemler 2 maçla gerçekçi değil, bkz. rapor)
- [x] `src/pose_loading.py`: ham pose jsonl'ını (3.2GB/maç) streaming parse edip sadece joint'i
      dolu satırları wide parquet'e yazıyor (~1.5M satır/maç, ~3.5dk/maç)
- [x] `src/pose_simulation.py`: hız/ivme/dönüş hızı (Bruderlin & Calvert) + ayak bileği dikey
      salınımından (lAnkle_z - rAnkle_z) çıkarılan gait fazı (PFNN'den esinle) özellik vektörü;
      gerçek pose kareleri root(tracking x,y)'e göre yerelleştirilip hareket yönüne hizalanarak
      bir "motion kütüphanesi" oluşturuluyor; `scipy.spatial.cKDTree` ile en yakın komşu arama
      (Motion Matching — FIFA/oyun motorlarında üretimde kullanılan öğrenmesiz teknik)
- [x] **Doğrulama — tek bir metrik yerine literatürden 4 farklı test açısı** (`src/pose_metrics.py`,
      `src/validate_pose_simulation.py`), çapraz maç (bir maçtan öğren, diğerinde test et, her iki
      yönde, 20K tekil-frame + 5K ardışık-segment örneklemi):

      1. **MPJPE** (Mean Per Joint Position Error, cm — Human3.6M pose-tahmin benchmark konvansiyonu,
         Ionescu ve ark.): ortalama **~29cm**, SkillCorner'ın kendi `p90_mae_cm` ortalaması **~12.6cm**
         — oran **~2.3x**. İki yön tutarlı (28.80cm / 29.16cm).
      2. **PA-MPJPE** (Procrustes-hizalı MPJPE — aynı benchmark konvansiyonu, root/heading
         yerleşimimizden bağımsız "saf poz şekli" hatası): ortalama **~16cm** (15.93cm / 16.17cm) —
         ham hatanın **~%45'i aslında root/heading hizalama belirsizliğinden geliyor**, poz şeklinin
         kendisi MPJPE'nin işaret ettiğinden daha isabetli.
      3. **Kemik uzunluğu tutarlılığı** (motion matching'in başka oyuncudan kare "ödünç alma" riskini
         ölçer — literatürde adı konmamış ama yöntemin doğal zayıflık noktası): simüle kemik
         uzunlukları gerçek değerlere **~%1-2 fark** ile çok yakın (örn. lKnee-lAnkle: 42.83cm sim vs
         42.50cm gerçek), sistematik vücut-ölçüsü uyumsuzluğu yok.
      4. **Ayak kayması oranı** (PFNN / Motion Matching literatüründeki standart fiziksel-gerçekçilik
         testi — Holden ve ark. 2017): simüle **~0.98**, gerçek pose'un kendi kaydında da **~0.79-0.83**
         (SkillCorner'ın kendi ölçüm gürültüsü zaten yüksek) — motion-matching'in eklediği ek
         süreksizlik artefaktı bu farkla sınırlı, abartılı değil.
      5. **Kütüphane çeşitliliği** (üretken model literatüründeki "diversity" kontrolünün basit hali):
         5000 sorgudan ~4930'u (**~%99**) benzersiz kütüphane karesi kullanmış, normalize entropi
         ~0.999 — mode collapse (sürekli aynı birkaç kareye dönme) yok.
- **Dürüst değerlendirme:** v1 "çalışıyor" ama SkillCorner'ın kendi tahmininden ~2.3x daha belirsiz
  (ham MPJPE'de); poz şekli doğruluğu (PA-MPJPE) daha iyi. Sıfır eğitimli, saf en-yakın-komşu bir
  yöntem için makul bir başlangıç, zayıf noktaları (ayak kayması, ham pozisyon hatası) net biçimde
  ölçülmüş durumda.

### Faz 2a.2 — 2024+ literatür taraması ve 3 teknikli karşılaştırma (tamamlandı)

İkinci bir literatür taraması (bkz. `reports/2024 pose simülasyon teknikleri.md`) 2024-2025
yayınlarında üç farklı teknik ailesi + MPJPE/FID'in ötesinde doğrulama yöntemleri buldu. Bulgulara
göre **2 ek teknik** uygulanıp, mevcut Motion Matching (artık "Teknik 1") ile karşılaştırıldı:

| Teknik | Yöntem | Literatür kaynağı |
|---|---|---|
| **1 — Motion Matching** | En yakın 1 komşuyu kopyala (öğrenmesiz) | Bruderlin & Calvert 1989, PFNN 2017 |
| **2 — Çekirdek-ağırlıklı k-NN** | En yakın k=15 komşunun Gauss-çekirdek ağırlıklı ortalaması (Nadaraya-Watson) | GP/çekirdek regresyonu ailesi (2024+ rapor) |
| **3 — Öğrenilmiş regresyon** | Random Forest, (hareket özellikleri → yerel poz) parametrik fonksiyon öğrenir | Pseudo-label ince ayar ailesi (Suzuki ve ark. 2024, AthletePose3D 2025) — video yerine tracking'e uyarlanmış |

**Doğrulama metodolojisi de yenilendi:** Artık tek nokta tahmini değil, literatürden (2024+)
**hareketli blok bootstrap + BCa %95 güven aralığı** (maç-içi, otokorelasyonu koruyarak) ve
**k=2 meta-analiz (Hartung-Knapp-Sidik-Jonkman düzeltmesi)** ile iki yönün sonucu istatistiksel
olarak havuzlanıyor (`src/stats_validation.py`).

**Küçük-örneklem (15K ardışık frame, 2 yön) sonuçları — `src/compare_techniques.py`:**

| Teknik | MPJPE (HKSJ havuzlanmış) | PA-MPJPE | Süre/yön |
|---|---|---|---|
| 1. Motion Matching | 28.14cm [26.14–30.13] | 15.78cm [15.51–16.04] | ~30sn |
| 2. Çekirdek-ağırlıklı k-NN | **20.79cm** [14.65–26.92] | **13.83cm** [11.04–16.61] | ~30sn |
| 3. RF regresyon | **20.18cm** [13.73–26.64] | **13.73cm** [9.71–17.74] | ~765sn |

**Yorum:** Teknik 2 ve 3, Teknik 1'den MPJPE'de ~%26-28 daha iyi (yön-bazlı GA'lar hiç örtüşmüyor —
güvenilir bir fark). Ama k=2 havuzlanmış GA'ları beklenenden geniş (between-fold varyans yüksek) —
yani ortalama performans daha iyi ama hangi maçtan öğrenilip hangisinde test edildiğine daha duyarlı;
bu nüansı "tek sayı daha düşük = daha iyi" demek yerine açıkça raporluyoruz. **Teknik 2 ve 3
birbirine pratikte eşit (GA'ları tam örtüşüyor) ama Teknik 3, Teknik 2'den ~25 kat daha yavaş**
(RF eğitimi).

- **ÖNEMLİ — bu ilk değerlendirme yanıltıcı çıktı:** Sadece MPJPE'ye bakarak burada Teknik 2/3'ü
  önermiştik. Ama tam-ölçek (18 maç) Faz 2b çalıştırıldığında ortaya çıkan bulgu bu tavsiyeyi
  **tersine çevirdi** — bkz. aşağıdaki Faz 2b bölümü: Teknik 2/3 düşük MPJPE'yi, hareketin doğal
  varyansını (özellikle diz fleksiyon dinamiğini) ezerek elde ediyor, bu da Faz 3'ün tam ihtiyaç
  duyduğu sinyali yok ediyor. **Nihai karar (Teknik 4 geliştirildikten sonra): Teknik 4 (adaptif
  hibrit)** — bkz. Faz 2a.3, hem Teknik 1'den düşük MPJPE hem de fleksiyon sinyalinin ~%78'ini
  koruyor.

### Faz 2b — Genelleme (3 teknik, tamamlandı — KRİTİK BULGU: Teknik 2/3 fleksiyon sinyalini yok ediyor)

**Çalıştırıldı (18 maç × 3 teknik, toplam ~17.3M satır/teknik).** Mantık kontrolü ilk bakışta üçü de
"geçti" gösterdi (diz açısı >%99 satır 10-180° aralığında), ama **diz açısı medyanları arasında
sistematik ve büyük bir fark** ortaya çıktı:

| Teknik | Diz açısı medyanı | std | IQR | p5 | **<100° (derin fleksiyon) oranı** |
|---|---|---|---|---|---|
| 1. Motion Matching | ~139° | **22.7°** | **31.3°** | 90.7° | **%8.8** |
| 2. Çekirdek-ağırlıklı k-NN | ~150° | 17.7° | 27.3° | 116.3° | %0.36 |
| 3. RF regresyon | ~151° | 17.5° | 27.6° | 119.1° | **%0.01** |

(1874553 maçı üzerinden doğrulandı — diğer 17 maçta da aynı örüntü, medyan değerler README'nin ilk
sürümünde listelenmişti.)

**Bu ne anlama geliyor:** Teknik 2 ve 3, komşu kareleri **ortalayarak/ağırlıklı birleştirerek**
çalıştığı için, sprint itişi veya keskin dönüş gibi anlardaki **derin diz fleksiyonu** (gerçek veride
oyuncu-frame'lerin ~%9'unda görülen <100° anlar) neredeyse tamamen kayboluyor — Teknik 3'te
pratik olarak **hiç yok** (%0.01). Bu, 2024+ literatür taramasının uyardığı tam o risk: ortalama/
regresyon tabanlı yöntemler pozisyon hatasını (MPJPE) düşürürken, hareketin **doğal varyansını/
gerçekçiliğini** eziyor (bkz. rapor — FID'nin "ezberleyen/ortalayan" bir üreticiyi ödüllendirmesi
eleştirisi, PP-Motion'ın fiziksel-algısal makuliyet ayrımı).

**Bu, projenin planını doğrudan etkiliyor:** Faz 3a'nın temel yorgunluk göstergesi olarak
**diz fleksiyon açısının düşüşünü** (literatürdeki 57°→37° bulgusu) kullanmayı planlıyoruz. Eğer
simülasyon yöntemi bu değişkeni zaten düzleştiriyorsa, üzerine kurulacak yorgunluk sinyali de
anlamsızlaşır — **ölçmek istediğimiz şeyi simülasyon adımında kendi elimizle yok etmiş oluruz.**

**Revize edilen öneri (Teknik 4 ile güncellendi, bkz. Faz 2a.3):** Faz 2a.2'deki "Teknik 2
production'a alınsın" tavsiyesi geri çekildi. İlk tepki "Teknik 1'e dön" oldu, ama ardından bu
ikilemi çözmeye çalışan bir **4. teknik (adaptif hibrit)** geliştirildi — bkz. aşağıdaki Faz 2a.3.
Bu, "düşük hata = iyi yöntem" gibi tek-boyutlu bir karşılaştırmanın yanıltıcı olabileceğinin somut
bir örneği — burada MPJPE'nin kendisi değil, **downstream kullanım amacına uygunluk** devreye girdi.

- [x] `src/apply_pose_simulation.py`: 3 teknik, 18 maç, `data/processed/pose_simulated/{teknik}/` altında ayrı ayrı üretildi
- [x] `src/report_faz2.py`: her teknik için ayrı mantık kontrolü + Excel raporu (`reports/technique_comparison/{teknik}/faz2b_full_scale_sanity_check.xlsx`)
- [x] **Yeni kontrol eklendi (bu bulgu sayesinde):** basit "aralıkta mı" testinin yetersiz olduğu görüldü — ileride diz açısı **std/IQR/p5** gibi dağılım-şekli metrikleri de otomatik rapora eklenmeli (şu an sadece medyan + %-aralıkta kontrolü var)

**Uygulama detayları:**
- `src/apply_pose_simulation.py`: 3 tekniğin hepsini 18 maça uygulayıp her birini **ayrı klasöre**
  yazıyor: `data/processed/pose_simulated/{teknik_adı}/{match_id}_pose_simulated.parquet`
  (18 maç × 3 teknik, toplam ~17.3M satır/teknik, ~15-20dk)
- İki pose-maçından **birleşik** kütüphane/model (3.08M örnek) kuruluyor; **faz özelliği
  kullanılmıyor** (`FEATURE_COLS_NO_PHASE`) — hedef maçlarda gerçek faz bilgisi olmadığından,
  faz boyutunu yapay olarak 0'a sabitlemek sistematik yanlılık yaratırdı
- Her 3 teknik için vektörize batch-predict (`query_pose_batch`, `query_pose_kernel_weighted_batch`,
  `query_pose_regression_batch`) — milyonlarca satırı tek seferde işliyor
- `src/report_faz2.py`: `data/processed/pose_simulated/` altındaki her tekniği otomatik bulup,
  her biri için ayrı mantık kontrolü yapıp ayrı CSV/Excel'e yazıyor
  (`reports/technique_comparison/{teknik}/faz2b_full_scale_sanity_check.xlsx`)

### Faz 2a.3 — Teknik 4: Adaptif Hibrit (tamamlandı, tam-ölçekte doğrulandı — production seçimi)

Teknik 1 (gerçekçi ama yüksek MPJPE) ile Teknik 2 (düşük MPJPE ama fleksiyonu yok eden) arasında
tek bir anatomik olarak tutarlı pose üzerinden (joint'leri farklı tekniklerden karıştırmadan) bir
orta yol aranmaya çalışıldı: **Teknik 2'nin k (kaç komşu ortalanıyor) parametresini sabit tutmak
yerine hareket durumuna göre uyarlamak** — dinamik anlarda k→1 (Teknik 1 gibi), durağan anlarda
k→15 (Teknik 2 gibi).

**İlk deneme başarısız oldu ve neden önemli bir ders verdi:** "Dinamiklik" ilk başta ivme+dönüş-hızı
büyüklüğü olarak tanımlanmıştı (sprint/keskin dönüş = dinamik varsayımıyla). Sonuç: eşik ne olursa
olsun gerçek derin-fleksiyonun en fazla **~%55'i** korunabiliyordu (platoya ulaşıyordu — eşiği
düşürmeye devam etmek işe yaramıyordu). **Kök neden:** derin diz fleksiyonu ani ivme/dönüş anlarında
değil, **her koşu adımının normal salınım fazında** (sabit hızda koşarken bile) oluşuyor — bu
biyomekanik olarak beklenen bir şey (yürüyüşte yok ama koşu/sprintte her adımda var). İvme/dönüş
kriteri bunu yakalayamıyordu çünkü düz, sabit-hızlı koşu düşük ivme/dönüş gösteriyor ama yine de
her adımda derin fleksiyon içeriyor.

**Düzeltme:** Kriter, ham **hıza** çevrildi (ortalamanın üstünde mi). Yürüme/durma güvenle
yumuşatılabilir (zaten az fleksiyon var), yüksek hızda (koşu/sprint, ivmeleniyor olsun olmasın)
k→1. Sonuç çarpıcı: `src/optimize_hybrid_threshold.py` ile grid-search yapıldı (bkz. script'in
dokümantasyonu), **`speed_z_threshold=0.1`** seçildi:

| Teknik | MPJPE (2-maç çapraz, 8K örneklem) | Gerçek derin-fleksiyonun korunma oranı |
|---|---|---|
| 1. Motion Matching | ~31.7cm | ~%100 (referans) |
| 2. Çekirdek-ağırlıklı k-NN | ~23.5cm | ~%4 |
| **4. Adaptif hibrit (speed_z_threshold=0.1)** | **~26.75cm** | **~%82** |

Teknik 4, Teknik 1'den **düşük MPJPE** (~%16 daha iyi) **ve** gerçek fleksiyon dinamiğinin büyük
kısmını (~%82) koruyor — gerçek bir kazan-kazan, Teknik 2'nin "ucuz ama anlamsız" kazancının aksine.

- [x] `src/pose_simulation.py`: `query_pose_adaptive_hybrid[_batch]` — tek bir k_max=15-NN sorgusu
      yapılıp her satır için sadece ilk `k_row` (hıza göre hesaplanan, ≤15) komşu maskelenerek
      kullanılıyor (cKDTree satır-bazlı değişken k'yı native desteklemediği için)
- [x] `src/optimize_hybrid_threshold.py`: eşik grid-search'ü (önce yanlış ivme/dönüş kriteriyle,
      sonra doğru hız kriteriyle) — negatif eşiklerin formülün işaretini ters çevirip anlamsız
      sonuç ürettiği de bu süreçte fark edildi (sadece pozitif aralık geçerli)
- [x] `src/apply_pose_simulation.py` ve `src/compare_techniques.py`'a Teknik 4 eklendi
- [x] **Dosya-varsa-atla mantığı eklendi:** `apply_pose_simulation.py` artık her teknik için
      18 maçın hepsi zaten üretilmişse o tekniği (ve gerekiyorsa pahalı RF eğitimini) tamamen
      atlıyor — sadece eksik olan (örn. yeni eklenen Teknik 4) üretiliyor
- **Durum: TAMAMLANDI — 18 maçlık tam-ölçek sonucu doğrulandı.**

**Tam-ölçek (18 maç) karşılaştırma — `report_faz2.py` çıktısı:**

| Teknik | Diz açısı medyanı | std | Derin fleksiyon (<100°) | MPJPE (2-maç çapraz, 15K frame) |
|---|---|---|---|---|
| 1. Motion Matching | 139.2° | 22.7° | **%8.50** (referans) | 28.14cm |
| 2. Çekirdek-ağırlıklı k-NN | 150.0° | 17.9° | %0.35 | 20.79cm |
| 3. RF regresyon | 151.5° | 17.8° | %0.01 | 20.18cm |
| **4. Adaptif hibrit** | 151.1° | **23.1°** | **%6.60 (~%78'i)** | **23.67cm** |

**Dikkat çeken nüans:** Teknik 4'ün diz açısı medyanı (151°) beklenenden yüksek çıktı — Teknik 1'e
değil Teknik 2/3'e yakın. Ama **std (23.1°, Teknik 1'inkine neredeyse eşit) ve derin-fleksiyon
oranı (gerçek oranın ~%78'i)** Teknik 1'e çok yakın. Yorum: hibrit iki alt-popülasyonu karıştırıyor
— yavaş frame'lerde (muhtemelen maçın çoğunluğu) smoothing uygulanıp dağılımın **merkezini**
yukarı çekiyor, ama yüksek hızlı (koşu/sprint) frame'lerde k=1'e düşüp gerçek varyansı/derin
fleksiyonu koruyor. Faz 3'ün asıl ilgilendiği sinyal (sprint sırasındaki fleksiyon düşüşü, bkz.
literatür 57°→37° bulgusu) tam da bu yüksek-hız alt kümesinde — yani medyan kayması Faz 3 için
muhtemelen önemli değil, ama bu varsayım Faz 3a'da (hız-dilimine göre ayrıştırılmış analiz) teyit
edilmeli.

**Nihai karar:** Teknik 4 (adaptif hibrit), Teknik 1'e göre **~%16 daha düşük MPJPE** sağlarken
derin-fleksiyon sinyalinin **~%78'ini** koruyor (Teknik 2/3'ün ~%0-4'üne karşı) — bu açık ara en iyi
denge noktası. **Faz 3a/3b'ye Teknik 4'ün çıktısıyla devam edilecek**, ama hız-dilimine göre ayrı
analiz yapılarak medyan-kayması etkisinin fatigue sinyalini bozup bozmadığı erken aşamada kontrol
edilmeli.

---

### BİLEŞEN 2: Defans Üzerinden Enerji/Yorgunluk Analizi

### Faz 3 — 2024+ literatür taraması (tamamlandı, bulgulara göre plan revize edildi)

`/deep-research` ile ikinci bir tarama yapıldı (futbol/koşu sporlarında pose-tabanlı yorgunluk,
yorgunluk-savunma ilişkisi, substitution-zamanlaması). **Not:** Workflow'un otomatik sentez adımı
bozuk çıktı verdi (placeholder veri döndürdü); bulgular, workflow'un ham journal'ından (23 kaynak,
51 doğrulanmış iddia) elle derlendi — ayrı bir rapor dosyası üretilmedi, bulgular doğrudan aşağıya
işlendi.

**Faz 3a planını değiştiren bulgular:**
- **Diz fleksiyonu-yorgunluk ilişkisi sanıldığından daha belirsiz:** 2025 tarihli bir derleme,
  literatürün bu konuda **tutarsız** olduğunu gösteriyor (bazı çalışmalar artış, bazıları azalış,
  bazıları değişim yok buluyor, koşu protokolüne bağlı) — daha önce dayandığımız tek yönlü "57°→37°"
  bulgusu literatürün tamamını temsil etmiyor.
- **Yer temas süresi basitçe artmıyor, yeniden dağılıyor:** Ön ayak temas süresi azalırken topuk/orta
  ayak temas süresi artıyor.
- **Çarpıcı bulgu:** 2026 tarihli bir çalışma, yorgunluk etkisinin **bacak mekaniğinden çok gövde/
  pelvis hareketinde** yoğunlaştığını gösteriyor — elimizdeki eklem setinde (midHip, neck, omuzlar)
  zaten var olan **gövde eğimi** göstergesi, diz fleksiyonu kadar (belki ondan daha) güvenilir olabilir.
- **Bireyselleştirme şart:** Birden fazla kaynak, yorgunluk etkisinin popülasyon-geneli değil
  **oyuncuya-özgü, ince** değişimler olduğunu vurguluyor — kompozit indeks oyuncunun **kendi maç-içi
  ortalamasına göre** normalize edilmeli (PSV99 mantığıyla tutarlı).

**Faz 3b'yi doğrulayan bulgu:** 2024 Scientific Reports makalesi tracking verisinden PLS-SEM ile
3-bileşenli bir kompozit fiziksel performans indeksi kurmuş (metodolojik şablon olarak faydalı) ama
savunma metrikleriyle **hiç ilişkilendirmemiş**. İki 2024/2025 makalesi (time-to-intercept / Pitch
Control tabanlı) sofistike pressing-yoğunluğu metrikleri üretmiş ama ikisi de "yorgunlukla
ilişkilendirme"yi **açıkça gelecek çalışma olarak bırakmış**. Sonuç: bu bağlantı 2024/2025'te de
hâlâ kurulmamış — projenin özgünlüğü teyit ediliyor, ama kopyalanacak bir şablon da yok.

**Faz 4'ün beklentisini ayarlayan bulgular:** 2025 UEFA EURO 2024 analizi (466 değişiklik, 51 maç):
değişikliklerin **%72'si taktiksel**, yorgunluk-kaynaklı değil; en etkili pencere 60-85. dakika — bu,
"sub kararı çok faktörlü" uyarımızı somut sayılarla destekliyor. 2026 tarihli bir Dijkhuis-takipçisi
(GPS+HR tabanlı, iyi kaynaklı) oyun-süresi tahmininde **zayıf performans** elde etmiş (R²=0.17, MAE
22.5dk) — bu, bizim "karar destek sinyali" hedefimiz için gerçekçi bir beklenti çıtası: yüksek
kesinlik iddia etmemeliyiz, ama simüle edilmiş yorgunluk seviyelerine göre eşik-dakika tahmini
üretme yöntemi (z-FAmatch benzeri) doğrudan uyarlanabilir bir metodolojik şablon.

### Faz 3a — Pose'dan yorgunluk göstergesi çıkarımı (2 gerçek pose-maçı, keşifsel)
- **Girdi:** `bodypose/raw/{id}.jsonl` (gerçek pose), Faz 1 tablosu, Teknik 4'ün simüle pose'u
- **Özellikler (2024+ literatüre göre revize edildi):**
  - **Gövde eğimi** (midHip-neck hattının dikeyden sapması) — yeni bulguya göre diz fleksiyonu kadar
    güvenilir, belki daha fazla; eşit öncelikle ele alınacak
  - Diz fleksiyon açısı (hip-knee-ankle) — ama tek yönlü bir "düşüş" beklentisi yerine, oyuncuya özgü
    trend olarak ele alınacak (literatür tutarsızlığı nedeniyle)
  - Yer temas süresi — forefoot/heel ayrımı yapılarak (basit "artış" değil, yeniden dağılım izlenecek)
  - Adım frekansı / adım uzunluğu değişimi
- **Normalizasyon:** Her özellik oyuncunun **kendi maç-içi ortalamasına göre** göreli skora
  çevrilecek (bireyselleştirme bulgusuna göre; popülasyon-geneli mutlak eşik kullanılmayacak)
- **Analiz:** Within-player zaman trendi (cross-player değil — 2 maçlık veride cross-player genelleme
  daha da zayıf)
- **Çıktı:** Yorumlanabilir "pose yorgunluk skoru" — aynı zamanda Bileşen 1'in simülasyon kalitesini
  dolaylı olarak doğrulayan bir referans (simüle pose'dan aynı skor çıkarılıp gerçek skorla
  karşılaştırılabilir)

### Faz 3b — Savunma metrikleriyle ilişkilendirme ve 20 maça genelleme
- **Girdi:** Faz 2b Teknik 4 çıktısı (20 maç simüle pose/hareket özellikleri) + Faz 3a pose skoru
  (2 maç, referans) + `dynamic_events.csv` (pressing/recovery_press/counter_press) + `phases_of_play.csv`
  (team_out_of_possession width/length)
- **İşler:**
  - 2 pose-maçında, pose yorgunluk skoru ile (a) tracking-only/simüle-pose özellikleri ve (b)
    **savunma event/faz metrikleri** arasındaki korelasyonu ölç
  - En güçlü korelasyonu veren özelliği "yorgunluk proxy'si" seç
  - Proxy'yi 20 maça uygula, oyuncu bazlı zaman serisi **"savunma yorgunluğu" eğrisi** üret
- **Çıktı:** 20 maç × oyuncu × zaman bazlı savunma-yorgunluk proxy eğrisi + limitasyon notu
- **Dürüstlük notu (2024+ bulgulara göre):** Bu ilişki literatürde henüz kurulmamış bir alan —
  sonuçlar "keşif/vaka çalışması" olarak sunulmalı, kurulu bir benchmark'a karşı doğrulanmış gibi değil.

### Faz 4 — Değişim (substitution) zamanlamasıyla karşılaştırma
- **Girdi:** Faz 3b eğrileri + `match.json`'dan gerçek sub zamanları
- **Analiz:** Gerçek sub anındaki skor seviyesi, benzer dakikadaki sub olmayan oyunculara göre nasıl?
  Basit eşik/anomali tabanlı öneri mantığı kurulabilir mi?
- **Beklenti ayarı (2024+ bulgulara göre):** Gerçek substitution'ların çoğu (~%72) taktiksel, yorgunluk
  dışı nedenlerle yapılıyor — modelin "doğru" sub anlarını yüksek isabetle tahmin etmesi beklenmemeli.
  İyi kaynaklı bir 2026 takip çalışması bile zayıf tahmin performansı (R²=0.17) elde etmiş; bizim
  hedefimiz de benzer şekilde mütevazı olmalı.
- **Çıktı:** Vaka analizleri + açık limitasyon tartışması — **"karar destek sinyali"** olarak sunulacak,
  kesin tahmin olarak değil

---

### Faz 5 — Final teslim hazırlığı
- [ ] Bölge seçimi (Europe/Paris veya USA/Boston) — katılım kararı netleştirilmeli
- [ ] Kök `README.md`'yi ≤1000 kelime + ≤2 görsel formatına indir (bu detaylı plan `docs/PLANNING.md`'ye taşınacak)
- [ ] `LICENSE.md` ekle (MIT/Apache 2.0)
- [ ] 1 dakikalık tanıtım videosu senaryosu
- [ ] "Out of the box" çalışabilirlik testi (temiz ortamda reprodüksiyon)

## Değerlendirilip Vazgeçilen Fikirler

- **Sezon-aggregate'den ortalama saha pozisyonu üretme ("Bileşen 0"):** 155 pose/tracking'i olmayan
  maç için, oyuncu-sezon aggregate istatistiklerinden (175 maçın toplamı) bir ortalama pozisyon/hareket
  örüntüsü türetmek düşünüldü. **Vazgeçildi:** `matches.json` sadece 20 tracking-maçını listeliyor,
  diğer 155 maç için hiçbir maç-seviyesi bilgi (rakip, tarih, skor, dakika bazlı olaylar) yok —
  aggregate veriler tamamen oyuncu-sezon toplamı. Bu, o maçlardaki gerçek olayları geri getirmenin
  bir modelleme sorunu değil, bilgi eksikliği sorunu olduğu anlamına geliyor; üretilebilecek tek şey
  "bu profildeki bir oyuncu tipik olarak nasıl davranır" türünden sentetik bir temsil olurdu, gerçek
  veri değil. Mevcut plan (Bileşen 1 + 2) bu karmaşıklığı eklemeden de yeterli görüldü.

## Açık Sorular

- Bölge seçimi (Europe vs USA) ne zaman netleşecek?
- Faz 3'teki "transfer" için basit korelasyon mu, hafif regresyon modeli mi kullanılacak?
- Final README'de hangi 2 görsel/tablo seçilecek (savunma heatmap + oyuncu zaman serisi öncelikli aday)?
- ~~Hangi teknik production'a alınacak?~~ **Çözüldü:** Teknik 4 (adaptif hibrit,
  `speed_z_threshold=0.1`) — 18 maçlık tam-ölçek sonuçta hem Teknik 1'den ~%16 düşük MPJPE hem de
  gerçek derin-fleksiyonun ~%78'ini koruduğu doğrulandı (bkz. Faz 2b). Faz 3a/3b'ye bu teknikle
  devam edilecek.
- **Yeni soru:** Teknik 4'ün diz açısı medyanının (151°) beklenenden yüksek çıkması (Teknik 1:
  139°) — hıza göre dilimlenmiş bir analizle (düşük/orta/yüksek hız) bu kaymanın sadece düşük-hız
  frame'lerinden mi geldiği, yüksek-hız/sprint dilimlerinde Teknik 1'e yakın mı kaldığı Faz 3a'da
  erken kontrol edilmeli.
- ~~Faz 2b raporuna diz açısı std/IQR/p5 gibi dağılım-şekli metrikleri eklenmeli mi?~~ **Çözüldü:**
  `compute_faz2b` artık `knee_angle_std_deg`, `knee_angle_iqr_deg`, `deep_flexion_lt100deg_pct`
  kolonlarını da üretiyor — Teknik 4'ün yukarıdaki doğrulaması bu sayede yapılabildi.

## Çalıştırma Sırası (Sıfırdan — tamamlandı, 2026-10-07 ilk koşu + 2026-10-09 Teknik 4 eklentisi)

Aşağıdaki sıra kullanıcı tarafından baştan sona çalıştırıldı, sonuçlar bu dosyaya işlendi
(bkz. Faz 2a.2, Faz 2a.3, Faz 2b). `apply_pose_simulation.py` ve `compare_techniques.py` artık
dosya-varsa-atla mantığına sahip — Teknik 1-3 zaten üretilmişse yeniden çalıştırmak saniyeler
sürer, sadece eksik teknik hesaplanır. Temiz bir ortamda sıfırdan üretmek için:

```
python -m src.data_loading all              # Faz 1 — 20 maç, ~3-4dk
python -m src.pose_loading 1925299           # Faz 2a hazırlık — ~3.5dk
python -m src.pose_loading 1996435           # Faz 2a hazırlık — ~3.5dk
python -m src.apply_pose_simulation          # Faz 2b — 4 teknik x 18 maç, RF eğitimi dahil ~15-20dk
python -m src.compare_techniques             # 4 teknik küçük-örneklem karşılaştırma — zaten üretilmiş teknikler atlanır (~1dk ilk 3'ü atlayarak, ~28dk sıfırdan)
python -m src.report_faz2                    # Teknik 1 derin metrikler + 4 tekniğin Faz2b kontrolü — ~15dk
```

**Çıktı konumları:**
- `data/processed/{match_id}_player_frames.parquet` — Faz 1 (20 dosya)
- `data/processed/{match_id}_pose_wide.parquet` — Faz 2a hazırlık (2 dosya)
- `data/processed/pose_simulated/{teknik_adı}/{match_id}_pose_simulated.parquet` — Faz 2b, **her teknik ayrı klasörde** (4×18 dosya)
- `reports/technique_comparison/{teknik_adı}/` — her tekniğin küçük-örneklem sonucu (`frame_errors_*.csv`,
  `summary.csv`, `sonuclar.xlsx`) + tam-ölçek Faz2b kontrolü (`faz2b_full_scale_sanity_check.csv/.xlsx`)
- `reports/technique_comparison/teknik_karsilastirma_ozeti.csv` — 4 tekniğin yan yana özeti
- `reports/faz2_motion_matching_detayli_rapor.xlsx` — Teknik 1'in derin metrik raporu (bone/foot-skating/diversity)

`report_faz2.py`'ın rolü **değişmedi, genişledi**: Faz 2a'nın derin metrik bataryasını (bone
consistency, foot-skating, library diversity — `compare_techniques.py`'da yok) hâlâ sadece Teknik 1
için hesaplıyor; Faz 2b kısmı artık `data/processed/pose_simulated/` altında bulduğu **her tekniği**
otomatik işleyip ayrı ayrı raporluyor.

## Kurulum Notları

- `data/opendata` kendi başına ayrı bir git reposu (nested) — ana repo bunu `.gitignore` ile hariç
  tutuyor.
- Python 3.10; kullanılan kütüphaneler: pandas, numpy, scipy (`cKDTree`, `find_peaks`, bootstrap için
  `scipy.stats`), scikit-learn (Teknik 3 — `RandomForestRegressor`), openpyxl (grafikli Excel raporları),
  pyarrow (parquet). `kloppy`/`databallpy`/`polars` henüz kurulmadı/kullanılmadı — pandas şimdiye kadar
  yeterli oldu.

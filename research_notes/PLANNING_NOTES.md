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

### Faz 2a.4 — Pencere-tabanlı motion matching (fikir aşaması, henüz implementasyona alınmadı)

**Motivasyon:** Faz 3a'da teşhis edilen kök sorun — Teknik 4'ün eşleştirmesi SADECE anlık kinematiğe
(hız/ivme/dönüş) bakıyor, birikmiş yük/faz bilgisi taşımıyor — pose simülasyonunun kendisinde de
potansiyel bir iyileştirme alanı işaret ediyor. 2024-2025 literatürüne hızlı bir tarama (deep-research
açmadan, sadece web search) yapıldı:

- **Guided Motion Diffusion (GMD, ICCV 2023)** — trajectory-conditioned motion synthesis'in temel
  referansı. Kilit fikir: "trajectory conditioning, her frame'in keyframe olduğu bir keyframe-conditioning
  özel durumu" — yani tek-frame değil, bir **yörünge penceresi** eşleştiriliyor/koşullanıyor.
  https://arxiv.org/pdf/2305.12577
- **IKMo (2025)** — trajectory + poz koşullu diffusion, mevcut yöntemlerin trajectory/poz girdisini
  "global" işlemesinin (yani pencere/yerel yapıyı göz ardı etmesinin) sub-optimal olduğunu savunuyor.
  https://web3.arxiv.org/abs/2505.21146
- **CMC (2026)** — trajectory kontrolünü destabilize eden hareket-temsili redundancy'si üzerine.
  https://arxiv.org/pdf/2605.13729
- **Avatars Grow Legs / AGRoL (CVPR 2023, Meta)** — sparse tracking sinyalinden (headset+controller)
  tam-vücut hareketi üreten diffusion modeli; bizim senaryomuzla (sparse girdi → tam poz) kavramsal
  olarak örtüşüyor ama VR/AR bağlamında, spor/tracking-only değil.
  https://arxiv.org/pdf/2304.08577
- **Genel gözlem:** 2024-2025'te sporda/tracking-only senaryoda bu konuya özel bir çalışma
  bulunamadı — alan hâlâ büyük ölçüde VR/AR motion synthesis'ten besleniyor. Bu, kendi
  yaklaşımımızın (motion matching + kinematik özellik mühendisliği) nispeten özgün kaldığını
  destekliyor (bkz. "Originality" kriteri).

**Çıkarılan fikir:** Oyun endüstrisindeki "gerçek" motion matching de aslında tek frame değil, kısa
bir **geçmiş pencere** (ör. son 0.4-0.6 saniyelik hız/heading dizisi) eşleştirir. Bizim mevcut
`_query_vector`'ımız sadece anlık `(speed, accel, turning_rate)` kullanıyor. Pencereli bir özellik
vektörüne geçmek (örn. son N frame'in bu 3 özelliğinin birleştirilmiş hali), gerçek faz bilgisi
olmasa bile bir trajectory penceresinin gait-cycle'daki konumunu dolaylı olarak kodlayabilir —
Faz 3a'da tespit edilen "anlık kinematik yeterli bilgi taşımıyor" sorununu kök nedeninden hedefler.

**Önerilen değerlendirme planı (henüz çalıştırılmadı):**
1. `src/optimize_hybrid_threshold.py` tarzında, ayrı bir deneysel script (`src/pose_simulation`'a
   DOKUNMADAN) ile pencere uzunluğu (ör. 5/10/15 frame @25fps) grid-search'ü — sadece 2 pose-maçının
   test örnekleminde (15-20K frame), mevcut üretim pipeline'ına hiç dokunmadan.
2. Metrikler: MPJPE/PA-MPJPE (mevcut Teknik 4'e karşı) + derin-fleksiyon korunma oranı — aynı
   `compare_techniques.py` bataryası.
3. Sadece test sonuçları mevcut Teknik 4'ü hem MPJPE hem fleksiyon-korunumunda net biçimde geçerse
   (`apply_pose_simulation.py`, `compare_techniques.py` gibi) production koduna entegre edilecek —
   aksi halde burada "denendi, işe yaramadı" olarak dürüstçe kayıt altına alınacak.
4. **Risk:** Pencere uzunluğu arttıkça motion-library'nin standardize özellik uzayı boyutu artar,
   bu da k-NN'de "boyutun laneti" etkisiyle en-yakın-komşu kalitesini bozabilir (özellikle 2 maçlık
   küçük kütüphanede) — bu riski test sırasında MPJPE'de gözlemlenebilir bir bozulma olarak takip et.

**Durum: Test edildi, SONUÇ YETERSİZ — pipeline'a eklenmedi.**

`src/experiment_windowed_matching.py` ile 2 pose-maçında çapraz test edildi (window=5/10/15,
saf k=1 pencereli motion matching):

| Yöntem | MPJPE (ort., 2 yön) | Derin-fleksiyon korunumu |
|---|---|---|
| Teknik 1 (anlık, referans) | 31.6cm | ~%99 |
| **Teknik 4 (production, adaptif hibrit)** | **26.6cm** | ~%80 |
| Pencereli motion matching (k=1, window=5/10/15) | 30.6-30.9cm | ~%96-99 |

**Sonuç:** Pencereleme fleksiyonu gerçekten iyi koruyor (Teknik 1'e yakın) ama MPJPE'de ciddi bir
iyileşme sağlamıyor — Teknik 4'ten hâlâ ~%15 daha kötü. Faz 2a.3'teki "hem düşük MPJPE hem korunan
fleksiyon" kazan-kazan kriterini karşılamıyor; sadece farklı bir denge noktasına düşüyor (Teknik
1'in biraz denoise edilmiş hali). **Pipeline'a entegre edilmedi, Teknik 4 production seçimi olarak
kalıyor.**

**Sonraki adım — denendi, KÜÇÜK AMA GERÇEK bir kazanç bulundu:**

`src/experiment_windowed_hybrid.py` ile, Teknik 4'ün adaptif-k mantığı (hıza göre k=1↔15) aynen
korunarak, sadece k-NN arama uzayı anlık özellik yerine pencereli özelliğe (window=5/10/15)
çevrildi. 2 pose-maçında çapraz test edildi:

| Yöntem | MPJPE (ort., 2 yön) | Derin-fleksiyon korunumu |
|---|---|---|
| Teknik 4 (production, anlık) | 26.64cm | ~%80.3 |
| **Pencereli hibrit (window=10)** | **26.12cm** | **~%82.2** |
| Pencereli hibrit (window=5) | 26.07cm | ~%79.2 (fleksiyon biraz düşük) |
| Pencereli hibrit (window=15) | 26.18cm | ~%82.0 |

**`window=10`, Teknik 4'e göre HEM düşük MPJPE (~%2 daha iyi) HEM yüksek fleksiyon korunumu
(~2 puan daha iyi) sağlıyor** — Faz 2a.3'teki kazan-kazan kriterini (saf windowed motion matching
denemesinin aksine) sağlıyor. Ama iyileşme marjinal (dramatik değil) — bu yüzden production'a
almadan önce daha büyük bir örneklemde (tam 18-maç ölçeğinde, `compare_techniques.py`/
`report_faz2.py` bataryasıyla) doğrulanmalı; şu an sadece 8K frame'lik hızlı bir testten geliyor.

**Tam-ölçek doğrulama (resmi battery, `src/experiment_windowed_hybrid_compare.py` — aynı
BCa blok-bootstrap + HKSJ k=2 metodolojisi, 15K ARDIŞIK frame, `compare_techniques.py`'ın
`_sequential_eval_sample`'ı kullanılarak) — SONUÇ TERSİNE DÖNDÜ, FİKİR REDDEDİLDİ:**

| | MPJPE (HKSJ pooled) | PA-MPJPE (HKSJ pooled) |
|---|---|---|
| **Teknik 4 (production, resmi battery)** | **~23.6cm** (yön bazlı CI: [22.77,24.16] / [23.27,24.53]) | **~15.2cm** |
| Windowed hibrit (window=10, resmi battery) | ~25.78cm (yön bazlı CI: [25.06,26.43] / [25.19,26.39]) | ~17.77cm |

İki tekniğin güven aralıkları **hiç örtüşmüyor** — bu, windowed hibritin Teknik 4'e göre
istatistiksel olarak anlamlı şekilde **daha kötü** olduğu anlamına geliyor (~2.1cm daha yüksek
MPJPE, ~2.5cm daha yüksek PA-MPJPE — PA-MPJPE'nin de kötü çıkması, sorunun sadece
root/heading hizalaması değil, gerçekten daha kötü komşu poz bulma olduğunu gösteriyor).

**Kök neden (ilk testin yanıltıcı olmasının nedeni):** İlk hızlı test (`experiment_windowed_hybrid.py`,
8K frame) RASTGELE örnekleme kullanıyordu; resmi battery ise production'daki 4 tekniğin de
değerlendirildiği protokolle aynı şekilde **uzun ardışık segmentler** (`_sequential_eval_sample`,
≥500 frame) seçiyor. İlk testteki "küçük kazanç" (26.12cm vs 26.64cm), rastgele örneklemin ürettiği
bir artefaktmış — doğru/tutarlı metodolojide tekrarlanmadı, aksine tersine döndü.

**NİHAİ KARAR: Windowed hibrit fikri (hem saf hem adaptif-k ile birleşik hali) REDDEDİLDİ.
Teknik 4 (adaptif hibrit, anlık özellik uzayı) production seçimi olarak kalıyor.** Bu, pose
simülasyon metodolojisinde ele alınan son iyileştirme denemesi — sonuç negatif olsa da dürüstçe
test edilip raporlandı (bkz. "Methodology" kriteri: başarısız denemeleri gizlememe).

**Ders:** Hızlı/küçük-örneklemli ön testler (random sampling, düşük N) yönlendirici olabilir ama
kesin karar için her zaman resmi/tutarlı battery (sequential sample + bootstrap CI) ile doğrulanmalı
— aksi halde yanlış pozitif bir "iyileştirme" production'a girebilirdi.

### Faz 2a.5 — Epistemik düzeltme: yanlış literatür alanına bakıyorduk

İki windowed deneme de başarısız olunca, 2024-2025 akademik ML literatürüne (diffusion-tabanlı
motion synthesis — GMD, IKMo, CMC, AGRoL) daha fazla bakmak yerine **neden bulamadığımızı**
sorguladık. Cevap: aradığımız yer yanlıştı. Bu akademik literatür VR/AR (headset+controller) sparse
tracking senaryosundan besleniyor, bizim senaryomuza (küçük örneklem, spor, gerçek-zamanlı retrieval)
hitap etmiyor. "Motion matching" teriminin asıl kaynağı akademik ML değil, **oyun endüstrisi**:

- **Simon Clavet, Ubisoft Montreal — GDC 2016, "Motion Matching and The Road to Next-Gen Animation"**
  https://gdcvault.com/play/1022985/Motion-Matching-and-The-Road — tekniğin orijinal tanıtımı.
- **GameAnim — "Motion Matching Explained(ish)"** https://www.gameanim.com/?p=14043 — konuşmanın
  erişilebilir bir özeti.
- **DualShockers — Ubisoft'un Motion Matching duyurusu** https://www.dualshockers.com/ubisoft-introduces-motion-matching-the-first-step-to-next-gen-animation/

**Kritik fark:** Gerçek motion matching, hiçbir zaman birden fazla gerçek pozu sürekli (frame-bazlı)
harmanlamıyor. Sistem her an TEK bir gerçek klip/kareyi oynatıyor; klip DEĞİŞİMİ anında (nadir)
kısa bir cross-fade uyguluyor. Bizim Teknik 2/3/4'ümüz ise HER frame'de k-komşuyu ağırlıklı
ortalamayla sürekli harmanlıyor — bu, "gerçek" motion matching'den bir sapma.

**Sonuç — kendi metodolojimizi sorguladık:** Teknik 1 (saf, blend'siz, tek-en-yakın-komşu) aslında
literatürdeki "doğru" motion matching'in ta kendisi — bu yüzden ~%100 derin-fleksiyon koruyor.
Teknik 2/3/4'ün MPJPE kazancı, k-komşuyu ortalayarak varyansı düşürmekten (bias-variance ödünü)
geliyor — ama bu ortalama, anatomik gerçekliği (fleksiyon sinyalini) bastırıyor. Bileşen 2'nin asıl
ihtiyacı ham eklem-pozisyon hassasiyeti değil, **doğru diz-fleksiyon dinamiği** olduğundan, bu MPJPE
kazancının Bileşen 2 için gerçekten değerli olup olmadığı sorgulandı — bkz. aşağıdaki test.

**Hipotez testi (`src/experiment_technique_choice_for_fatigue.py`) — HİPOTEZ DOĞRULANMADI,
ama değerli bir bulgu verdi:** Faz 3a/3b'nin tam doğrulama bataryası (tracking-korelasyonu,
yedek-tazelik testi, pressing-korelasyonu), Teknik 1 ve Teknik 4'ün 18-maçlık sentetik çıktısıyla
ayrı ayrı koşturuldu:

| | Teknik 1 (sentetik, 18 maç) | Teknik 4 (sentetik, 18 maç) |
|---|---|---|
| Tracking-korelasyon (ort. Pearson r) | -0.269 | -0.356 |
| Yedek-tazelik isabeti | %51.0 (125/245) | %51.4 (126/245) |
| Pressing-korelasyon (ort. Pearson r) | -0.035 | -0.037 |

(Gerçek 2 maçta iki teknik de birebir aynı sonucu veriyor — beklenen, çünkü gerçek maçlarda sentetik
teknik seçimi hiç devreye girmiyor.) **Üç metrikte de pratikte fark yok** — Teknik 4 hatta iki
metrikte marjinal olarak biraz daha iyi. Yani "Teknik 1 anatomik olarak daha doğru, Bileşen 2 için
daha savunulabilir olabilir" hipotezi **yanlış çıktı**.

**Yorum:** Bu aslında Faz 3a'daki kök-neden teşhisini güçlendiriyor — darboğaz "hangi teknik"
değil, tüm kinematik-eşleştirme ailesinin yapısal sınırı (birikmiş yorgunluk/kimlik bilgisi
taşımaması). Hangi teknik kullanılırsa kullanılsın (saf tek-komşu ya da harmanlanmış) sentetik
veride sonuç aynı kalıyor çünkü sorun teknik-spesifik değil.

**NİHAİ KARAR: Teknik 4, Bileşen 2 için de en az Teknik 1 kadar iyi (ve daha düşük MPJPE'ye sahip)
olduğu doğrulandığı için production seçimi olarak KESİNLEŞTİ — değiştirmek için hiçbir gerekçe yok.**

### Faz 2a.6 — Kimlik-koşullandırma (identity conditioning): "doğru yöntemle" test edildi, yine olumsuz

Soru şuydu: açık kaynağa sunduğumuzda başkalarının elinde çok daha fazla veri (çok maçlık, tekrar
eden oyunculu) olabilir — bu durumda "doğru" yöntem olan kimlik-koşullandırmayı (Faz 2a.5'te
literatürde bulduğumuz identity/content disentanglement fikri) en azından mekanik olarak doğru
kurup test etsek ne çıkar?

**Veri kısıtı sorunu çözüldü:** 2 pose-maçımız arasında ortak oyuncu yok (çapraz-maç testinde kimlik
sinyali yapısal olarak hiç var olamaz), bu yüzden **tek bir maçın 1. periyodu kütüphane, 2. periyodu
test** olacak şekilde (aynı oyuncular her iki periyotta da mevcut) kuruldu — kimlik bilgisinin
GERÇEKTEN var olduğu, çok-veri senaryosunu simüle eden en adil test. Yöntem: Random Forest
regresyon (Teknik 3 ailesi), sadece kinematik özellikler vs kinematik + oyuncu kimliği (one-hot).

| | MPJPE | Fleksiyon korunumu (gerçek ~%9-10) |
|---|---|---|
| Sadece kinematik (baseline) | 22.9cm / 22.4cm | ~%0.01-0.03 |
| Kinematik + oyuncu kimliği (one-hot) | 22.7cm / 22.2cm | ~%0.002-0.017 |

**Sonuç: Kimlik bilgisi MPJPE'de ufak bir iyileşme sağlıyor (~%1) ama asıl sorunu (fleksiyon
sinyalinin neredeyse tamamen yok olması) ÇÖZMÜYOR.** Kök neden kimlik eksikliği değil, RF/ortalama-
tabanlı regresyonun doğasında var olan aşırı-yumuşatma (Teknik 3'te zaten gördüğümüz aynı sorun) —
bu, veri ölçeği büyüse (daha çok maç, daha çok tekrar eden oyuncu) bile düzelmeyecek bir **mimari**
sınırlama, veri kıtlığı sınırlaması değil.

**NİHAİ KARAR: Kimlik-koşullandırma fikri, en uygun koşullarda (kimlik sinyali gerçekten mevcutken)
bile anlamlı katkı sağlamadığı için REDDEDİLDİ.** Bu, Faz 2a.5'teki literatür bulgusunun (identity/
content disentanglement çalışmaları çok daha büyük veri + farklı model mimarileri — fizik-tabanlı
kontrol veya derin öğrenme latent-uzay yöntemleri — kullanıyor) bizim RF-tabanlı basit yaklaşımımıza
doğrudan taşınamayacağını doğruluyor. Gelecekte bu yöne gidilecekse, RF yerine derin öğrenme tabanlı
bir disentanglement mimarisi (örn. VAE) gerekir — bu, mevcut proje kapsamının (saf scikit-learn/
scipy, "out of the box" basitlik hedefi) dışında kalan ayrı bir araştırma hattı olarak not düşülüyor.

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

### Faz 3a — Pose'dan yorgunluk göstergesi çıkarımı (kararlar kesinleşti)
- **Girdi:** `bodypose/raw/{id}.jsonl` (gerçek pose, 2 maç, 25fps) + Faz 2b Teknik 4 çıktısı (18 maç,
  simüle pose, 10fps) + Faz 1 tablosu
- **Özellik tanımları (kesinleşti):**
  - **Gövde eğimi:** midHip→neck hattının dikeyden sapma açısı, yandan görünümde (ileri/yükseklik
    ekseni — `visualize_skeleton_comparison.py`'daki `_to_side_view` ile aynı dönüşüm)
  - **Diz fleksiyonu:** hip-knee-ankle açısı, sol/sağ **minimum** (o an hangi bacak bükülüyse onu yakalar)
  - **Yer temas süresi:** ayak bileği yüksekliği `z < 0.08m` eşiğinin altında kaldığı süre
    (`pose_metrics.foot_skating_ratio`'daki eşikle tutarlı)
  - **Adım frekansı:** sadece 2 gerçek pose-maçında (25fps) hesaplanacak, referans/doğrulama amaçlı —
    18 simüle maçta (10fps) güvenilir hesaplanamadığı için ana kompozit indekse dahil edilmeyecek
- **Normalizasyon (kesinleşti, düzeltildi):** Oyuncunun **kendi sahaya giriş anına göre ilk 15
  dakikası** baseline (Mohr/Krustrup geleneğinin bireyselleştirilmiş hali) — maçın mutlak ilk 15
  dakikası değil, çünkü geç giren bir yedeğin mutlak ilk-15-dakika verisi hiç olmaz (baseline NaN
  çıkardı, bunu uygularken fark edip düzelttik)
- **Zaman çözünürlüğü (kesinleşti):** **5 dakikalık bloklar** (literatürle doğrudan karşılaştırılabilir,
  ham frame-bazlı veriden çok daha az gürültülü)
- **Kompozit indeks (kesinleşti):** Normalize edilmiş (gövde eğimi + diz fleksiyonu + yer temas süresi)
  skorlarının **basit eşit-ağırlıklı ortalaması**; ankle_contact_ratio zaten 0-1 arası bir oran
  olduğundan ona MUTLAK fark, açı bazlı iki özelliğe ORANSAL fark uygulanıyor (oransal fark, oran
  baseline'ı sıfıra yakın olduğunda patlıyordu — gözlemlenip düzeltildi)
- **Çıktı:** Oyuncu × 5-dakikalık-blok bazlı "pose yorgunluk skoru" (`src/fatigue_features.py`)

**Doğrulama — iki bağımsız test, 2 gerçek + 18 sentetik maçın tamamında (`src/validate_fatigue_index.py`):**

1. **Yedek-oyuncu tazelik testi:** Yedeğin sahaya girdiği ilk bloktaki skoru, aynı dakikada sahada
   olan tüm-maç oyuncularının ortalamasıyla karşılaştırılıyor (düşük = taze, beklenen).
2. **Tracking-only çapraz doğrulama:** Pose-skoru ile (aynı baseline mantığıyla hesaplanan) bağımsız
   hız-düşüşü oranı arasındaki korelasyon (negatif = beklenen).

| | Gerçek (2 maç) | Sentetik/Teknik 4 (18 maç) |
|---|---|---|
| Tracking-only korelasyon (ort. Pearson r) | -0.335 (2/2 beklenen yönde) | **-0.356 (16/18 beklenen yönde)** — neredeyse aynı güçte |
| Yedek-tazelik (yedek daha düşük oranı) | **%83.3** (15/18) | **%51.4** (126/245) — rastgeleye yakın |

**Kök neden analizi:** Teknik 4'ün pose eşleştirmesi SADECE anlık kinematiğe (hız/ivme/dönüş) bakıyor,
oyuncu kimliği/birikmiş yük bilgisi yok. Bu yüzden sentetik veride çıkarılan pose özelliği büyük
ölçüde anlık hızın başka bir temsili — tracking-hız korelasyonunun güçlü çıkması bu yüzden kısmen
**yarı-totolojik** (tam bağımsız bir doğrulama değil). Yedek-tazelik testi ise gerçekten bağımsız
bilgi gerektiriyor ("aynı hızda koşan iki oyuncudan biri neden daha az yorgun görünüyor") ve Teknik
4'ün bunu ayırt edecek mekanizması yok.

**Denenen düzeltme (başarısız, terk edildi):** Eşleştirme özelliklerine "oyuncunun o ana kadarki oyun
süresi" eklemek denendi (`FEATURE_COLS_NO_PHASE_WITH_LOAD`, artık kodda yok). Diagnostik: en yakın
komşu seçimini gerçekten değiştiriyordu (%97.6 farklı komşu) ama yedek-tazelik metriğini
**iyileştirmedi** (aynı %75/%60 çıktı iki yönde de) — mekanik olarak çalışan ama amaca hizmet etmeyen
bir değişiklik. Daha fazla ayar denemek yerine terk edildi, Teknik 4 orijinal (3 özellikli) haliyle
bırakıldı.

**Ek gözlem (henüz araştırılmadı, ileride bakılacak):** 18 sentetik maçtan **2'sinde** (1899585,
1996436) tracking-only korelasyon **ters yönde** çıktı. Maç-seviyesi hız karakteristiklerinde
(ortalama hız, HSR oranı, örneklem büyüklüğü) bu 2 maçı diğerlerinden ayıran sistematik bir fark
bulunamadı — muhtemelen gerçek istatistiksel varyans (-0.35 civarı bir popülasyon etkisiyle, 18
denemeden 2'sinin ters çıkması istatistiksel olarak beklenir) ama kesin değil.

**Pratik sonuç — Faz 3b/4'e taşınacak kural:** İnce-taneli/oyuncu-bazlı iddialar (örn. "bu oyuncu
tam bu dakikada yorgun") için **2 gerçek pose-maçı ana kanıt**; 18 sentetik maç sadece **toplu/
dağılım-seviyesi** iddialar (örn. "yorgunluk arttıkça pressing sıklığı genel olarak düşüyor") için
kullanılacak.

### Faz 3b — Savunma metrikleriyle ilişkilendirme (tamamlandı)
- **Analiz birimi: oyuncu-bazlı**, takım-bazlı değil — `dynamic_events.csv`'deki `event_subtype`
  alanı `pressure`/`recovery_press`/`pressing`/`counter_press` olan event'lerin oyuncu başına
  5-dakikalık-blok sıklığı kullanıldı (`phases_of_play.csv`'nin takım-bazlı genişlik/derinlik
  metrikleri kullanılmadı — analiz birimiyle uyuşmuyor)
- **Kod:** `src/defense_correlation.py` — pose yorgunluk skoru (`fatigue_score`) ile oyuncu-bazlı
  pressing event sayısı arasında Pearson/Spearman korelasyonu, 2 gerçek + 18 sentetik maçın tamamında

**Sonuçlar:**

| | Ortalama Pearson r | Beklenen yönde (negatif) | İstatistiksel anlamlı (p<0.05) |
|---|---|---|---|
| **Gerçek (2 maç)** | **-0.243** | 2/2 | **2/2** (p<0.0001 ikisinde de) |
| Sentetik/Teknik 4 (18 maç) | -0.037 | 15/18 | sadece 3/18 (1 maçta anlamlı **ters** yönde) |

**Bu, Faz 3a'daki tanıyı tam olarak doğruluyor:** Gerçek pose verisinde yorgunluk arttıkça pressing
sıklığının düştüğü, güçlü ve istatistiksel olarak sağlam bir bulgu (**literatürde kurulmamış bir
bağlantı — projenin özgün katkısı**). Sentetik veride ise sinyal neredeyse kayboluyor — çünkü bu test
de (yedek-tazelik testi gibi) Teknik 4'ün yapısal olarak sağlayamadığı ince-taneli/bireysel ayrımı
gerektiriyor (aynı hızda koşan ama farklı yorgunlukta iki oyuncuyu ayırt edememe).

- **Sunum kararı:** Ana bulgu olarak **2 gerçek pose-maçındaki sonuç** öne çıkarılacak (güçlü,
  anlamlı, savunulabilir); 18 sentetik maçın sonucu "beklenen bir sınırlama, önceden teşhis edildi
  ve teyit edildi" şeklinde dürüstçe not edilecek — gizlenmeyecek.
- **Dürüstlük notu (2024+ bulgulara göre):** Bu ilişki literatürde henüz kurulmamış bir alan —
  sonuçlar "keşif/vaka çalışması" olarak sunulmalı, kurulu bir benchmark'a karşı doğrulanmış gibi değil.

### Faz 4 — Değişim (substitution) zamanlamasıyla karşılaştırma (tamamlandı)
- **Çerçeve: tanımlayıcı vaka analizi**, formal istatistiksel test değil (Mann-Whitney gibi bir test,
  literatürdeki zayıf R² (0.17) bulgusuna göre abartılı kesinlik iddia eder)
- **Kod:** `src/substitution_case_studies.py` — sahadan **çıkarılan** oyuncunun, çıkarılmadan hemen
  önceki bloktaki yorgunluk skorunu, **aynı pozisyon grubunda sahada kalan** (henüz çıkmamış, sakat/
  kart almamış) oyuncuların aynı dakikadaki ortalamasıyla karşılaştırıyor. Sadece 2 gerçek pose-maçında
  çalıştırıldı (ince-taneli oyuncu-bazlı analiz için gerçek veri ana kanıt kuralı).

**Sonuç:** 18 vakanın **15'inde (%83.3)**, çıkarılan oyuncunun skoru aynı pozisyondaki sahada kalan
oyunculardan **daha yüksek** (ortalama fark +0.129) — yani beklenen yönde. Bu oran, Faz 3a'daki
**giriş-tazelik testinin aynı oranıyla (%83.3) simetrik** — sahaya taze giren yedekler düşük skor,
sahadan çıkarılan oyuncular yüksek skor gösteriyor, her ikisi de tutarlı bir hikaye anlatıyor.

- **Not:** Bir vakada (B. Warland, 1925299, 33. dk) aşırı yüksek bir skor (1.31) görüldü — tipik
  aralığın (~0.03-0.3) çok üzerinde, muhtemelen o bloktaki bir pose-gürültüsü anomalisi. Tanımlayıcı
  vaka analizi çerçevesinde olduğu gibi raporlanıyor (dışlanmıyor), ama tek bir aykırı değerin genel
  orana (%83.3) etkisi küçük (çıkarılsa bile 14/17 ≈ %82.4).
- **Beklenti ayarı (2024+ bulgulara göre):** Gerçek substitution'ların çoğu (~%72) taktiksel, yorgunluk
  dışı nedenlerle yapılıyor — bu oranın %100 olmaması zaten beklenen bir şey, aksine %83 oldukça güçlü.
- **Çıktı:** `reports/fatigue_validation/faz4_substitution_case_studies.csv` — **"karar destek
  sinyali"** olarak sunulacak, kesin tahmin olarak değil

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

### Faz 4b — Değişim-önerici simülatör (tamamlandı, bağımsız açık kaynak araç)

Faz 3a (yorgunluk indeksi) + Faz 4'ün (pozisyon-içi karşılaştırma) metodolojisini, **herhangi bir
maç için çalışan genel amaçlı bir araca** dönüştürdük — Bileşen 1'in (pose simülatörü) ruhuna uygun,
bağımsız kullanılabilir ikinci bir açık kaynak parça.

- **Kod:** `src/substitution_simulator.py` — `python -m src.substitution_simulator <match_id> [--interval 15] [--top-n 1]`
- **Ne yapıyor:** Verilen maç için (gerçek pose veya Teknik 4 simüle pose'u, otomatik algılanıyor)
  yorgunluk indeksini hesaplıyor, her 5-dakikalık blokta **her pozisyon grubunun en yorgun oyuncusunu**
  işaretliyor. Koçun/analistin maç boyunca trendi takip edebilmesi için (sadece son anlık görüntü
  değil) **her 15 dakikada bir, pozisyon başına tüm oyuncuların** skorunu gösteren bir kontrol-noktası
  tablosu basıyor (en yorgun oyuncu ⚠ ile işaretli); ayrıca en güncel bloğun özet önerisini de basıyor.
  Tüm blokların tam tablosunu CSV'ye yazıyor.
- **Neden pozisyon-içi karşılaştırma:** Faz 4'te doğruladığımız yöntemle birebir aynı (aynı pozisyonda
  sahada kalanlara göre göreli yorgunluk) — rastgele bir eşik değil, %83.3 isabetle doğrulanmış bir kural.
- **Hem gerçek hem sentetik veride çalışıyor** (2 gerçek + 18 sentetik maçın hepsinde test edildi) —
  ama yukarıdaki TODO'da belirtilen sınırlama burada da geçerli: sentetik maçlardaki öneriler, gerçek
  pose-maçlarındaki kadar güvenilir değil, bu açıkça belirtilmeli.
- **Çıktı:** `reports/fatigue_validation/substitution_recommendations_{match_id}.csv`

## TODO (Faz 5'ten önce)

- [ ] **Sentetik veriyi (Teknik 4) iyileştir.** Faz 3a/3b'de gösterildi ki Teknik 4, ince-taneli/
  oyuncu-bazlı sinyalleri (yedek-tazelik, pressing korelasyonu) taşımıyor çünkü eşleştirme sadece
  anlık kinematiğe bakıyor. Denenen basit düzeltme (oyun süresi özelliği eklemek) işe yaramadı —
  daha temelli bir yaklaşım gerekebilir (örn. farklı bir retrieval stratejisi, veya sentetik veriyi
  sadece toplu/dağılım-seviyesi iddialar için kullanmaya devam edip bunu kalıcı bir sınırlama olarak
  kabul etmek). Zaman kalırsa tekrar bakılacak, final teslimi bloke etmiyor.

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
python -m src.visualize_skeleton_comparison  # Gerçek vs Teknik 4 iskelet görseli (sakin + sprint anı) — ~2dk
python -m src.validate_fatigue_index         # Faz 3a — 2 gerçek + 18 sentetik maçta yorgunluk indeksi doğrulaması — ~1dk
python -m src.defense_correlation            # Faz 3b — yorgunluk x pressing sıklığı korelasyonu, 20 maç — ~1dk
python -m src.substitution_case_studies      # Faz 4 — substitution vaka analizi, 2 gerçek maç — ~10sn
python -m src.substitution_simulator <match_id>  # Faz 4b — herhangi bir maç için değişim önerisi — ~5sn
```

**Çıktı konumları:**
- `data/processed/{match_id}_player_frames.parquet` — Faz 1 (20 dosya)
- `data/processed/{match_id}_pose_wide.parquet` — Faz 2a hazırlık (2 dosya)
- `data/processed/pose_simulated/{teknik_adı}/{match_id}_pose_simulated.parquet` — Faz 2b, **her teknik ayrı klasörde** (4×18 dosya)
- `reports/technique_comparison/{teknik_adı}/` — her tekniğin küçük-örneklem sonucu (`frame_errors_*.csv`,
  `summary.csv`, `sonuclar.xlsx`) + tam-ölçek Faz2b kontrolü (`faz2b_full_scale_sanity_check.csv/.xlsx`)
- `reports/technique_comparison/teknik_karsilastirma_ozeti.csv` — 4 tekniğin yan yana özeti
- `reports/faz2_motion_matching_detayli_rapor.xlsx` — Teknik 1'in derin metrik raporu (bone/foot-skating/diversity)
- `reports/fatigue_validation/fatigue_index_validation_all_matches.csv` — Faz 3a'nın 20 maçlık
  doğrulama sonucu (yedek-tazelik + tracking-only korelasyon, her maç için)
- `reports/fatigue_validation/faz3b_pressing_correlation_all_matches.csv` — Faz 3b'nin 20 maçlık
  yorgunluk × pressing-sıklığı korelasyon sonucu
- `reports/fatigue_validation/faz4_substitution_case_studies.csv` — Faz 4'ün 18 vakalık substitution
  karşılaştırma tablosu (2 gerçek maç)
- `reports/figures/pose_simulasyon_karsilastirma.png` — Gerçek vs Teknik 4 iskelet karşılaştırması
  (sakin an + sprint/derin fleksiyon anı, yandan görünüm) — final teslimin 2 görsel hakkından biri için aday

`report_faz2.py`'ın rolü **değişmedi, genişledi**: Faz 2a'nın derin metrik bataryasını (bone
consistency, foot-skating, library diversity — `compare_techniques.py`'da yok) hâlâ sadece Teknik 1
için hesaplıyor; Faz 2b kısmı artık `data/processed/pose_simulated/` altında bulduğu **her tekniği**
otomatik işleyip ayrı ayrı raporluyor.

## Faz 5 — savunma hipotezinin genişletilmesi (Faz 3c: marking distance — ÇALIŞTIRILDI, SONUÇLAR AŞAĞIDA)

**Sorun tespiti:** Yarışmanın önerdiği "Defensive Positioning" teması altı alt-boyut listeliyor:
*"team shape, spacing, pressure, compactness, marking, defensive decision-making"*. Bizim mevcut
hipotezimiz (Faz 3b, yorgunluk × pressing-sıklığı) bunlardan sadece **pressure**'a dokunuyor —
team shape/spacing/compactness/marking tamamen ele alınmamıştı. Bu, kullanıcı tarafından fark edilen
gerçek bir kapsam zayıflığıydı ("sadece yorgunluk analizi yapıyoruz gibi geldi").

**Çözüm (yeni veri gerekmedi):** `src/defense_correlation.py`'a **Faz 3c — marking distance** eklendi:
- `compute_marking_distance()`: her oyuncunun her frame'de **en yakın rakibe olan mesafesini**
  (sadece Faz 1 tracking x,y,team_id'den, pose'a hiç gerek yok) hesaplayıp 5-dakikalık bloklara
  ortalıyor. Bu, **pose-simülasyonunun yapısal sınırlarına (Faz 2a.5/2a.6'da teşhis edilen
  kimlik/geçmiş eksikliği) hiç tabi değil** — tüm 20 maçta eşit derecede güvenilir olması bekleniyor
  (pressing/pose-fatigue gibi sadece 2 gerçek maçta güçlü olma riski yok).
- `correlate_fatigue_with_marking_distance()`: yorgunluk skoru ile marking distance arasındaki
  korelasyonu test ediyor. **Beklenen yön POZİTİF** (pressing'in aksine) — yorgun oyuncu daha gevşek
  markaj yapar, mesafe açılır.
- `__main__` bloğu güncellendi: artık hem Faz 3b (pressing) hem Faz 3c (marking distance) aynı
  koşuda hesaplanıp ayrı CSV'lere yazılıyor (`faz3b_pressing_correlation_all_matches.csv` +
  `faz3c_marking_distance_correlation_all_matches.csv`). `run_pipeline.py`'da ek adım gerekmedi —
  zaten `python -m src.defense_correlation` çağrılıyordu, modül genişledi.
- **Dürüstlük notu (koda da yazıldı):** Possession (top kimde) bilgisi filtrelenmiyor — bu, "markaj"ı
  değil, genel "en yakın rakibe mesafe"yi ölçüyor (savunma fazına özel değil). Bilinçli bir
  basitleştirme, gizlenmiyor.
- **Performans notu:** Frame-bazlı groupby (~500K+ satır/maç) kullanıyor, `compute_pressing_frequency`
  (event-bazlı, seyrek) kadar hızlı değil — 20 maçta muhtemelen birkaç dakika sürecek.

**SONUÇLAR (20 maçın tamamında çalıştırıldı, `faz3c_marking_distance_correlation_all_matches.csv`):**

| | Ort. Pearson r | Yön | Anlamlılık |
|---|---|---|---|
| **Gerçek (2 maç)** | **+0.29 (1925299) / +0.34 (1996435)** | **beklenen (pozitif)** | p<1.5e-10 / p<2.3e-13 — ikisi de çok güçlü |
| Sentetik (18 maç) | **ort. ~-0.17** | **TERS (negatif)** | **18/18 maçta negatif**, çoğu p<0.05 |

**Gerçek maçlarda bu, projenin EN GÜÇLÜ tek bulgusu** — pressing korelasyonundan (r=-0.243) bile
daha yüksek etki büyüklüğü ve daha anlamlı (p<1e-10 seviyesinde). Yorgunluk arttıkça markaj
mesafesinin açıldığı iddiası çok sağlam destekleniyor.

Ama sentetik veride **rastgele değil, sistemli bir ters dönüş** var — önceki testlerdeki "rastgeleye
yakın" sonuçtan farklı, 18/18 maçta aynı (yanlış) yönde. **Olası mekanizma:** marking distance sürekli
ölçülen bir değişken, yüksek-yoğunluklu pres anlarında (sıkı kapanma) doğal olarak küçülüyor. Teknik
4'ün sentetik fatigue_score'u ise yüksek hızda/dinamik anlarda (tam o pres anlarında) retrieval
davranışı gereği yapay olarak yükseliyor (Faz 2a.5'teki "anlık yoğunluk, gerçek yorgunlukla
karıştırılıyor" teşhisiyle birebir tutarlı) — bu ikisi çakışınca sahte negatif korelasyon doğuyor.

**Karar:** Gerçek-maç bulgusu README'ye taşınmalı (projenin en güçlü kanıtı). Sentetik-maç tersine
dönüşü dürüstçe not düşülecek — gizlenmeyecek, ama Faz 2a.5/2a.6'daki teşhisi daha da güçlendiren
ek bir kanıt parçası olarak çerçevelenecek.

## Faz 5 — adım 2: speed_ratio'nun kendi başına yedek-tazelik testi (ÇALIŞTIRILDI — BAŞARILI, gerçek bir iyileştirme)

**Soru:** Pose-tabanlı yedek-tazelik testi 18 sentetik maçta rastgeleye yakın (~%51) — bunun kök
nedeni Faz 2a.5/2a.6'da teşhis edildi (retrieval kimlik/geçmiş taşımıyor). Peki `compute_speed_index`
(speed_ratio) — pose'a hiç dayanmayan, DOĞRUDAN ÖLÇÜLMÜŞ tracking verisi — kendi başına aynı testte
daha iyi sonuç verir mi? Bu yapısal sınırlamaya hiç tabi olmaması gerekir çünkü simüle/retrieval
değil, gerçek ölçüm.

**Yapılan kod değişiklikleri:**
- `src/fatigue_features.py`: `substitute_vs_starter_gap()`'a `score_col` parametresi eklendi
  (varsayılan `"fatigue_score"`, geriye uyumlu) — artık herhangi bir (player_col, block,
  block_start_min) yapısına sahip skor sütunuyla kullanılabiliyor.
- `src/validate_fatigue_index.py`: `validate_match()` artık `speed_df` üzerinde de
  `substitute_vs_starter_gap` çağırıyor. **Dikkat — işaret (sign) düzeltmesi gerekti:**
  `fatigue_score`'da düşük=taze ama `speed_ratio`'da YÜKSEK=taze (daha hızlı koşuyor) — bu yüzden
  `-speed_ratio` (`inverted_speed_ratio`) kullanılarak aynı "düşük=taze" kuralına çevrildi, aksi halde
  sonuç ters yorumlanırdı. Çıktıya `n_subs_speed`, `n_subs_fresher_speed`, `diff_avg_speed` kolonları
  eklendi; özet bölümü artık pose-tabanlı ve speed-tabanlı "taze oranı"nı yan yana basıyor.
- `run_pipeline.py`'da değişiklik gerekmedi — zaten `python -m src.validate_fatigue_index` çağrılıyor.

**SONUÇLAR (20 maçın tamamında çalıştırıldı, `fatigue_index_validation_all_matches.csv`):**

| | Pose-tabanlı (önceki) | Speed-tabanlı (yeni) |
|---|---|---|
| Gerçek (2 maç) | %83.3 (15/18) | **%88.9 (16/18)** |
| Sentetik (18 maç) | %51.4 (126/245, rastgeleye yakın) | **%67.3 (165/245)** |

**Hipotez doğrulandı — bu gerçek bir iyileştirme.** Tracking-only `speed_ratio`, sentetik maçlarda
pose-tabanlı skordan **+16 puan** daha isabetli bir "tazelik" göstergesi veriyor (%51→%67), çünkü
gerçek ölçülmüş veri olduğu için retrieval'ın kimlik/geçmiş-eksikliği sorununa hiç tabi değil.
Gerçek maçlarda da hafif bir iyileşme var (%83.3→%88.9).

**Karar:** 18 sentetik maç kapsamında, yedek-tazelik iddiası için **birincil kanıt artık speed_ratio
olmalı**, pose-tabanlı fatigue_score sadece 2 gerçek maçta zenginleştirici/tamamlayıcı katman olarak
kalmalı. Bu, projenin "sentetik veride bireysel sinyal zayıf" eleştirisine karşı somut, çalışan bir
kısmi çözüm — README'ye yansıtılmalı.

## Faz 2a.7 — pozisyona-özel kısıtlı kütüphane (test edildi, REDDEDİLDİ)

**Fikir:** "Sentetik veriyi vücut tipine göre iyileştirebilir miyiz?" sorusundan çıktı. SkillCorner
açık verisinde boy/kilo/uzuv ölçüsü HİÇ YOK (match.json ve aggregate dosyaları kontrol edildi,
yok) — ama her oyuncunun **spesifik pozisyonu** (match.json `player_role.acronym`, örn. LB/LCB/RCB)
hem 2 gerçek hem 18 sentetik maçta mevcut. Kimlik-koşullandırmadan (Faz 2a.6) farklı olarak, bir
pozisyonda (örn. "CB") birden fazla FARKLI oyuncu var (veri kıtlığı duvarına çarpmıyor).

**Yapılan test (`src/experiment_position_specific_matching.py`, artık silindi):** Kütüphaneyi,
hedef oyuncuyla AYNI spesifik pozisyondaki (LB, veya LCB+RCB="CB") oyunculara ait karelerle
kısıtlayıp, aynı test setinde (tüm oyuncuları kapsayan) mevcut Teknik 4 ile karşılaştırıldı —
çapraz-maç, 2 yön × 2 bucket (LB, CB) = 4 ölçüm.

**Sonuç: 4 yönün 4'ünde de MPJPE kötüleşti** (veya aynı kaldı), fleksiyon karışık/çoğunlukla kötü.
**Kök neden:** Pozisyona kısıtlamak kütüphaneyi ~45 oyuncudan 2-5 oyuncuya düşürüyor — k-NN
kalitesi aday çeşitliliğine bağlı, havuzu küçültmenin "daha az seçenek" kaybı "anatomik tutarlılık"
kazancından ağır basıyor. **Yine aynı temel darboğaza çıkıyor: 2 maçlık veri, ince-taneli hiçbir
koşullandırmayı (kimlik, pencere, pozisyon) desteklemeye yetmiyor.**

**NİHAİ KARAR: REDDEDİLDİ.** Açık kaynak anlatımını güçlendiren bir yan bulgu: "daha büyük bir
maç/oyuncu veri setiyle bu yöntem muhtemelen işe yarar" iddiası artık somut bir deneyle destekleniyor.

## Faz 2a.8 — taban kalibrasyonu + bacak-segmenti retargeting (test edildi, REDDEDİLDİ)

**Fikir:** İki parçalı. (1) Gerçek pose verisinde oyuncular arası "taban" (ayak-z referansı) ölçüldü
— **~5-8cm kayma var** (1. yüzdelik ayak-z: maç 1'de -6.5cm ile +1.1cm arası, maç 2'de -4.4cm ile
+0.8cm arası), bu da `ANKLE_CONTACT_THRESHOLD_M=0.08` eşiğiyle aynı büyüklükte — potansiyel bir
kalibrasyon gürültüsü kaynağı. (2) Çekilen pozun bacak uzunluğu (hip→knee→ankle), hedef oyuncunun
değil, kaynak kütüphane oyuncusunun gerçek ölçüsü — klasik "motion retargeting" ile (açıları koruyup
sadece segment uzunluğunu hedefe göre ölçekleyerek) düzeltilebilir mi diye test edildi.

**Yapılan test (`src/experiment_retargeting.py`, artık silindi):** 2 gerçek maçın kapalı döngüsünde
(hedef oyuncunun GERÇEK bacak uzunluğu ve taban seviyesi bilinirken), Teknik-1-tarzı (k=1) retrieval
üzerinde 4 varyant karşılaştırıldı: baseline, +taban kalibrasyonu, +bacak retargeting, +ikisi birden.

**Sonuç: Tutarsız, kazan-kazan yok.** Taban kalibrasyonu bir yönde ankle-contact oranını gerçeğe
yaklaştırdı (0.111→0.129, gerçek 0.142), diğer yönde etkisizdi. Bacak retargeting bir yönde
neredeyse etkisizken, diğer yönde ankle-contact oranını gerçeğin TERSİ yönünde bozdu (0.142→0.200,
gerçek 0.112). MPJPE'de her iki düzeltme de her iki yönde ölçüm-gürültüsü seviyesinde kaldı
(±0.01-0.08cm) — çünkü birkaç cm'lik taban kayması, toplam ~31cm'lik MPJPE'nin yanında ihmal
edilebilir kalıyor. Bacak retargeting'in bir yönde zararlı çıkması: uzunluğu düzeltmek, retrieval'ın
zaten yanlış seçtiği POZ ŞEKLİNİ (kalça pozisyonu, genel duruş) düzeltmiyor, üstüne yeni bir hata
türü bindirebiliyor.

**NİHAİ KARAR: REDDEDİLDİ** — iki yönde tutarlı bir kazanç yok. Taban kalibrasyonunun bir yönde
gösterdiği kısmi iyileşme, "gözlemlenen sorun gerçek ama düzeltmesi basit bir doğrusal ofsetten daha
karmaşık" sonucunu destekliyor, ileride (daha büyük veri + daha sofistike retargeting modeliyle)
tekrar bakılabilecek bir not olarak bırakılıyor.

## Faz 3a.1 — Kalman/üstel-düzleştirme + CUSUM ile yedek-tazelik testi (test edildi, REDDEDİLDİ)

**Fikir kaynağı:** Farklı alanlara bakıldı (spor dışı): endüstriyel "predictive maintenance"
literatürü, gürültülü sensör ölçümlerinden bir birimin gerçek/yavaş aşınma trendini Kalman filtresi
ile çıkarıp CUSUM ile sürdürülebilir kaymayı tespit ediyor — bizim "gürültülü pose_fatigue_score
altında gerçek bir yorgunluk trendi var" şeklimizle örtüşüyor gibi görünüyordu. Bu yöntem, pose
üretimine hiç dokunmadan, zaten hesaplanmış zaman serisi üzerinde çalıştığı için önceki 3 denemenin
(kimlik, pencere, pozisyon) çarptığı veri-kıtlığı duvarına hiç çarpmıyor.

**Yapılan test (`src/experiment_smoothed_freshness.py`, artık silindi):** `pandas.ewm` ile her
oyuncunun kendi blok dizisi (sabit-kazançlı Kalman filtresinin basit eşdeğeri, α=0.2/0.4/0.6)
düzleştirildi, yedek-tazelik testi hem pose hem speed_ratio sinyaliyle, 20 maçın tamamında tekrar
koşturuldu.

| | Ham | α=0.2 | α=0.4 | α=0.6 |
|---|---|---|---|---|
| Sentetik — pose | %51.4 | %49.4 | %51.0 | %51.0 |
| Sentetik — speed | **%67.3** | %63.3 | %65.3 | %66.1 |

**Sonuç: Hiçbir düzleştirme seviyesi ham veriyi geçemedi — tam tersine, düzleştirme arttıkça (α
küçüldükçe) sonuç tutarlı şekilde kötüleşti**, α→1 (düzleştirme yok) ile ham veriye geri döndü.

**Kök neden (önemli bir metodolojik ders):** Endüstriyel sensör gürültüsü, gerçek durumun etrafında
SİMETRİK ölçüm hatasıdır — altındaki durum yavaş/kararlı değişir. Bizim durumumuzda bir oyuncunun
GÜNCEL bloktaki skoru kısmen GERÇEK bir anlık fiziksel duruma (o blokta sprint mi attı) karşılık
geliyor — bunu geçmişle düzleştirmek gürültüyü temizlemiyor, güncel bilgiyi geçmişin ortalamasıyla
bulandırıyor (lag/gecikme sorunu). **Sorun "gürültülü ama altında güçlü bir sinyal var" değil —
sinyalin kendisi zaten yeterince bilgilendirici değil; zayıf bir sinyali filtrelemek onu
güçlendirmiyor ("garbage in, garbage out").**

**NİHAİ KARAR: REDDEDİLDİ.** Bu, dördüncü ardışık ret (kimlik, pencere, pozisyon, şimdi filtreleme)
— hepsi aynı köke çıkıyor: retrieval'ın ürettiği sinyal, üretim adımında düzeltilsin ya da sonradan
filtrelensin, temelde yeterli bilgi taşımıyor.

## Faz 2a.9 — Synthetic Control Method esinli, sezonluk profil ile yeniden sıralama (test edildi, REDDEDİLDİ)

**Fikir kaynağı:** Spor dışı bir alana (ekonometri/nedensel çıkarım) bakıldı — "Synthetic Control
Method" (Abadie ve ark.): ikizi olmayan bir birimin karşı-olgusal seyrini, bir **donör havuzundan**
ağırlıklı kombinasyonla kurma yöntemi. Bizim problemimize haritalandı: hedef oyuncunun gerçek pozu
yok ama kütüphanedeki ~45 donör oyuncudan sentetik bir temsil kurulabilir — hangi donörün seçileceğine
sadece anlık kinematikle değil, **sezonluk fiziksel profille** (SkillCorner'ın
`aus1league_physicalaggregates` dosyası — ligdeki ~268 oyuncunun hepsinde mevcut, sadece 2 pose-
maçıyla sınırlı değil) karar vererek. Önceki iki koşullandırma denemesinden (kimlik — veri kıtlığı;
pozisyon-kısıtlama — çeşitlilik kaybı) farklı olarak, bu YUMUŞAK bir yeniden-sıralama (tam aday
havuzu korunuyor, sert kısıtlama yok) ve zengin/her-oyuncuda-mevcut bir sinyal kullanıyor — teorik
olarak her iki duvarı da atlatması bekleniyordu.

**Yapılan test (`src/experiment_synthetic_control_matching.py`, artık silindi):** En yakın 50
kinematik komşu arasından, hedefin sezonluk profiline (metersperminute, hsr/dk, sprint/dk, psv99 —
z-skorlanmış) en yakın olanı seçecek şekilde yeniden sıralama yapıldı (λ=0.5/1.0/2.0), çapraz-maç
(2 yön), Teknik-1-tarzı (k=1) retrieval ile.

| Yön | Baseline MPJPE | En iyi λ (2.0) | Fark |
|---|---|---|---|
| 1925299→1996435 | 31.32cm | 31.50cm | +0.18cm (kötü) |
| 1996435→1925299 | 31.83cm | 31.70cm | -0.13cm (iyi) |

**Sonuç: Etki ölçüm-gürültüsü seviyesinde (<%1), bir yönde iyi bir yönde kötü — tutarlı bir kazanç
yok.** Fleksiyon korunumu pratikte değişmedi. **Kök neden:** en-yakın-50-kinematik-komşu zaten
birbirine çok benzer (hepsi benzer hız/ivme/dönüşte) — bu homojen küme içinde sezonluk profil farkı,
seçimi anlamlı şekilde değiştirmeye yetecek kadar güçlü bir ayırt edici değil; kinematik benzerliğin
yanında marjinal kalıyor.

**NİHAİ KARAR: REDDEDİLDİ.** Bu, ardışık **beşinci** ret (kimlik, pencere, pozisyon, filtreleme,
şimdi profil-tabanlı yeniden sıralama) — hepsi farklı açılardan aynı temel sınıra çıkıyor.

## Sentetik veride bireysel-seviye sinyali iyileştirme çabası — KAPATILDI (5 farklı yöntem, 5 ret)

Faz 2a.6'dan buraya kadar, "18 sentetik maçta bireysel oyuncu-seviyesi yorgunluk sinyalini nasıl
güçlendiririz" sorusuna **5 farklı, birbirinden bağımsız ve literatüre dayanan yöntemle** dürüstçe
yaklaşıldı:

1. **Kimlik-koşullandırma** (one-hot player_id, RF) — REDDEDİLDİ (veri kıtlığı: 2 maçta hiç
   tekrar eden oyuncu yok)
2. **Pozisyona-özel kısıtlı kütüphane** (LB/CB bucket'ları) — REDDEDİLDİ (havuz küçülünce çeşitlilik
   kaybı, kazançtan ağır bastı)
3. **Taban kalibrasyonu + bacak-segmenti retargeting** (motion retargeting) — REDDEDİLDİ (iki yönde
   tutarsız, MPJPE'de ölçüm-gürültüsü seviyesinde etki)
4. **Kalman/üstel-düzleştirme + CUSUM** (endüstriyel predictive-maintenance esinli) — REDDEDİLDİ
   (düzleştirme sinyali güçlendirmiyor, zayıflatıyor — "garbage in, garbage out")
5. **Synthetic Control Method esinli profil-yeniden-sıralama** (ekonometri esinli) — REDDEDİLDİ
   (etki ölçüm-gürültüsü seviyesinde, tutarsız yön)

**Ortak sonuç:** Beşi de farklı bir açıdan aynı yapısal duvara çarptı — ya (a) 2 maçlık veri
ince-taneli hiçbir koşullandırmayı desteklemeye yetmiyor, ya da (b) retrieval'ın ürettiği ham sinyal
zaten yeterince bilgilendirici değil, hiçbir sonradan-düzeltme bunu telafi edemiyor. Bu, rastgele bir
şans eseri değil — 5 bağımsız, farklı-mekanizmalı yöntemin hepsinin aynı sonuca çıkması, sınırın
gerçek ve yapısal olduğunu güçlü şekilde destekliyor.

**Karar: Bu araştırma hattı kapatıldı.** Teknik 4 production seçimi olarak kalıyor. Projenin
duruşu değişmiyor: ince-taneli/oyuncu-bazlı iddialar için 2 gerçek pose-maçı ana kanıt, 18 sentetik
maç toplu/dağılım-seviyesi sinyal (ve artık speed_ratio ile kısmen güçlendirilmiş yedek-tazelik
sinyali, bkz. Faz 5 adım 2) sağlıyor. Bu sınırın bu kadar sistematik şekilde araştırılıp
belgelenmesi, projenin "Methodology" kriterini zayıflatmak yerine güçlendiriyor.

## Kurulum Notları

- `data/opendata` kendi başına ayrı bir git reposu (nested) — ana repo bunu `.gitignore` ile hariç
  tutuyor.
- Python 3.10; kullanılan kütüphaneler: pandas, numpy, scipy (`cKDTree`, `find_peaks`, bootstrap için
  `scipy.stats`), scikit-learn (Teknik 3 — `RandomForestRegressor`), openpyxl (grafikli Excel raporları),
  pyarrow (parquet). `kloppy`/`databallpy`/`polars` henüz kurulmadı/kullanılmadı — pandas şimdiye kadar
  yeterli oldu.

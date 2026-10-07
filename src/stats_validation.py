"""2024+ literatüründen istatistiksel doğrulama katmanı (teknikten bağımsız).

Kaynak: reports/2024 pose simülasyon teknikleri.md — "2 maçlık ground-truth'u
istatistiksel olarak sağlam raporlamanın somut reçetesi" bölümü.

Seviye 1 — maç-içi hareketli blok bootstrap (MBB) + BCa %95 güven aralığı:
ardışık frame'lerin hatası otokorelasyonlu olduğundan (hareket sürekliliği),
naif i.i.d. bootstrap güven aralığını yapay olarak daraltır; blok bootstrap
otokorelasyonu bloklar içinde koruyarak bunu düzeltir.

Seviye 2 — k=2 meta-analiz: iki maç-yönü tahminini Hartung-Knapp-Sidik-Jonkman
(HKSJ) düzeltmesiyle havuzlar, within/between varyansı ayrı raporlar
(DerSimonian-Laird k=2'de dengesiz olduğu için kullanılmıyor).
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy import stats


@dataclass
class BootstrapResult:
    point_estimate: float
    ci_low: float
    ci_high: float
    n_boot: int
    block_length: int


def moving_block_bootstrap_bca(
    values: np.ndarray, block_length: int = 50, n_boot: int = 2000,
    alpha: float = 0.05, seed: int = 0, statistic=np.mean,
) -> BootstrapResult:
    """Ardışık (zaman sıralı) bir hata dizisi için blok-bootstrap BCa GA.

    Args:
        values: zaman sırasına göre dizilmiş hata serisi (örn. frame bazlı MPJPE)
        block_length: blok uzunluğu (frame) — otokorelasyon çözülme süresine göre
        n_boot: bootstrap tekrar sayısı
        statistic: örneklemden nokta istatistiği hesaplayan fonksiyon (varsayılan ortalama)
    """
    values = np.asarray(values)
    values = values[~np.isnan(values)]
    n = len(values)
    rng = np.random.default_rng(seed)
    theta_hat = statistic(values)

    n_blocks = int(np.ceil(n / block_length))
    boot_stats = np.empty(n_boot)
    for b in range(n_boot):
        starts = rng.integers(0, n - block_length + 1, size=n_blocks)
        sample = np.concatenate([values[s:s + block_length] for s in starts])[:n]
        boot_stats[b] = statistic(sample)

    # BCa düzeltme terimleri
    z0 = stats.norm.ppf(np.mean(boot_stats < theta_hat))
    jack = np.array([
        statistic(np.delete(values, i)) for i in range(0, n, max(1, n // 500))
    ])  # tam jackknife n milyonlarca satırda pahalı; alt-örneklenmiş jackknife ile a tahmini
    jack_mean = jack.mean()
    num = ((jack_mean - jack) ** 3).sum()
    den = 6.0 * (((jack_mean - jack) ** 2).sum() ** 1.5)
    a = num / den if den != 0 else 0.0

    def _adj(p):
        z_p = stats.norm.ppf(p)
        return stats.norm.cdf(z0 + (z0 + z_p) / (1 - a * (z0 + z_p)))

    lo = np.percentile(boot_stats, 100 * _adj(alpha / 2))
    hi = np.percentile(boot_stats, 100 * _adj(1 - alpha / 2))
    return BootstrapResult(float(theta_hat), float(lo), float(hi), n_boot, block_length)


@dataclass
class PooledResult:
    pooled_estimate: float
    ci_low: float
    ci_high: float
    within_fold_variance: float
    between_fold_variance: float
    fold_estimates: list[float]
    fold_cis: list[tuple[float, float]]


def hksj_pool_k2(fold_results: list[BootstrapResult]) -> PooledResult:
    """k=2 (veya genel k) Hartung-Knapp-Sidik-Jonkman düzeltmeli havuzlama.

    DerSimonian-Laird yerine kullanılıyor çünkü tau^2 tahmini k=2'de
    güvenilmez (bkz. rapor). Her fold'un kendi bootstrap GA'sından
    yaklaşık standart hatası çıkarılıp ters-varyans ağırlıklı ortalama
    alınıyor, sonra HKSJ'nin t-dağılımı tabanlı geniş GA'sı uygulanıyor.
    """
    k = len(fold_results)
    estimates = np.array([f.point_estimate for f in fold_results])
    # GA genişliğinden yaklaşık SE (normal yaklaşım: GA ~ ±1.96*SE)
    ses = np.array([(f.ci_high - f.ci_low) / (2 * 1.96) for f in fold_results])
    weights = 1 / (ses ** 2)

    pooled = (weights * estimates).sum() / weights.sum()
    within_var = (1 / weights).mean()
    between_var = estimates.var(ddof=1) if k > 1 else 0.0

    q = (weights * (estimates - pooled) ** 2).sum()
    df = k - 1
    if df > 0:
        se_hksj = np.sqrt(q / df / weights.sum()) if q > 0 else np.sqrt(1 / weights.sum())
        t_crit = stats.t.ppf(0.975, df)
        margin = t_crit * se_hksj
    else:
        margin = 1.96 * np.sqrt(1 / weights.sum())

    return PooledResult(
        pooled_estimate=float(pooled),
        ci_low=float(pooled - margin),
        ci_high=float(pooled + margin),
        within_fold_variance=float(within_var),
        between_fold_variance=float(between_var),
        fold_estimates=list(estimates),
        fold_cis=[(f.ci_low, f.ci_high) for f in fold_results],
    )


def format_report(name: str, folds: list[tuple[str, BootstrapResult]], pooled: PooledResult) -> str:
    lines = [f"--- {name}: istatistiksel doğrulama (BCa blok-bootstrap + HKSJ k=2 havuzlama) ---"]
    for label, f in folds:
        lines.append(
            f"  {label}: {f.point_estimate:.2f} (%95 BCa GA [{f.ci_low:.2f}, {f.ci_high:.2f}], "
            f"N={f.n_boot} bootstrap, blok={f.block_length} frame)"
        )
    overlap = pooled.fold_cis[0][1] >= pooled.fold_cis[1][0] and pooled.fold_cis[1][1] >= pooled.fold_cis[0][0] \
        if len(pooled.fold_cis) == 2 else None
    lines.append(
        f"  HKSJ havuzlanmış: {pooled.pooled_estimate:.2f} "
        f"(%95 GA [{pooled.ci_low:.2f}, {pooled.ci_high:.2f}])"
    )
    lines.append(
        f"  İçinde-katman varyansı: {pooled.within_fold_variance:.3f}, "
        f"katmanlar-arası varyans: {pooled.between_fold_variance:.3f}"
    )
    if overlap is not None:
        lines.append(f"  İki yönün GA'ları örtüşüyor mu: {'EVET (fark yok diyebiliriz)' if overlap else 'HAYIR (maça-özgü farklılık var)'}")
    return "\n".join(lines)

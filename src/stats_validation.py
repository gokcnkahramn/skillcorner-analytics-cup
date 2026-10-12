"""Statistical validation layer from the 2024+ literature (technique-agnostic).

Source: reports/2024 pose simulation techniques.md — "a concrete recipe for
statistically sound reporting of 2-match ground truth" section.

Level 1 — within-match moving block bootstrap (MBB) + BCa 95% confidence
interval: since consecutive frames' error is autocorrelated (movement
continuity), a naive i.i.d. bootstrap would artificially narrow the
confidence interval; the block bootstrap corrects this by preserving
autocorrelation within blocks.

Level 2 — k=2 meta-analysis: pools the two match-direction estimates with
the Hartung-Knapp-Sidik-Jonkman (HKSJ) correction, reporting within/between
variance separately (DerSimonian-Laird isn't used since it's unreliable at k=2).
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
    """Block-bootstrap BCa CI for a sequential (time-ordered) error array.

    Args:
        values: error series ordered by time (e.g. per-frame MPJPE)
        block_length: block length (frames) — based on autocorrelation decay time
        n_boot: number of bootstrap repetitions
        statistic: function computing a point statistic from a sample (default: mean)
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

    # BCa correction terms
    z0 = stats.norm.ppf(np.mean(boot_stats < theta_hat))
    jack = np.array([
        statistic(np.delete(values, i)) for i in range(0, n, max(1, n // 500))
    ])  # full jackknife is expensive at n in the millions; a is estimated via subsampled jackknife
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
    """k=2 (or general k) Hartung-Knapp-Sidik-Jonkman corrected pooling.

    Used instead of DerSimonian-Laird because the tau^2 estimate is
    unreliable at k=2 (see the report). An approximate standard error is
    derived from each fold's own bootstrap CI and an inverse-variance
    weighted average is taken, then HKSJ's wider t-distribution-based CI is applied.
    """
    k = len(fold_results)
    estimates = np.array([f.point_estimate for f in fold_results])
    # approximate SE from CI width (normal approximation: CI ~ ±1.96*SE)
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
    lines = [f"--- {name}: statistical validation (BCa block-bootstrap + HKSJ k=2 pooling) ---"]
    for label, f in folds:
        lines.append(
            f"  {label}: {f.point_estimate:.2f} (95% BCa CI [{f.ci_low:.2f}, {f.ci_high:.2f}], "
            f"N={f.n_boot} bootstrap, block={f.block_length} frames)"
        )
    overlap = pooled.fold_cis[0][1] >= pooled.fold_cis[1][0] and pooled.fold_cis[1][1] >= pooled.fold_cis[0][0] \
        if len(pooled.fold_cis) == 2 else None
    lines.append(
        f"  HKSJ pooled: {pooled.pooled_estimate:.2f} "
        f"(95% CI [{pooled.ci_low:.2f}, {pooled.ci_high:.2f}])"
    )
    lines.append(
        f"  Within-fold variance: {pooled.within_fold_variance:.3f}, "
        f"between-fold variance: {pooled.between_fold_variance:.3f}"
    )
    if overlap is not None:
        lines.append(f"  Do the two directions' CIs overlap: {'YES (we can say there is no difference)' if overlap else 'NO (match-specific difference exists)'}")
    return "\n".join(lines)

"""LUFS-style loudness budgeting and gain/pan maths (estimates, labelled).

These are planning estimates in the spirit of ITU-R BS.1770 integrated
loudness: stems are combined by power summation. They are not a
measurement of rendered audio, which does not exist until a backend
renders the stems.
"""
from __future__ import annotations

import math


def db_to_linear(db: float) -> float:
    return 10 ** (db / 20.0)


def power_sum_lufs(levels: list[float]) -> float | None:
    """Integrated level of uncorrelated stems summed by power."""
    present = [l for l in levels if l is not None]
    if not present:
        return None
    return round(10 * math.log10(sum(10 ** (l / 10.0) for l in present)), 2)


def coverage_adjusted_lufs(active_lufs: float, coverage: float) -> float | None:
    """Gated integrated estimate for a stem active part of the runtime.

    BS.1770 gating excludes near-silent blocks, so a part-time stem's
    integrated level sits between its active level and the naive
    coverage-weighted level; the square root of coverage is the
    planning approximation used here, and it is labelled an estimate.
    """
    if coverage <= 0:
        return None
    return round(active_lufs + 10 * math.log10(math.sqrt(min(coverage, 1.0))), 2)


def equal_power_pan(pan: float) -> tuple[float, float]:
    """(left, right) linear gains for pan in [-1, 1], equal-power law."""
    pan = max(-1.0, min(1.0, pan))
    angle = (pan + 1.0) * math.pi / 4.0
    return round(math.cos(angle), 4), round(math.sin(angle), 4)


def stem_budget(policy: dict, coverage: dict[str, float],
                estimated_peak_dbtp: float) -> dict:
    """Per-stem budget plus normalisation to the delivery target."""
    active = {"dialogue": policy["dialogue_lufs"],
              "ambience": policy["ambience_lufs"],
              "foley": policy["foley_lufs"],
              "music": policy["music_lufs"]}
    stems = {}
    for stem, level in active.items():
        cov = round(min(max(coverage.get(stem, 0.0), 0.0), 1.0), 4)
        stems[stem] = {
            "active_lufs": level,
            "coverage": cov,
            "integrated_lufs_estimate": coverage_adjusted_lufs(level, cov),
        }
    integrated = power_sum_lufs(
        [s["integrated_lufs_estimate"] for s in stems.values()])
    wanted = round(policy["target_lufs"] - integrated, 2) \
        if integrated is not None else 0.0
    peak_room = round(policy["true_peak_dbtp"] - estimated_peak_dbtp, 2)
    applied = round(min(wanted, peak_room), 2)
    return {
        "stems": stems,
        "integrated_lufs_estimate": integrated,
        "target_lufs": policy["target_lufs"],
        "true_peak_ceiling_dbtp": policy["true_peak_dbtp"],
        "estimated_peak_dbtp": round(estimated_peak_dbtp, 2),
        "normalisation_gain_wanted_db": wanted,
        "normalisation_gain_applied_db": applied,
        "peak_limited": applied < wanted,
        "final_integrated_lufs_estimate":
            round(integrated + applied, 2) if integrated is not None else None,
        "note": "Planning estimate by power summation, not a BS.1770 "
                "measurement of rendered audio.",
    }

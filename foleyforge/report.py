"""Human-readable Markdown sound-design report from a plan."""
from __future__ import annotations


def render_report(plan: dict) -> str:
    s, qc, budget = plan["summary"], plan["qc"], plan["loudness_budget"]
    lines = [
        f"# Sound-design package — {plan['project']}",
        "",
        f"{plan['scene_count']} scenes · {plan['total_duration_s']:g}s · "
        f"{s['ambience_layer_count']} ambience layers · "
        f"{s['foley_event_count']} foley events · "
        f"{s['music_cue_count']} music cues · "
        f"{s['dialogue_line_count']} dialogue lines "
        f"({s['dialogue_seconds']:g}s ducked)",
        "",
        f"> {plan['honest_scope']}",
        "",
        "## Loudness budget (LUFS-style estimate)",
        "",
        "| Stem | Active LUFS | Coverage | Integrated estimate |",
        "|---|---|---|---|",
    ]
    for stem, row in budget["stems"].items():
        est = row["integrated_lufs_estimate"]
        lines.append(f"| {stem} | {row['active_lufs']:g} | "
                     f"{row['coverage']:.0%} | "
                     f"{est if est is not None else '—'} |")
    lines += [
        "",
        f"Integrated estimate {budget['integrated_lufs_estimate']} LUFS → "
        f"normalisation {budget['normalisation_gain_applied_db']:+g} dB "
        f"(peak-limited: {budget['peak_limited']}) → final "
        f"{budget['final_integrated_lufs_estimate']} LUFS against target "
        f"{budget['target_lufs']:g} LUFS / "
        f"{budget['true_peak_ceiling_dbtp']:g} dBTP ceiling.",
        "",
        "## Foley cue sheet (synced to picture)",
        "",
        "| Onset (s) | Scene | Action | Dur (s) | Gain (dB) | Pan | "
        "Sync offset | Ducked |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for e in plan["foley_events"]:
        lines.append(
            f"| {e['onset_s']:.2f} | {e['scene_id']} | {e['action']} | "
            f"{e['duration_s']:g} | {e['gain_db']:+g} | {e['pan']:+g} | "
            f"{e['sync_offset_ms']} ms | "
            f"{'yes' if e['duck_under_dialogue'] else 'no'} |")
    lines += ["", "## Dialogue ducking", "",
              f"Music ducked {plan['ducking']['curves']['music']['depth_db']:g} dB, "
              f"ambience {plan['ducking']['curves']['ambience']['depth_db']:g} dB, "
              f"foley {plan['ducking']['curves']['foley']['depth_db']:g} dB; "
              f"attack {plan['ducking']['attack_s']:g}s, "
              f"release {plan['ducking']['release_s']:g}s.", "",
              "## Subtitle-safe cues (SDH)", ""]
    for cue in plan["subtitle_cues"]:
        lines.append(f"- `{cue['start_s']:.2f}–{cue['end_s']:.2f}s` "
                     f"{cue['text']} ({cue['chars_per_second']:g} chars/s, "
                     f"{cue['placement']})")
    lines += ["", f"## QC — {qc['score']:g}/100 (grade {qc['grade']})", "",
              f"Sync coverage {qc['sync_coverage']:.0%} · "
              f"{qc['events_per_minute']:g} foley events/min · "
              f"{qc['readable_cues']}/{qc['cue_count']} cues readable.", ""]
    if qc["flags"]:
        for flag in qc["flags"]:
            where = flag["scene_id"] or "overall"
            lines.append(f"- **{flag['flag']}** ({where}): {flag['detail']}")
    else:
        lines.append("- No flags.")
    lines.append("")
    return "\n".join(lines)

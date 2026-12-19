"""Compile a silent scene list into a timed sound-design package.

Output: ambience layers per scene, foley events synced to on-screen
actions (onset/duration/gain/pan/fades/reverb), a dialogue-ducking curve
per stem, a LUFS-style stem budget, subtitle-safe SDH cues, and QC flags.
"""
from __future__ import annotations

import math

from .loudness import equal_power_pan, stem_budget
from .models import (AMBIENCE_PRESETS, FOLEY_PRESETS, MOOD_GAIN_DB,
                     validate_policy, validate_scene_list)

DUCK_FRACTION = {"music": 1.0, "ambience": 0.7, "foley": 0.4}


def _r(value: float) -> float:
    return round(value, 3)


def _overlaps(a0: float, a1: float, b0: float, b1: float) -> bool:
    return a0 < b1 and b0 < a1


def merge_intervals(intervals: list[tuple[float, float]]) -> list[list[float]]:
    merged: list[list[float]] = []
    for start, end in sorted(intervals):
        if merged and start <= merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], end)
        else:
            merged.append([start, end])
    return merged


def ducking_curve(dialogue_intervals, policy: dict) -> dict:
    """Gain-reduction keyframe points per stem around dialogue."""
    merged = merge_intervals(dialogue_intervals)
    attack, release = policy["duck_attack_s"], policy["duck_release_s"]
    curves = {}
    for stem, fraction in DUCK_FRACTION.items():
        depth = round(-policy["duck_db"] * fraction, 2)
        points = []
        for start, end in merged:
            points += [
                {"t_s": _r(max(0.0, start - attack)), "gain_db": 0.0},
                {"t_s": _r(start), "gain_db": depth},
                {"t_s": _r(end), "gain_db": depth},
                {"t_s": _r(end + release), "gain_db": 0.0},
            ]
        curves[stem] = {"depth_db": depth, "points": points}
    return {
        "dialogue_intervals": [{"start_s": _r(s), "end_s": _r(e)}
                               for s, e in merged],
        "ducked_seconds": _r(sum(e - s for s, e in merged)),
        "attack_s": attack, "release_s": release,
        "curves": curves,
    }


def _cue(text: str, start: float, duration: float, kind: str,
         dialogue_intervals, policy: dict) -> dict:
    duration = max(1.2, min(duration, 4.0))
    cps = round(len(text) / duration, 1)
    overlaps = any(_overlaps(start, start + duration, s, e)
                   for s, e in dialogue_intervals)
    return {
        "start_s": _r(start), "end_s": _r(start + duration),
        "duration_s": _r(duration), "text": text, "kind": kind,
        "chars": len(text), "chars_per_second": cps,
        "readable": cps <= policy["cue_max_cps"],
        "overlaps_dialogue_subtitle": overlaps,
        "placement": "above dialogue subtitle" if overlaps else "standard",
    }


def build_plan(data: dict, policy: dict | None = None) -> dict:
    policy = validate_policy(policy)
    scenes = validate_scene_list(data)
    total = sum(s["duration_s"] for s in scenes)

    dialogue_intervals = [
        (s["timeline_start_s"] + d["at_s"],
         s["timeline_start_s"] + d["at_s"] + d["duration_s"])
        for s in scenes for d in s["dialogue"]]

    ambience, foley, music_cues, flags = [], [], [], []
    known_actions = 0
    for scene in scenes:
        start, dur = scene["timeline_start_s"], scene["duration_s"]
        preset = AMBIENCE_PRESETS[scene["environment"]]
        crossfade = round(min(1.5, dur * 0.2), 2)
        for name, prompt, offset, pan in preset["layers"]:
            gain = round(offset + MOOD_GAIN_DB[scene["mood"]]
                         + (scene["intensity"] - 0.5) * 6.0, 2)
            left, right = equal_power_pan(pan)
            ambience.append({
                "scene_id": scene["id"], "layer": name, "stem": "ambience",
                "prompt": f"{prompt}, {scene['mood']} mood, seamless loop",
                "start_s": _r(start), "end_s": _r(start + dur),
                "duration_s": _r(dur), "gain_db": gain, "pan": pan,
                "left_gain": left, "right_gain": right,
                "crossfade_in_s": crossfade, "crossfade_out_s": crossfade,
                "reverb_send": preset["reverb_send"], "loop": True,
            })
        if scene["dialogue"]:
            loudest = max(a["gain_db"] for a in ambience
                          if a["scene_id"] == scene["id"])
            effective = policy["ambience_lufs"] + loudest + 2.0
            if effective > policy["dialogue_lufs"] - policy["masking_margin_db"]:
                flags.append({
                    "scene_id": scene["id"], "flag": "ambience_masking_risk",
                    "detail": f"ambience near {effective:.1f} LUFS vs dialogue "
                              f"{policy['dialogue_lufs']} LUFS; ducking applied"})
        for act in scene["actions"]:
            spec = FOLEY_PRESETS.get(act["action"])
            if spec is None:
                flags.append({"scene_id": scene["id"],
                              "flag": "unknown_action_generic_prompt",
                              "detail": f"{act['action']!r} has no preset; "
                                        "generic prompt planned"})
                spec = dict(prompt=act["action"].replace("_", " ")
                            + ", close foley recording",
                            duration_s=1.0, gain_db=-12.0, pre_roll_s=0.02,
                            band="mid", priority="normal")
            else:
                known_actions += 1
            duration = act["duration_s"] or spec["duration_s"]
            onset = start + act["at_s"] - spec["pre_roll_s"]
            onset = max(start, onset)
            gain = round(max(-24.0, min(3.0,
                         spec["gain_db"] + (act["intensity"] - 0.5) * 12.0)), 2)
            left, right = equal_power_pan(act["screen_x"])
            overlaps_dialogue = any(
                _overlaps(onset, onset + duration, s, e)
                for s, e in dialogue_intervals)
            event = {
                "scene_id": scene["id"], "action": act["action"],
                "stem": "foley", "prompt": spec["prompt"],
                "onset_s": _r(onset), "end_s": _r(onset + duration),
                "duration_s": _r(duration),
                "sync_offset_ms": round(-spec["pre_roll_s"] * 1000),
                "gain_db": gain, "pan": act["screen_x"],
                "left_gain": left, "right_gain": right,
                "fade_in_s": _r(min(0.05, duration * 0.1)),
                "fade_out_s": _r(min(0.25, duration * 0.3)),
                "reverb_send": preset["reverb_send"],
                "band": spec["band"], "priority": spec["priority"],
                "overlaps_dialogue": overlaps_dialogue,
                "duck_under_dialogue": overlaps_dialogue,
            }
            foley.append(event)
            if overlaps_dialogue and gain > -12.0:
                flags.append({
                    "scene_id": scene["id"], "flag": "foley_masking_risk",
                    "detail": f"{act['action']} at {onset:.2f}s, {gain} dB, "
                              "overlaps dialogue; ducked in the mix plan"})
        if scene["music"]:
            gain = round(-6.0 + (scene["music"]["intensity"] - 0.5) * 8.0, 2)
            music_cues.append({
                "scene_id": scene["id"], "stem": "music",
                "style": scene["music"]["style"],
                "prompt": f"{scene['music']['style']}, {scene['mood']} "
                          "underscore, no vocals, seamless loop",
                "start_s": _r(start), "end_s": _r(start + dur),
                "duration_s": _r(dur), "gain_db": gain, "pan": 0.0,
                "fade_in_s": _r(min(2.0, dur * 0.25)),
                "fade_out_s": _r(min(2.0, dur * 0.25)),
            })

    foley.sort(key=lambda e: e["onset_s"])
    ducking = ducking_curve(dialogue_intervals, policy)

    coverage = {
        "dialogue": sum(e - s for s, e in dialogue_intervals) / total,
        "ambience": 1.0,
        "foley": min(1.0, sum(e["duration_s"] for e in foley) / total),
        "music": sum(m["duration_s"] for m in music_cues) / total,
    }
    peak = -6.0 + max([0.0] + [e["gain_db"] + 6.0 for e in foley
                               if e["gain_db"] > -6.0])
    budget = stem_budget(policy, coverage, peak)
    if budget["peak_limited"]:
        flags.append({"scene_id": None, "flag": "peak_limited_normalisation",
                      "detail": "true-peak ceiling caps normalisation gain"})

    cues = []
    for scene in scenes:
        first = next(a for a in ambience if a["scene_id"] == scene["id"])
        label = scene["environment"].replace("_", " ")
        cues.append(_cue(f"[{label} ambience]", scene["timeline_start_s"],
                         2.5, "ambience", dialogue_intervals, policy))
        _ = first
    for event in foley:
        if event["priority"] == "high" or event["gain_db"] > -11.0:
            cues.append(_cue(f"[{event['action'].replace('_', ' ')}]",
                             event["onset_s"], event["duration_s"] + 0.8,
                             "foley", dialogue_intervals, policy))
    for cue_music in music_cues:
        cues.append(_cue("[music enters]", cue_music["start_s"], 2.0,
                         "music", dialogue_intervals, policy))
    cues.sort(key=lambda c: c["start_s"])
    unreadable = [c for c in cues if not c["readable"]]
    if unreadable:
        flags.append({"scene_id": None, "flag": "cue_reading_speed",
                      "detail": f"{len(unreadable)} cue(s) above "
                                f"{policy['cue_max_cps']} chars/s"})

    events_per_minute = round(len(foley) / total * 60, 1) if total else 0.0
    if events_per_minute > policy["max_events_per_minute"]:
        flags.append({"scene_id": None, "flag": "foley_density_high",
                      "detail": f"{events_per_minute} events/min above "
                                f"{policy['max_events_per_minute']}"})
    busy = sorted([(s, e) for s, e in dialogue_intervals]
                  + [(e["onset_s"], e["end_s"]) for e in foley])
    gaps, cursor = [], 0.0
    for s, e in merge_intervals(busy):
        if s - cursor > 12.0:
            gaps.append(round(s - cursor, 1))
        cursor = max(cursor, e)
    if total - cursor > 12.0:
        gaps.append(round(total - cursor, 1))
    if gaps:
        flags.append({"scene_id": None, "flag": "sparse_stretch",
                      "detail": f"no dialogue/foley for {max(gaps)}s "
                                "(ambience only)"})

    action_total = sum(len(s["actions"]) for s in scenes)
    penalty = (6 * sum(1 for f in flags if "masking" in f["flag"])
               + 4 * sum(1 for f in flags if f["flag"] != "ambience_masking_risk"
                         and "masking" not in f["flag"]))
    qc_score = max(0.0, round(100.0 - penalty, 1))
    return {
        "project": str(data.get("project", "Untitled")),
        "scene_count": len(scenes), "total_duration_s": _r(total),
        "scenes": scenes, "ambience_layers": ambience,
        "foley_events": foley, "music_cues": music_cues,
        "ducking": ducking, "loudness_budget": budget,
        "subtitle_cues": cues,
        "qc": {
            "score": qc_score,
            "grade": "A" if qc_score >= 90 else "B" if qc_score >= 75
                     else "C" if qc_score >= 60 else "D",
            "flags": flags,
            "sync_coverage": round(known_actions / action_total, 3)
                             if action_total else 1.0,
            "events_per_minute": events_per_minute,
            "cue_count": len(cues),
            "readable_cues": len(cues) - len(unreadable),
            "max_duck_db": policy["duck_db"],
        },
        "policy": policy,
        "summary": {
            "ambience_layer_count": len(ambience),
            "foley_event_count": len(foley),
            "music_cue_count": len(music_cues),
            "dialogue_line_count": sum(len(s["dialogue"]) for s in scenes),
            "dialogue_seconds": ducking["ducked_seconds"],
            "final_integrated_lufs_estimate":
                budget["final_integrated_lufs_estimate"],
        },
        "honest_scope": "FoleyForge plans and mixes on paper: it emits "
                        "timed stems, ducking, loudness budgets and render "
                        "manifests. A GPU or hosted text-to-audio backend "
                        "renders the actual audio; no audio is fabricated.",
    }

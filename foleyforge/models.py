"""Scene-list validation plus ambience and foley preset libraries.

FoleyForge plans sound design; it renders no audio. Presets carry the
prompt language, default timing and gain a sound designer would write on
a cue sheet, so a text-to-audio backend can render each stem later.
"""
from __future__ import annotations

# environment -> (reverb_send 0..1, layers[(name, prompt, gain_offset_db, pan)])
AMBIENCE_PRESETS: dict[str, dict] = {
    "rain_street": {"reverb_send": 0.25, "layers": [
        ("rain_base", "steady monsoon rain on wet asphalt, city street", -2.0, 0.0),
        ("roof_detail", "rain drumming on tin shop awnings, close detail", -8.0, -0.3),
        ("distant_traffic", "distant traffic hiss and occasional horn, far away", -14.0, 0.4)]},
    "river_dawn": {"reverb_send": 0.35, "layers": [
        ("river_base", "wide slow river at dawn, gentle water movement", -3.0, 0.0),
        ("reeds_detail", "reeds and grasses moving in light breeze", -10.0, -0.4),
        ("distant_birds", "sparse distant dawn birds over water", -13.0, 0.5)]},
    "market_day": {"reverb_send": 0.20, "layers": [
        ("crowd_base", "busy outdoor market crowd murmur, no clear words", -2.0, 0.0),
        ("stall_detail", "crates, cloth and metal stall sounds nearby", -9.0, 0.3),
        ("distant_calls", "distant vendor calls, unintelligible, far away", -15.0, -0.5)]},
    "interior_room": {"reverb_send": 0.15, "layers": [
        ("room_tone", "quiet interior room tone, soft air, faint building hum", -6.0, 0.0),
        ("window_detail", "muffled street sound through a closed window", -14.0, 0.4)]},
    "forest_night": {"reverb_send": 0.40, "layers": [
        ("night_base", "night forest ambience, crickets and soft leaves", -3.0, 0.0),
        ("canopy_detail", "occasional branch creaks and leaf rustle overhead", -11.0, -0.3),
        ("distant_owl", "a distant owl calling once in a while, far away", -16.0, 0.6)]},
    "desert_wind": {"reverb_send": 0.30, "layers": [
        ("wind_base", "open desert wind over sand, slow swells", -2.0, 0.0),
        ("sand_detail", "fine sand grains hissing against dry brush", -10.0, 0.3)]},
    "train_station": {"reverb_send": 0.55, "layers": [
        ("hall_base", "large reverberant train station hall, crowd wash", -2.0, 0.0),
        ("platform_detail", "luggage wheels and footsteps on stone platform", -9.0, -0.3),
        ("distant_brakes", "distant train brakes and announcements, unintelligible", -14.0, 0.5)]},
    "harbour": {"reverb_send": 0.35, "layers": [
        ("water_base", "harbour water lapping against wooden hulls", -3.0, 0.0),
        ("rigging_detail", "ropes and rigging creaking, metal fittings clinking", -9.0, 0.4),
        ("distant_gulls", "distant gulls over a harbour, sparse", -14.0, -0.5)]},
    "kitchen": {"reverb_send": 0.18, "layers": [
        ("kitchen_base", "warm kitchen ambience, low stove hiss", -5.0, 0.0),
        ("pot_detail", "gentle simmering pot and occasional utensil sounds", -10.0, -0.3)]},
    "mountain": {"reverb_send": 0.45, "layers": [
        ("wind_base", "high mountain wind, thin air, slow gusts", -3.0, 0.0),
        ("stream_detail", "small cold stream over stones nearby", -11.0, 0.4)]},
}

# action -> prompt, default duration, gain_db at intensity 0.5, pre_roll_s
# (how early the sound starts so its transient lands on the picture),
# band (dominant frequency region), priority for subtitle cues.
FOLEY_PRESETS: dict[str, dict] = {
    "footsteps_gravel": dict(prompt="footsteps crunching on wet gravel, close", duration_s=1.6, gain_db=-12.0, pre_roll_s=0.02, band="mid", priority="normal"),
    "footsteps_wood": dict(prompt="footsteps on old wooden floorboards, creaking", duration_s=1.4, gain_db=-13.0, pre_roll_s=0.02, band="low-mid", priority="normal"),
    "match_strike": dict(prompt="a match struck and flaring, close and dry", duration_s=0.7, gain_db=-10.0, pre_roll_s=0.05, band="high", priority="high"),
    "door_creak": dict(prompt="heavy wooden door creaking open slowly", duration_s=1.8, gain_db=-11.0, pre_roll_s=0.04, band="mid", priority="high"),
    "door_slam": dict(prompt="wooden door slamming shut, solid thud", duration_s=0.6, gain_db=-6.0, pre_roll_s=0.01, band="low", priority="high"),
    "glass_clink": dict(prompt="two glass cups clinking together, bright", duration_s=0.5, gain_db=-12.0, pre_roll_s=0.01, band="high", priority="normal"),
    "paper_rustle": dict(prompt="paper letter being unfolded and smoothed, close", duration_s=1.2, gain_db=-14.0, pre_roll_s=0.03, band="high", priority="normal"),
    "splash": dict(prompt="a stone splashing into river water", duration_s=1.0, gain_db=-10.0, pre_roll_s=0.02, band="mid", priority="high"),
    "thunder": dict(prompt="distant rolling thunder, long low rumble", duration_s=3.5, gain_db=-8.0, pre_roll_s=0.10, band="low", priority="high"),
    "bell": dict(prompt="a single deep ferry bell tolling, resonant", duration_s=2.4, gain_db=-9.0, pre_roll_s=0.02, band="low-mid", priority="high"),
    "engine_start": dict(prompt="small diesel engine coughing then starting", duration_s=2.2, gain_db=-9.0, pre_roll_s=0.05, band="low-mid", priority="high"),
    "keyboard": dict(prompt="fast mechanical keyboard typing, close", duration_s=1.8, gain_db=-15.0, pre_roll_s=0.01, band="high", priority="normal"),
    "umbrella_open": dict(prompt="umbrella snapping open in rain, fabric and ribs", duration_s=0.8, gain_db=-11.0, pre_roll_s=0.03, band="mid-high", priority="normal"),
    "cloth_rustle": dict(prompt="heavy coat fabric rustling as someone turns", duration_s=0.9, gain_db=-15.0, pre_roll_s=0.02, band="mid-high", priority="normal"),
    "metal_clang": dict(prompt="metal gate clanging shut, ringing decay", duration_s=1.3, gain_db=-8.0, pre_roll_s=0.01, band="mid-high", priority="high"),
    "bird_flutter": dict(prompt="a bird bursting into flight, wings fluttering", duration_s=1.1, gain_db=-12.0, pre_roll_s=0.03, band="mid-high", priority="normal"),
    "water_pour": dict(prompt="water poured from a jug into a metal cup", duration_s=1.6, gain_db=-12.0, pre_roll_s=0.02, band="mid-high", priority="normal"),
    "zipper": dict(prompt="a bag zipper pulled open, close detail", duration_s=0.7, gain_db=-14.0, pre_roll_s=0.02, band="high", priority="normal"),
    "heartbeat": dict(prompt="slow heavy heartbeat, intimate and tense", duration_s=2.0, gain_db=-13.0, pre_roll_s=0.0, band="low", priority="high"),
    "whoosh": dict(prompt="fast air whoosh as something passes camera", duration_s=0.7, gain_db=-10.0, pre_roll_s=0.08, band="broadband", priority="high"),
    "bicycle_bell": dict(prompt="a bicycle bell ringing twice, bright", duration_s=0.9, gain_db=-11.0, pre_roll_s=0.01, band="high", priority="normal"),
    "keys_jangle": dict(prompt="a bunch of keys jangling in a hand", duration_s=0.8, gain_db=-13.0, pre_roll_s=0.01, band="high", priority="normal"),
}

MOOD_GAIN_DB = {"calm": -2.0, "warm": -1.0, "neutral": 0.0, "tense": 1.5,
                "urgent": 2.5, "somber": -1.5, "joyful": 0.5}

DEFAULT_POLICY = {
    "target_lufs": -14.0, "true_peak_dbtp": -1.0,
    "dialogue_lufs": -16.0, "ambience_lufs": -28.0,
    "foley_lufs": -22.0, "music_lufs": -24.0,
    "duck_db": 6.0, "duck_attack_s": 0.25, "duck_release_s": 0.6,
    "cue_max_cps": 20.0, "masking_margin_db": 8.0,
    "max_events_per_minute": 30.0,
}


def _num(value, field, lo, hi):
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        raise ValueError(f"{field} must be a number, got {value!r}")
    if not lo <= float(value) <= hi:
        raise ValueError(f"{field} must be between {lo} and {hi}, got {value}")
    return float(value)


def validate_policy(policy: dict | None) -> dict:
    merged = dict(DEFAULT_POLICY)
    if policy:
        unknown = set(policy) - set(DEFAULT_POLICY)
        if unknown:
            raise ValueError(f"unknown policy keys: {sorted(unknown)}")
        merged.update(policy)
    for key in ("target_lufs", "dialogue_lufs", "ambience_lufs",
                "foley_lufs", "music_lufs"):
        _num(merged[key], key, -60, 0)
    _num(merged["true_peak_dbtp"], "true_peak_dbtp", -12, 0)
    _num(merged["duck_db"], "duck_db", 0, 24)
    _num(merged["duck_attack_s"], "duck_attack_s", 0, 5)
    _num(merged["duck_release_s"], "duck_release_s", 0, 10)
    _num(merged["cue_max_cps"], "cue_max_cps", 5, 60)
    _num(merged["masking_margin_db"], "masking_margin_db", 0, 30)
    _num(merged["max_events_per_minute"], "max_events_per_minute", 1, 240)
    return merged


def validate_scene_list(data: dict) -> list[dict]:
    """Validate a silent scene list; return scenes with timeline starts."""
    if not isinstance(data, dict) or not isinstance(data.get("scenes"), list):
        raise ValueError("input must be an object with a 'scenes' list")
    if not data["scenes"]:
        raise ValueError("scene list is empty")
    scenes, seen, cursor = [], set(), 0.0
    for raw in data["scenes"]:
        if not isinstance(raw, dict):
            raise ValueError(f"scene must be an object, got {raw!r}")
        sid = raw.get("id")
        if not sid or not isinstance(sid, str):
            raise ValueError("every scene needs a string 'id'")
        if sid in seen:
            raise ValueError(f"duplicate scene id: {sid}")
        seen.add(sid)
        env = raw.get("environment")
        if env not in AMBIENCE_PRESETS:
            raise ValueError(
                f"{sid}: unknown environment {env!r}; "
                f"known: {sorted(AMBIENCE_PRESETS)}")
        mood = raw.get("mood", "neutral")
        if mood not in MOOD_GAIN_DB:
            raise ValueError(f"{sid}: unknown mood {mood!r}; "
                             f"known: {sorted(MOOD_GAIN_DB)}")
        duration = _num(raw.get("duration_s"), f"{sid}.duration_s", 0.5, 600)
        scene = {
            "id": sid,
            "scene_intent": str(raw.get("scene_intent", "")).strip(),
            "duration_s": duration,
            "environment": env,
            "mood": mood,
            "intensity": _num(raw.get("intensity", 0.5),
                              f"{sid}.intensity", 0, 1),
            "timeline_start_s": round(cursor, 3),
            "dialogue": [], "actions": [], "music": None,
        }
        for line in raw.get("dialogue", []):
            at = _num(line.get("at_s"), f"{sid}.dialogue.at_s", 0, duration)
            dur = _num(line.get("duration_s"),
                       f"{sid}.dialogue.duration_s", 0.2, duration)
            if at + dur > duration + 1e-9:
                raise ValueError(f"{sid}: dialogue overruns the scene")
            scene["dialogue"].append({
                "speaker": str(line.get("speaker", "Speaker")),
                "at_s": at, "duration_s": dur,
                "line": str(line.get("line", ""))})
        for act in raw.get("actions", []):
            name = act.get("action")
            if not name or not isinstance(name, str):
                raise ValueError(f"{sid}: every action needs an 'action' name")
            at = _num(act.get("at_s"), f"{sid}.actions.at_s", 0, duration)
            dur = act.get("duration_s")
            if dur is not None:
                dur = _num(dur, f"{sid}.actions.duration_s", 0.05, duration)
            scene["actions"].append({
                "action": name, "at_s": at, "duration_s": dur,
                "intensity": _num(act.get("intensity", 0.5),
                                  f"{sid}.actions.intensity", 0, 1),
                "screen_x": _num(act.get("screen_x", 0.0),
                                 f"{sid}.actions.screen_x", -1, 1)})
        music = raw.get("music")
        if music:
            scene["music"] = {
                "style": str(music.get("style", "soft underscore")),
                "intensity": _num(music.get("intensity", 0.5),
                                  f"{sid}.music.intensity", 0, 1)}
        scenes.append(scene)
        cursor += duration
    return scenes

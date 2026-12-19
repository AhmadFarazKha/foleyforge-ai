"""Render manifests for text-to-audio backends plus an ffmpeg mix plan.

Manifests are data. FoleyForge never executes them and never renders
audio; a GPU or hosted backend does, from these jobs.
"""
from __future__ import annotations

import zlib


def _seed(*parts: str) -> int:
    return zlib.crc32("|".join(parts).encode()) % (2 ** 31)


def _jobs(plan: dict) -> list[dict]:
    jobs = []
    for layer in plan["ambience_layers"]:
        jobs.append({"job_id": f"{layer['scene_id']}-amb-{layer['layer']}",
                     "stem": "ambience", "prompt": layer["prompt"],
                     "duration_s": layer["duration_s"],
                     "start_s": layer["start_s"], "gain_db": layer["gain_db"],
                     "pan": layer["pan"], "loop": True})
    for i, event in enumerate(plan["foley_events"], 1):
        jobs.append({"job_id": f"{event['scene_id']}-fx{i:02d}-{event['action']}",
                     "stem": "foley", "prompt": event["prompt"],
                     "duration_s": event["duration_s"],
                     "start_s": event["onset_s"], "gain_db": event["gain_db"],
                     "pan": event["pan"], "loop": False})
    for cue in plan["music_cues"]:
        jobs.append({"job_id": f"{cue['scene_id']}-music", "stem": "music",
                     "prompt": cue["prompt"], "duration_s": cue["duration_s"],
                     "start_s": cue["start_s"], "gain_db": cue["gain_db"],
                     "pan": 0.0, "loop": True})
    return jobs


def stable_audio_manifest(plan: dict) -> dict:
    return {
        "backend": "stable-audio-open-style",
        "note": "Jobs for a Stable Audio style text-to-audio model. "
                "Durations are clamped to the model's 47 s window; loop "
                "stems are rendered once and looped in the mix.",
        "sample_rate": 44100,
        "jobs": [{
            "job_id": j["job_id"], "stem": j["stem"], "prompt": j["prompt"],
            "negative_prompt": "vocals, speech, distortion, clipping",
            "seconds_total": min(47.0, max(1.0, j["duration_s"])),
            "steps": 100, "cfg_scale": 7.0,
            "seed": _seed(j["job_id"], j["prompt"]),
            "timeline_start_s": j["start_s"], "gain_db": j["gain_db"],
            "pan": j["pan"], "loop_in_mix": j["loop"],
        } for j in _jobs(plan)],
    }


def audiogen_manifest(plan: dict) -> dict:
    return {
        "backend": "audiogen-style",
        "note": "Jobs for an AudioGen style text-to-audio model "
                "(16 kHz native; upsample in the mix if needed).",
        "sample_rate": 16000,
        "jobs": [{
            "job_id": j["job_id"], "stem": j["stem"],
            "prompt": j["prompt"],
            "duration_s": min(10.0, max(1.0, j["duration_s"])),
            "guidance_scale": 3.0, "top_k": 250, "top_p": 0.0,
            "seed": _seed("audiogen", j["job_id"]),
            "timeline_start_s": j["start_s"], "gain_db": j["gain_db"],
            "pan": j["pan"], "loop_in_mix": j["loop"],
        } for j in _jobs(plan)],
    }


def hosted_manifest(plan: dict) -> dict:
    return {
        "backend": "hosted-text-to-audio",
        "note": "Generic hosted text-to-audio request shape. Replace the "
                "model id and endpoint with your provider's; FoleyForge "
                "sends nothing itself.",
        "requests": [{
            "job_id": j["job_id"], "stem": j["stem"],
            "method": "POST", "endpoint": "/v1/audio/generations",
            "body": {"model": "hosted-text-to-audio",
                     "prompt": j["prompt"],
                     "duration_s": j["duration_s"],
                     "output_format": "wav", "sample_rate": 48000,
                     "seed": _seed("hosted", j["job_id"])},
            "timeline_start_s": j["start_s"], "gain_db": j["gain_db"],
            "pan": j["pan"], "loop_in_mix": j["loop"],
        } for j in _jobs(plan)],
    }


def ffmpeg_mix_manifest(plan: dict) -> dict:
    """ffmpeg commands (as data) to assemble rendered stems."""
    jobs = _jobs(plan)
    budget = plan["loudness_budget"]
    filters, labels = [], []
    for i, job in enumerate(jobs):
        delay_ms = int(round(job["start_s"] * 1000))
        pan = job["pan"]
        left = round((1 - max(pan, 0)) ** 0.5, 3)
        right = round((1 + min(pan, 0)) ** 0.5, 3)
        label = f"s{i}"
        filters.append(
            f"[{i}:a]adelay={delay_ms}|{delay_ms},"
            f"volume={job['gain_db']}dB,"
            f"pan=stereo|c0={left}*c0|c1={right}*c1[{label}]")
        labels.append(f"[{label}]")
    filters.append(
        "".join(labels)
        + f"amix=inputs={len(jobs)}:normalize=0,"
        + f"loudnorm=I={budget['target_lufs']}:"
        + f"TP={budget['true_peak_ceiling_dbtp']}:LRA=11[out]")
    inputs = " ".join(f"-i stems/{j['job_id']}.wav" for j in jobs)
    command = (f"ffmpeg {inputs} -filter_complex \""
               + ";".join(filters)
               + "\" -map \"[out]\" -c:a pcm_s24le mix_master.wav")
    duck_points = plan["ducking"]["curves"]["music"]["points"]
    return {
        "backend": "ffmpeg-mix",
        "note": "Run only after a backend has rendered stems/<job_id>.wav. "
                "Dialogue stem is added as a further input and the ducking "
                "points below become a volume envelope / sidechain in "
                "your DAW or ffmpeg filter. Commands are data; "
                "FoleyForge never executes them.",
        "stem_count": len(jobs),
        "total_duration_s": plan["total_duration_s"],
        "loudnorm": {"integrated_lufs": budget["target_lufs"],
                     "true_peak_dbtp": budget["true_peak_ceiling_dbtp"],
                     "lra": 11},
        "music_ducking_points": duck_points,
        "commands": [command],
    }


def build_manifests(plan: dict) -> dict[str, dict]:
    return {
        "stable_audio_manifest.json": stable_audio_manifest(plan),
        "audiogen_manifest.json": audiogen_manifest(plan),
        "hosted_t2a_manifest.json": hosted_manifest(plan),
        "ffmpeg_mix_manifest.json": ffmpeg_mix_manifest(plan),
    }

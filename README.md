# FoleyForge AI

**A sound-design compiler for silent AI video** — pure Python standard library, zero runtime dependencies, Python 3.10+.

FoleyForge AI takes a silent scene/shot list (scene intent, environment, mood, on-screen actions with timing and screen position, dialogue timing, music intent) and compiles it the way a sound designer writes a cue sheet: layered ambience per scene, foley events synced to on-screen actions with onset/duration/gain/pan/fades/reverb-send, a dialogue-ducking curve per stem, a LUFS-style loudness budget per stem with normalisation to a delivery target, subtitle-safe SDH cues, a QC pass that flags dialogue masking before you spend GPU time, and ready-to-run render manifests for Stable Audio style, AudioGen style and hosted text-to-audio backends, plus an ffmpeg mix plan.

> **Honest scope:** FoleyForge *plans and mixes on paper*. It does not render audio and never fabricates any — a GPU or hosted text-to-audio backend renders the actual stems from the emitted manifests, and ffmpeg (or your DAW) assembles them. Loudness figures are labelled planning estimates, not measurements of rendered audio.

> Built by **Ahmad Faraz Khan**, Senior Full-Stack AI Engineer, based in Islamabad, Pakistan, working with teams in Rawalpindi, across Pakistan, and remote worldwide.

![Timed sound-design stems](outputs/timeline_chart.png)

![Loudness budget and ducking](outputs/loudness_chart.png)

![CLI output](outputs/cli_output.png)

## The problem

AI video generators now produce striking silent footage, and text-to-audio models can render a sound from a prompt — but nothing connects the two. Creators paste one generic "cinematic rain ambience" prompt under a whole film, foley lands late or not at all, music swallows the dialogue, loudness is whatever the export happened to be, and subtitle viewers get no sound cues at all. Typical local demos stop at one lucky audio prompt. There is no planning layer where a director can say *"thunder at 26.7 seconds, centred, minus 3.8 dB, duck the music 6 dB under the captain's line, deliver at minus 14 LUFS"* and have that intent compiled, checked for masking, and translated into the dialect each backend understands.

FoleyForge AI is that planning layer, deterministically:

- **An ambience library, not one loop** — 10 environments (rain street, harbour, train station, forest night…) each compiled into base/detail/distant layers with prompts, gain offsets, stereo placement, crossfades and a reverb send.
- **Foley synced to picture** — 22 named actions (match strike, ferry bell, footsteps, thunder…) each with a default duration, gain, frequency band and a pre-roll so the transient lands *on* the visual event; gain scales with action intensity, pan follows screen position with an equal-power law.
- **Dialogue ducking as data** — attack/release gain-reduction keyframes per stem (music −6 dB, ambience −4.2 dB, foley −2.4 dB by default) around every merged dialogue interval.
- **A loudness budget before rendering** — per-stem active LUFS targets, coverage, a gated integrated estimate by power summation, normalisation gain to the delivery target, and a true-peak ceiling that can cap that gain.
- **Subtitle-safe cues** — SDH cues for ambience changes, notable foley and music entries, each checked for reading speed (chars/second) and placed above the dialogue subtitle when they overlap it.
- **QC before GPU spend** — masking risk (loud foley or ambience over dialogue), unknown actions, foley density, sparse stretches, unreadable cues and peak-limited normalisation are flagged with a 0–100 score.
- **Four render manifests** — Stable Audio style jobs, AudioGen style jobs, a generic hosted text-to-audio request shape, and an ffmpeg mix plan (`adelay` + `volume` + `pan` per stem, `amix`, `loudnorm`) — commands as data, never executed.

## Features

| Area | What it does |
|---|---|
| Scene-list input | JSON: `id`, `scene_intent`, `duration_s`, `environment`, `mood`, `intensity`, `dialogue[]`, `actions[]` (`action`, `at_s`, `intensity`, `screen_x`), `music`; fully validated |
| Ambience | 10 environments × layered prompts, gain/pan, loop + crossfades, reverb send, mood gain |
| Foley | 22 action presets; onset = action time − pre-roll; gain by intensity; equal-power pan from `screen_x`; fades; band/priority |
| Ducking | Merged dialogue intervals; per-stem depth fractions; attack/release keyframe points |
| Loudness | Stem LUFS targets, coverage, gated integrated estimate, normalisation, true-peak cap |
| Subtitle cues | SDH text, timing, chars/second readability, dialogue-overlap placement |
| QC | 0–100 score + grade; masking/density/sparse/cue/peak flags; sync coverage |
| Manifests | `stable_audio_manifest.json`, `audiogen_manifest.json`, `hosted_t2a_manifest.json`, `ffmpeg_mix_manifest.json` |
| Report | `sound_design_report.md` cue sheet + budget + cues + QC |
| CLI | `foleyforge plan` and `foleyforge library` |
| Demo | Original fictional 6-scene short, stem timeline + loudness/ducking charts, CLI screenshot, measured numbers, presenter demo video |

## Architecture

```mermaid
flowchart TD
    A["Silent scene list JSON<br/>intent · environment · actions · dialogue · music"] --> B["Validation<br/>environments · moods · bounds · overruns"]
    B --> C["Ambience compiler<br/>10 environments, layered stems<br/>gain · pan · crossfade · reverb"]
    B --> D["Foley sync engine<br/>22 action presets, pre-roll onset<br/>intensity gain · equal-power pan"]
    B --> E["Dialogue ducking<br/>merged intervals, attack/release<br/>per-stem depth curve"]
    C --> F["Loudness budget<br/>stem LUFS · coverage · gated estimate<br/>normalisation + true-peak cap"]
    D --> F
    E --> F
    D --> G["Subtitle-safe SDH cues<br/>reading speed · overlap placement"]
    F --> H["QC pass<br/>masking · density · sparse · cues<br/>0-100 score"]
    H --> I["sound_design_plan.json<br/>sound_design_report.md"]
    I --> J["stable_audio_manifest.json"]
    I --> K["audiogen_manifest.json"]
    I --> L["hosted_t2a_manifest.json"]
    I --> M["ffmpeg_mix_manifest.json<br/>adelay · volume · pan · loudnorm"]
    J --> N["GPU / hosted text-to-audio backend<br/>(renders actual stems)"]
    K --> N
    L --> N
    N --> M
```

## Measured results (bundled sample)

Sample: *The Night Ferry Bell*, an original fictional short written for this project (6 scenes, 44 s). Numbers below are from `outputs/measured.json`, produced by `scripts/run_demo.py` on this machine.

| Metric | Measured |
|---|---|
| Scenes compiled | 6 |
| Total duration | 44 s |
| Ambience layers | 17 (rain street → interior → market → harbour → station → river dawn) |
| Foley events synced | 20, sync coverage 100% |
| Music cues | 3 |
| Dialogue | 6 lines, 12.5 s ducked (music −6 dB, ambience −4.2 dB, foley −2.4 dB) |
| Foley density | 27.3 events/min |
| Subtitle cues | 20/20 readable |
| Loudness | integrated estimate −16.49 LUFS → +2.49 dB normalisation → **−14.0 LUFS** final estimate (target −14, ceiling −1 dBTP) |
| QC score | **94/100, grade A** |
| Flagged | 1 — thunder at 26.70 s, −3.8 dB, overlaps the captain's line; correctly flagged as masking risk and ducked in the mix plan |
| Manifests emitted | 4 (Stable Audio style, AudioGen style, hosted, ffmpeg mix), 40 stem jobs each |
| Compile runtime | ~1 ms (exact value in `measured.json`) |
| Runtime dependencies | 0 |
| Tests | 44 passing (`python -m unittest discover -s tests`) |

## Setup

Requires Python 3.10+. The package itself has **zero runtime dependencies**; `Pillow` is only needed to regenerate the demo charts/CLI image.

### Linux / macOS

```bash
git clone https://github.com/AhmadFarazKha/foleyforge-ai.git
cd foleyforge-ai
python3 -m foleyforge plan \
  --scenes examples/night_ferry_scene_list.json \
  --config examples/policy.json \
  --out-dir outputs
```

### Windows (PowerShell)

```powershell
git clone https://github.com/AhmadFarazKha/foleyforge-ai.git
cd foleyforge-ai
py -m foleyforge plan `
  --scenes examples\night_ferry_scene_list.json `
  --config examples\policy.json `
  --out-dir outputs
```

### Demo images + measured numbers (optional)

```bash
pip install Pillow   # demo only, not a runtime dependency
python3 scripts/run_demo.py
```

Windows PowerShell: `py -m pip install Pillow` then `py scripts\run_demo.py`.

### Tests

```bash
python3 -m unittest discover -s tests -v
```

## Usage

```bash
# Compile a scene list into plan + report + 4 manifests
python3 -m foleyforge plan --scenes my_scenes.json --out-dir outputs

# List the 10 ambience environments and 22 foley actions
python3 -m foleyforge library
```

Scene-list JSON (`examples/night_ferry_scene_list.json`):

```json
{
  "project": "My short",
  "scenes": [
    {"id": "S01", "scene_intent": "Courier shelters under a tin awning",
     "duration_s": 8, "environment": "rain_street", "mood": "tense",
     "intensity": 0.8,
     "dialogue": [{"speaker": "Courier", "at_s": 4.0, "duration_s": 2.0,
                   "line": "The ferry leaves at nine."}],
     "actions": [{"action": "umbrella_open", "at_s": 0.8,
                  "intensity": 0.7, "screen_x": -0.4}],
     "music": {"style": "soft solo piano", "intensity": 0.4}}
  ]
}
```

Mix policy (`examples/policy.json`) is configurable: delivery target LUFS, true-peak ceiling, per-stem LUFS targets, duck depth/attack/release, cue reading-speed limit and masking margin.

Rendering: feed `outputs/stable_audio_manifest.json` jobs to a Stable Audio style model, `audiogen_manifest.json` to an AudioGen style model, POST the hosted manifest to your provider, save stems as `stems/<job_id>.wav`, then run the ffmpeg mix command from `ffmpeg_mix_manifest.json`. FoleyForge never executes any of this itself.

## Project structure

```
foleyforge-ai/
├── foleyforge/        # package: models, planner, loudness, manifests, report, cli
├── tests/             # 44 stdlib unittest tests
├── examples/          # fictional scene list + mix policy config
├── scripts/run_demo.py
├── outputs/           # plan, report, 4 manifests, charts, CLI shot, measured.json, demo video
├── pyproject.toml
└── README.md
```

## Limitations (read this)

- **Planning, not rendering.** No audio is produced; manifests are data for a GPU/hosted backend. There is no fake audio anywhere in this project.
- **Loudness is a labelled estimate.** Stem levels are planning targets combined by power summation with a gated-coverage approximation in the spirit of ITU-R BS.1770 — not a measurement. Always measure the rendered mix (the ffmpeg plan includes `loudnorm` for exactly that).
- **Backends may not honour prompts exactly.** Prompt language is a strong hint, not a guarantee; a rendered stem can drift in character or level, which is why gains, pans and ducking are applied in the mix plan rather than trusted to the model.
- **Sync is only as good as the action list.** FoleyForge syncs to the action timings you give it; it does not detect actions from video frames. Pair it with a shot list or an action-recognition pass.
- **Masking QC is a calibrated heuristic.** Gain/overlap thresholds reflect common mix practice, not a learned perceptual model; an intentional thunderclap over dialogue will (correctly) be flagged for a human decision.
- Unknown actions still get a generic prompt and a flag, rather than failing the compile — review those before rendering.

## Roadmap

- Action-list import from video analysis (timestamps + screen position from a vision model)
- Per-stem rendered-audio QC: measure true LUFS/peak of returned stems and re-balance against the budget
- Sidechain-ducking ffmpeg filter generation from the ducking curve
- 5.1 / spatial stem placement from screen position and depth
- Music cue sheet with tempo/key continuity across scenes

## Credits and licenses

- Sample short *The Night Ferry Bell* — original fictional scene list written for this project; any resemblance to real films is coincidental.
- Manifests target [Stable Audio Open](https://github.com/Stability-AI/stable-audio-tools) style models, [AudioGen](https://github.com/facebookresearch/audiocraft) style models (MIT), hosted text-to-audio APIs, and [FFmpeg](https://ffmpeg.org) (LGPL/GPL depending on build); none are bundled, and their licenses apply to those tools, not to this planner. Check each model's own license before commercial use of rendered audio.
- Loudness planning follows the spirit of ITU-R BS.1770 gated loudness; it is an estimate, not a certified measurement.
- Demo charts/CLI images rendered with [Pillow](https://python-pillow.org) (HPND license); not a runtime dependency.
- This project is released under the MIT License — see [LICENSE](LICENSE).

## Author

**Ahmad Faraz Khan** — Senior Full-Stack AI Engineer specialising in generative AI, AI video tools, computer vision, LLM/RAG systems and production ML. Based in Islamabad, Pakistan, collaborating with teams in Rawalpindi and across Pakistan, and open to remote roles worldwide.

GitHub: https://github.com/AhmadFarazKha/foleyforge-ai

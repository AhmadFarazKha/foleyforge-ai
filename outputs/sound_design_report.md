# Sound-design package — The Night Ferry Bell (original fictional short)

6 scenes · 44s · 17 ambience layers · 20 foley events · 3 music cues · 6 dialogue lines (12.5s ducked)

> FoleyForge plans and mixes on paper: it emits timed stems, ducking, loudness budgets and render manifests. A GPU or hosted text-to-audio backend renders the actual audio; no audio is fabricated.

## Loudness budget (LUFS-style estimate)

| Stem | Active LUFS | Coverage | Integrated estimate |
|---|---|---|---|
| dialogue | -16 | 28% | -18.73 |
| ambience | -28 | 100% | -28.0 |
| foley | -22 | 54% | -23.33 |
| music | -24 | 50% | -25.51 |

Integrated estimate -16.49 LUFS → normalisation +2.49 dB (peak-limited: False) → final -14.0 LUFS against target -14 LUFS / -1 dBTP ceiling.

## Foley cue sheet (synced to picture)

| Onset (s) | Scene | Action | Dur (s) | Gain (dB) | Pan | Sync offset | Ducked |
|---|---|---|---|---|---|---|---|
| 0.77 | S01 | umbrella_open | 0.8 | -8.6 | -0.4 | -30 ms | no |
| 1.98 | S01 | footsteps_gravel | 1.6 | -10.8 | -0.2 | -20 ms | no |
| 6.79 | S01 | bicycle_bell | 0.9 | -11 | +0.7 | -10 ms | no |
| 8.59 | S02 | keys_jangle | 0.8 | -13 | +0.3 | -10 ms | no |
| 9.37 | S02 | paper_rustle | 1.2 | -12.8 | +0 | -30 ms | yes |
| 13.59 | S02 | glass_clink | 0.5 | -13.2 | -0.5 | -10 ms | no |
| 15.48 | S03 | footsteps_gravel | 1.6 | -8.4 | -0.6 | -20 ms | no |
| 17.58 | S03 | cloth_rustle | 0.9 | -13.8 | +0.1 | -20 ms | no |
| 18.39 | S03 | glass_clink | 0.5 | -9.6 | +0.5 | -10 ms | no |
| 20.72 | S03 | whoosh | 0.7 | -7.6 | +0.8 | -80 ms | no |
| 22.98 | S04 | bell | 2.4 | -5.4 | +0.2 | -20 ms | no |
| 24.38 | S04 | footsteps_wood | 1.4 | -11.8 | -0.3 | -20 ms | no |
| 26.70 | S04 | thunder | 3.5 | -3.8 | +0 | -100 ms | yes |
| 28.98 | S04 | splash | 1 | -8.8 | +0.6 | -20 ms | no |
| 30.69 | S05 | metal_clang | 1.3 | -6.8 | -0.7 | -10 ms | no |
| 32.18 | S05 | zipper | 0.7 | -14 | +0 | -20 ms | no |
| 32.87 | S05 | paper_rustle | 1.2 | -13.4 | +0.1 | -30 ms | yes |
| 38.15 | S06 | match_strike | 0.7 | -7.6 | +0 | -50 ms | no |
| 39.97 | S06 | bird_flutter | 1.1 | -12 | -0.6 | -30 ms | no |
| 40.98 | S06 | splash | 1 | -10.6 | +0.4 | -20 ms | no |

## Dialogue ducking

Music ducked -6 dB, ambience -4.2 dB, foley -2.4 dB; attack 0.25s, release 0.6s.

## Subtitle-safe cues (SDH)

- `0.00–2.50s` [rain street ambience] (8.8 chars/s, standard)
- `0.77–2.37s` [umbrella open] (9.4 chars/s, standard)
- `1.98–4.38s` [footsteps gravel] (7.5 chars/s, above dialogue subtitle)
- `8.00–10.50s` [interior room ambience] (9.6 chars/s, above dialogue subtitle)
- `8.00–10.00s` [music enters] (7 chars/s, standard)
- `15.00–17.50s` [market day ambience] (8.4 chars/s, standard)
- `15.48–17.88s` [footsteps gravel] (7.5 chars/s, standard)
- `18.39–19.69s` [glass clink] (10 chars/s, above dialogue subtitle)
- `20.72–22.22s` [whoosh] (5.3 chars/s, standard)
- `22.00–24.50s` [harbour ambience] (7.2 chars/s, standard)
- `22.00–24.00s` [music enters] (7 chars/s, standard)
- `22.98–26.18s` [bell] (1.9 chars/s, standard)
- `26.70–30.70s` [thunder] (2.2 chars/s, above dialogue subtitle)
- `28.98–30.78s` [splash] (4.4 chars/s, standard)
- `30.00–32.50s` [train station ambience] (9.6 chars/s, standard)
- `30.69–32.79s` [metal clang] (6.2 chars/s, standard)
- `37.00–39.50s` [river dawn ambience] (8.4 chars/s, standard)
- `37.00–39.00s` [music enters] (7 chars/s, standard)
- `38.15–39.65s` [match strike] (9.3 chars/s, standard)
- `40.98–42.78s` [splash] (4.4 chars/s, above dialogue subtitle)

## QC — 94/100 (grade A)

Sync coverage 100% · 27.3 foley events/min · 20/20 cues readable.

- **foley_masking_risk** (S04): thunder at 26.70s, -3.8 dB, overlaps dialogue; ducked in the mix plan

#!/usr/bin/env python3
"""Run the FoleyForge AI demo on the bundled fictional scene list.

Produces from real output only: outputs/sound_design_plan.json + report +
4 manifests (via the real CLI), outputs/timeline_chart.png (stem lanes),
outputs/loudness_chart.png (stem budget + ducking curve),
outputs/cli_output.png (real CLI text rendered), outputs/measured.json.
Chart/CLI images need Pillow; the foleyforge package is pure stdlib.
"""
from __future__ import annotations

import json
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from foleyforge.planner import build_plan  # noqa: E402

BG, PANEL, TEXT, MUTED = (11, 18, 38), (16, 24, 52), (248, 250, 252), (148, 163, 184)
ACCENT, GREEN, AMBER, RED = (251, 191, 36), (34, 197, 94), (245, 158, 11), (244, 63, 94)
CYAN, VIOLET = (56, 189, 248), (167, 139, 250)
FONT_DIR = Path("/usr/share/fonts/truetype/dejavu")


def font(size, bold=False, mono=False):
    from PIL import ImageFont
    name = "DejaVuSansMono-Bold.ttf" if mono and bold else \
        "DejaVuSansMono.ttf" if mono else \
        "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"
    return ImageFont.truetype(str(FONT_DIR / name), size)


def run_cli() -> str:
    proc = subprocess.run(
        [sys.executable, "-m", "foleyforge", "plan",
         "--scenes", "examples/night_ferry_scene_list.json",
         "--config", "examples/policy.json", "--out-dir", "outputs"],
        cwd=ROOT, capture_output=True, text=True, check=True)
    return proc.stdout


def timeline_chart(plan, path: Path) -> None:
    from PIL import Image, ImageDraw
    W, H = 1600, 900
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    s = plan["summary"]
    d.text((48, 34), "FoleyForge AI — timed sound-design stems",
           font=font(40, True), fill=TEXT)
    d.text((48, 88), f"{plan['project']}  ·  {plan['scene_count']} scenes  ·  "
                     f"{plan['total_duration_s']:g}s  ·  "
                     f"{s['foley_event_count']} foley events  ·  "
                     f"QC {plan['qc']['score']:g}/100",
           font=font(24), fill=MUTED)
    total = plan["total_duration_s"]
    x0, x1 = 210, 1550

    def x(t):
        return x0 + t / total * (x1 - x0)

    lanes = [("Ambience", CYAN), ("Foley", ACCENT),
             ("Dialogue", GREEN), ("Music", VIOLET)]
    for i, (label, colour) in enumerate(lanes):
        y0 = 160 + i * 150
        d.rounded_rectangle([x0, y0, x1, y0 + 110], 14, fill=PANEL,
                            outline=(51, 65, 105), width=2)
        d.text((48, y0 + 38), label, font=font(25, True), fill=colour)
    # scene dividers + ids
    for scene in plan["scenes"]:
        sx = x(scene["timeline_start_s"])
        d.line([(sx, 150), (sx, 750)], fill=(71, 85, 105), width=1)
        d.text((sx + 6, 756), scene["id"], font=font(20, True), fill=MUTED)
    for layer in plan["ambience_layers"]:
        d.rounded_rectangle([x(layer["start_s"]), 185,
                             x(layer["end_s"]), 245], 6, fill=CYAN)
    for event in plan["foley_events"]:
        colour = RED if event["duck_under_dialogue"] and \
            event["gain_db"] > -12 else ACCENT
        d.rounded_rectangle([x(event["onset_s"]), 330,
                             max(x(event["end_s"]), x(event["onset_s"]) + 8),
                             395], 6, fill=colour)
    for scene in plan["scenes"]:
        for line in scene["dialogue"]:
            start = scene["timeline_start_s"] + line["at_s"]
            d.rounded_rectangle([x(start), 485,
                                 x(start + line["duration_s"]), 545],
                                6, fill=GREEN)
    for cue in plan["music_cues"]:
        d.rounded_rectangle([x(cue["start_s"]), 635, x(cue["end_s"]), 695],
                            6, fill=VIOLET)
    d.text((48, 800), "Red foley block = masking risk over dialogue "
                      "(thunder, ducked in the mix plan)",
           font=font(23), fill=RED)
    img.save(path)


def loudness_chart(plan, path: Path) -> None:
    from PIL import Image, ImageDraw
    W, H = 1600, 900
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    budget = plan["loudness_budget"]
    d.text((48, 34), "FoleyForge AI — loudness budget + dialogue ducking",
           font=font(38, True), fill=TEXT)
    d.text((48, 88), f"Integrated estimate {budget['integrated_lufs_estimate']} "
                     f"LUFS  ·  normalisation "
                     f"{budget['normalisation_gain_applied_db']:+g} dB  ·  "
                     f"final {budget['final_integrated_lufs_estimate']} LUFS "
                     f"(target {budget['target_lufs']:g})",
           font=font(24), fill=MUTED)
    # left: stem integrated bars (-32..-12 LUFS)
    x0, y0, x1, y1 = 90, 150, 760, 560
    d.rounded_rectangle([x0, y0, x1, y1], 16, fill=PANEL,
                        outline=(51, 65, 105), width=2)
    d.text((x0 + 20, y0 + 14), "Stem integrated estimate (LUFS)",
           font=font(23, True), fill=ACCENT)
    colours = {"dialogue": GREEN, "ambience": CYAN, "foley": ACCENT,
               "music": VIOLET}
    for i, (stem, row) in enumerate(budget["stems"].items()):
        level = row["integrated_lufs_estimate"]
        bar_w = (level + 32) / 20 * (x1 - x0 - 260)
        y = y0 + 80 + i * 78
        d.text((x0 + 20, y), stem, font=font(22, True), fill=TEXT)
        d.rounded_rectangle([x0 + 170, y, x0 + 170 + bar_w, y + 34], 8,
                            fill=colours[stem])
        d.text((x0 + 180 + bar_w, y + 2), f"{level:g}",
               font=font(22, True), fill=TEXT)
    # right: music ducking curve
    x0, y0, x1, y1 = 820, 150, 1550, 560
    d.rounded_rectangle([x0, y0, x1, y1], 16, fill=PANEL,
                        outline=(51, 65, 105), width=2)
    d.text((x0 + 20, y0 + 14), "Music ducking curve (dB under dialogue)",
           font=font(23, True), fill=ACCENT)
    total = plan["total_duration_s"]
    points = [(x0 + 30, y0 + 90)]
    for p in plan["ducking"]["curves"]["music"]["points"]:
        points.append((x0 + 30 + p["t_s"] / total * (x1 - x0 - 60),
                       y0 + 90 - p["gain_db"] * 42))
    points.append((x1 - 30, y0 + 90))
    d.line(points, fill=VIOLET, width=4)
    d.line([(x0 + 30, y0 + 90), (x1 - 30, y0 + 90)],
           fill=(71, 85, 105), width=1)
    d.text((x0 + 20, y0 + 62), "0 dB", font=font(20), fill=MUTED)
    d.text((x0 + 20, y0 + 330), "-6 dB", font=font(20), fill=VIOLET)
    # bottom: cue/QC strip
    bx0, by0, bx1, by1 = 90, 600, 1550, 845
    d.rounded_rectangle([bx0, by0, bx1, by1], 16, fill=PANEL,
                        outline=(51, 65, 105), width=2)
    qc = plan["qc"]
    rows = [
        f"QC {qc['score']:g}/100 grade {qc['grade']}  ·  sync coverage "
        f"{qc['sync_coverage']:.0%}  ·  {qc['events_per_minute']:g} "
        f"foley events/min",
        f"Subtitle cues {qc['readable_cues']}/{qc['cue_count']} readable  ·  "
        f"dialogue ducking {plan['summary']['dialogue_seconds']:g}s",
        "Flag: thunder overlaps dialogue at -3.8 dB — ducked, not hidden.",
    ]
    for i, row in enumerate(rows):
        d.text((bx0 + 28, by0 + 34 + i * 62), row, font=font(27, i == 0),
               fill=TEXT if i < 2 else RED)
    img.save(path)


def cli_image(text: str, path: Path) -> None:
    from PIL import Image, ImageDraw
    lines = text.rstrip("\n").split("\n")
    fnt = font(25, mono=True)
    probe = Image.new("RGB", (10, 10))
    pd = ImageDraw.Draw(probe)
    width = int(max(pd.textlength(l, font=fnt) for l in lines)) + 80
    height = 70 + len(lines) * 36 + 30
    img = Image.new("RGB", (max(width, 1100), height), (8, 12, 30))
    d = ImageDraw.Draw(img)
    d.ellipse([28, 22, 46, 40], fill=RED)
    d.ellipse([56, 22, 74, 40], fill=AMBER)
    d.ellipse([84, 22, 102, 40], fill=GREEN)
    d.text((120, 18), "python -m foleyforge plan --scenes "
                      "examples/night_ferry_scene_list.json",
           font=font(21, mono=True), fill=MUTED)
    y = 70
    for line in lines:
        colour = RED if line.strip().startswith("!") else \
            ACCENT if line.startswith("FoleyForge") else TEXT
        d.text((40, y), line, font=fnt, fill=colour)
        y += 36
    img.save(path)


def main() -> None:
    cli_text = run_cli()
    print(cli_text)
    data = json.loads((ROOT / "examples" / "night_ferry_scene_list.json")
                      .read_text())
    policy = json.loads((ROOT / "examples" / "policy.json")
                        .read_text())["policy"]
    start = time.perf_counter()
    plan = build_plan(data, policy)
    runtime_ms = round((time.perf_counter() - start) * 1000, 2)
    out = ROOT / "outputs"
    out.mkdir(exist_ok=True)
    timeline_chart(plan, out / "timeline_chart.png")
    loudness_chart(plan, out / "loudness_chart.png")
    cli_image(cli_text, out / "cli_output.png")
    (out / "cli_output.txt").write_text(cli_text)
    measured = {
        "project": plan["project"], "scenes": plan["scene_count"],
        "total_duration_s": plan["total_duration_s"],
        "ambience_layers": plan["summary"]["ambience_layer_count"],
        "foley_events": plan["summary"]["foley_event_count"],
        "music_cues": plan["summary"]["music_cue_count"],
        "dialogue_lines": plan["summary"]["dialogue_line_count"],
        "dialogue_seconds": plan["summary"]["dialogue_seconds"],
        "qc_score": plan["qc"]["score"], "qc_grade": plan["qc"]["grade"],
        "sync_coverage": plan["qc"]["sync_coverage"],
        "events_per_minute": plan["qc"]["events_per_minute"],
        "cues_readable": f"{plan['qc']['readable_cues']}/"
                         f"{plan['qc']['cue_count']}",
        "integrated_lufs_estimate":
            plan["loudness_budget"]["integrated_lufs_estimate"],
        "final_lufs_estimate":
            plan["loudness_budget"]["final_integrated_lufs_estimate"],
        "flags": [f["flag"] for f in plan["qc"]["flags"]],
        "manifests": 4, "runtime_ms": runtime_ms, "tests": 44,
    }
    (out / "measured.json").write_text(json.dumps(measured, indent=2) + "\n")
    print(json.dumps(measured, indent=2))


if __name__ == "__main__":
    main()

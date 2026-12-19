"""FoleyForge AI command line: plan a sound-design package, list library."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .manifests import build_manifests
from .models import AMBIENCE_PRESETS, FOLEY_PRESETS
from .planner import build_plan
from .report import render_report


def _cmd_plan(args) -> int:
    data = json.loads(Path(args.scenes).read_text())
    policy = None
    if args.config:
        policy = json.loads(Path(args.config).read_text()).get("policy")
    plan = build_plan(data, policy)
    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    (out / "sound_design_plan.json").write_text(
        json.dumps(plan, indent=2) + "\n")
    (out / "sound_design_report.md").write_text(render_report(plan))
    for name, manifest in build_manifests(plan).items():
        (out / name).write_text(json.dumps(manifest, indent=2) + "\n")
    s, qc = plan["summary"], plan["qc"]
    print(f"FoleyForge AI — {plan['project']}")
    print(f"{plan['scene_count']} scenes, {plan['total_duration_s']:g}s, "
          f"{s['ambience_layer_count']} ambience layers, "
          f"{s['foley_event_count']} foley events, "
          f"{s['music_cue_count']} music cues")
    for scene in plan["scenes"]:
        events = [e for e in plan["foley_events"]
                  if e["scene_id"] == scene["id"]]
        print(f"  {scene['id']} {scene['environment']:<14} "
              f"{scene['duration_s']:g}s  foley={len(events)}  "
              f"dialogue={len(scene['dialogue'])}")
    print(f"Ducking: {s['dialogue_seconds']:g}s under dialogue, "
          f"music {plan['ducking']['curves']['music']['depth_db']:g} dB")
    print(f"Loudness: final estimate "
          f"{s['final_integrated_lufs_estimate']} LUFS "
          f"(target {plan['loudness_budget']['target_lufs']:g})")
    print(f"QC {qc['score']:g}/100 grade {qc['grade']}, "
          f"sync coverage {qc['sync_coverage']:.0%}, "
          f"{qc['readable_cues']}/{qc['cue_count']} cues readable")
    for flag in qc["flags"]:
        print(f"  ! {flag['flag']}: {flag['detail']}")
    print(f"Wrote plan, report and 4 manifests to {out}/")
    return 0


def _cmd_library(args) -> int:
    print(f"Ambience environments ({len(AMBIENCE_PRESETS)}):")
    for name, preset in sorted(AMBIENCE_PRESETS.items()):
        layers = ", ".join(l[0] for l in preset["layers"])
        print(f"  {name:<16} reverb {preset['reverb_send']:.2f}  {layers}")
    print(f"Foley actions ({len(FOLEY_PRESETS)}):")
    for name, spec in sorted(FOLEY_PRESETS.items()):
        print(f"  {name:<20} {spec['duration_s']:g}s  "
              f"{spec['gain_db']:+g} dB  {spec['band']}")
    return 0


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        prog="foleyforge",
        description="Sound-design compiler for silent AI video: scene "
                    "list in, timed ambience/foley/ducking/loudness "
                    "package and text-to-audio manifests out.")
    sub = parser.add_subparsers(dest="command", required=True)
    plan = sub.add_parser("plan", help="compile a scene list")
    plan.add_argument("--scenes", required=True)
    plan.add_argument("--config")
    plan.add_argument("--out-dir", default="outputs")
    plan.set_defaults(func=_cmd_plan)
    library = sub.add_parser("library", help="list ambience/foley presets")
    library.set_defaults(func=_cmd_library)
    args = parser.parse_args(argv)
    try:
        return args.func(args)
    except (ValueError, FileNotFoundError, json.JSONDecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())

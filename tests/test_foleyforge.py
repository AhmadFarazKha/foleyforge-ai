"""FoleyForge AI tests — stdlib unittest, no third-party packages."""
import json
import math
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from foleyforge import build_plan  # noqa: E402
from foleyforge.loudness import (coverage_adjusted_lufs, db_to_linear,  # noqa: E402
                                 equal_power_pan, power_sum_lufs,
                                 stem_budget)
from foleyforge.manifests import build_manifests  # noqa: E402
from foleyforge.models import (AMBIENCE_PRESETS, FOLEY_PRESETS,  # noqa: E402
                               validate_policy, validate_scene_list)
from foleyforge.planner import ducking_curve, merge_intervals  # noqa: E402
from foleyforge.report import render_report  # noqa: E402

SAMPLE = json.loads((ROOT / "examples" / "night_ferry_scene_list.json")
                    .read_text())
POLICY = json.loads((ROOT / "examples" / "policy.json").read_text())["policy"]


def mini(**over):
    scene = {"id": "A", "scene_intent": "rain", "duration_s": 6,
             "environment": "rain_street", "mood": "calm",
             "dialogue": [{"speaker": "X", "at_s": 2, "duration_s": 2,
                           "line": "hello"}],
             "actions": [{"action": "bell", "at_s": 1, "intensity": 0.5,
                          "screen_x": 0.5}]}
    scene.update(over)
    return {"project": "mini", "scenes": [scene]}


class TestValidation(unittest.TestCase):
    def test_sample_validates_with_timeline(self):
        scenes = validate_scene_list(SAMPLE)
        self.assertEqual(len(scenes), 6)
        self.assertEqual(scenes[1]["timeline_start_s"], 8)
        self.assertEqual(scenes[-1]["timeline_start_s"], 37)

    def test_empty_scene_list_rejected(self):
        with self.assertRaises(ValueError):
            validate_scene_list({"scenes": []})

    def test_duplicate_scene_id_rejected(self):
        data = mini()
        data["scenes"].append(dict(data["scenes"][0]))
        with self.assertRaises(ValueError):
            validate_scene_list(data)

    def test_unknown_environment_rejected(self):
        with self.assertRaises(ValueError):
            validate_scene_list(mini(environment="spaceship"))

    def test_unknown_mood_rejected(self):
        with self.assertRaises(ValueError):
            validate_scene_list(mini(mood="spooky"))

    def test_dialogue_overrun_rejected(self):
        with self.assertRaises(ValueError):
            validate_scene_list(mini(dialogue=[
                {"speaker": "X", "at_s": 5, "duration_s": 2}]))

    def test_screen_x_bounds(self):
        with self.assertRaises(ValueError):
            validate_scene_list(mini(actions=[
                {"action": "bell", "at_s": 1, "screen_x": 2}]))

    def test_unknown_policy_key_rejected(self):
        with self.assertRaises(ValueError):
            validate_policy({"loudness": -14})

    def test_policy_defaults_merge(self):
        policy = validate_policy({"duck_db": 9})
        self.assertEqual(policy["duck_db"], 9)
        self.assertEqual(policy["target_lufs"], -14.0)


class TestLoudness(unittest.TestCase):
    def test_power_sum_two_equal_stems(self):
        self.assertAlmostEqual(power_sum_lufs([-20, -20]), -16.99, places=1)

    def test_power_sum_empty_is_none(self):
        self.assertIsNone(power_sum_lufs([None]))

    def test_coverage_zero_is_none(self):
        self.assertIsNone(coverage_adjusted_lufs(-16, 0))

    def test_full_coverage_unchanged(self):
        self.assertEqual(coverage_adjusted_lufs(-16, 1.0), -16.0)

    def test_db_to_linear(self):
        self.assertAlmostEqual(db_to_linear(0), 1.0)
        self.assertAlmostEqual(db_to_linear(-20), 0.1)

    def test_equal_power_centre(self):
        left, right = equal_power_pan(0)
        self.assertAlmostEqual(left, right)
        self.assertAlmostEqual(left ** 2 + right ** 2, 1.0, places=3)

    def test_equal_power_hard_left(self):
        left, right = equal_power_pan(-1)
        self.assertAlmostEqual(left, 1.0, places=3)
        self.assertAlmostEqual(right, 0.0, places=3)

    def test_budget_normalises_to_target(self):
        budget = stem_budget(validate_policy(None),
                             {"dialogue": 0.3, "ambience": 1.0,
                              "foley": 0.5, "music": 0.5}, -6.0)
        self.assertEqual(budget["final_integrated_lufs_estimate"], -14.0)
        self.assertFalse(budget["peak_limited"])

    def test_budget_peak_limited(self):
        budget = stem_budget(validate_policy(None),
                             {"dialogue": 0.3, "ambience": 1.0,
                              "foley": 0.5, "music": 0.5}, -1.5)
        self.assertTrue(budget["peak_limited"])
        self.assertLess(budget["final_integrated_lufs_estimate"], -14.0)


class TestPlanner(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plan = build_plan(SAMPLE, POLICY)

    def test_summary_counts(self):
        s = self.plan["summary"]
        self.assertEqual((s["ambience_layer_count"], s["foley_event_count"],
                          s["music_cue_count"]), (17, 20, 3))
        self.assertEqual(self.plan["total_duration_s"], 44)

    def test_foley_sorted_by_onset(self):
        onsets = [e["onset_s"] for e in self.plan["foley_events"]]
        self.assertEqual(onsets, sorted(onsets))

    def test_sync_pre_roll_applied(self):
        thunder = next(e for e in self.plan["foley_events"]
                        if e["action"] == "thunder")
        self.assertEqual(thunder["sync_offset_ms"], -100)
        self.assertAlmostEqual(thunder["onset_s"], 26.7, places=2)

    def test_pan_follows_screen_position(self):
        bell = next(e for e in self.plan["foley_events"]
                    if e["action"] == "bicycle_bell")
        self.assertGreater(bell["right_gain"], bell["left_gain"])

    def test_gain_scales_with_intensity(self):
        quiet = build_plan(mini(actions=[
            {"action": "bell", "at_s": 1, "intensity": 0.0}]))
        loud = build_plan(mini(actions=[
            {"action": "bell", "at_s": 1, "intensity": 1.0}]))
        self.assertLess(quiet["foley_events"][0]["gain_db"],
                        loud["foley_events"][0]["gain_db"])

    def test_unknown_action_generic_prompt_flagged(self):
        plan = build_plan(mini(actions=[{"action": "laser_zap", "at_s": 1}]))
        self.assertEqual(plan["qc"]["sync_coverage"], 0.0)
        self.assertTrue(any(f["flag"] == "unknown_action_generic_prompt"
                            for f in plan["qc"]["flags"]))

    def test_thunder_masking_flagged_and_ducked(self):
        flags = [f for f in self.plan["qc"]["flags"]
                 if f["flag"] == "foley_masking_risk"]
        self.assertEqual(len(flags), 1)
        thunder = next(e for e in self.plan["foley_events"]
                       if e["action"] == "thunder")
        self.assertTrue(thunder["duck_under_dialogue"])

    def test_ducking_depths_by_stem(self):
        curves = self.plan["ducking"]["curves"]
        self.assertEqual(curves["music"]["depth_db"], -6.0)
        self.assertEqual(curves["ambience"]["depth_db"], -4.2)
        self.assertEqual(curves["foley"]["depth_db"], -2.4)

    def test_ducking_points_attack_release(self):
        curve = ducking_curve([(10.0, 12.0)], validate_policy(None))
        points = curve["curves"]["music"]["points"]
        self.assertEqual(points[0], {"t_s": 9.75, "gain_db": 0.0})
        self.assertEqual(points[-1], {"t_s": 12.6, "gain_db": 0.0})
        self.assertEqual(curve["ducked_seconds"], 2.0)

    def test_merge_intervals(self):
        self.assertEqual(merge_intervals([(5, 7), (1, 3), (2, 4)]),
                         [[1, 4], [5, 7]])

    def test_ambience_crossfades_and_loops(self):
        layer = self.plan["ambience_layers"][0]
        self.assertTrue(layer["loop"])
        self.assertGreater(layer["crossfade_in_s"], 0)

    def test_music_fades(self):
        cue = self.plan["music_cues"][0]
        self.assertGreater(cue["fade_in_s"], 0)
        self.assertGreater(cue["fade_out_s"], 0)

    def test_cues_readable_and_placed(self):
        self.assertEqual(self.plan["qc"]["readable_cues"],
                         self.plan["qc"]["cue_count"])
        overlapping = [c for c in self.plan["subtitle_cues"]
                       if c["overlaps_dialogue_subtitle"]]
        self.assertTrue(all(c["placement"] == "above dialogue subtitle"
                            for c in overlapping))

    def test_qc_score_and_grade(self):
        self.assertEqual(self.plan["qc"]["score"], 94.0)
        self.assertEqual(self.plan["qc"]["grade"], "A")

    def test_loudness_final_on_target(self):
        self.assertEqual(
            self.plan["loudness_budget"]["final_integrated_lufs_estimate"],
            -14.0)

    def test_honest_scope_present(self):
        self.assertIn("renders the actual audio",
                      self.plan["honest_scope"])

    def test_library_sizes(self):
        self.assertEqual(len(AMBIENCE_PRESETS), 10)
        self.assertEqual(len(FOLEY_PRESETS), 22)


class TestManifestsAndReport(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plan = build_plan(SAMPLE, POLICY)
        cls.manifests = build_manifests(cls.plan)

    def test_four_manifests(self):
        self.assertEqual(sorted(self.manifests), [
            "audiogen_manifest.json", "ffmpeg_mix_manifest.json",
            "hosted_t2a_manifest.json", "stable_audio_manifest.json"])

    def test_job_counts_match_stems(self):
        expected = 17 + 20 + 3
        self.assertEqual(
            len(self.manifests["stable_audio_manifest.json"]["jobs"]),
            expected)
        self.assertEqual(
            len(self.manifests["hosted_t2a_manifest.json"]["requests"]),
            expected)
        self.assertEqual(
            self.manifests["ffmpeg_mix_manifest.json"]["stem_count"],
            expected)

    def test_stable_audio_duration_clamped(self):
        jobs = self.manifests["stable_audio_manifest.json"]["jobs"]
        self.assertTrue(all(j["seconds_total"] <= 47 for j in jobs))

    def test_seeds_deterministic(self):
        again = build_manifests(self.plan)
        self.assertEqual(
            again["stable_audio_manifest.json"]["jobs"][0]["seed"],
            self.manifests["stable_audio_manifest.json"]["jobs"][0]["seed"])

    def test_ffmpeg_command_has_loudnorm_and_delays(self):
        cmd = self.manifests["ffmpeg_mix_manifest.json"]["commands"][0]
        self.assertIn("loudnorm=I=-14.0:TP=-1.0", cmd)
        self.assertIn("adelay=", cmd)
        self.assertIn("amix=inputs=40", cmd)

    def test_report_sections(self):
        report = render_report(self.plan)
        for heading in ("Loudness budget", "Foley cue sheet",
                        "Dialogue ducking", "Subtitle-safe cues", "QC"):
            self.assertIn(heading, report)
        self.assertIn("thunder", report)


class TestCli(unittest.TestCase):
    def test_cli_plan_writes_outputs(self):
        with tempfile.TemporaryDirectory() as tmp:
            proc = subprocess.run(
                [sys.executable, "-m", "foleyforge", "plan",
                 "--scenes", "examples/night_ferry_scene_list.json",
                 "--config", "examples/policy.json", "--out-dir", tmp],
                cwd=ROOT, capture_output=True, text=True)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertIn("QC 94/100", proc.stdout)
            for name in ("sound_design_plan.json", "sound_design_report.md",
                         "stable_audio_manifest.json",
                         "ffmpeg_mix_manifest.json"):
                self.assertTrue((Path(tmp) / name).exists(), name)

    def test_cli_library(self):
        proc = subprocess.run([sys.executable, "-m", "foleyforge", "library"],
                              cwd=ROOT, capture_output=True, text=True)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("rain_street", proc.stdout)
        self.assertIn("thunder", proc.stdout)

    def test_cli_bad_input_exit_code(self):
        with tempfile.TemporaryDirectory() as tmp:
            bad = Path(tmp) / "bad.json"
            bad.write_text('{"scenes": []}')
            proc = subprocess.run(
                [sys.executable, "-m", "foleyforge", "plan",
                 "--scenes", str(bad), "--out-dir", tmp],
                cwd=ROOT, capture_output=True, text=True)
            self.assertEqual(proc.returncode, 2)
            self.assertIn("error:", proc.stderr)


if __name__ == "__main__":
    unittest.main()

"""FoleyForge AI — sound-design compiler for silent AI video.

By Ahmad Faraz Khan. Pure Python standard library, zero dependencies.
Plans ambience, synced foley, dialogue ducking, LUFS-style loudness
budgets and subtitle-safe cues; a GPU/hosted backend renders the audio.
"""
from .planner import build_plan

__version__ = "1.0.0"
__all__ = ["build_plan", "__version__"]

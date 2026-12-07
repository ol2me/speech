"""Keep installed desktop data separate from the program; source mode is unchanged."""
import os
from pathlib import Path
ROOT = Path(__file__).resolve().parent
DATA = Path(os.environ["SPEECH_DATA_DIR"]).resolve() if os.environ.get("SPEECH_DATA_DIR") else ROOT
VOICES = DATA / "voices"

import os
import subprocess
import sys
from pathlib import Path

def test_installed_data_root(tmp_path):
    root = Path(__file__).resolve().parents[1]
    env = dict(os.environ, SPEECH_DATA_DIR=str(tmp_path))
    output = subprocess.check_output([sys.executable, "-c", "from speech_paths import VOICES; print(VOICES)"], cwd=root, env=env, text=True)
    assert Path(output.strip()) == tmp_path / "voices"

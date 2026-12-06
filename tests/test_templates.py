import os
import subprocess
import sys

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def test_templates_sizes(tmp_path):
    script = os.path.join(ROOT, "tools", "make_templates.py")
    subprocess.check_call([sys.executable, script, str(tmp_path)])
    offre = Image.open(str(tmp_path / "offre-1440x1080.png"))
    info = Image.open(str(tmp_path / "info-1920x980.png"))
    assert offre.size == (1440, 1080)
    assert info.size == (1920, 980)
    tuile = Image.open(str(tmp_path / "tuile-520x394.png"))
    assert tuile.size == (520, 394)
    pleine = Image.open(str(tmp_path / "tuile-pleine-520x394.png"))
    assert pleine.size == (520, 394)

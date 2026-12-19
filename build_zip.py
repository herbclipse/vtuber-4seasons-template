"""Build vtuber_4seasons_template.zip: live.html is shipped as index.html (OBS local file entry point)."""
import zipfile, re
from pathlib import Path
ROOT = Path(__file__).parent
out = ROOT / "vtuber_4seasons_template.zip"
html = (ROOT / "live.html").read_text(encoding="utf-8")
html = re.sub(r'\s*<a href="\./vtuber_4seasons_template\.zip"[^>]*id="dlBtn"[^>]*></a>', "", html)  # no dead link inside the ZIP
assert "vtuber_4seasons_template.zip" not in html
with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
    z.writestr("index.html", html)
    for f in ["config.js", "README.md", "vtuber_layers.psd", "vtuber_base.jpg"]:
        z.write(ROOT / f, f)
    for f in sorted((ROOT / "layers").glob("*.png")):
        z.write(f, f"layers/{f.name}")
print(out, out.stat().st_size)

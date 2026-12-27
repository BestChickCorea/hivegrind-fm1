#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""The web site (GitHub Pages) from site/, which ./build.sh made: the front page, emu/, manual/, install/, firmware/.

    tools/make_pages.py [OUT_DIR]        (default: build/pages)

It goes on the gh-pages branch: tools/publish_pages.sh."""
import hashlib
import re
import shutil
import subprocess
import sys
from pathlib import Path

root = Path(__file__).resolve().parent.parent
out = Path(sys.argv[1]) if len(sys.argv) > 1 else root / "build/pages"
version = re.search(r'#define APP_VERSION "([^"]+)"', (root / "app/app.h").read_text()).group(1)
pkg = f"hivegrind-fm1-{version}.fwsc"
AT = {"Emulator": "emu", "Guide": "manual", "Installer": "install"}

if out.exists():
    shutil.rmtree(out)
for name, folder in AT.items():
    page = (root / f"site/Hivegrind FM1 {name}.html").read_text(encoding="utf-8")
    for other, there in AT.items():
        page = page.replace(f'href="Hivegrind FM1 {other}.html"', f'href="../{there}/"').replace(f'href="Hivegrind FM1 {other}.html#', f'href="../{there}/#')
    page = page.replace("open <b>Hivegrind FM1 Installer.html</b> in", 'open <a href="../install/">the installer</a> in')
    page = page.replace("<h1>", '<p><a href="../">Hivegrind FM1 home</a></p>\n<h1>', 1)
    (out / folder).mkdir(parents=True)
    (out / folder / "index.html").write_text(page, encoding="utf-8")
(out / "firmware").mkdir()
shutil.copy(root / "site/hivegrind-fm1.fwsc", out / "firmware" / pkg)
(out / "claude").mkdir()
shutil.copy(root / "site/Hivegrind-FM1.mcpb", out / "claude" / "Hivegrind-FM1.mcpb")
(out / "img").mkdir()
shutil.copy(root / "docs/img/screen-home.png", out / "img/screen.png")
front = (root / "web/landing.html").read_text(encoding="utf-8").replace("/*HIVE*/", (root / "web/hive.css").read_text(encoding="utf-8"))
(out / "index.html").write_text(front.replace("{{VERSION}}", version).replace("{{PKG}}", pkg), encoding="utf-8")
(out / ".nojekyll").touch()
# the plugin: its page, and the zips .github/workflows/plugin.yml built, tested and put on the branch plugin-builds
subprocess.run(["git", "-C", str(root), "fetch", "-q", "origin", "plugin-builds"], check=True)
got = lambda name: subprocess.run(["git", "-C", str(root), "show", f"FETCH_HEAD:{name}"], check=True, capture_output=True).stdout
if f"Hivegrind FM1 {version}," not in got("README.md").decode():
    raise SystemExit(f"plugin-builds isn't {version}: " + got("README.md").decode())
(out / "plugin").mkdir()
sums = dict(reversed(line.split()) for line in got("SHA256SUMS").decode().splitlines())
page = (root / "web/plugin.html").read_text(encoding="utf-8").replace("/*HIVE*/", (root / "web/hive.css").read_text(encoding="utf-8")).replace("{{VERSION}}", version)
for system in ("Mac", "Windows", "Linux"):
    name = f"Hivegrind-FM1-{system}.zip"
    data = got(name)
    if hashlib.sha256(data).hexdigest() != sums[name]:
        raise SystemExit(f"{name} isn't what was built")
    (out / "plugin" / name).write_bytes(data)
    page = page.replace("{{" + system.upper() + "}}", f"{len(data) / 1e6:.1f} MB")
(out / "plugin/SHA256SUMS").write_bytes(got("SHA256SUMS"))
(out / "plugin/index.html").write_text(page, encoding="utf-8")
shutil.copy(root / "docs/readme/plugin.jpg", out / "plugin/plugin.jpg")
shutil.copy(root / "plugin/THIRD-PARTY.txt", out / "plugin/THIRD-PARTY.txt")
left = [str(p) for p in out.rglob("*.html") if re.search(r'href="Hivegrind FM1 |\{\{[A-Z]+\}\}', p.read_text(encoding="utf-8"))]
if left:
    raise SystemExit("links or placeholders left in: " + ", ".join(left))
print(f"pages {out}: Hivegrind FM1 {version}")

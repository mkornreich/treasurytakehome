"""Build the browser-only copy of Label Check: plain static files for GitHub Pages or any web host.

    python scripts/build_static_site.py _site

The page runs every check in the browser (tesseract.js and the rules in app/static/local/).
It makes no request to a server: <html data-mode="local"> tells app.js that there is none.
Paths are relative, so the copy also works from a subfolder (https://user.github.io/repo/).
Only the standard library is used, so the build needs nothing but Python 3.
"""

import argparse
import hashlib
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STATIC = ROOT / "app" / "static"
SAMPLES = ROOT / "samples"


def build_index() -> str:
    html = (STATIC / "index.html").read_text(encoding="utf-8")
    # The same content fingerprint as the server's versioned_index() (app/main.py),
    # so a browser never runs an old app.js under a new page.
    for name in ("app.css", "app.js"):
        digest = hashlib.sha256((STATIC / name).read_bytes()).hexdigest()[:12]
        html = html.replace(f'"/static/{name}"', f'"/static/{name}?v={digest}"')
    html = html.replace('"/static/', '"static/').replace('"/samples/', '"samples/')
    marked = html.replace('<html lang="en">', '<html lang="en" data-mode="local">', 1)
    if marked == html:
        raise SystemExit('index.html has no <html lang="en"> tag to mark as browser-only.')
    return marked


def build(out: Path) -> None:
    if out.exists():
        shutil.rmtree(out)
    shutil.copytree(STATIC, out / "static", ignore=shutil.ignore_patterns("index.html", "package.json"))
    shutil.copytree(SAMPLES / "labels", out / "samples" / "labels")
    shutil.copy2(SAMPLES / "batch_applications.csv", out / "samples")
    (out / "index.html").write_text(build_index(), encoding="utf-8")
    # A prototype: keep every crawler out, as the server does (app/main.py).
    (out / "robots.txt").write_text("User-agent: *\nDisallow: /\n", encoding="utf-8")
    (out / ".nojekyll").touch()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("out", type=Path, nargs="?", default=ROOT / "_site", help="output folder (replaced)")
    out = parser.parse_args().out.resolve()
    if out in (ROOT, STATIC, SAMPLES) or ROOT.is_relative_to(out):
        raise SystemExit(f"Refusing to replace {out}.")
    build(out)
    files = [p for p in out.rglob("*") if p.is_file()]
    size = sum(p.stat().st_size for p in files) / 1e6
    print(f"Built {out}: {len(files)} files, {size:.1f} MB.")


if __name__ == "__main__":
    main()

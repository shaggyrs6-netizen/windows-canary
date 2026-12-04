"""Build the offline x64 setup from pinned upstream archives and NSIS 3."""
import argparse
import hashlib
from pathlib import Path
import shutil
import subprocess
import tempfile
import urllib.request
import zipfile

HERE = Path(__file__).resolve().parent
PACKAGES = [
    ("https://www.python.org/ftp/python/3.12.10/python-3.12.10-embed-amd64.zip",
     "4acbed6dd1c744b0376e3b1cf57ce906f9dc9e95e68824584c8099a63025a3c3"),
    ("https://files.pythonhosted.org/packages/8e/0f/5d8c6da7586e57ee032643e0c0e62335ef1a1add1a980160ddd1654f1d8d/PySide6_Essentials-6.8.3-cp39-abi3-win_amd64.whl",
     "3c0fae5550aff69f2166f46476c36e0ef56ce73d84829eac4559770b0c034b07"),
    ("https://files.pythonhosted.org/packages/aa/29/e77f3fba5337f2d98f977eece0fd24cda6cf7d83be2699514d2ca1d34f6c/shiboken6-6.8.3-cp39-abi3-win_amd64.whl",
     "bca3a94513ce9242f7d4bbdca902072a1631888e0aa3a8711a52cc5dbe93588f"),
]
APP_FILES = ("canary.py", "dashboard.py", "feeds.py", "indicator.py", "notifications.py", "updates.py", "wake_watch.py",
             "countries.json", "notification-icon.png", "LICENSE", "README.md", "VERSION", "TESTING.md")


def build(output, makensis):
    output = output.resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as work:
        stage = Path(work) / "payload"
        runtime = stage / "runtime"
        runtime.mkdir(parents=True)
        for url, digest in PACKAGES:
            archive = Path(work) / url.rsplit("/", 1)[1]
            urllib.request.urlretrieve(url, archive)
            with archive.open("rb") as stream:
                if hashlib.file_digest(stream, "sha256").hexdigest() != digest:
                    raise ValueError("Unexpected digest for " + archive.name)
            with zipfile.ZipFile(archive) as package:
                package.extractall(runtime)
        for name in APP_FILES:
            shutil.copy2(HERE.parent / name, stage / name)
        shutil.copy2(HERE / "canary.ico", stage)
        shutil.copytree(HERE.parent / "test-reports", stage / "test-reports")
        shutil.copytree(HERE.parent / "artwork", stage / "artwork")
        shutil.copytree(HERE.parent / "screenshots", stage / "screenshots")
        shutil.copytree(HERE / "notices", stage / "notices")
        removal = Path(work) / "remove.nsh"
        with removal.open("w", encoding="utf-8-sig") as f:
            for path in sorted(stage.rglob("*"), key=lambda p: len(p.parts), reverse=True):
                instruction = "RMDir" if path.is_dir() else "Delete"
                relative = str(path.relative_to(stage).as_posix()).replace("/", "\\")
                print(f'{instruction} "$INSTDIR\\{relative}"', file=f)
        subprocess.run([makensis, "-V2", f"-DOUTPUT={output}",
                        "-DBETA_VERSION=" + (stage / "VERSION").read_text().strip(), f"-DPAYLOAD={stage}",
                        f"-DREMOVE_LIST={removal}", "installer.nsi"], cwd=HERE, check=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--makensis", default="makensis")
    args = parser.parse_args()
    build(args.output, args.makensis)

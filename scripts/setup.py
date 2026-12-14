"""Install checksum-pinned tools under .tools without changing shell profiles."""

import argparse
import hashlib
import json
import os
import platform
import subprocess
import tempfile
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parent.parent
PINS = json.loads((ROOT / "toolchain.json").read_text(encoding="utf-8"))
TOOLS = ROOT / ".tools"


def fetch(url, path, checksum):
    print(f"Fetching {url}", flush=True)
    subprocess.run(
        [
            "curl",
            "-fsSL",
            "--proto",
            "=https",
            "--proto-redir",
            "=https",
            "--retry",
            "2",
            "--max-time",
            "240",
            "-o",
            path,
            url,
        ],
        check=True,
    )
    if hashlib.sha256(path.read_bytes()).hexdigest() != checksum:
        raise SystemExit(f"SHA-256 mismatch for {path.name}")


def install_tlc(tmp):
    jar = TOOLS / "tla2tools.jar"
    pin = PINS["tlc"]
    if jar.exists() and hashlib.sha256(jar.read_bytes()).hexdigest() == pin["sha256"]:
        print(f"TLA+ Tools {pin['version']} already verified")
        return
    url = f"https://github.com/tlaplus/tlaplus/releases/download/v{pin['version']}/{jar.name}"
    download = tmp / jar.name
    fetch(url, download, pin["sha256"])
    download.replace(jar)


def install_moon(tmp):
    pin = PINS["moon"]
    target = {("Linux", "x86_64"): "linux-x86_64", ("Darwin", "arm64"): "darwin-aarch64"}.get(
        (platform.system(), platform.machine())
    )
    if target is None:
        raise SystemExit("No pinned MoonBit build for this platform. Install moon separately.")
    version = quote(pin["version"], safe="")
    home = TOOLS / "moon"
    if home.exists():
        if (home / ".version").read_text().strip() != pin["version"]:
            raise SystemExit("Move .tools/moon aside before installing another version")
        print(f"MoonBit {pin['version']} already installed")
        return
    base = "https://cli.moonbitlang.com"
    compiler, core = tmp / "compiler.tar.gz", tmp / "core.tar.gz"
    fetch(f"{base}/binaries/{version}/moonbit-{target}.tar.gz", compiler, pin[target])
    fetch(f"{base}/cores/core-{version}.tar.gz", core, pin["core"])
    dest = tmp / "moon"
    dest.mkdir()
    for archive, directory in [(compiler, dest), (core, dest / "lib")]:
        subprocess.run(["tar", "-xzf", archive, "-C", directory], check=True)
    bin_dir = dest / "bin"
    for file in [*bin_dir.iterdir(), bin_dir / "internal" / "tcc"]:
        if file.is_file():
            file.chmod(file.stat().st_mode | 0o111)
    env = dict(os.environ, MOON_HOME=str(dest), PATH=f"{bin_dir}:{os.environ['PATH']}")
    subprocess.run(
        [bin_dir / "moon", "-C", dest / "lib" / "core", "bundle", "--warn-list", "-a", "--all"],
        check=True,
        env=env,
    )
    (dest / ".version").write_text(pin["version"] + "\n")
    dest.rename(home)


def setup(*, with_moon):
    TOOLS.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=TOOLS) as tmp:
        install_tlc(Path(tmp))
        if with_moon:
            install_moon(Path(tmp))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--moon", action="store_true", help="also install the pinned MoonBit toolchain"
    )
    args = parser.parse_args()
    setup(with_moon=args.moon)
    if args.moon:
        print('export MOON_HOME="$PWD/.tools/moon" PATH="$PWD/.tools/moon/bin:$PATH"')

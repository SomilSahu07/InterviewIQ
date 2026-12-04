"""Package the standalone web build and Linux CPython wheels for a single F1 instance."""

import argparse
import shutil
import tarfile
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
parser = argparse.ArgumentParser()
parser.add_argument("web_build", type=Path)
parser.add_argument("wheels", type=Path)
parser.add_argument("node_archive", type=Path)
parser.add_argument("destination", type=Path)
args = parser.parse_args()
with tempfile.TemporaryDirectory() as work:
    stage = Path(work)
    shutil.copytree(
        ROOT / "apps/api",
        stage / "api",
        ignore=shutil.ignore_patterns("__pycache__", "*.db*", ".data", ".env*"),
    )
    shutil.copytree(
        args.web_build / "standalone",
        stage / "web",
        ignore=shutil.ignore_patterns("*darwin*", ".env*"),
    )
    shutil.copytree(args.web_build / "static", stage / "web/.next/static", dirs_exist_ok=True)
    for file in args.wheels.glob("*.whl"):
        if file.name.startswith(("ruff-", "pytest-")):
            continue
        with zipfile.ZipFile(file) as wheel:
            wheel.extractall(stage / "lib")
    with tarfile.open(args.node_archive) as archive:
        with archive.extractfile("package/bin/node") as source:
            (stage / "node").write_bytes(source.read())
    (stage / "node").chmod(0o755)
    with tarfile.open(stage / "runtime.tar.gz", "w:gz", compresslevel=4) as archive:
        for name in ("api", "web", "node", "lib"):
            archive.add(stage / name, arcname=name)
    with zipfile.ZipFile(args.destination, "w") as package:
        package.write(stage / "runtime.tar.gz", "runtime.tar.gz")
        package.write(Path(__file__).with_name("start.sh"), "start.sh")
        package.write(Path(__file__).with_name("bootstrap.py"), "bootstrap.py")

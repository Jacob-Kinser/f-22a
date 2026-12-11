#!/usr/bin/env python3
"""Build the flight model and zip it with every changed mod file, ready to unzip over an installed v2.1.0.

Needs `pip install ziglang`, which stands in for the Windows compiler. Writes out/f-22a-patch.zip (out/ is gitignored).
"""
import pathlib
import subprocess
import sys
import tempfile
import zipfile

ROOT = pathlib.Path(__file__).resolve().parents[2]
OUT = ROOT / "out"
RELEASE = "24dc1f5"  # the commit v2.1.0 was built from
NOT_SHIPPED = (".claude/", ".git", "EFM/", "CMake", "README", "CONTRIBUTING")  # as in .github/workflows/deploy.yaml


def git(*args):
    out = subprocess.run(["git", *args, "-z"], cwd=ROOT, check=True, capture_output=True, text=True).stdout
    return out.strip("\0").split("\0")


OUT.mkdir(exist_ok=True)
build = tempfile.TemporaryDirectory()
dll = pathlib.Path(build.name) / "f22.dll"
subprocess.run(
    [sys.executable, "-m", "ziglang", "c++", "-target", "x86_64-windows-gnu", "-shared", "-O2", "-std=c++23", "-w",
     "-fno-sanitize=undefined", "-D_USE_MATH_DEFINES", "-DNOMINMAX", "-IEFM/include",
     "EFM/source/RAPTOR.cpp", "EFM/source/dllmain.cpp", "-o", str(dll)],
    cwd=ROOT, check=True)

changed = git("diff", "--name-only", "--diff-filter=d", RELEASE) + git("ls-files", "--others", "--exclude-standard")
files = sorted(name for name in changed if name and not name.startswith(NOT_SHIPPED))

patch = OUT / "f-22a-patch.zip"
with zipfile.ZipFile(patch, "w", zipfile.ZIP_DEFLATED) as z:
    z.write(dll, "f-22a/bin/f22.dll")
    for name in files:
        z.write(ROOT / name, "f-22a/" + name)

print(f"{patch}: f22.dll and {len(files)} changed files")

"""Parse every Lua file in the mod. Exits 1 and names the file if one won't load."""
import sys

from dcs_mock import ROOT, new_lua

lua = new_lua()
compile_chunk = lua.eval("function(src, name) local f, e = loadstring(src, name); return f ~= nil, e end")
files = sorted(p for p in ROOT.rglob("*.lua") if ".git" not in p.parts and ".claude" not in p.parts)
bad = 0
for path in files:
    src = path.read_bytes()
    if src.startswith(b"version https://git-lfs"):
        continue
    ok, error = compile_chunk(src.removeprefix(b"\xef\xbb\xbf").decode("latin-1"), "@" + str(path.relative_to(ROOT)))
    if not ok:
        bad += 1
        print("BAD ", error)
print(f"{len(files)} Lua files, {bad} with syntax errors")
sys.exit(1 if bad else 0)

"""What moves in a 3D model, and the animation argument that moves it.

    python model.py Cockpit/Shape/Cockpit_F-22A.EDM            every animated part
    python model.py Cockpit/Shape/Cockpit_F-22A.EDM 83 724     these arguments, with positions

The models in this repo are Git LFS pointers, so this gets the real file from the mod's GitHub page.
It reads the parts and their animation, not their shapes. Format: EDM version 10.
"""
import hashlib
import pathlib
import re
import struct
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[2]
SOURCE = "https://media.githubusercontent.com/media/grinnellidesigns/f-22a/main/"


def fetch(path):
    data = (ROOT / path).read_bytes()
    if data[:3] == b"EDM":
        return data
    digest = re.search(rb"sha256:(\w+)", data)[1].decode()
    cached = pathlib.Path(tempfile.gettempdir()) / f"f22-model-{digest}.edm"
    if not cached.exists():
        subprocess.run(["curl", "-sfL", SOURCE + path, "-o", cached], check=True)
    data = cached.read_bytes()
    if hashlib.sha256(data).hexdigest() != digest:
        cached.unlink()
        sys.exit("The download is incomplete, or isn't the version this repo uses.")
    return data


class Reader:
    WIDTH = {"float": 1, "unsigned int": 1, "osg::Vec2f": 2, "osg::Vec3f": 3, "osg::Vec4f": 4}

    def __init__(self, data):
        self.data, self.at = data, 3
        assert data[:3] == b"EDM" and self.get("H") == 10, "not an EDM version 10 model"
        self.names = self.text().split("\0")

    def get(self, kind, count=1):
        values = struct.unpack_from(f"<{count}{kind}", self.data, self.at)
        self.at += struct.calcsize(f"<{count}{kind}")
        return values[0] if count == 1 else values

    def text(self):
        size = self.get("I")
        self.at += size
        return self.data[self.at - size:self.at].decode("latin-1")

    def name(self):
        return self.names[self.get("I")]

    def repeat(self, read):
        return [read() for _ in range(self.get("I"))]

    def keys(self, kind, count):  # [(argument value, position), ...]
        return self.repeat(lambda: (self.get("d"), self.get(kind, count)))

    def property(self):
        kind, name = self.name(), self.name()
        width = self.WIDTH[re.search("<(.*)>", kind)[1]]
        if "Animated" in kind:
            return name, (self.get("I"), self.keys("f", width))
        return name, self.get("I" if "unsigned" in kind else "f", width)

    def properties(self):
        return dict(self.repeat(self.property))

    def header(self):
        return self.text(), self.get("I"), self.properties()

    def material(self):
        def entry():
            key = self.name()
            if key in ("BLENDING", "CULLING", "SHADOWS"): return key, self.get("B")
            if key == "DEPTH_BIAS": return key, self.get("I")
            if key == "VERTEX_FORMAT": return key, self.repeat(lambda: self.get("B"))
            if key == "TEXTURE_COORDINATES_CHANNELS": return key, self.repeat(lambda: self.get("i"))
            if key in ("UNIFORMS", "ANIMATED_UNIFORMS"): return key, self.properties()
            if key == "TEXTURES": return key, self.repeat(lambda: (self.get("i", 2), self.name(), self.get("I", 4), self.get("f", 16)))
            return key, self.name()
        return dict(self.repeat(entry))

    def part(self):
        """(name, [(argument, kind of movement, keys), ...])"""
        kind = self.name().split("::")[1]
        name, _, _ = self.header()
        moves = []
        if kind == "TransformNode":
            self.get("d", 16)
        elif kind == "Bone":
            self.get("d", 32)
        elif kind == "ArgVisibilityNode":
            moves = self.repeat(lambda: (self.get("I"), "shows", self.repeat(lambda: self.get("d", 2))))
        elif kind.startswith("Arg"):
            self.get("d", 16 + 3 + 4 + 4 + 3)
            moves += self.repeat(lambda: (self.get("I"), "slides", self.keys("d", 3)))
            moves += self.repeat(lambda: (self.get("I"), "turns", self.keys("d", 4)))
            moves += self.repeat(lambda: (self.get("I"), "scales", (self.keys("d", 4), self.keys("d", 3))))
            if kind == "ArgAnimatedBone":
                self.get("d", 16)
        elif kind != "Node":
            sys.exit(f"Don't know how to read a {kind}")
        return name, moves

    def parts(self):
        for _ in range(2):
            self.repeat(lambda: (self.name(), self.get("I")))
        self.name(), self.header()
        self.get("d", 18)  # bounding boxes
        materials = self.repeat(self.material)
        self.get("I", 2)
        glows = [(m["NAME"], [(value[0], "glows", value[1])]) for m in materials for value in m.get("ANIMATED_UNIFORMS", {}).values()]
        return glows + self.repeat(self.part)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    wanted = set(map(int, sys.argv[2:]))
    found = [(argument, kind, name, keys) for name, moves in Reader(fetch(sys.argv[1])).parts() for argument, kind, keys in moves]
    for argument, kind, name, keys in sorted(found, key=lambda move: move[0]):
        if not wanted or argument in wanted:
            print(f"{argument:4}  {kind:7} {name}")
            for key in keys if wanted else ():
                print("           ", key)

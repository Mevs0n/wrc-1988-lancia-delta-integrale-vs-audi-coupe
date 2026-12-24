"""The typefaces of the interface: cuts of Archivo and Doto (both SIL Open Font License 1.1), reduced to the letters the game writes. The point, the comma and the colon of Doto look like plus signs: they are left out and come from the next typeface.
    pip install fonttools brotli;  npm i @fontsource-variable/archivo @fontsource-variable/doto   (in any folder)
    python src/ui/build/fonts.py FOLDER/node_modules/@fontsource-variable src/ui/type"""
import os, sys
from fontTools.merge import Merger
from fontTools.subset import Options, Subsetter
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

SRC, OUT = sys.argv[1:3]
SIGNS = "".join(map(chr, [*range(0x20, 0x7f), *range(0xa0, 0x180), 0x218, 0x219, 0x21a, 0x21b])) + "–—‘’“”„…•−×€"
CUTS = [("text-500", "archivo", "wdth-normal", dict(wght=500, wdth=94)), ("text-700", "archivo", "wdth-normal", dict(wght=700, wdth=94)), ("wide", "archivo", "wdth-italic", dict(wght=850, wdth=122)), ("print", "doto", "full-normal", dict(wght=900, ROND=0))]
for name, family, kind, at in CUTS:
    parts = []
    for part in ("latin", "latin-ext"):
        f = TTFont(f"{SRC}/{family}/files/{family}-{part}-{kind}.woff2"); axes = {a.axisTag for a in f["fvar"].axes}; f = instantiateVariableFont(f, {k: v for k, v in at.items() if k in axes}); f.flavor = None
        o = Options(); o.layout_features = ["kern", "mark", "mkmk", "ccmp", "tnum"]; s = Subsetter(o); s.populate(text=SIGNS if name != "print" else SIGNS.translate({46: None, 44: None, 58: None})); s.subset(f); p = f"/tmp/{name}-{part}.ttf"; f.save(p); parts.append(p)
    f = Merger().merge(parts); f.flavor = "woff2"; f.save(f"{OUT}/{name}.woff2"); print(name, os.path.getsize(f"{OUT}/{name}.woff2"))

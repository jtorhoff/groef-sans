"""Keep only the family's own weights in the menus of the variable fonts.

gftools adds a named style for every standard weight within the range of the
axis, including ExtraLight and SemiBold, which Groef Sans does not have. The
design is not affected: every weight in between can still be set by number.
"""

from pathlib import Path

from fontTools.ttLib import TTFont

FONTS = Path(__file__).resolve().parent.parent / "fonts"
WEIGHTS = {100, 300, 400, 500, 700}

for path in sorted(FONTS.glob("*/*[[]wght[]].*")):
    font = TTFont(path)
    fvar = font["fvar"]
    kept = [i for i in fvar.instances if i.coordinates["wght"] in WEIGHTS]
    if len(kept) != len(fvar.instances):
        fvar.instances = kept
        font["name"].removeUnusedNames(font)
        font.save(path)
    print(path.name, len(kept), "styles")

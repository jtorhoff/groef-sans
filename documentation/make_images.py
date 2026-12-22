"""Render the documentation images from the built fonts.

Build the fonts first, then run from anywhere:

    venv/bin/python documentation/make_images.py [output folder]

Images are written next to this script unless an output folder is given.
"""

import sys
from pathlib import Path

import skia
import uharfbuzz as hb
from PIL import Image, ImageCms

DOCS = Path(__file__).resolve().parent
FONTS = DOCS.parent / "fonts" / "ttf"

WIDTH, HEIGHT, MARGIN = 1813, 1020, 70
GREEN, PINK, PALE = "#0F3B2E", "#F7B5D0", "#EDF3F1"
BLACK, HOT_PINK = "#101413", "#DF447E"
WEIGHTS = ["ExtraLight", "Light", "Regular", "Medium", "SemiBold", "Bold"]


class Font:
    def __init__(self, weight):
        path = str(FONTS / f"GroefSans-{weight}.ttf")
        self.shaper = hb.Font(hb.Face(hb.Blob.from_file_path(path)))
        # Outlines are taken at 1000 units (the font's em) and scaled later.
        self.outlines = skia.Font(skia.Typeface.MakeFromFile(path), 1000)
        self.outlines.setHinting(skia.FontHinting.kNone)
        self.outlines.setLinearMetrics(True)

    def shape(self, text, language=None):
        """Return [(glyph id, x)] and the total width, in font units."""
        buf = hb.Buffer()
        buf.add_str(text)
        buf.guess_segment_properties()
        if language:
            buf.language = language
        hb.shape(self.shaper, buf)
        x, glyphs = 0, []
        for info, pos in zip(buf.glyph_infos, buf.glyph_positions):
            glyphs.append((info.codepoint, x + pos.x_offset))
            x += pos.x_advance
        return glyphs, x

    def width(self, text, size, language=None):
        return self.shape(text, language)[1] * size / 1000

    def path(self, text, x, y, size, language=None):
        result = skia.Path()
        for glyph, glyph_x in self.shape(text, language)[0]:
            outline = self.outlines.getPath(glyph)
            if outline is None:
                continue
            matrix = skia.Matrix()
            matrix.setScale(size / 1000, size / 1000)
            matrix.postTranslate(x + glyph_x * size / 1000, y)
            outline.transform(matrix)
            result.addPath(outline)
        return result


def rgb(value):
    return skia.Color(*(int(value[i : i + 2], 16) for i in (1, 3, 5)))


def new_canvas(background):
    surface = skia.Surface(WIDTH, HEIGHT)
    canvas = surface.getCanvas()
    canvas.clear(rgb(background))
    return surface, canvas


def fill(canvas, path, color):
    canvas.drawPath(path, skia.Paint(AntiAlias=True, Color=rgb(color)))


def split_contours(path):
    contours = []
    for verb, points in path:
        if verb == skia.Path.kMove_Verb:
            contours.append(skia.Path())
            contours[-1].moveTo(points[0])
        elif verb == skia.Path.kLine_Verb:
            contours[-1].lineTo(points[1])
        elif verb == skia.Path.kQuad_Verb:
            contours[-1].quadTo(points[1], points[2])
        elif verb == skia.Path.kCubic_Verb:
            contours[-1].cubicTo(points[1], points[2], points[3])
        elif verb == skia.Path.kClose_Verb:
            contours[-1].close()
    return contours


def title():
    """The family name next to a record."""
    surface, canvas = new_canvas(PINK)
    x, y = 1500, HEIGHT

    def disc(radius, color):
        canvas.drawCircle(x, y, radius, skia.Paint(AntiAlias=True, Color=rgb(color)))

    disc(800, GREEN)
    for i in range(23):
        groove = skia.Paint(
            AntiAlias=True,
            Color=rgb(PINK),
            Style=skia.Paint.kStroke_Style,
            StrokeWidth=5.5 if i % 5 == 2 else 1.4,
        )
        canvas.drawCircle(x, y, 784 - 22 * i, groove)
    disc(245, PINK)
    disc(34, GREEN)

    font = Font("Bold")
    fill(canvas, font.path("Groef", MARGIN, 300, 290), GREEN)
    fill(canvas, font.path("Sans", MARGIN, 560, 290), GREEN)
    return surface


def weights():
    """One word in every weight, with the weight names on the right."""
    surface, canvas = new_canvas(GREEN)
    label = Font("Regular")
    for i, weight in enumerate(WEIGHTS):
        y = 165 + 157 * i
        fill(canvas, Font(weight).path("Platenspeler", MARGIN, y, 158), PALE)
        x = WIDTH - MARGIN - label.width(weight, 40)
        fill(canvas, label.path(weight, x, y, 40), PINK)
    return surface


def dots():
    """Large words with every round dot picked out in pink."""
    surface, canvas = new_canvas(PALE)
    font = Font("Bold")
    # The first line is moved right to make room for the tail of the j.
    for text, x, y in (("jij & ik?", MARGIN + 25, 430), ("reünie!", MARGIN, 880)):
        letters, round_dots = skia.Path(), skia.Path()
        for contour in split_contours(font.path(text, x, y, 440)):
            box = contour.computeTightBounds()
            is_dot = abs(box.width() - box.height()) < 2 and 60 < box.width() < 90
            (round_dots if is_dot else letters).addPath(contour)
        fill(canvas, letters, BLACK)
        fill(canvas, round_dots, HOT_PINK)
    return surface


def alphabet():
    """The character set, with each row justified between the margins."""
    surface, canvas = new_canvas(BLACK)
    font, size = Font("Medium"), 140
    rows = [
        ("ABCDEFGHIJKLM", PALE),
        ("NOPQRSTUVWXYZ", PALE),
        ("abcdefghijklmn", PALE),
        ("opqrstuvwxyz", PALE),
        ("0123456789&@", PINK),
        ("ÄÇÉÑØÞßæœðłž", PINK),
    ]
    for i, (row, color) in enumerate(rows):
        widths = [font.width(char, size) for char in row]
        gap = (WIDTH - 2 * MARGIN - sum(widths)) / (len(row) - 1)
        x = MARGIN
        for char, width in zip(row, widths):
            fill(canvas, font.path(char, x, 165 + 158 * i, size), color)
            x += width + gap
    return surface


def cyrillic():
    """Words for records and sound in five languages, named on the right."""
    surface, canvas = new_canvas(PINK)
    font, label = Font("Bold"), Font("Regular")
    rows = [
        ("Пластинка", "Русский", "ru"),
        ("Платівка", "Українська", "uk"),
        ("Звукозапис", "Български", "bg"),
        ("Грамофон", "Српски", "sr"),
        ("Күйтабақ", "Қазақша", "kk"),
    ]
    for i, (word, name, language) in enumerate(rows):
        y = 178 + 187 * i
        fill(canvas, font.path(word, MARGIN, y, 158, language), GREEN)
        x = WIDTH - MARGIN - label.width(name, 40, language)
        fill(canvas, label.path(name, x, y, 40, language), GREEN)
    return surface


# Each list is one column; each string is one paragraph.
TEXT = [
    [
        "A record has only one groove on each side. It starts at the edge, "
        "winds slowly towards the label, and on a long-playing album runs for "
        "nearly half a kilometre. Everything you hear is drawn in its walls: "
        "the kick drum, the breath before a verse, even the hiss of the tape "
        "it was cut from.",
        "In a stereo groove, each wall carries its own channel. The stylus "
        "follows both at once, moving sideways, up and down, thousands of "
        "times a second. “It shouldn’t work,” you might think, “and yet it "
        "does.” Bass takes up the most room, so it’s turned down before "
        "cutting; the amplifier then puts it back.",
        "Hold a side up to the light and you can read it before you play it. "
        "Loud passages look rough and wide, quiet ones smooth and glossy, and "
        "the thin bright rings are the gaps between tracks. With practice you "
        "can find a chorus by eye, lift the arm, and drop the needle within a "
        "bar or two of where you wanted it. Off by one? Try again: 7 inches, "
        "10 or 12, the trick is the same.",
    ],
    [
        "The LP arrived in 1948, the 45 a year later. One was made for "
        "listening, the other for jukeboxes, and for a while shops had to "
        "stock both, along with the old 78s. Collectors still argue about "
        "which sounds best: first pressings, quiet vinyl, or whatever happens "
        "to be on the turntable.",
        "Looking after them is simple. Keep them upright, away from the sun, "
        "and hold them by the edge; brush off the dust before each play, not "
        "after. A worn stylus does more harm than a careless guest, so "
        "replace it in time. Treated well, a record will easily outlast the "
        "player, the shelf, and quite possibly its owner.",
        "Het woord groef is kort, maar je hoort er van alles in. Leg de naald "
        "neer, wacht op de eerste tik, en de kamer verandert. Wie goed kijkt, "
        "ziet de stille stukken glanzen: daar liggen de lijnen dicht bij "
        "elkaar. Bij de harde passages worden ze breder, alsof de muziek zelf "
        "om ruimte vraagt. Daarna draai je de plaat om, schuif je wat dichter "
        "bij de boxen, en begint alles weer van voren af aan.",
    ],
]


def text():
    """Dense running text.

    The images are shown at about half their size, so 32 pixels here reads as
    16 CSS pixels, which is 12 points.
    """
    surface, canvas = new_canvas(PALE)
    font, size, leading, gutter, indent = Font("Regular"), 32, 42, 73, 42
    column = (WIDTH - 2 * MARGIN - gutter) / 2
    for i, paragraphs in enumerate(TEXT):
        left, y = MARGIN + i * (column + gutter), 95
        for j, paragraph in enumerate(paragraphs):
            line, x = "", left + (indent if j else 0)
            for word in paragraph.split():
                longer = f"{line} {word}".strip()
                if x + font.width(longer, size) > left + column:
                    fill(canvas, font.path(line, x, y, size), BLACK)
                    line, x, y = word, left, y + leading
                else:
                    line = longer
            fill(canvas, font.path(line, x, y, size), BLACK)
            y += leading
    return surface


def main():
    output = Path(sys.argv[1]) if len(sys.argv) > 1 else DOCS
    output.mkdir(parents=True, exist_ok=True)
    srgb = ImageCms.ImageCmsProfile(ImageCms.createProfile("sRGB")).tobytes()
    for number, draw in enumerate((title, weights, dots, alphabet, cyrillic, text), 1):
        pixels = draw().makeImageSnapshot().toarray(
            colorType=skia.kRGBA_8888_ColorType
        )
        path = output / f"groefsans{number:02}.jpg"
        Image.fromarray(pixels).convert("RGB").save(
            path, quality=95, subsampling=0, icc_profile=srgb
        )
        print(path)


if __name__ == "__main__":
    main()

"""Write the specimen page from the built fonts.

Build the fonts first, then run from anywhere:

    venv/bin/python documentation/make_specimen.py [output file]

The page is a single file with the variable fonts embedded, so it also works
when opened straight from disk. It is written next to this script unless an
output file is given.
"""

import base64
import sys
import unicodedata
from html import escape
from pathlib import Path

import uharfbuzz as hb
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont

from make_images import TEXT

DOCS = Path(__file__).resolve().parent
FONTS = DOCS.parent / "fonts"
VARIABLE = FONTS / "variable" / "GroefSans[wght].ttf"
ITALIC = FONTS / "variable" / "GroefSans-Italic[wght].ttf"
WEBFONT = FONTS / "webfonts" / "GroefSans[wght].woff2"
ITALIC_WEBFONT = FONTS / "webfonts" / "GroefSans-Italic[wght].woff2"

WEIGHTS = [
    (200, "ExtraLight", "Platenspeler", "nl"),
    (300, "Light", "Gramofon", "pl"),
    (400, "Regular", "Проигрыватель", "ru"),
    (500, "Medium", "Plattenspieler", "de"),
    (600, "SemiBold", "Πικάπ", "el"),
    (700, "Bold", "Tourne-disque", "fr"),
]

# (language, weight, size class, text); "italic" in the class sets it in italic
HEADLINES = [
    ("en", 700, "xl", "Side A starts quietly"),
    ("en", 300, "l", "First pressing, fifty copies, all gone by Friday afternoon"),
    ("en", 700, "l italic", "Quiet please, the needle is down"),
    ("nl", 600, "l", "Jij & ik op 45 toeren"),
    ("ru", 500, "m", "Тише, пластинка крутится"),
    ("el", 200, "m", "Ο δίσκος γυρίζει ακόμα"),
    ("vi", 700, "m", "Thả kim xuống và lắng nghe"),
    ("en", 400, "m italic", "Lift the arm, flip it over, begin again"),
]

LANGUAGES = [
    ("en", "English", "A record has one long groove on each side. The needle follows it from the edge to the label, and the walls move it just enough to make music."),
    ("nl", "Nederlands", "Een plaat heeft aan elke kant één lange groef. De naald volgt die van de rand naar het label, en de wanden bewegen hem net genoeg om muziek te maken."),
    ("de", "Deutsch", "Eine Schallplatte hat auf jeder Seite eine einzige lange Rille. Die Nadel folgt ihr vom Rand bis zum Etikett, und schon kleinste Auslenkungen genügen, um daraus Musik zu machen."),
    ("fr", "Français", "Un disque n’a qu’un seul long sillon par face. L’aiguille le suit du bord jusqu’à l’étiquette, et ses parois la font bouger juste assez pour créer de la musique."),
    ("es", "Español", "Un disco tiene un solo surco largo en cada cara. La aguja lo sigue desde el borde hasta la etiqueta, y sus paredes la mueven lo justo para que suene la música."),
    ("pl", "Polski", "Płyta ma po każdej stronie jeden długi rowek. Igła podąża nim od krawędzi aż do etykiety, a jego ścianki poruszają nią akurat tyle, by powstała muzyka."),
    ("cs", "Čeština", "Deska má na každé straně jednu dlouhou drážku. Jehla ji sleduje od okraje až ke štítku a stěny drážky s ní pohybují právě tolik, aby vznikla hudba."),
    ("hu", "Magyar", "A lemez mindkét oldalán egyetlen hosszú barázda fut. A tű a szélétől a címkéig követi, a barázda falai pedig épp annyira mozgatják, hogy zene szülessen."),
    ("ro", "Română", "Un disc are pe fiecare față un singur șanț lung. Acul îl urmează de la margine până la etichetă, iar pereții lui îl mișcă exact cât trebuie ca să se nască muzica."),
    ("tr", "Türkçe", "Bir plağın her yüzünde tek bir uzun oluk vardır. İğne onu kenardan etikete kadar izler; oluğun duvarları iğneyi müzik çıkaracak kadar titreştirir."),
    ("is", "Íslenska", "Á hvorri hlið plötunnar er ein löng rás. Nálin fylgir henni frá brúninni að miðjunni og veggir rásarinnar hreyfa hana rétt nóg til að úr verði tónlist."),
    ("vi", "Tiếng Việt", "Mỗi mặt đĩa than chỉ có một rãnh dài duy nhất. Kim đi theo rãnh từ mép đĩa vào đến nhãn, và hai vách rãnh làm kim rung vừa đủ để tạo nên âm nhạc."),
    ("ru", "Русский", "На каждой стороне пластинки всего одна длинная канавка. Игла идёт по ней от края к этикетке, а стенки канавки раскачивают её ровно настолько, чтобы зазвучала музыка."),
    ("uk", "Українська", "На кожному боці платівки лише одна довга доріжка. Голка йде нею від краю до етикетки, а стінки доріжки рухають її рівно настільки, щоб зазвучала музика."),
    ("bg", "Български", "Всяка страна на плочата има само една дълга бразда. Иглата я следва от ръба до етикета, а стените ѝ я движат точно толкова, че да зазвучи музика."),
    ("sr", "Српски", "Свака страна плоче има само један дугачак жлеб. Игла га прати од ивице до етикете, а његови зидови је померају таман толико да настане музика."),
    ("kk", "Қазақша", "Күйтабақтың әр бетінде бір ғана ұзын жолақ бар. Ине оны шетінен ортасына дейін қуалап өтеді, ал жолақтың қабырғалары инені музыка шығатындай ғана тербелтеді."),
    ("el", "Ελληνικά", "Κάθε πλευρά ενός δίσκου έχει ένα μόνο μακρύ αυλάκι. Η βελόνα το ακολουθεί από την άκρη ως την ετικέτα, και τα τοιχώματά του την κινούν ακριβώς όσο χρειάζεται για να γεννηθεί η μουσική."),
]

# (size, line height, weight, column width class, paragraphs)
SIZES = [
    (40, 1.2, 400, "wide", [TEXT[0][0]]),
    (28, 1.3, 400, "wide", [TEXT[0][1]]),
    (20, 1.45, 400, "two", [TEXT[0][2], TEXT[1][0]]),
    (20, 1.45, 400, "two italic", [TEXT[1][1]]),
    (16, 1.5, 400, "two", TEXT[0]),
    (14, 1.5, 400, "three", TEXT[0] + TEXT[1][:2]),
    (12, 1.5, 400, "three", TEXT[0] + TEXT[1][:2]),
]

GROUPS = [
    "Latin capitals", "Latin lowercase", "Ligatures", "Cyrillic", "Greek",
    "Figures", "Punctuation", "Currency and math", "Arrows and symbols",
    "Accents", "Alternates",
]  # fmt: skip


class Shaper:
    def __init__(self, font):
        self.names = font.getGlyphOrder()
        self.font = hb.Font(hb.Face(hb.Blob.from_file_path(str(VARIABLE))))

    def glyphs(self, text, feature=None, language=None):
        buf = hb.Buffer()
        buf.add_str(text)
        buf.guess_segment_properties()
        if language:
            buf.language = language
        hb.shape(self.font, buf, {feature: True} if feature else {})
        return [self.names[info.codepoint] for info in buf.glyph_infos]


def find_alternates(font, cmap):
    """Map glyphs without a character to text that shows them on their own.

    Returns {glyph name: (text, feature, language)}.
    """
    shaper, encoded, found = Shaper(font), set(cmap.values()), {}
    chars = [chr(code) for code in cmap]
    ligatures = [a + b for a in "ft" for b in "fbhijklt"]
    ligatures += ["ff" + b for b in "bhijklt"]
    accented = ["J\u0301", "j\u0301", "ÍJ\u0301", "íj\u0301"]
    tries = [(text, None, None) for text in ligatures + accented]
    tries += [(text, None, "nl") for text in accented]
    for language in ("tr", "ca", "mh", "bg", "sr"):
        tries += [(char, None, language) for char in chars]
    for feature in ("case", "tnum", "numr", "dnom"):
        tries += [(char, feature, None) for char in chars]
    for text, feature, language in tries:
        glyphs = shaper.glyphs(text, feature, language)
        if len(glyphs) == 1 and glyphs[0] not in encoded:
            found.setdefault(glyphs[0], (text, feature, language))
    return found


def group_of(name, char):
    if char is None:
        return "Alternates"
    if len(char) > 1 and not unicodedata.combining(char[-1]):
        return "Ligatures"
    code, category = ord(char[0]), unicodedata.category(char[0])
    if 0xFB00 <= code <= 0xFB06:
        return "Ligatures"
    if category in ("Mn", "Sk", "Lm"):
        return "Accents"
    if category in ("Nd", "No"):
        return "Figures"
    if category in ("Sc", "Sm") and not 0x2190 <= code <= 0x21FF:
        return "Currency and math"
    script = unicodedata.name(char[0], "").split()[0]
    if category[0] == "L" and script == "GREEK":
        return "Greek"
    if category[0] == "L" and script == "CYRILLIC":
        return "Cyrillic"
    if category in ("Lu", "Lt"):
        return "Latin capitals"
    if category[0] == "L":
        return "Latin lowercase"
    if category[0] in "PZ":
        return "Punctuation"
    return "Arrows and symbols"


def outline(font, name):
    """The glyph as SVG paths in the lightest and boldest weight."""
    paths = []
    for weight in (200, 700):
        glyphs = font.getGlyphSet(location={"wght": weight})
        pen = SVGPathPen(glyphs, ntos=lambda value: str(round(value)))
        # Explicit commands keep the two paths point for point comparable.
        pen._lineTo = lambda point, pen=pen: pen._commands.append(
            f"L{round(point[0])} {round(point[1])}"
        )
        glyphs[name].draw(pen)
        paths.append(pen.getCommands())
    return paths


def glyph_cells(font, italic):
    cmap = font.getBestCmap()
    alternates = find_alternates(font, cmap)
    chars = {}
    for code, name in sorted(cmap.items()):
        chars.setdefault(name, chr(code))
    groups = {group: [] for group in GROUPS}
    names = font.getGlyphOrder()
    encoded = [name for _, name in sorted(cmap.items())]
    order = list(dict.fromkeys(encoded + names))
    assert set(order) == set(names)
    for name in order:
        feature = language = None
        char = chars.get(name)
        text = char
        if char is None and name in alternates:
            text, feature, language = alternates[name]
        group = group_of(name, char or (text if not (feature or language) else None))
        blank = char is not None and unicodedata.category(char)[0] == "Z"
        drawn = not blank and (
            text is None or (char and unicodedata.category(char) == "Mn")
        )

        info = []
        if char:
            info.append(f"U+{ord(char):04X} {unicodedata.name(char, '').capitalize()}")
        elif text and feature:
            info.append(f"{text} with the {feature} feature")
        elif text and language:
            info.append(f"{text} in text marked as {language}")
        elif text:
            info.append("Typed as " + " + ".join(text))
        else:
            info.append("Used inside other glyphs or picked automatically")

        attributes = f'data-name="{escape(name)}" data-info="{escape(info[0])}"'
        if drawn:
            light, bold = outline(font, name)
            italic_light, italic_bold = outline(italic, name)
            body = (
                '<svg viewBox="0 -1000 1000 1300" aria-hidden="true">'
                f'<path transform="scale(1 -1)" d="{light}" data-light="{light}" '
                f'data-bold="{bold}" data-italic-light="{italic_light}" '
                f'data-italic-bold="{italic_bold}"/></svg>'
            )
        elif blank:
            body = '<span class="blank" aria-hidden="true"></span>'
        else:
            style = f" style=\"font-feature-settings:'{feature}'\"" if feature else ""
            lang = f' lang="{language}"' if language else ""
            body = f"<span{lang}{style}>{escape(text)}</span>"
        label = escape(f"{name}, {info[0]}")
        groups[group].append(
            f'<button type="button" aria-label="{label}" {attributes}>{body}</button>'
        )
    return groups, len(names)


def check_coverage(font):
    texts = [text for *_, text in HEADLINES]
    texts += [name + text for _, name, text in LANGUAGES]
    texts += [word for _, _, word, _ in WEIGHTS]
    texts += [text for *_, paragraphs in SIZES for text in paragraphs]
    missing = set("".join(texts)) - {chr(code) for code in font.getBestCmap()}
    if missing:
        sys.exit(f"The font has no glyphs for: {' '.join(sorted(missing))}")


def build():
    font = TTFont(VARIABLE)
    check_coverage(font)
    italic = TTFont(ITALIC)
    assert italic.getGlyphOrder() == font.getGlyphOrder()
    groups, count = glyph_cells(font, italic)

    weights = "\n".join(
        f'<li style="font-weight:{weight}"><span class="word" lang="{language}">{word}'
        f'</span><span class="word italic" lang="{language}">{word}</span>'
        f'<span class="name">{name} {weight}</span></li>'
        for weight, name, word, language in WEIGHTS
    )
    headlines = "\n".join(
        f'<p class="{size}" lang="{language}" style="font-weight:{weight}">'
        f"{escape(text)}</p>"
        for language, weight, size, text in HEADLINES
    )
    sizes = "\n".join(
        f'<div class="size"><h3>{size} px{" italic" if "italic" in width else ""}</h3>'
        f'<div class="{width}" '
        f'style="font-size:{size}px;line-height:{leading};font-weight:{weight}">'
        + "".join(f"<p>{escape(text)}</p>" for text in paragraphs)
        + "</div></div>"
        for size, leading, weight, width, paragraphs in SIZES
    )
    languages = "\n".join(
        f'<div lang="{code}"><h3>{name}</h3><p>{escape(text)}</p></div>'
        for code, name, text in LANGUAGES
    )
    glyphs = "\n".join(
        f'<section><h3>{group} <span class="count">{len(cells)}</span></h3>'
        f'<div class="grid">{"".join(cells)}</div></section>'
        for group, cells in groups.items()
        if cells
    )
    picker = "".join(
        f'<label><input type="radio" name="weight" value="{weight}"'
        f'{" checked" if weight == 400 else ""}><span>{name}</span></label>'
        for weight, name, *_ in WEIGHTS
    )
    grooves = "".join(
        f'<circle r="{784 - 22 * i}" stroke-width="{5.5 if i % 5 == 2 else 1.4}"/>'
        for i in range(23)
    )
    page = (DOCS / "specimen_template.html").read_text(encoding="utf-8")
    for key, value in {
        "FONT": base64.b64encode(WEBFONT.read_bytes()).decode(),
        "ITALIC_FONT": base64.b64encode(ITALIC_WEBFONT.read_bytes()).decode(),
        "COUNT": f"{count:,}",
        "GROOVES": grooves,
        "WEIGHTS": weights,
        "HEADLINES": headlines,
        "SIZES": sizes,
        "LANGUAGES": languages,
        "PICKER": picker,
        "GLYPHS": glyphs,
    }.items():
        page = page.replace("{{" + key + "}}", value)
    return page, count


def main():
    output = Path(sys.argv[1]) if len(sys.argv) > 1 else DOCS / "specimen.html"
    page, count = build()
    output.write_text(page, encoding="utf-8")
    print(f"{output} ({count} glyphs, {len(page) // 1024} KB)")


if __name__ == "__main__":
    main()

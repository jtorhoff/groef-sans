# Groef Sans

Groef Sans is a grotesque sans serif with round dots, open spacing and five weights from Thin to Bold, each with an italic. The name is Dutch for "groove", as in the groove of a record.

It is a modified version of [Stack Sans](https://github.com/DylanYoungKoto/Stack-Sans), designed by Koto and Dylan Young.

It supports Latin (including Vietnamese), Cyrillic and Greek. The Cyrillic, Greek and additional Latin glyphs are drawn from Groef Sans shapes where possible, and otherwise adapted from [Google Sans](https://github.com/googlefonts/googlesans), which is also licensed under the SIL Open Font License.

**[See the specimen](https://jtorhoff.github.io/groef-sans/)** for headlines, running text in eighteen languages and every glyph. After rebuilding the fonts, update it with `venv/bin/python documentation/make_specimen.py`.

The italics are derived from the upright letters. After changing the upright source, run `venv/bin/python sources/make_italic.py` before building the fonts.

![Sample Image](documentation/groefsans01.jpg)
![Sample Image](documentation/groefsans02.jpg)
![Sample Image](documentation/groefsans03.jpg)
![Sample Image](documentation/groefsans04.jpg)
![Sample Image](documentation/groefsans05.jpg)
![Sample Image](documentation/groefsans06.jpg)

## Credits

Groef Sans is maintained by Juri Torhoff. The original Stack Sans was made by [Koto](https://koto.studio/) and Dylan Young; neither is involved in or endorses this modified version.

## Changelog

**Version 1.101**

- Straight quotes for `"` and `'`
- Clearer at small sizes: more open 5, 6, 9, G and c, more space between dots, a larger bullet, and a tabular 1 with a foot
- Cleaner outlines in Thin, and properly joined arms in the Cyrillic К and Ж
- Letters for Bambara, Dyula and Yoruba

**Version 1.100**

- Five evenly spaced weights: ExtraLight is now Thin (weight 100) and clearly lighter, Light is lighter too, and the former SemiBold is now Bold (weight 700), replacing the heavier Bold
- Italics for all weights
- Cyrillic, Greek and Vietnamese
- Ligatures for f and t
- More currency signs, fractions, spaces and combining marks, and punctuation that lines up with capitals (the `case` feature)
- Kerning reviewed for every pair of letters within each script

**Version 1.000**

- Stack Sans, on which Groef Sans is based

## License

This Font Software is licensed under the SIL Open Font License, Version 1.1.
This license is available with a FAQ at https://openfontlicense.org

## Repository Layout

This font repository structure is inspired by [Unified Font Repository v0.3](https://github.com/unified-font-repository/Unified-Font-Repository), modified for the Google Fonts workflow.

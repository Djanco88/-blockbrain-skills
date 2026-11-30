"""Embed the open fonts a saved deck uses, so it shows them where they are not installed.

``embed_fonts(path)`` rewrites the saved ``.pptx`` in place. For every typeface the
text on slides, charts, and notes uses that matches a font bundled with this skill, it
adds the regular, bold, italic, and bold-italic faces that text uses as Embedded
OpenType parts and lists them in the presentation, as PowerPoint does when saving with
fonts embedded. Each face keeps Latin, common symbols, and every character the deck
uses, so the text stays editable at a fraction of the full font's size. Typefaces
without a bundled font, such as Calibri, and fonts the deck already embedded are left
as they are. Fonts this module embedded are rebuilt on every call, so a family the
text stopped using is removed, and PowerPoint is asked to keep embedding fonts only
while some are. ``auto_embed`` runs it after every python-pptx save, starting only on
decks made from scratch, so a deck that came from the user is left as it was.
"""

import hashlib
import io
import json
import os
import re
import shutil
import stat
import struct
import tempfile
from pathlib import Path
from zipfile import ZIP64_LIMIT, ZIP_DEFLATED, ZipFile, ZipInfo

from fontTools import subset
from fontTools.misc import sstruct
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables.O_S_2f_2 import panoseFormat
from lxml import etree

__all__ = ["embed_fonts"]

_FONT_DIRECTORY = Path(__file__).resolve().parent.parent / ".bundled"
# Written by the payload build (scripts/bundled-font-index.ts): each font's family, style, and embeddability.
_FONT_INDEX = "fonts.json"
_CACHE_DIRECTORY = Path(tempfile.gettempdir()) / "le-chat-embedded-fonts"
_P = "http://schemas.openxmlformats.org/presentationml/2006/main"
_R = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
_A = "http://schemas.openxmlformats.org/drawingml/2006/main"
_C = "http://schemas.openxmlformats.org/drawingml/2006/chart"
_PACKAGE_RELATIONSHIPS = "http://schemas.openxmlformats.org/package/2006/relationships"
_CONTENT_TYPES = "http://schemas.openxmlformats.org/package/2006/content-types"
_FONT_RELATIONSHIP = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/font"
_FONT_CONTENT_TYPE = "application/x-fontdata"
_OWNED_PREFIX = "fonts/embedded-"
_STYLES = ("regular", "bold", "italic", "boldItalic")
_TRUE = ("1", "true")
# Latin, punctuation, currency, arrows, math, and box-drawing marks, beyond the deck's own text.
_KEPT_CHARACTERS = (
    *range(0x20, 0x7F),
    *range(0xA0, 0x180),
    0x192,
    *range(0x2C6, 0x2DE),
    *range(0x2000, 0x2070),
    *range(0x20A0, 0x20D0),
    *range(0x2100, 0x2123),
    *range(0x2190, 0x219A),
    0x2212,
    0x2215,
    0x2219,
    0x221E,
    0x2248,
    *range(0x2260, 0x2266),
    *range(0x25A0, 0x25D0),
    0xFB01,
    0xFB02,
)
_TITLE_PLACEHOLDERS = ("title", "ctrTitle")
# The parts read to decide the fonts; the others, such as media, are only copied.
_READ_PARTS = re.compile(
    r"\[Content_Types\]\.xml|ppt/presentation\.xml|ppt/_rels/presentation\.xml\.rels|ppt/theme/theme\d+\.xml"
    r"|ppt/(slides|notesSlides)/[^/]+\.xml|ppt/charts/chart\d+\.xml|ppt/" + re.escape(_OWNED_PREFIX) + r".*"
)
# Ask PowerPoint to keep embedding the fonts, subset, when the deck is edited and saved again.
_EMBED_FLAGS = {"embedTrueTypeFonts": "1", "saveSubsetFonts": "1"}
# Children of p:presentation that follow p:embeddedFontLst in the schema's sequence.
_AFTER_FONT_LIST = (
    "custShowLst",
    "photoAlbum",
    "custDataLst",
    "kinsoku",
    "defaultTextStyle",
    "modifyVerifier",
    "extLst",
)


def embed_fonts(path, *, start=True):
    """Embed the bundled fonts the deck at ``path`` uses; return the embedded families.

    With ``start`` false, a deck holding none of this module's fonts is left untouched.
    """
    path = Path(path)
    with ZipFile(path) as archive:
        entries = {name: archive.read(name) for name in archive.namelist() if _READ_PARTS.fullmatch(name)}
    presentation = etree.fromstring(entries["ppt/presentation.xml"])
    relationships = etree.fromstring(entries["ppt/_rels/presentation.xml.rels"])
    targets = {node.get("Id"): node.get("Target", "") for node in relationships}
    font_list = presentation.find(f"{{{_P}}}embeddedFontLst")
    owned, foreign = _embedded_fonts(font_list, targets)
    if not start and not owned:
        return []
    library = _bundled_fonts()
    used, characters = _used_styles(entries)
    wanted = {
        family: sorted(styles & library[family].keys(), key=_STYLES.index)
        for family, styles in used.items()
        if family in library and family not in foreign and styles & library[family].keys()
    }
    parts = {
        _part_name(family, style): _eot(_subset(library[family][style], characters[family]))
        for family, styles in wanted.items()
        for style in styles
    }
    existing = {
        name.removeprefix("ppt/"): data for name, data in entries.items() if name.startswith(f"ppt/{_OWNED_PREFIX}")
    }
    # The flags make PowerPoint embed every font on each save: set them while fonts are embedded, and
    # take back the ones this module set once none are; a deck it never embedded into keeps its own.
    flags = {name: value if wanted else None for name, value in _EMBED_FLAGS.items()} if wanted or owned else {}
    if parts == existing and len(owned) == len(wanted) and all(presentation.get(n) == v for n, v in flags.items()):
        return list(wanted)
    changed = {}

    for embedded in owned:
        font_list.remove(embedded)
    removed = {f"ppt/{name}" for name in existing}
    for relationship in list(relationships):
        if relationship.get("Target", "").startswith(_OWNED_PREFIX):
            relationships.remove(relationship)
    for name, value in flags.items():
        if value is None:
            presentation.attrib.pop(name, None)
        else:
            presentation.set(name, value)
    if wanted:
        if font_list is None:
            font_list = etree.Element(f"{{{_P}}}embeddedFontLst")
            anchor = next((child for child in presentation if etree.QName(child).localname in _AFTER_FONT_LIST), None)
            if anchor is None:
                presentation.append(font_list)
            else:
                anchor.addprevious(font_list)
        next_id = max(
            (int(match[1]) for node in relationships if (match := re.fullmatch(r"rId(\d+)", node.get("Id") or ""))),
            default=0,
        )
        for family, styles in wanted.items():
            embedded = etree.SubElement(font_list, f"{{{_P}}}embeddedFont")
            etree.SubElement(embedded, f"{{{_P}}}font", typeface=family)
            for style in styles:
                next_id += 1
                name = _part_name(family, style)
                changed[f"ppt/{name}"] = parts[name]
                etree.SubElement(
                    relationships,
                    f"{{{_PACKAGE_RELATIONSHIPS}}}Relationship",
                    Id=f"rId{next_id}",
                    Type=_FONT_RELATIONSHIP,
                    Target=name,
                )
                etree.SubElement(embedded, f"{{{_P}}}{style}").set(f"{{{_R}}}id", f"rId{next_id}")
        changed["[Content_Types].xml"] = _with_font_content_type(entries["[Content_Types].xml"])
    if font_list is not None and len(font_list) == 0:
        presentation.remove(font_list)
    changed["ppt/presentation.xml"] = _serialize(presentation)
    changed["ppt/_rels/presentation.xml.rels"] = _serialize(relationships)
    _write(path, changed, removed - changed.keys())
    return list(wanted)


def _embedded_fonts(font_list, targets):
    """Split the deck's embedded fonts into those this module wrote and the families of the others."""
    owned, foreign = [], set()
    for embedded in font_list if font_list is not None else ():
        ids = [node.get(f"{{{_R}}}id") for node in embedded if etree.QName(node).localname in _STYLES]
        if ids and all(targets.get(value, "").startswith(_OWNED_PREFIX) for value in ids):
            owned.append(embedded)
        else:
            font = embedded.find(f"{{{_P}}}font")
            foreign.add(font.get("typeface") if font is not None else "")
    return owned, foreign


def _part_name(family, style):
    return f"{_OWNED_PREFIX}{re.sub(r'[^A-Za-z0-9]+', '', family)}-{style}.fntdata"


def _bundled_fonts():
    """Map each bundled family to its faces by style, skipping fonts licensed as not embeddable.

    The fonts sit on a lazy remote mount where opening every face costs tens of seconds, so
    they are looked up in the index the skill payload's build writes beside them; a payload
    built without one has each face opened instead.
    """
    try:
        index = json.loads((_FONT_DIRECTORY / _FONT_INDEX).read_text(encoding="utf-8"))
    except FileNotFoundError:
        return _scan_bundled_fonts()
    fonts = {}
    for name, face in sorted(index.items()):
        if face["embeddable"]:
            fonts.setdefault(face["family"], {}).setdefault(face["style"], _FONT_DIRECTORY / name)
    return fonts


def _scan_bundled_fonts():
    fonts = {}
    for path in sorted(_FONT_DIRECTORY.glob("*.ttf")):
        font = TTFont(path, lazy=True)
        family = font["name"].getDebugName(1)
        if not family or "OS/2" not in font or font["OS/2"].fsType & 0x0002:
            continue
        selection = font["OS/2"].fsSelection
        fonts.setdefault(family, {}).setdefault(_style(selection & 0x20, selection & 0x01), path)
    return fonts


def _used_styles(entries):
    theme_fonts = {}
    for name, data in entries.items():
        if not re.fullmatch(r"ppt/theme/theme\d+\.xml", name):
            continue
        theme = etree.fromstring(data)
        for slot, tag in (("+mj-lt", "majorFont"), ("+mn-lt", "minorFont")):
            latin = theme.find(f".//{{{_A}}}{tag}/{{{_A}}}latin")
            if latin is not None and latin.get("typeface"):
                theme_fonts.setdefault(slot, latin.get("typeface"))
    used, characters = {}, {}
    for name, data in entries.items():
        if not re.fullmatch(r"ppt/(slides|notesSlides)/[^/]+\.xml|ppt/charts/chart\d+\.xml", name):
            continue
        for run in etree.fromstring(data).iter(f"{{{_A}}}r", f"{{{_A}}}fld"):
            text = "".join(node.text or "" for node in run.iter(f"{{{_A}}}t"))
            if not text.strip():
                continue
            chain = _run_properties(run)
            latins = (node.find(f"{{{_A}}}latin") for node in chain)
            typeface = next((latin.get("typeface") for latin in latins if latin is not None and latin.get("typeface")), None)
            style = _style(_inherited(chain, "b") in _TRUE, _inherited(chain, "i") in _TRUE)
            _note(used, characters, theme_fonts, typeface or _default_font(run), style, text)
        if name.startswith("ppt/charts/"):
            _add_chart_text(etree.fromstring(data), theme_fonts, used, characters)
    return used, characters


def _add_chart_text(chart, theme_fonts, used, characters):
    """Charts draw axis, label, and legend text from their values in the fonts their text properties set."""
    text = "".join(node.text or "" for node in chart.iter(f"{{{_C}}}v"))
    if not text.strip():
        return
    # Text properties without a typeface take the chart's own, else the theme's body font.
    default = chart.find(f"{{{_C}}}txPr//{{{_A}}}defRPr/{{{_A}}}latin")
    default = default.get("typeface") if default is not None and default.get("typeface") else "+mn-lt"
    styles = [
        (
            latin.get("typeface") if latin is not None and latin.get("typeface") else default,
            node.get("b"),
            node.get("i"),
        )
        for body in chart.iter(f"{{{_C}}}txPr")
        for node in body.iter(f"{{{_A}}}defRPr")
        for latin in (node.find(f"{{{_A}}}latin"),)
    ] or [(default, None, None)]
    for typeface, bold, italic in styles:
        _note(used, characters, theme_fonts, typeface, _style(bold in _TRUE, italic in _TRUE), text)


def _style(bold, italic):
    return _STYLES[(1 if bold else 0) + (2 if italic else 0)]


def _note(used, characters, theme_fonts, typeface, style, text):
    """Record that ``text`` draws in ``typeface``, a theme slot standing for the theme's font, and ``style``."""
    family = theme_fonts.get(typeface, typeface)
    if family.startswith("+"):
        return
    used.setdefault(family, set()).add(style)
    characters.setdefault(family, set()).update(map(ord, text))


def _run_properties(run):
    """The run's own properties, then its paragraph's defaults, which the run inherits first."""
    paragraph = run.getparent()
    defaults = paragraph.find(f"{{{_A}}}pPr/{{{_A}}}defRPr") if paragraph is not None else None
    return [node for node in (run.find(f"{{{_A}}}rPr"), defaults) if node is not None]


def _inherited(chain, attribute):
    return next((node.get(attribute) for node in chain if node.get(attribute) is not None), None)


def _default_font(run):
    """The theme slot a run without its own typeface draws with: major in titles, minor elsewhere."""
    shape = next(run.iterancestors(f"{{{_P}}}sp"), None)
    placeholder = shape.find(f"{{{_P}}}nvSpPr/{{{_P}}}nvPr/{{{_P}}}ph") if shape is not None else None
    in_title = placeholder is not None and placeholder.get("type") in _TITLE_PLACEHOLDERS
    return "+mj-lt" if in_title else "+mn-lt"


def _subset(path, characters):
    """The face cut down to the kept and used characters, cached across saves."""
    font = path.read_bytes()
    unicodes = sorted({*_KEPT_CHARACTERS, *characters})
    key = hashlib.sha256(font + ",".join(map(str, unicodes)).encode()).hexdigest()
    cached = _CACHE_DIRECTORY / f"{key}.ttf"
    if cached.exists():
        return cached.read_bytes()
    options = subset.Options()
    options.layout_features = ["*"]
    options.name_IDs = ["*"]
    options.name_languages = ["*"]
    options.hinting = False
    options.notdef_outline = True
    options.glyph_names = False
    options.recalc_bounds = True
    loaded = TTFont(io.BytesIO(font))
    subsetter = subset.Subsetter(options)
    subsetter.populate(unicodes=unicodes)
    subsetter.subset(loaded)
    output = io.BytesIO()
    loaded.save(output)
    data = output.getvalue()
    _CACHE_DIRECTORY.mkdir(parents=True, exist_ok=True)
    descriptor, temporary = tempfile.mkstemp(dir=_CACHE_DIRECTORY, suffix=".ttf")
    with os.fdopen(descriptor, "wb") as handle:
        handle.write(data)
    os.replace(temporary, cached)
    return data


def _eot(font):
    """Wrap a TrueType font in an uncompressed Embedded OpenType 2.1 header."""
    parsed = TTFont(io.BytesIO(font))
    os2, names = parsed["OS/2"], parsed["name"]

    def name(name_id):
        value = (names.getDebugName(name_id) or "").encode("utf-16-le")
        return struct.pack("<HH", 0, len(value)) + value

    body = (
        sstruct.pack(panoseFormat, os2.panose)
        + struct.pack("<BBIHH", 1, os2.fsSelection & 0x01, os2.usWeightClass, os2.fsType, 0x504C)
        + struct.pack("<IIII", os2.ulUnicodeRange1, os2.ulUnicodeRange2, os2.ulUnicodeRange3, os2.ulUnicodeRange4)
        + struct.pack("<II", getattr(os2, "ulCodePageRange1", 0), getattr(os2, "ulCodePageRange2", 0))
        + struct.pack("<IIIII", parsed["head"].checkSumAdjustment, 0, 0, 0, 0)
        + name(1)
        + name(2)
        + name(5)
        + name(4)
        + struct.pack("<HH", 0, 0)
    )
    header_size = 16 + len(body)
    return struct.pack("<IIII", header_size + len(font), len(font), 0x00020001, 0) + body + font


def _with_font_content_type(data):
    types = etree.fromstring(data)
    if not any(node.get("Extension", "").lower() == "fntdata" for node in types):
        etree.SubElement(types, f"{{{_CONTENT_TYPES}}}Default", Extension="fntdata", ContentType=_FONT_CONTENT_TYPE)
    return _serialize(types)


def _serialize(element):
    return etree.tostring(element, xml_declaration=True, encoding="UTF-8", standalone=True)


def _write(path, changed, removed):
    """Rewrite the package with the changed parts, streaming the others with their own compression."""
    descriptor, temporary = tempfile.mkstemp(dir=path.parent, suffix=".pptx")
    os.close(descriptor)
    try:
        # mkstemp creates the file owner-only; keep the deck's own permissions.
        os.chmod(temporary, stat.S_IMODE(path.stat().st_mode))
        with ZipFile(path) as source, ZipFile(temporary, "w", ZIP_DEFLATED) as archive:
            for info in source.infolist():
                if info.filename in removed:
                    continue
                if info.filename in changed:
                    archive.writestr(info.filename, changed.pop(info.filename))
                    continue
                copy = ZipInfo(info.filename, info.date_time)
                copy.compress_type = info.compress_type
                copy.external_attr = info.external_attr
                large = info.file_size >= ZIP64_LIMIT
                with source.open(info) as data, archive.open(copy, "w", force_zip64=large) as out:
                    shutil.copyfileobj(data, out)
            for name, data in changed.items():
                archive.writestr(name, data)
        os.replace(temporary, path)
    except BaseException:
        Path(temporary).unlink(missing_ok=True)
        raise

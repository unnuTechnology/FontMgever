"""Post-build verification.

A font that builds is not automatically a correct fusion: names can be stale,
the wrong cmap can win, a frozen feature can survive, or tabular digits can
silently become proportional.  These checks turn those failure modes into a
failed build instead of a broken release.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from fontTools.ttLib import TTFont

from .config import Config, FreezeCfg
from .errors import VerifyError
from .freeze import feature_tags
from .hint import is_hinted
from .linebox import (
    configured_default_line_box,
    latin_descender_need,
    line_height_ink_extents,
    resolve_line_metrics,
)
from .ranges import RangeSet


@dataclass
class Check:
    name: str
    ok: bool
    detail: str = ""


@dataclass
class Verification:
    path: Path
    checks: list[Check] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return all(c.ok for c in self.checks)

    def as_dict(self) -> dict:
        return {
            "path": str(self.path),
            "ok": self.ok,
            "checks": [{"name": c.name, "ok": c.ok, "detail": c.detail} for c in self.checks],
        }


def _name(font: TTFont, name_id: int, lang: int = 0x0409) -> str:
    record = font["name"].getName(name_id, 3, 1, lang)
    return str(record) if record is not None else ""


def verify_font(
    path: Path,
    cfg: Config,
    style: str,
    *,
    expected_family: str,
    expected_postscript: str,
    hinting: str,
    freeze_cfg: FreezeCfg | None = None,
    ignore_frozen_tags: set[str] | None = None,
    expected_upem: int | None = None,
    mono_target: int | None = None,
    mono_ranges: RangeSet | None = None,
    variant: str | None = None,
) -> Verification:
    result = Verification(path=path)
    font = TTFont(str(path), lazy=False)
    tags = set(feature_tags(font))
    cmap = font.getBestCmap() or {}

    def check(name: str, ok: bool, detail: str = "") -> None:
        result.checks.append(Check(name, bool(ok), detail))

    check("sfnt-version", font.sfntVersion == "\x00\x01\x00\x00", f"sfntVersion={font.sfntVersion!r}")
    want_upem = expected_upem or cfg.merge.upem or 1000
    check("upem", font["head"].unitsPerEm == want_upem, f"upem={font['head'].unitsPerEm} (want {want_upem})")
    glyphs = len(font.getGlyphOrder())
    check("glyph-count", glyphs >= cfg.verify.min_glyphs, f"{glyphs} glyphs (min {cfg.verify.min_glyphs})")
    missing = [ch for ch in cfg.verify.required_chars if ord(ch) not in cmap]
    check("required-chars", not missing, "missing: " + ", ".join(f"U+{ord(c):04X}" for c in missing) if missing else "all present")

    family = _name(font, 1)
    typographic_family = _name(font, 16)
    style_name = _name(font, 2)
    check("family-name", typographic_family == expected_family, f"nameID16={typographic_family!r} expected {expected_family!r}")
    check("style-name", style_name in {style, "Regular"}, f"nameID2={style_name!r}")
    ps = _name(font, 6)
    check("postscript-name", ps == expected_postscript, f"nameID6={ps!r}")
    check("weight-class", font["OS/2"].usWeightClass == cfg.family.weight_class(style), f"usWeightClass={font['OS/2'].usWeightClass}")
    check("use-typo-metrics", bool(font["OS/2"].fsSelection & 0x80), f"fsSelection=0x{font['OS/2'].fsSelection:04X}")

    # The typographic line box is what hhea, OS/2 typo and OS/2 win must all
    # describe; a negative lineGap or a diverging win box breaks line spacing
    # in GDI apps even when the outlines are fine.
    hhea = font["hhea"]
    os2 = font["OS/2"]
    box = os2.sTypoAscender - os2.sTypoDescender + os2.sTypoLineGap
    resolved = resolve_line_metrics(cfg, want_upem)
    win_box = os2.usWinAscent + os2.usWinDescent
    # Win metrics default to the same box as hhea/typo.  An explicit [metrics]
    # win_* override may describe a different box until the minimum-line-height
    # guard grows the box and re-syncs win; both outcomes are valid.
    if cfg.metrics.win_ascent is None and cfg.metrics.win_descent is None:
        win_ok = win_box == box
    else:
        win_ok = win_box in {box, resolved.win_box}
    check(
        "line-box-consistent",
        (hhea.ascent - hhea.descent + hhea.lineGap) == box
        and win_ok
        and hhea.lineGap >= 0
        and os2.sTypoLineGap >= 0,
        f"hhea={hhea.ascent}/{hhea.descent}/{hhea.lineGap} "
        f"typo={os2.sTypoAscender}/{os2.sTypoDescender}/{os2.sTypoLineGap} "
        f"win={os2.usWinAscent}/{os2.usWinDescent}",
    )
    descender_need = latin_descender_need(font)
    check(
        "descender-contained",
        os2.sTypoDescender <= -descender_need,
        f"sTypoDescender={os2.sTypoDescender} need=-{descender_need}",
    )
    extents = line_height_ink_extents(font)
    if extents is not None:
        ink_y_min, ink_y_max = extents
        check(
            "ink-inside-line-box",
            os2.sTypoAscender >= ink_y_max and os2.sTypoDescender <= ink_y_min,
            f"ink={ink_y_min}..{ink_y_max} box={os2.sTypoDescender}..{os2.sTypoAscender}",
        )
    if variant in {"ui", "ui-mono"}:
        default_box = configured_default_line_box(cfg, want_upem)
        check(
            "ui-line-height-differs",
            box != default_box,
            f"ui box={box} default box={default_box}",
        )
    check("family-short-name", bool(family), f"nameID1={family!r}")

    if freeze_cfg is not None:
        # A tag such as calt/dlig can legitimately survive because the CJK base
        # has its own feature under the same tag.  Only the tags that the base
        # does not carry can prove the override was frozen.
        ignored = ignore_frozen_tags or set()
        remaining = [t for t in freeze_cfg.tags if t in tags and t not in ignored]
        check("frozen-features-absent", not remaining, f"still present: {remaining}" if remaining else "ok")

    if cfg.ui.tnum:
        widths = {}
        for digit in "0123456789":
            glyph = cmap.get(ord(digit))
            if glyph is None:
                continue
            widths[digit] = font["hmtx"].metrics[glyph][0]
        check("tabular-figures", len(set(widths.values())) <= 1, f"digit widths={sorted(set(widths.values()))}")

    size_mb = path.stat().st_size / (1024 * 1024)
    check("file-size", size_mb <= cfg.verify.max_size_mb, f"{size_mb:.1f} MB (max {cfg.verify.max_size_mb})")

    if mono_target is not None and mono_ranges is not None:
        wrong = [
            codepoint
            for codepoint in mono_ranges.filter(set(cmap))
            if font["hmtx"].metrics.get(cmap[codepoint], (0, 0))[0] != mono_target
        ]
        check(
            "mono-advance",
            not wrong,
            f"{len(wrong)} codepoint(s) not at {mono_target}" if wrong else f"all at {mono_target}",
        )

    if hinting == "hinted":
        check("hinted", is_hinted(font), "no bytecode found")
    else:
        check("unhinted", not is_hinted(font), "bytecode present in an unhinted build")

    if not result.ok:
        failures = [f"{c.name}: {c.detail}" for c in result.checks if not c.ok]
        raise VerifyError(f"{path.name} failed verification:\n  " + "\n  ".join(failures))
    return result

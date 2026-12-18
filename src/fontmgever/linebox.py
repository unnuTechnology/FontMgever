"""Shared line-box helpers: sampled ink extents and line-box targets.

The UI variant, the minimum-line-height guard and verification all need to
agree on what "the ink fits" and "the default line box" mean, so the samples
and the arithmetic live in one place.
"""

from __future__ import annotations

from dataclasses import dataclass

from fontTools.ttLib import TTFont

from .config import Config

# A-Z/a-z cover normal Latin, including the descender letters g/j/p/q/y.
# Brackets and the pipe are the usual deep-ink punctuation in Latin fonts.
LATIN_DESCENDER_SAMPLE = (
    *range(0x41, 0x5B),
    *range(0x61, 0x7B),
    0x28,
    0x29,
    0x5B,
    0x5D,
    0x7B,
    0x7D,
    0x7C,
)

# The line-height guard also samples representative CJK glyphs, which are the
# tallest ink in a fused CJK/Latin font.
LINE_HEIGHT_SAMPLE = (*LATIN_DESCENDER_SAMPLE, 0x4E2D, 0x3042, 0xD55C)

# Inter's designed descender is 0.24 em; UI keeps at least this much below the
# baseline even when the sampled ink is shallower.
INTER_DESCENDER_RATIO = 0.24

# CJK ideographs sit on the 0.88 em top of the default typographic box.
CJK_TOP_RATIO = 0.88


def _ink_extents(font: TTFont, sample: tuple[int, ...]) -> tuple[int, int] | None:
    cmap = font.getBestCmap() or {}
    glyf = font["glyf"]
    y_min: int | None = None
    y_max: int | None = None
    for codepoint in sample:
        name = cmap.get(codepoint)
        if name is None:
            continue
        glyph = glyf[name]
        glyph.recalcBounds(glyf)
        if glyph.numberOfContours == 0:
            continue
        y_min = glyph.yMin if y_min is None else min(y_min, glyph.yMin)
        y_max = glyph.yMax if y_max is None else max(y_max, glyph.yMax)
    if y_min is None or y_max is None:
        return None
    return int(y_min), int(y_max)


def line_height_ink_extents(font: TTFont) -> tuple[int, int] | None:
    """Vertical ink extents of the line-height sample in the final cmap."""

    return _ink_extents(font, LINE_HEIGHT_SAMPLE)


def latin_descender_need(font: TTFont) -> int:
    """Positive ink depth below the baseline required by Latin glyphs.

    Returns ``0`` when no sampled Latin glyph reaches below the baseline.
    """

    extents = _ink_extents(font, LATIN_DESCENDER_SAMPLE)
    if extents is None:
        return 0
    y_min, _y_max = extents
    return max(0, -y_min)


@dataclass(frozen=True)
class LineMetrics:
    """Resolved default-variant line metrics."""

    ascender: int
    descender: int
    line_gap: int
    typo_ascender: int
    typo_descender: int
    typo_line_gap: int
    win_ascent: int
    win_descent: int

    @property
    def box(self) -> int:
        return self.typo_ascender - self.typo_descender + self.typo_line_gap

    @property
    def win_box(self) -> int:
        return self.win_ascent + self.win_descent


def resolve_line_metrics(cfg: Config, upem: int) -> LineMetrics:
    """Resolve the default variant's line metrics from ``[metrics]``.

    Omitted hhea/typo values fall back to 0.88/0.12 em.  A typo-only override
    is mirrored into hhea (and vice versa) so the hhea and OS/2 typo boxes stay
    equal by construction.  Win defaults to the same box as typo (any positive
    typo gap folded into win ascent); explicit ``win_ascent``/``win_descent``
    overrides are kept as-is.
    """

    metrics = cfg.metrics
    ascender = metrics.ascender if metrics.ascender is not None else (
        metrics.typo_ascender if metrics.typo_ascender is not None else int(upem * CJK_TOP_RATIO)
    )
    descender = metrics.descender if metrics.descender is not None else (
        metrics.typo_descender if metrics.typo_descender is not None else -int(upem * (1 - CJK_TOP_RATIO))
    )
    line_gap = metrics.line_gap if metrics.line_gap is not None else (
        metrics.typo_line_gap if metrics.typo_line_gap is not None else 0
    )
    typo_asc = metrics.typo_ascender if metrics.typo_ascender is not None else ascender
    typo_desc = metrics.typo_descender if metrics.typo_descender is not None else descender
    typo_gap = metrics.typo_line_gap if metrics.typo_line_gap is not None else line_gap
    win_asc = metrics.win_ascent if metrics.win_ascent is not None else typo_asc + max(0, typo_gap)
    win_desc = metrics.win_descent if metrics.win_descent is not None else -typo_desc
    return LineMetrics(
        ascender=ascender,
        descender=descender,
        line_gap=line_gap,
        typo_ascender=typo_asc,
        typo_descender=typo_desc,
        typo_line_gap=typo_gap,
        win_ascent=win_asc,
        win_descent=win_desc,
    )


def configured_default_line_box(cfg: Config, upem: int) -> int:
    """Line box the default variant gets from ``[metrics]`` (or its defaults)."""

    return resolve_line_metrics(cfg, upem).box


def ui_line_box(font: TTFont, cfg: Config) -> tuple[int, int, int]:
    """Return ``(ascent, descent, box)`` for the UI variant.

    The baseline is the anchor: the descent covers the Latin ink floor (and
    Inter's 0.24 em descender) while the ascent keeps the CJK 0.88 em top.
    If ``ui.line_height`` is too tight to hold both, the CJK top wins and the
    box grows to the minimum that still contains the ink.
    """

    upem = int(font["head"].unitsPerEm)
    box = round(upem * cfg.ui.line_height)
    cjk_top = round(upem * CJK_TOP_RATIO)
    need_desc = max(round(upem * INTER_DESCENDER_RATIO), latin_descender_need(font))
    if box <= cjk_top:
        box = cjk_top + need_desc
        room = need_desc
    else:
        room = box - cjk_top
    desc = -min(need_desc, room)
    asc = box + desc
    return asc, desc, box

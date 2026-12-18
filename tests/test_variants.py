from __future__ import annotations

from pathlib import Path

from fontTools.ttLib import TTFont

from fontmgever.build import build_weight
from fontmgever.config import load_config


def _build(config_file, base_font, donor_font, tmp_path: Path, variant: str):
    cfg = load_config(config_file)
    result = build_weight(
        cfg,
        cfg.combos[0],
        variant,
        "Regular",
        base_font,
        donor_font,
        work_dir=tmp_path / f"work-{variant}",
        dist_dir=tmp_path / f"dist-{variant}",
        hinting_variants=("unhinted",),
        source_tags={"cjk": "test", "latin": "test"},
    )
    return cfg, result, TTFont(str(result.hintings[0].path), lazy=False)


def test_ui_variant_trims_quote_margins_and_tightens_line_box(config_file, base_font, donor_font, tmp_path: Path):
    cfg, _, default = _build(config_file, base_font, donor_font, tmp_path, "default")
    _, _, ui = _build(config_file, base_font, donor_font, tmp_path, "ui")

    quote = default.getBestCmap()[0x201C]
    advance, _lsb = default["hmtx"].metrics[quote]
    glyph = default["glyf"][quote]
    glyph.recalcBounds(default["glyf"])
    width = glyph.xMax - glyph.xMin
    margin = min(cfg.ui.quote_margin, max(0, (advance - width) // 2))

    assert ui["hmtx"].metrics[quote][0] == advance - 2 * margin

    # UI tightens the line box by moving ascent/descent, never by a negative
    # lineGap, and hhea / typo / win all describe the same box.
    upem = ui["head"].unitsPerEm
    box = round(upem * cfg.ui.line_height)
    assert ui["hhea"].lineGap == 0
    assert ui["OS/2"].sTypoLineGap == 0
    assert ui["hhea"].ascent - ui["hhea"].descent == box
    assert (ui["hhea"].ascent, ui["hhea"].descent) == (ui["OS/2"].sTypoAscender, ui["OS/2"].sTypoDescender)
    assert (ui["OS/2"].usWinAscent, ui["OS/2"].usWinDescent) == (ui["hhea"].ascent, -ui["hhea"].descent)
    assert (ui["head"].yMax, ui["head"].yMin) == (ui["hhea"].ascent, ui["hhea"].descent)
    # The descent still covers Inter's 0.24 em descender.
    assert ui["hhea"].descent <= -round(upem * 0.24)

    # The UI box follows ui.line_height and differs from the default box.
    default_box = default["hhea"].ascent - default["hhea"].descent + default["hhea"].lineGap
    assert box == round(upem * cfg.ui.line_height)
    assert box != default_box


def test_mono_variant_forces_half_width_latin(config_file, base_font, donor_font, tmp_path: Path):
    cfg, result, mono = _build(config_file, base_font, donor_font, tmp_path, "mono")
    cmap = mono.getBestCmap()
    cjk_advance = mono["hmtx"].metrics[cmap[0x4E2D]][0]
    target = round(cjk_advance * cfg.mono.ratio)

    for codepoint in (0x41, 0x61, 0x30, 0x201C):
        assert mono["hmtx"].metrics[cmap[codepoint]][0] == target
    assert mono["hmtx"].metrics[cmap[0x4E2D]][0] == cjk_advance
    assert mono["post"].isFixedPitch == 1
    assert result.hintings[0].verification.ok


def test_ui_mono_variant_combines_both(config_file, base_font, donor_font, tmp_path: Path):
    cfg, _, _default = _build(config_file, base_font, donor_font, tmp_path, "default")
    _, _, combined = _build(config_file, base_font, donor_font, tmp_path, "ui-mono")
    cmap = combined.getBestCmap()
    # Mono advances win after UI trimming, and the UI line box is still applied.
    assert combined["hmtx"].metrics[cmap[0x201C]][0] == round(
        combined["hmtx"].metrics[cmap[0x4E2D]][0] * cfg.mono.ratio
    )
    upem = combined["head"].unitsPerEm
    box = round(upem * cfg.ui.line_height)
    assert combined["hhea"].lineGap == 0
    assert combined["OS/2"].sTypoLineGap == 0
    assert combined["hhea"].ascent - combined["hhea"].descent == box
    assert (combined["OS/2"].usWinAscent, combined["OS/2"].usWinDescent) == (
        combined["hhea"].ascent,
        -combined["hhea"].descent,
    )
    assert combined["post"].isFixedPitch == 1


def test_mono_scale_fit_shrinks_overwide_glyph(config_file, base_font):
    from dataclasses import replace

    from fontmgever.variants import apply_mono_variant

    cfg = load_config(config_file)
    font = TTFont(str(base_font))
    scaled = replace(cfg, mono=replace(cfg.mono, fit="scale"))
    apply_mono_variant(font, scaled)

    cmap = font.getBestCmap()
    glyph_name = cmap[0x41]
    glyph = font["glyf"][glyph_name]
    glyph.recalcBounds(font["glyf"])
    target = round(font["hmtx"].metrics[cmap[0x4E2D]][0] * cfg.mono.ratio)
    assert font["hmtx"].metrics[glyph_name][0] == target
    assert glyph.xMax - glyph.xMin <= target

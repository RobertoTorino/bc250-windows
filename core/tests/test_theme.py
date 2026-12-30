# SPDX-License-Identifier: GPL-3.0-or-later
"""The suite's theme: one choice for every app, kept in one file, portable when none is chosen."""

from __future__ import annotations

from dataclasses import replace

import pytest

from bc250_core import theme


def test_the_default_is_portable(tmp_path):
    assert theme.DEFAULT_THEME == "portable"
    assert theme.theme_name(tmp_path / "theme") == "portable"                   # nothing chosen


def test_a_chosen_theme_is_kept(tmp_path):
    path = tmp_path / "bc250-windows-suite" / "theme"
    theme.save_theme_name("silver", path)
    assert path.read_text(encoding="utf-8") == "silver\n"
    assert theme.theme_name(path) == "silver"


def test_an_unknown_theme_is_the_default(tmp_path):
    path = tmp_path / "theme"
    path.write_text("Titanium\n", encoding="utf-8")
    assert theme.theme_name(path) == "portable"
    with pytest.raises(ValueError):
        theme.save_theme_name("titanium", path)


def test_five_themes():
    assert list(theme.THEMES) == ["portable", "gunmetal", "gunmetal-waves", "silver", "warm"]
    assert [t.dark for t in theme.THEMES.values()] == [True, True, True, False, True]


def test_gunmetal_waves_is_gunmetal_with_waves():
    """Gunmetal Waves (owner, 14-12-2026): Gunmetal's colors, with six slow lines in the logo's purple and the
    suite's orange, glowing and 90 % transparent; no other theme has them. The particles are plain Gunmetal's
    alone."""
    for themes in (theme.THEMES, theme.PORTAL_THEMES):
        waves = themes["gunmetal-waves"]
        assert waves.label == "Gunmetal Waves" and waves.particles is None and waves.drift is None
        assert replace(waves, label="Gunmetal", waves=None, particles=theme.PARTICLES, drift=theme.DRIFT) \
            == themes["gunmetal"]
        assert [name for name, t in themes.items() if t.particles is not None] == ["gunmetal"]
        assert [name for name, t in themes.items() if t.drift is not None] == ["gunmetal"]
        assert waves.waves is theme.WAVES
        assert [t.waves for name, t in themes.items() if name != "gunmetal-waves"] == [None] * 4
    look = theme.WAVES
    assert (theme.WAVE_PURPLE, theme.WAVE_ORANGE) == (theme.PURPLE, theme.ORANGE)
    assert [line[0] for line in look.lines] == [theme.PURPLE, theme.ORANGE] * 3
    assert (look.opacity, look.thickness, look.period, look.fps) == (0.10, 4.0, 40.0, 10)
    assert theme.GRAY_WINDOW["gunmetal-waves"] == theme.GRAY_WINDOW["gunmetal"]


def test_a_theme_can_have_a_color_for_its_check_boxes(qapp):
    """Fusion draws a check box's frame from the window's color, which does not show on black."""
    from dataclasses import replace

    from PyQt6.QtGui import QPalette
    from PyQt6.QtWidgets import QCheckBox
    kinds, before = ("QCheckBox", "QAbstractItemView"), qapp.palette()
    try:
        theme.apply_theme(qapp, theme=replace(theme.THEMES["portable"], check="#a0a0a0"))
        assert [qapp.palette(kind).color(QPalette.ColorRole.Window).name() for kind in kinds] == ["#a0a0a0"] * 2
        box = QCheckBox("One")
        box.ensurePolished()
        assert box.palette().color(QPalette.ColorRole.Window).name() == "#a0a0a0"
        assert qapp.palette().color(QPalette.ColorRole.Window).name() == "#000000"
    finally:
        for kind in kinds:
            qapp.setPalette(before, kind)
        qapp.setPalette(before)
        qapp.setStyleSheet("")
    assert not any(one.check for one in theme.THEMES.values())      # none of the user's choices has one


def test_the_file_is_in_the_suites_settings_folder(tmp_path, monkeypatch):
    monkeypatch.setenv("APPDATA", str(tmp_path / "Roaming"))
    assert theme.theme_file() == tmp_path / "Roaming" / "bc250-windows-suite" / "theme"
    theme.save_theme_name("warm")
    assert theme.theme_name() == "warm"


@pytest.mark.parametrize("name", list(theme.THEMES))
def test_apply_theme(qapp, name):
    chosen = theme.THEMES[name]
    before = qapp.styleSheet()
    try:
        theme.apply_theme(qapp, "QLabel { color:red; }", chosen)
        assert qapp.palette().window().color().name() == chosen.window
        assert qapp.palette().highlight().color().name() == chosen.accent
        assert qapp.styleSheet() == theme.stylesheet(chosen) + "QLabel { color:red; }"     # the app's sheet after
    finally:
        theme.apply_theme(qapp, before.replace(theme.stylesheet(), ""))


def test_surface_style():
    plain = theme.surface_style()
    assert f"border-left:4px solid {theme.THEME.edge};" in plain and theme.THEME.text in plain
    assert "border-left:4px solid #ef6c00;" in theme.surface_style(theme.RED, "QLabel", 6)    # red is our orange
    assert theme.ALARM_RED == "#c62828" != theme.RED    # but for a second step past the orange (owner, 06-12-2026)
    assert theme.surface_style(selector="QLabel", radius=6).startswith("QLabel {")


@pytest.mark.parametrize("name", list(theme.THEMES))
def test_muted_lies_between_text_and_window(name):
    from PyQt6.QtGui import QColor
    t = theme.THEMES[name]
    lightness = sorted(QColor(c).lightness() for c in (t.text, t.window))
    assert lightness[0] < QColor(theme.muted(t)).lightness() < lightness[1]


def test_hover_focus_and_chosen_borders_are_silver():
    """Every border under the mouse, with the focus or on the chosen tab is silver (owner, 05-11-2026), a darker
    silver on the light theme, never the accent; a theme without an outline of its own (the Windows design's amber,
    Nexus's) keeps its accent."""
    from bc250_core.nexus import NEXUS
    assert {name: t.outline for name, t in theme.THEMES.items()} == {
        "portable": "", "gunmetal": "#c0c4c9", "gunmetal-waves": "#c0c4c9", "silver": "#7d8389",
        "warm": "#c0c4c9"}
    for t in theme.THEMES.values():
        sheet = theme.stylesheet(t)
        edge = theme.outline(t)
        assert f"QPushButton:hover, QToolButton:hover {{ border-color:{edge}; }}" in sheet
        assert f"border-top:2px solid {edge}" in sheet and (not t.outline or f"border-color:{t.accent}" not in sheet)
    assert theme.outline(NEXUS) == NEXUS.accent
    assert theme.OUTLINE in theme.HOVER_STYLESHEET


@pytest.mark.parametrize("name", ["portable", "gunmetal", "gunmetal-waves", "warm"])
def test_dark_themes_take_cu_unlocks_window_text_pills_and_menus(name):
    """The apps' dark themes have a black window, silver text, the pills' sheen and a black menu (owner,
    06-12-2026)."""
    t = theme.THEMES[name]
    assert (t.window, t.text, t.button, t.button_low, t.menu) == ("#000000", "#c0c0c0", "#1a1a1a", "#0a0a0a",
                                                                  "#000000")
    assert theme.surface_style(theme.GREEN, theme=t).count("#1a1a1a") == 1
    assert f"QMenu {{ background:#000000; color:#c0c0c0; border:1px solid {theme.RING};" in theme.stylesheet(t)


def test_portable_keeps_its_amber():
    assert (theme.THEMES["portable"].accent, theme.THEMES["portable"].accent_text) == ("#f5a524", "#141414")


def test_the_portal_keeps_its_own_design():
    """The apps' design changes leave the portal alone (owner, 05-12-2026): its pills as before, with Qt's own
    menus. Its text is silver as the apps'. The apps' themes differ from it in the sheen and the menu only."""
    assert {name: (t.text, t.button, t.button_low) for name, t in theme.PORTAL_THEMES.items()} == {
        "portable": ("#c0c0c0", "#292b31", "#1d1e22"), "gunmetal": ("#c0c0c0", "#4a5058", "#3b4048"),
        "gunmetal-waves": ("#c0c0c0", "#4a5058", "#3b4048"),
        "silver": ("#1e2226", "#eef0f2", "#c4c8cd"), "warm": ("#c0c0c0", "#57534d", "#45423d")}
    assert list(theme.PORTAL_THEMES) == list(theme.THEMES)
    for name, portal in theme.PORTAL_THEMES.items():
        assert "QMenu" not in theme.stylesheet(portal)
        app = theme.THEMES[name]
        assert app.text == portal.text
        assert replace(app, button=portal.button, button_low=portal.button_low, menu="") == portal
    assert theme.THEMES["silver"] == theme.PORTAL_THEMES["silver"]


def test_every_portal_theme_holds_the_portals_own_colors():
    """Every color of the portal is in PORTAL_THEMES (owner, 05-12-2026): its own ones the same in each theme."""
    for portal in theme.PORTAL_THEMES.values():
        assert portal.portal is theme.PORTAL_COLORS
    assert theme.PORTAL_COLORS.tour_text == theme.SILVER_TEXT
    assert theme.PORTAL_COLORS.box == "white" and theme.PORTAL_COLORS.box_text == "#1b1b1b"


def test_windows_font_is_what_windows_reports():
    """The tests' offscreen platform takes Windows' message font (the apps' conftest): a family and a size in points
    on Windows, none elsewhere."""
    import sys

    from bc250_core.theme import windows_font
    found = windows_font()
    if sys.platform != "win32":
        assert found is None
        return
    assert found is not None and found[0] and 5 <= found[1] <= 30

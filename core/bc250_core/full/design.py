# SPDX-License-Identifier: GPL-3.0-or-later
"""The view's sizes, the portal's own (its design.py), so the two look alike on a TV. A size is in px on a window
FULL_HEIGHT high or higher; a lower window draws the view smaller, down to SMALLEST. The colors are the theme's, with
its accent for what has the focus or is chosen."""

from typing import NamedTuple

FULL_HEIGHT, SMALLEST = 1000, 0.68

MARGIN, MARGIN_TOP, MARGIN_BOTTOM = 48, 28, 20
ROW_GAP = 16
TITLE_FONT, STATUS_FONT, KEYS_FONT, MESSAGE_FONT = 44, 22, 24, 20

SYMBOL_PX, GLYPH_PX, SYMBOL_GAP, SYMBOL_RADIUS = 78, 56, 6, 16
BATTERY_W, BATTERY_H, BATTERY_FONT = 58, 84, 17

# A game's box: as high as a tile of the portal, as wide as two of them and the gap between them
TILE_W, TILE_H, GAP = 244, 270, 20
BOX_RADIUS = 22


class Box(NamedTuple):
    w: int
    h: int
    icon: int
    left: int                           # of the icon, and the room right of the text
    gap: int                            # between the icon and the text
    name: int                           # the fonts
    source: int
    state: bool = True                  # whether the line with the game's state is in it


BOX = Box(2 * TILE_W + GAP, TILE_H, 184, 28, 24, 26, 20)
BOX_MEDIUM = Box(440, 220, 150, 24, 22, 25, 20)         # over a page that needs the room
BOX_SMALL = Box(430, 92, 64, 16, 16, 21, 17, state=False)

# A game as a square, for a long list (owner, 26-12-2026): TILES fill a row, more on a window so wide that they would be
# wider than TILE_MAX
TILES, TILE_MAX, TILE_FONT, TILE_PAD, TILE_LINE = 8, 260, 26, 14, 5

PAGE_W, PAGE_H, PAGE_FONT = 190, 64, 28                 # the button that opens a page

# A page's own parts (pages.py): the boxes with a value, the buttons of two lines, and the line at the bottom right
VALUE_H, VALUE_FONT, CAPTION_FONT = 170, 44, 22
ACTION_H, ACTION_FONT, ACTION_CAPTION = 112, 30, 20
OUTPUT_FONT = 22
PAGE_TOP = 20
CHECK_H, CHECK_BOX, CHECK_GAP = 70, 34, 8               # a row that is checked or not, its box and the gap between two
CHECK_FONT, CHECK_SMALL = 26, 21
LOGO_H, LOGO_FONT = 72, 26                              # in the header: a logo's height, and the words before it
DIVIDER_W, DIVIDER_H, DIVIDER_GAP = 3, 46, 30           # the line between the title and those words, and the room beside it

# What opens over the view, to be read from the couch (owner, 19-12-2026)
POPUP_FONT, POPUP_TITLE, POPUP_CAPTION = 30, 42, 22
POPUP_WIDTH = 900                                       # the widest text of an info symbol or a tooltip
TIP_ALPHA = 180                                         # of 255: a tooltip is 70 % dark (owner, 01-01-2027)
POPUP_ROW, POPUP_GLYPH, POPUP_RADIUS, POPUP_ROW_RADIUS = 68, 40, 18, 12
POPUP_BUTTON_W = 220
POPUP_PICTURE = 1400, 640                               # the preview of Print

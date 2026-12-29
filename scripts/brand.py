"""High Level Worx brand settings, used by the PDF and the draw.io file.

Change the name, links, logo or colors here and rebuild.
"""
import base64
from pathlib import Path

ASSETS = Path(__file__).resolve().parent.parent / "assets"

NAME = "High Level Worx"
COMMUNITY_URL = "https://member.highlevelworx.com/"
COMMUNITY_TEXT = "Join the High Level Worx community"

LOGO = ASSETS / "logo.png"              # full size, for the PDF
LOGO_SMALL = ASSETS / "logo-small.png"  # light copy, for the draw.io file and its link
LOGO_RATIO = 1200 / 207                 # width divided by height
FONTS = ASSETS / "fonts"

# Taken from the logo
BLACK, BLUE, YELLOW, GREEN = "#111111", "#198CF5", "#FDBD00", "#35CA38"
LINK = "#0B66C3"  # darker blue, so small text and white button text stay readable
ARROW = "#444B54"

# fill, line
COLORS = {
    "stage": (BLACK, BLACK), "trigger": ("#E1F6E2", GREEN),
    "human": ("#FFF2CC", YELLOW), "system": ("#E9ECEF", "#8A939D"),
    "ai": ("#DCEDFD", BLUE), "exit": ("#FFFFFF", BLACK),
    "stuck": ("#FBE1DD", "#D2503F"), "kpi": ("#FFFFFF", "#8A939D"),
    "lane": ("#F4F5F7", "#CBD0D6"), "plain": ("#FFFFFF", "#CBD0D6"),
    "none": ("none", "none"),
}


def logo_data():
    """The small logo as text, or an empty string when there is no logo."""
    return base64.b64encode(LOGO_SMALL.read_bytes()).decode() if LOGO_SMALL.exists() else ""

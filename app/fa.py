"""Persian text shaping, digit conversion and font registration.

Kivy's SDL2 text provider does not shape Arabic script, so all Persian
strings are passed through arabic_reshaper + python-bidi (visual order)
before being shown in a Label/Button.  ``shape()`` is idempotent-safe only
for plain logical text: never pass already-shaped text to it twice.
"""

import os

_ASSETS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets")
FONTS_DIR = os.path.join(_ASSETS, "fonts")

try:
    import arabic_reshaper
    from bidi.algorithm import get_display

    _SHAPER = True
except Exception:  # pragma: no cover - fallback for minimal environments
    _SHAPER = False

_DIGITS = str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")


def fa_num(value):
    """Convert Latin digits of a value to Persian digits (text stays logical)."""
    return str(value).translate(_DIGITS)


def num(value, grouping=True):
    """Format an integer with Persian digits and thousands separators."""
    try:
        n = int(round(float(value)))
    except Exception:
        n = 0
    s = f"{abs(n):,}" if grouping else str(abs(n))
    s = s.replace(",", "٬").translate(_DIGITS)
    return ("-" if n < 0 else "") + s


def money(value):
    """Return unshaped Persian money text, e.g. '۹۵۰٬۰۰۰ تومان'."""
    return f"{num(value)} تومان"


def shape(text, digits=True):
    """Shape Persian/Arabic text into visual order for Kivy labels."""
    s = "" if text is None else str(text)
    if digits:
        s = s.translate(_DIGITS)
    if not _SHAPER:
        return s
    out = []
    for line in s.split("\n"):
        if not line:
            out.append("")
            continue
        try:
            out.append(get_display(arabic_reshaper.reshape(line)))
        except Exception:
            out.append(line)
    return "\n".join(out)


def register_fonts():
    """Register Vazirmatn with Kivy. Returns (regular_name, bold_name)."""
    regular = os.path.join(FONTS_DIR, "Vazirmatn-Regular.ttf")
    bold = os.path.join(FONTS_DIR, "Vazirmatn-Bold.ttf")
    if os.path.exists(regular) and os.path.exists(bold):
        try:
            from kivy.core.text import LabelBase

            LabelBase.register(name="Vazir", fn_regular=regular, fn_bold=bold)
            LabelBase.register(name="VazirBold", fn_regular=bold)
            return "Vazir", "VazirBold"
        except Exception:
            pass
    return "Roboto", "Roboto"

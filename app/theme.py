"""Colours and small colour helpers."""

from kivy.utils import get_color_from_hex

COLORS = {
    "bg": "#F3F6FB",
    "surface": "#FFFFFF",
    "surface2": "#EDF2F9",
    "primary": "#1F63D8",
    "primary_dark": "#174AA6",
    "primary_soft": "#E6F0FF",
    "accent": "#0E9F8A",
    "accent_soft": "#E1F6F2",
    "bus": "#2563EB",
    "bus_soft": "#E5EEFF",
    "train": "#7C3AED",
    "train_soft": "#F0E9FF",
    "success": "#16A34A",
    "success_soft": "#E6F7EC",
    "danger": "#DC2626",
    "danger_soft": "#FDECEC",
    "warning": "#D97706",
    "warning_soft": "#FCF3E3",
    "text": "#0F1B2D",
    "ink": "#0F1B2D",
    "muted": "#6B7A90",
    "line": "#DCE5F0",
    "seat_free": "#EEF3FA",
    "seat_taken": "#DEE6F0",
    "white": "#FFFFFF",
}


def rgba(value, alpha=1.0):
    if isinstance(value, str):
        if value.startswith("#"):
            r, g, b, a = get_color_from_hex(value)
            return (r, g, b, a * alpha)
        value = COLORS.get(value, "#000000")
        r, g, b, a = get_color_from_hex(value)
        return (r, g, b, a * alpha)
    if isinstance(value, (tuple, list)):
        if len(value) == 4:
            return (value[0], value[1], value[2], value[3] * alpha)
        return (value[0], value[1], value[2], alpha)
    return (0.0, 0.0, 0.0, alpha)


def col(name, alpha=1.0):
    return rgba(name, alpha)

"""Reusable RTL/Persian widgets and layout helpers for the app."""

from kivy.clock import Clock
from kivy.core.text import Label as CoreLabel
from kivy.graphics import Color, Line, Rectangle, RoundedRectangle
from kivy.metrics import dp, sp
from kivy.properties import BooleanProperty, ColorProperty, NumericProperty, StringProperty
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.modalview import ModalView
from kivy.uix.scrollview import ScrollView
from kivy.uix.textinput import TextInput
from kivy.uix.widget import Widget

from . import fa, theme

FONT, FONT_BOLD = fa.register_fonts()


def C(name, alpha=1.0):
    return theme.col(name, alpha)


def measure_text(text, size=13, bold=False, digits=True):
    """Measure shaped text width in pixels using the Kivy text engine."""
    shaped = fa.shape(text) if digits else str(text)
    try:
        probe = CoreLabel(
            text=shaped,
            font_name=FONT_BOLD if bold else FONT,
            font_size=sp(size),
        )
        probe.refresh()
        return probe.texture.size[0]
    except Exception:
        return sp(size) * 0.55 * max(1, len(str(text)))


# --------------------------------------------------------------------------- labels
class FaLabel(Label):
    """Label that automatically shapes Persian text and keeps text_size in sync."""

    def __init__(self, text="", **kw):
        kw.setdefault("font_name", FONT)
        kw.setdefault("font_size", sp(13))
        kw.setdefault("color", C("text"))
        kw.setdefault("halign", "right")
        kw.setdefault("valign", "middle")
        super().__init__(**kw)
        self.bind(size=self._sync_size)
        self.set_fa(text)

    def set_fa(self, text):
        self.text = fa.shape(text)

    def _sync_size(self, *args):
        if self.width > 0 and self.height > 0:
            self.text_size = (self.width, self.height)


def label(text, size=13, color="text", bold=False, height=None, halign="right",
          shorten=False, max_lines=0, **kw):
    lbl = FaLabel(
        text=text,
        font_name=FONT_BOLD if bold else FONT,
        font_size=sp(size),
        color=C(color),
        halign=halign,
        bold=False,
        **kw,
    )
    lbl.size_hint_y = None
    lbl.height = height if height is not None else dp(size * 1.85)
    if shorten:
        lbl.shorten = True
        lbl.shorten_from = "center"
        lbl.max_lines = max_lines or 1
    return lbl


# --------------------------------------------------------------------------- layout helpers
def hbox(spacing=dp(8), height=None, **kw):
    box = BoxLayout(orientation="horizontal", spacing=spacing, **kw)
    if height is not None:
        box.size_hint_y = None
        box.height = height
    return box


def vbox(spacing=dp(6), height=None, **kw):
    box = BoxLayout(orientation="vertical", spacing=spacing, **kw)
    if height is not None:
        box.size_hint_y = None
        box.height = height
    return box


def hspacer(width):
    return Widget(size_hint_x=None, width=width)


def vspacer(height):
    return Widget(size_hint_y=None, height=height)


def form_field(title, widget):
    box = BoxLayout(orientation="vertical", spacing=dp(4), size_hint_y=None)
    box.add_widget(label(title, 11.5, "muted", height=dp(18)))
    box.add_widget(widget)
    h = widget.height if widget.size_hint_y is None else dp(48)
    box.height = dp(18) + dp(4) + h
    return box


def scroll_column(padding=dp(16), spacing=dp(12)):
    content = BoxLayout(
        orientation="vertical",
        spacing=spacing,
        padding=[padding, padding, padding, padding],
        size_hint_y=None,
    )
    content.bind(minimum_height=content.setter("height"))
    sv = ScrollView(
        do_scroll_x=False,
        bar_width=dp(3),
        bar_color=C("primary", 0.45),
        bar_inactive_color=C("line"),
    )
    sv.add_widget(content)
    return sv, content


# --------------------------------------------------------------------------- buttons
class RButton(Button):
    bg_color = ColorProperty([0, 0, 0, 1])
    text_color = ColorProperty([1, 1, 1, 1])
    radius = NumericProperty(dp(12))

    def __init__(self, text="", **kw):
        bg = kw.pop("bg", None)
        fg = kw.pop("fg", None)
        kw.setdefault("font_name", FONT_BOLD)
        kw.setdefault("font_size", sp(14))
        kw.setdefault("background_normal", "")
        kw.setdefault("background_down", "")
        kw.setdefault("background_color", (0, 0, 0, 0))
        kw.setdefault("disabled_color", C("muted"))
        kw.setdefault("size_hint_y", None)
        kw.setdefault("height", dp(46))
        if bg is not None:
            kw["bg_color"] = C(bg) if isinstance(bg, str) else bg
        if fg is not None:
            kw["text_color"] = C(fg) if isinstance(fg, str) else fg
        super().__init__(**kw)
        self._raw_text = text
        self.text = fa.shape(text)
        self.color = self.text_color
        with self.canvas.before:
            self._bg_inst = Color(*self.bg_color)
            self._bg_rect = RoundedRectangle(
                pos=self.pos, size=self.size, radius=[self.radius] * 4
            )
        self.bind(
            pos=self._sync_canvas,
            size=self._sync_canvas,
            bg_color=self._sync_canvas,
            radius=self._sync_canvas,
            text_color=self._sync_text,
            state=self._sync_canvas,
            disabled=self._sync_canvas,
        )
        self._sync_canvas()
        self._sync_text()

    def _sync_canvas(self, *args):
        self._bg_rect.pos = self.pos
        self._bg_rect.size = self.size
        self._bg_rect.radius = [self.radius] * 4
        if self.disabled:
            color = C("surface2")
        elif self.state == "down":
            base = self.bg_color
            color = (base[0] * 0.86, base[1] * 0.86, base[2] * 0.86, base[3])
        else:
            color = self.bg_color
        self._bg_inst.rgba = color

    def _sync_text(self, *args):
        if not self.disabled:
            self.color = self.text_color

    def set_label(self, text):
        self._raw_text = text
        self.text = fa.shape(text)

    def set_style(self, bg=None, fg=None):
        if bg is not None:
            self.bg_color = C(bg) if isinstance(bg, str) else bg
        if fg is not None:
            self.text_color = C(fg) if isinstance(fg, str) else fg
        self.color = self.text_color


class BackButton(RButton):
    """Square button with a canvas-drawn chevron pointing right (RTL back)."""

    def __init__(self, **kw):
        kw.setdefault("bg", "surface2")
        kw.setdefault("fg", "text")
        kw.setdefault("size_hint", (None, None))
        kw.setdefault("size", (dp(42), dp(42)))
        kw.setdefault("radius", dp(12))
        super().__init__(text="", **kw)
        with self.canvas.after:
            self._chev_c = Color(*C("text"))
            self._chev = Line(points=[], width=dp(2), cap="round", join="round")
        self.bind(pos=self._sync_chev, size=self._sync_chev)
        self._sync_chev()

    def _sync_chev(self, *args):
        cx, cy = self.center_x, self.center_y
        w, h = dp(4.5), dp(6)
        self._chev.points = [cx - w, cy + h, cx + w, cy, cx - w, cy - h]


# --------------------------------------------------------------------------- containers
class Card(BoxLayout):
    bg_color = ColorProperty([1, 1, 1, 1])
    radius = NumericProperty(dp(16))

    def __init__(self, **kw):
        kw.setdefault("orientation", "vertical")
        kw.setdefault("padding", dp(14))
        kw.setdefault("spacing", dp(8))
        auto = kw.pop("auto", True)
        bg = kw.pop("bg", None)
        bg_color = kw.pop("bg_color", None)
        if bg_color is None and bg is not None:
            bg_color = C(bg) if isinstance(bg, str) else bg
        if bg_color is not None:
            kw["bg_color"] = bg_color
        super().__init__(**kw)
        if auto:
            self.size_hint_y = None
            self.bind(minimum_height=self.setter("height"))
        with self.canvas.before:
            self._c = Color(*self.bg_color)
            self._rr = RoundedRectangle(
                pos=self.pos, size=self.size, radius=[self.radius] * 4
            )
        self.bind(
            pos=self._sync_canvas,
            size=self._sync_canvas,
            bg_color=self._sync_canvas,
            radius=self._sync_canvas,
        )
        self._sync_canvas()

    def _sync_canvas(self, *args):
        self._rr.pos = self.pos
        self._rr.size = self.size
        self._rr.radius = [self.radius] * 4
        self._c.rgba = self.bg_color


class Badge(Label):
    """Small colored pill with fixed measured width."""

    def __init__(self, text="", bg="primary_soft", fg="primary", **kw):
        shaped = fa.shape(text)
        w = measure_text(text, 10.5, bold=True, digits=False) + dp(20)
        kw.setdefault("font_name", FONT_BOLD)
        kw.setdefault("font_size", sp(10.5))
        kw.setdefault("color", C(fg))
        kw.setdefault("halign", "center")
        kw.setdefault("valign", "middle")
        kw.setdefault("padding", [dp(10), 0, dp(10), 0])
        kw.setdefault("size_hint", (None, None))
        kw["size"] = (w, dp(24))
        kw["text_size"] = (w, dp(24))
        super().__init__(text="", **kw)
        self.text = shaped
        with self.canvas.before:
            self._c = Color(*C(bg))
            self._rr = RoundedRectangle(
                pos=self.pos, size=self.size, radius=[dp(8)] * 4
            )
        self.bind(pos=self._sync_canvas, size=self._sync_canvas)
        self._sync_canvas()

    def _sync_canvas(self, *args):
        self._rr.pos = self.pos
        self._rr.size = self.size


# --------------------------------------------------------------------------- inputs
_BLANK_TEXTURE = None


def _blank_texture():
    global _BLANK_TEXTURE
    if _BLANK_TEXTURE is None:
        from kivy.graphics.texture import Texture

        tex = Texture.create(size=(1, 1), colorfmt="rgba")
        tex.blit_buffer(b"\x00\x00\x00\x00", colorfmt="rgba")
        _BLANK_TEXTURE = tex
    return _BLANK_TEXTURE


class _PlainInput(TextInput):
    """TextInput that keeps its value but draws no glyphs of its own."""

    def _create_line_label(self, text, hint=False):
        if self._label_cached is None:
            self._get_line_options()
        return _blank_texture()


class RTextInput(Widget):
    """Single-line input that shows shaped, right-aligned Persian text.

    Kivy's SDL2 text engine cannot shape Arabic script or reorder RTL text, so
    an invisible TextInput keeps the raw logical value while an overlay Label
    renders it shaped. ``text`` always holds the raw input and ``focus`` is
    forwarded to the inner TextInput.
    """

    text = StringProperty("")
    focus = BooleanProperty(False)

    def __init__(self, hint="", **kw):
        input_filter = kw.pop("input_filter", None)
        kw.setdefault("size_hint_y", None)
        kw.setdefault("height", dp(48))
        self._hint = hint
        super().__init__(**kw)
        self._input = _PlainInput(
            text=self.text,
            font_name=FONT,
            font_size=sp(14),
            multiline=False,
            write_tab=False,
            input_filter=input_filter,
            background_normal="",
            background_active="",
            background_color=(0, 0, 0, 0),
            foreground_color=(0, 0, 0, 0),
            cursor_color=(0, 0, 0, 0),
            selection_color=(0, 0, 0, 0),
            hint_text_color=(0, 0, 0, 0),
            padding=[dp(12), dp(13), dp(12), dp(10)],
            size_hint=(None, None),
            size=self.size,
            pos=self.pos,
        )
        self._overlay = Label(
            text="",
            font_name=FONT,
            font_size=sp(14),
            color=C("text"),
            halign="right",
            valign="middle",
            shorten=True,
            max_lines=1,
            size_hint=(None, None),
        )
        self.add_widget(self._input)
        self.add_widget(self._overlay)
        with self.canvas.before:
            self._c = Color(*C("surface2"))
            self._rr = RoundedRectangle(
                pos=self.pos, size=self.size, radius=[dp(12)] * 4
            )
            self._lc = Color(*C("line"))
            self._lr = Line(width=dp(1.2))
        self.bind(
            pos=self._sync_layout,
            size=self._sync_layout,
            text=self._on_wrapper_text,
            focus=self._on_wrapper_focus,
        )
        self._input.bind(text=self._on_input_text, focus=self._on_input_focus)
        self._sync_layout()

    def _on_input_text(self, inst, value):
        if self.text != value:
            self.text = value

    def _on_wrapper_text(self, *args):
        if self._input.text != self.text:
            self._input.text = self.text
        self._sync_overlay()

    def _on_input_focus(self, inst, value):
        if self.focus != value:
            self.focus = value

    def _on_wrapper_focus(self, *args):
        if self._input.focus != self.focus:
            self._input.focus = self.focus
        self._sync_canvas()

    def _sync_layout(self, *args):
        self._input.pos = self.pos
        self._input.size = self.size
        self._sync_canvas()
        self._sync_overlay()

    def _sync_overlay(self, *args):
        w = max(0, self.width - dp(24))
        self._overlay.pos = (self.x + dp(12), self.y)
        self._overlay.size = (w, self.height)
        self._overlay.text_size = (w, self.height)
        raw = self.text
        if raw:
            self._overlay.text = fa.shape(raw)
            self._overlay.color = C("text")
        else:
            self._overlay.text = fa.shape(self._hint)
            self._overlay.color = C("muted")

    def _sync_canvas(self, *args):
        self._rr.pos = self.pos
        self._rr.size = self.size
        self._lr.rounded_rectangle = (
            self.x, self.y, self.width, self.height, dp(12)
        )
        focused = self.focus
        self._c.rgba = C("surface") if focused else C("surface2")
        self._lc.rgba = C("primary") if focused else C("line")


class Sheet(ModalView):
    """Centered panel with dimmed overlay and our own rounded Card."""

    def __init__(self, panel, height, width_hint=0.88, **kw):
        kw.setdefault("size_hint", (width_hint, None))
        kw.setdefault("height", height)
        kw.setdefault("background", "")
        kw.setdefault("background_color", (0, 0, 0, 0))
        kw.setdefault("overlay_color", (0.04, 0.07, 0.13, 0.55))
        kw.setdefault("auto_dismiss", True)
        super().__init__(**kw)
        self.panel = panel
        self.add_widget(panel)


def open_options_popup(title, options, current, on_pick):
    panel = Card(bg="surface", radius=dp(20), padding=dp(14), spacing=dp(10), auto=False)
    if title:
        panel.add_widget(label(title, 14, "text", bold=True, height=dp(28), halign="center"))
    list_box = BoxLayout(orientation="vertical", spacing=dp(6), size_hint_y=None)
    list_box.bind(minimum_height=list_box.setter("height"))
    selected_btn = None
    sheet = Sheet(panel, height=dp(430))
    popup_holder = {"sheet": sheet}

    def pick(value):
        popup_holder["sheet"].dismiss()
        on_pick(value)

    for value, text in options:
        active = str(value) == str(current)
        btn = RButton(
            text=str(text),
            height=dp(44),
            radius=dp(11),
            font_size=sp(14),
            font_name=FONT_BOLD if active else FONT,
            bg="primary_soft" if active else "surface2",
            fg="primary" if active else "text",
        )
        btn.bind(on_release=lambda inst, v=value: pick(v))
        list_box.add_widget(btn)
        if active:
            selected_btn = btn
    sv = ScrollView(
        do_scroll_x=False,
        bar_width=dp(3),
        bar_color=C("primary", 0.45),
        bar_inactive_color=C("line"),
    )
    sv.add_widget(list_box)
    panel.add_widget(sv)

    def scroll_to_selected(dt):
        if selected_btn is not None:
            try:
                sv.scroll_to(selected_btn, padding=dp(8), animate=False)
            except Exception:
                pass

    sheet.bind(on_open=lambda *a: Clock.schedule_once(scroll_to_selected, 0.05))
    sheet.open()
    return sheet


class SelectField(RButton):
    """Button that opens a searchable-free option sheet and shows the chosen label."""

    def __init__(self, options, value=None, title="", on_select=None, **kw):
        self.options = []
        self._labels = {}
        self._on_select = on_select
        self._title = title
        self.value = None
        kw.setdefault("bg", "surface2")
        kw.setdefault("fg", "text")
        kw.setdefault("font_name", FONT)
        kw.setdefault("height", dp(48))
        kw.setdefault("radius", dp(12))
        kw.setdefault("font_size", sp(13.5))
        super().__init__(text="", **kw)
        with self.canvas.after:
            self._chev_c = Color(*C("muted"))
            self._chev = Line(points=[], width=dp(1.8), cap="round", join="round")
        self.bind(pos=self._sync_chevron, size=self._sync_chevron)
        self.set_options(options, value)
        self._sync_chevron()

    def set_options(self, options, value=None):
        self.options = [
            (o, o) if isinstance(o, str) else (o[0], o[1]) for o in options
        ]
        self._labels = {str(v): str(t) for v, t in self.options}
        if value is not None:
            self.value = str(value)
        if self.value not in self._labels:
            self.value = str(self.options[0][0]) if self.options else ""
        self.set_label(self._labels.get(self.value, ""))

    def set_value(self, value, notify=True):
        value = str(value)
        if value not in self._labels:
            return
        self.value = value
        self.set_label(self._labels.get(value, ""))
        if notify and self._on_select:
            self._on_select(value)

    def on_release(self, *args):
        open_options_popup(self._title, self.options, self.value, self.set_value)

    def _sync_chevron(self, *args):
        x = self.x + dp(16)
        cy = self.center_y
        s = dp(4.5)
        self._chev.points = [x - s, cy + dp(2.5), x, cy - dp(2.5), x + s, cy + dp(2.5)]


# --------------------------------------------------------------------------- header
def page_header(title, subtitle=None, on_back=None, action=None):
    box = BoxLayout(
        orientation="horizontal",
        size_hint_y=None,
        height=dp(68),
        padding=[dp(14), dp(9), dp(14), dp(8)],
        spacing=dp(8),
    )
    with box.canvas.before:
        bg_c = Color(*C("surface"))
        bg_r = Rectangle(pos=box.pos, size=box.size)
        line_c = Color(*C("line"))
        line_r = Rectangle(pos=box.pos, size=(box.width, dp(1)))

    def sync(inst, value):
        bg_r.pos = (box.x, box.y + dp(1))
        bg_r.size = (box.width, box.height - dp(1))
        line_r.pos = (box.x, box.y)
        line_r.size = (box.width, dp(1))

    box.bind(pos=sync, size=sync)
    sync(box, None)

    if action is not None:
        box.add_widget(action)
    title_box = BoxLayout(orientation="vertical", spacing=dp(0))
    title_lbl = FaLabel(
        text=title,
        font_name=FONT_BOLD,
        font_size=sp(16.5),
        color=C("text"),
        halign="right",
    )
    title_lbl.size_hint_y = 1
    title_box.add_widget(title_lbl)
    if subtitle:
        sub_lbl = FaLabel(
            text=subtitle,
            font_name=FONT,
            font_size=sp(11),
            color=C("muted"),
            halign="right",
        )
        sub_lbl.size_hint_y = None
        sub_lbl.height = dp(18)
        title_box.add_widget(sub_lbl)
    box.add_widget(title_box)
    if on_back is not None:
        box.add_widget(BackButton(on_release=on_back))
    return box


# --------------------------------------------------------------------------- dialogs
def _line_count(text, chars_per_line=34):
    total = 0
    for part in str(text).split("\n"):
        total += max(1, (len(part) + chars_per_line - 1) // chars_per_line)
    return total


def confirm_popup(title, message, confirm_text, on_confirm, cancel_text="انصراف", danger=False):
    panel = Card(bg="surface", radius=dp(20), padding=dp(16), spacing=dp(10), auto=False)
    panel.add_widget(label(title, 15, "text", bold=True, height=dp(26), halign="center"))
    lines = _line_count(message)
    panel.add_widget(
        label(message, 12.5, "text", height=dp(22) * lines, halign="center")
    )
    btn_row = hbox(spacing=dp(8), height=dp(44))
    cancel_btn = RButton(cancel_text, bg="surface2", fg="text", height=dp(44), radius=dp(14))
    confirm_btn = RButton(
        confirm_text,
        bg="danger" if danger else "primary",
        fg="white",
        height=dp(44),
        radius=dp(14),
    )
    btn_row.add_widget(cancel_btn)
    btn_row.add_widget(confirm_btn)
    panel.add_widget(btn_row)
    height = dp(16 * 2 + 26 + 44 + 10 * 2) + dp(22) * lines + dp(4)
    sheet = Sheet(panel, height=height)
    cancel_btn.bind(on_release=lambda *a: sheet.dismiss())

    def do_confirm(*args):
        sheet.dismiss()
        on_confirm()

    confirm_btn.bind(on_release=do_confirm)
    sheet.open()
    return sheet


# --------------------------------------------------------------------------- seats
class SeatButton(Button):
    def __init__(self, seat, taken=False, **kw):
        kw.setdefault("font_name", FONT_BOLD)
        kw.setdefault("font_size", sp(14))
        kw.setdefault("background_normal", "")
        kw.setdefault("background_down", "")
        kw.setdefault("background_color", (0, 0, 0, 0))
        kw.setdefault("disabled_color", C("muted"))
        kw.setdefault("size_hint", (1, 1))
        super().__init__(text=fa.shape(str(seat)), **kw)
        self.seat = seat
        self.taken = taken
        self.selected = False
        self.radius = dp(10)
        self._bg = C("seat_free")
        self._fg = C("text")
        with self.canvas.before:
            self._c = Color(*self._bg)
            self._rr = RoundedRectangle(
                pos=self.pos, size=self.size, radius=[self.radius] * 4
            )
        self.bind(pos=self._sync_canvas, size=self._sync_canvas, state=self._sync_canvas)
        if taken:
            self.disabled = True
        self._apply_style()

    def _apply_style(self):
        if self.taken:
            self._bg = C("seat_taken")
            self._fg = C("muted")
        elif self.selected:
            self._bg = C("primary")
            self._fg = C("white")
        else:
            self._bg = C("seat_free")
            self._fg = C("text")
        self.color = self._fg
        self.disabled_color = C("muted")
        if self._c is not None:
            self._c.rgba = self._bg

    def set_selected(self, value):
        self.selected = bool(value)
        self._apply_style()

    def _sync_canvas(self, *args):
        self._rr.pos = self.pos
        self._rr.size = self.size
        self._rr.radius = [self.radius] * 4
        color = self._bg
        if self.state == "down" and not self.taken:
            color = (color[0] * 0.87, color[1] * 0.87, color[2] * 0.87, color[3])
        self._c.rgba = color

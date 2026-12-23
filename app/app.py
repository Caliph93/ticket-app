"""Kivy application: root layout, bottom navigation, toast and navigation logic."""

import os

from kivy.animation import Animation
from kivy.app import App
from kivy.clock import Clock
from kivy.graphics import Color, Rectangle, RoundedRectangle
from kivy.metrics import dp, sp
from kivy.properties import BooleanProperty
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.label import Label
from kivy.uix.modalview import ModalView
from kivy.uix.screenmanager import NoTransition, Screen, ScreenManager
from kivy.core.window import Window

from . import fa, jalali, theme
from .db import Database
from .screens import (
    CheckoutScreen,
    DashboardScreen,
    ReportsScreen,
    SearchScreen,
    SeatScreen,
    TicketsScreen,
    TripFormScreen,
    TripsScreen,
)
from .widgets import C, FONT, FONT_BOLD

NAV_ITEMS = [
    ("dashboard", "خانه"),
    ("search", "خرید"),
    ("tickets", "بلیت‌ها"),
    ("trips", "سفرها"),
    ("reports", "گزارش"),
]

SCREEN_TAB = {
    "dashboard": "dashboard",
    "search": "search",
    "seat": "search",
    "checkout": "search",
    "tickets": "tickets",
    "trips": "trips",
    "trip_form": "trips",
    "reports": "reports",
}


class NavItem(Button):
    active = BooleanProperty(False)

    def __init__(self, text="", **kw):
        kw.setdefault("font_name", FONT)
        kw.setdefault("font_size", sp(11.5))
        kw.setdefault("background_normal", "")
        kw.setdefault("background_down", "")
        kw.setdefault("background_color", (0, 0, 0, 0))
        kw.setdefault("color", C("muted"))
        super().__init__(**kw)
        self.text = fa.shape(text)
        with self.canvas.after:
            self._bar_c = Color(*C("primary", 0.0))
            self._bar = RoundedRectangle(pos=(0, 0), size=(dp(34), dp(3)), radius=[dp(2)] * 4)
        self.bind(pos=self._sync, size=self._sync, active=self._sync, state=self._sync)
        self._sync()

    def _sync(self, *args):
        active = self.active
        if active:
            self.color = C("primary_dark") if self.state == "down" else C("primary")
        else:
            self.color = C("muted")
        self._bar_c.rgba = C("primary") if active else C("primary", 0.0)
        self._bar.pos = (self.center_x - dp(17), self.top - dp(4))


class BottomNav(BoxLayout):
    def __init__(self, app, items, **kw):
        kw.setdefault("orientation", "horizontal")
        kw.setdefault("size_hint_y", None)
        kw.setdefault("height", dp(58))
        super().__init__(**kw)
        self.app = app
        self.items = {}
        with self.canvas.before:
            self._c = Color(*C("surface"))
            self._rect = Rectangle(pos=self.pos, size=self.size)
            self._lc = Color(*C("line"))
            self._line = Rectangle(pos=self.pos, size=(self.width, dp(1)))
        self.bind(pos=self._sync, size=self._sync)
        self._sync()
        for key, text in reversed(items):
            btn = NavItem(text=text)
            btn.bind(on_release=lambda inst, k=key: self.app.goto(k))
            self.items[key] = btn
            self.add_widget(btn)

    def _sync(self, *args):
        self._rect.pos = self.pos
        self._rect.size = self.size
        self._line.pos = (self.x, self.top - dp(1))
        self._line.size = (self.width, dp(1))

    def set_active(self, key):
        for name, btn in self.items.items():
            btn.active = name == key


class Toast(Label):
    def __init__(self, root, **kw):
        kw.setdefault("font_name", FONT_BOLD)
        kw.setdefault("font_size", sp(12.5))
        kw.setdefault("color", C("white"))
        kw.setdefault("halign", "center")
        kw.setdefault("valign", "middle")
        kw.setdefault("padding", [dp(16), 0, dp(16), 0])
        kw.setdefault("size_hint", (None, None))
        kw.setdefault("opacity", 0)
        super().__init__(**kw)
        self.root = root
        self._hide_ev = None
        self._anim = None
        self.shorten = True
        self.max_lines = 1
        with self.canvas.before:
            self._c = Color(*C("ink", 0.94))
            self._rr = RoundedRectangle(pos=self.pos, size=self.size, radius=[dp(14)] * 4)
        self.bind(pos=self._sync, size=self._sync)
        self._sync()
        self._reposition()

    def _sync(self, *args):
        self._rr.pos = self.pos
        self._rr.size = self.size

    def _reposition(self, *args):
        self.width = max(dp(160), min(self.root.width - dp(28), dp(360)))
        self.height = dp(44)
        self.x = (self.root.width - self.width) / 2.0
        self.y = (self.root.nav.height if getattr(self.root, "nav", None) else dp(58)) + dp(14)
        self.text_size = (self.width - dp(32), self.height)

    def show(self, message):
        self.text = fa.shape(message)
        if self._hide_ev is not None:
            self._hide_ev.cancel()
        if self._anim is not None:
            try:
                self._anim.cancel(self)
            except Exception:
                pass
        self.opacity = 0
        Animation(opacity=1, d=0.15).start(self)
        self._hide_ev = Clock.schedule_once(self._hide, 2.0)

    def _hide(self, *args):
        self._anim = Animation(opacity=0, d=0.25)
        self._anim.start(self)


class Root(FloatLayout):
    def __init__(self, app, **kw):
        self.app = app
        super().__init__(**kw)
        self.sm = ScreenManager(transition=NoTransition())
        self.nav = BottomNav(app, NAV_ITEMS)
        self.sm.bind(current=self._on_screen)
        screens = {
            "dashboard": DashboardScreen,
            "search": SearchScreen,
            "seat": SeatScreen,
            "checkout": CheckoutScreen,
            "tickets": TicketsScreen,
            "trips": TripsScreen,
            "trip_form": TripFormScreen,
            "reports": ReportsScreen,
        }
        self.screens = {}
        for name, cls in screens.items():
            screen = Screen(name=name)
            content = cls()
            content.size_hint = (1, 1)
            screen.add_widget(content)
            screen.bind(on_pre_enter=lambda *a, c=content: c.on_pre_enter())
            self.screens[name] = content
            self.sm.add_widget(screen)

        self.box = BoxLayout(orientation="vertical")
        self.box.add_widget(self.sm)
        self.box.add_widget(self.nav)
        self.add_widget(self.box)

        self.toast = Toast(self)
        self.add_widget(self.toast)
        self.bind(size=lambda *a: self.toast._reposition())

        self.sm.current = "dashboard"
        self.nav.set_active("dashboard")
        Clock.schedule_once(self._initial_refresh, 0)

    def _initial_refresh(self, *args):
        if self.sm.current == "dashboard":
            self.screens["dashboard"].on_pre_enter()

    def _on_screen(self, *args):
        self.nav.set_active(SCREEN_TAB.get(self.sm.current, "dashboard"))

    def handle_back(self):
        for child in Window.children:
            if isinstance(child, ModalView) and getattr(child, "_is_open", False):
                child.dismiss()
                return True
        current = self.sm.current
        if current == "seat":
            self.app.goto("search")
            return True
        if current == "checkout":
            self.app.goto("seat")
            return True
        if current == "trip_form":
            self.app.goto("trips")
            return True
        if current != "dashboard":
            self.app.goto("dashboard")
            return True
        return False


class TicketApp(App):
    title = "بلیت‌فروش"

    def build(self):
        Window.clearcolor = list(C("bg"))
        Window.softinput_mode = "below_target"
        db_path = os.path.join(self.user_data_dir, "tickets.db")
        self.db = Database(db_path)
        today = jalali.today_str()
        self.search_state = {
            "kind": "bus",
            "origin": "تهران",
            "destination": "مشهد",
            "date": today,
        }
        self.selected_trip_id = None
        self.selected_seats = []
        self.editing_trip_id = None
        self.root_widget = Root(self)
        return self.root_widget

    def on_start(self):
        Window.bind(on_keyboard=self._on_key)

    def on_stop(self):
        try:
            self.db.close()
        except Exception:
            pass

    def _on_key(self, window, key, *args):
        if key == 27:
            return self.root_widget.handle_back()
        return False

    # ------------------------------------------------------------------ navigation
    def goto(self, screen):
        if self.root_widget.sm.current != screen:
            self.root_widget.sm.current = screen

    def open_search(self, kind=None):
        if kind in ("bus", "train"):
            self.search_state["kind"] = kind
        if self.search_state.get("date", "") < jalali.today_str():
            self.search_state["date"] = jalali.today_str()
        self.selected_seats = []
        self.goto("search")

    def open_seat(self, trip_id):
        self.selected_trip_id = trip_id
        self.selected_seats = []
        self.goto("seat")

    def open_checkout(self, trip_id, seats):
        self.selected_trip_id = trip_id
        self.selected_seats = list(seats)
        self.goto("checkout")

    def open_trip_form(self, trip_id=None):
        self.editing_trip_id = trip_id
        self.goto("trip_form")

    def toast(self, message):
        try:
            self.root_widget.toast.show(message)
        except Exception:
            pass

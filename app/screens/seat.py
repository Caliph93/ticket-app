from kivy.clock import Clock
from kivy.graphics import Color, Rectangle
from kivy.metrics import dp, sp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.widget import Widget

from .. import fa, jalali
from ..db import KIND_LABELS
from ..widgets import (
    Badge,
    C,
    Card,
    RButton,
    SeatButton,
    hbox,
    hspacer,
    label,
    page_header,
    scroll_column,
    vspacer,
)
from .base import BaseScreen
from .common import kind_colors


class SeatScreen(BaseScreen):
    def __init__(self, **kw):
        super().__init__(**kw)
        self._trip_id = None
        self.trip = None
        self.selected = set()
        self.seat_buttons = {}
        self.sel_lbl = None
        self.total_lbl = None
        self.continue_btn = None

    def on_pre_enter(self, *args):
        app = self.app
        trip_id = app.selected_trip_id
        trip = self.db.get_trip(trip_id) if trip_id else None
        if not trip:
            Clock.schedule_once(lambda dt: app.goto("search"), 0)
            return
        self.trip = trip
        if trip_id != self._trip_id:
            self.selected = set()
            self._trip_id = trip_id
        else:
            self.selected = {
                int(s) for s in app.selected_seats if 1 <= int(s) <= trip["capacity"]
            }
        self.build_ui()

    def build_ui(self):
        self.clear_widgets()
        trip = self.trip
        self.seat_buttons = {}
        sold = self.db.sold_seats(trip["id"])
        self.selected = {s for s in self.selected if s not in sold}
        self.app.selected_seats = sorted(self.selected)

        self.add_widget(page_header(
            "انتخاب صندلی",
            subtitle=f"{trip['origin']} به {trip['destination']} • {jalali.format_short(trip['jdate'])}",
            on_back=lambda *a: self.app.goto("search"),
        ))
        sv, col = scroll_column(spacing=dp(12))

        kbg, kfg = kind_colors(trip["kind"])
        info = Card(bg="surface", padding=dp(13), spacing=dp(6))
        row1 = hbox(height=dp(26), spacing=dp(8))
        row1.add_widget(Badge(KIND_LABELS[trip["kind"]], kbg, kfg))
        row1.add_widget(label(
            f"{trip['origin']} به {trip['destination']}", 15.5, "text", bold=True,
            height=dp(26), size_hint_x=1, halign="right", shorten=True,
        ))
        row2 = hbox(height=dp(22), spacing=dp(6))
        row2.add_widget(label(
            fa.money(trip["price"]) + " برای هر نفر", 12.5, "primary", bold=True,
            height=dp(22), size_hint_x=0.48, halign="left", shorten=True,
        ))
        company = trip["company"] + (f" • {trip['vehicle']}" if trip["vehicle"] else "")
        row2.add_widget(label(
            company, 12, "muted", height=dp(22),
            size_hint_x=0.52, halign="right", shorten=True,
        ))
        row3 = hbox(height=dp(22), spacing=dp(6))
        row3.add_widget(label(
            f"ظرفیت آزاد: {fa.num(trip['remaining'])} صندلی", 12, "muted",
            height=dp(22), size_hint_x=0.48, halign="left", shorten=True,
        ))
        row3.add_widget(label(
            f"{jalali.format_short(trip['jdate'])} • ساعت {trip['time']}", 12, "text",
            height=dp(22), size_hint_x=0.52, halign="right", shorten=True,
        ))
        info.add_widget(row1)
        info.add_widget(row2)
        info.add_widget(row3)
        col.add_widget(info)

        col.add_widget(self._legend())

        seat_card = Card(bg="surface", padding=dp(12), spacing=dp(8))
        if trip["kind"] == "train":
            seat_card.add_widget(label("صندلی‌ها بر اساس کوپه", 11.5, "muted", height=dp(18), halign="center"))
        else:
            seat_card.add_widget(label("جلوی اتوبوس", 11, "muted", height=dp(18), halign="center"))

        capacity = trip["capacity"]
        rows = (capacity + 3) // 4
        for r in range(rows):
            if trip["kind"] == "train":
                seat_card.add_widget(label(f"کوپه {r + 1}", 11, "muted", height=dp(16)))
            row = hbox(spacing=dp(6), height=dp(44))
            slots = [r * 4 + 4, r * 4 + 3, None, r * 4 + 2, r * 4 + 1]
            for seat_no in slots:
                if seat_no is None:
                    row.add_widget(hspacer(dp(24)))
                elif seat_no <= capacity:
                    btn = SeatButton(seat_no, taken=seat_no in sold)
                    btn.bind(on_release=lambda inst: self.toggle_seat(inst.seat))
                    self.seat_buttons[seat_no] = btn
                    btn.set_selected(seat_no in self.selected)
                    row.add_widget(btn)
                else:
                    row.add_widget(Widget())
            seat_card.add_widget(row)
        col.add_widget(seat_card)
        col.add_widget(vspacer(dp(6)))
        self.add_widget(sv)
        self.add_widget(self._build_bottom())

    def _legend(self):
        row = hbox(spacing=dp(6), height=dp(26))
        row.add_widget(Widget())
        row.add_widget(Badge("فروخته‌شده", "seat_taken", "muted"))
        row.add_widget(Badge("انتخاب‌شده", "primary", "white"))
        row.add_widget(Badge("آزاد", "seat_free", "text"))
        row.add_widget(Widget())
        return row

    def _build_bottom(self):
        bar = hbox(
            spacing=dp(12), height=dp(76),
            padding=[dp(14), dp(10), dp(14), dp(10)],
        )
        with bar.canvas.before:
            bg_c = Color(*C("surface"))
            bg_r = Rectangle(pos=bar.pos, size=bar.size)
            line_c = Color(*C("line"))
            line_r = Rectangle(pos=bar.pos, size=(bar.width, dp(1)))

        def sync(inst, value):
            bg_r.pos = bar.pos
            bg_r.size = bar.size
            line_r.pos = (bar.x, bar.top - dp(1))
            line_r.size = (bar.width, dp(1))

        bar.bind(pos=sync, size=sync)
        sync(bar, None)

        info = BoxLayout(orientation="vertical", spacing=dp(2))
        self.sel_lbl = label("", 11.5, "muted", height=dp(20), shorten=True)
        self.total_lbl = label("", 14, "primary", bold=True, height=dp(24), shorten=True)
        info.add_widget(self.sel_lbl)
        info.add_widget(self.total_lbl)

        self.continue_btn = RButton(
            "ادامه", bg="primary", fg="white",
            size_hint=(None, None), size=(dp(116), dp(46)),
            radius=dp(14), font_size=sp(14.5),
        )
        self.continue_btn.bind(on_release=lambda *a: self.go_checkout())
        bar.add_widget(self.continue_btn)
        bar.add_widget(info)
        self.update_summary()
        return bar

    def toggle_seat(self, seat_no):
        btn = self.seat_buttons.get(seat_no)
        if not btn or btn.taken:
            return
        if seat_no in self.selected:
            self.selected.remove(seat_no)
        else:
            self.selected.add(seat_no)
        btn.set_selected(seat_no in self.selected)
        self.app.selected_seats = sorted(self.selected)
        self.update_summary()

    def update_summary(self):
        seats = sorted(self.selected)
        if seats:
            self.sel_lbl.set_fa("صندلی‌ها: " + "، ".join(str(s) for s in seats))
            total = len(seats) * self.trip["price"]
            self.total_lbl.set_fa("مبلغ: " + fa.money(total))
            self.continue_btn.disabled = False
        else:
            self.sel_lbl.set_fa("صندلی‌ای انتخاب نشده")
            self.total_lbl.set_fa("مبلغ: " + fa.money(0))
            self.continue_btn.disabled = True

    def go_checkout(self):
        seats = sorted(self.selected)
        if not seats or not self.trip:
            return
        self.app.open_checkout(self.trip["id"], seats)

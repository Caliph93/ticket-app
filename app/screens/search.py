from kivy.metrics import dp, sp

from .. import fa, jalali
from ..db import CITIES, KIND_LABELS
from ..widgets import (
    Badge,
    Card,
    RButton,
    SelectField,
    hbox,
    label,
    page_header,
    scroll_column,
    vbox,
    vspacer,
)
from .base import BaseScreen
from .common import empty_state, kind_colors


class SearchScreen(BaseScreen):
    def __init__(self, **kw):
        super().__init__(**kw)
        self._built = False
        self.kind = "bus"
        self.origin = "تهران"
        self.destination = "مشهد"
        self.date = jalali.today_str()
        self.results_box = None
        self.results_title = None

    def on_pre_enter(self, *args):
        st = self.app.search_state
        self.kind = st.get("kind", "bus")
        self.origin = st.get("origin", "تهران")
        self.destination = st.get("destination", "مشهد")
        self.date = st.get("date", jalali.today_str())
        if self.date < jalali.today_str():
            self.date = jalali.today_str()
        if not self._built:
            self.build_ui()
            self._built = True
        else:
            self.sync_ui()
        self.run_search()

    # ------------------------------------------------------------------ UI
    def build_ui(self):
        self.clear_widgets()
        self.add_widget(page_header("خرید بلیت", subtitle="نوع سفر، مسیر و تاریخ را انتخاب کنید"))
        sv, col = scroll_column()

        seg = hbox(spacing=dp(8), height=dp(42))
        self.bus_chip = RButton("اتوبوس", height=dp(42), radius=dp(13), font_size=sp(13.5))
        self.train_chip = RButton("قطار", height=dp(42), radius=dp(13), font_size=sp(13.5))
        self.bus_chip.bind(on_release=lambda *a: self.set_kind("bus"))
        self.train_chip.bind(on_release=lambda *a: self.set_kind("train"))
        seg.add_widget(self.train_chip)
        seg.add_widget(self.bus_chip)
        col.add_widget(seg)

        cities = [(c, c) for c in CITIES]
        selects = hbox(spacing=dp(8), height=dp(72))
        origin_box = vbox(spacing=dp(4), height=dp(72))
        origin_box.add_widget(label("مبدا", 11.5, "muted", height=dp(18)))
        self.origin_sel = SelectField(
            cities, value=self.origin, title="انتخاب مبدا",
            on_select=self._set_origin, height=dp(50),
        )
        origin_box.add_widget(self.origin_sel)
        dest_box = vbox(spacing=dp(4), height=dp(72))
        dest_box.add_widget(label("مقصد", 11.5, "muted", height=dp(18)))
        self.destination_sel = SelectField(
            cities, value=self.destination, title="انتخاب مقصد",
            on_select=self._set_destination, height=dp(50),
        )
        dest_box.add_widget(self.destination_sel)
        selects.add_widget(dest_box)
        selects.add_widget(origin_box)
        col.add_widget(selects)

        date_row = hbox(spacing=dp(8), height=dp(42))
        self.date_lbl = label("", 13, "text", bold=True, height=dp(42), halign="center", size_hint_x=1, shorten=True)
        prev_btn = RButton(
            "روز قبل", bg="surface", fg="text", height=dp(42), radius=dp(12),
            font_size=sp(12), size_hint=(None, None), size=(dp(74), dp(42)),
        )
        next_btn = RButton(
            "روز بعد", bg="surface", fg="text", height=dp(42), radius=dp(12),
            font_size=sp(12), size_hint=(None, None), size=(dp(74), dp(42)),
        )
        prev_btn.bind(on_release=lambda *a: self.shift_date(-1))
        next_btn.bind(on_release=lambda *a: self.shift_date(1))
        date_row.add_widget(next_btn)
        date_row.add_widget(self.date_lbl)
        date_row.add_widget(prev_btn)
        col.add_widget(date_row)

        col.add_widget(vspacer(dp(2)))
        self.results_title = label("", 14.5, "text", bold=True, height=dp(24))
        col.add_widget(self.results_title)
        self.results_box = vbox(spacing=dp(10), height=dp(0))
        self.results_box.bind(minimum_height=self.results_box.setter("height"))
        col.add_widget(self.results_box)
        col.add_widget(vspacer(dp(6)))
        self.add_widget(sv)
        self._sync_kind_chips()
        self._sync_date()

    def sync_ui(self):
        self._sync_kind_chips()
        self.origin_sel.set_value(self.origin, notify=False)
        self.destination_sel.set_value(self.destination, notify=False)
        self._sync_date()

    def _sync_kind_chips(self):
        for kind, chip in (("bus", self.bus_chip), ("train", self.train_chip)):
            active = kind == self.kind
            if active:
                chip.set_style("bus" if kind == "bus" else "train", "white")
            else:
                chip.set_style("surface", "muted")

    def _sync_date(self):
        today = jalali.today_str()
        if self.date == today:
            text = "امروز • " + jalali.format_short(self.date)
        elif self.date == jalali.add_days(today, 1):
            text = "فردا • " + jalali.format_short(self.date)
        else:
            text = jalali.format_short(self.date)
        self.date_lbl.set_fa(text)

    # ------------------------------------------------------------------ events
    def set_kind(self, kind):
        if kind == self.kind:
            return
        self.kind = kind
        self._sync_kind_chips()
        self.run_search()

    def _set_origin(self, value):
        if value == self.destination:
            self.destination, self.origin = self.origin, value
            self.destination_sel.set_value(self.destination, notify=False)
        self.origin = value
        self.origin_sel.set_value(self.origin, notify=False)
        self.run_search()

    def _set_destination(self, value):
        if value == self.origin:
            self.origin, self.destination = self.destination, value
            self.origin_sel.set_value(self.origin, notify=False)
        self.destination = value
        self.destination_sel.set_value(self.destination, notify=False)
        self.run_search()

    def shift_date(self, delta):
        today = jalali.today_str()
        new_date = jalali.add_days(self.date, delta)
        if new_date < today:
            return
        self.date = new_date
        self._sync_date()
        self.run_search()

    # ------------------------------------------------------------------ search
    def run_search(self):
        self.app.search_state.update({
            "kind": self.kind,
            "origin": self.origin,
            "destination": self.destination,
            "date": self.date,
        })
        box = self.results_box
        if box is None:
            return
        box.clear_widgets()
        if self.origin == self.destination:
            self.results_title.set_fa("جستجوی سفر")
            box.add_widget(empty_state("مبدا و مقصد یکسان است", "مبدا یا مقصد دیگری انتخاب کنید."))
            return
        trips = self.db.search_trips(self.kind, self.origin, self.destination, self.date)
        self.results_title.set_fa(f"سفرهای موجود ({len(trips)})")
        if not trips:
            box.add_widget(empty_state(
                "برای این مسیر و تاریخ سفری یافت نشد",
                "تاریخ دیگری را امتحان کنید یا از بخش «سفرها» سفر جدید تعریف کنید.",
            ))
            return
        for trip in trips:
            box.add_widget(self.trip_card(trip))

    def trip_card(self, trip):
        kind = trip["kind"]
        kbg, kfg = kind_colors(kind)
        card = Card(bg="surface", padding=dp(13), spacing=dp(6))

        row1 = hbox(height=dp(25), spacing=dp(6))
        row1.add_widget(label(
            fa.money(trip["price"]), 14, "primary", bold=True, height=dp(25),
            halign="left", size_hint_x=0.42, shorten=True,
        ))
        row1.add_widget(label(
            f"{trip['origin']} به {trip['destination']}", 15, "text", bold=True,
            height=dp(25), halign="right", size_hint_x=0.58, shorten=True,
        ))

        row2 = hbox(height=dp(21), spacing=dp(6))
        remaining = trip["remaining"]
        if remaining <= 0:
            rem_text, rem_color = "ظرفیت تکمیل", "danger"
        else:
            rem_text, rem_color = f"{fa.num(remaining)} صندلی آزاد", ("success" if remaining > 3 else "warning")
        row2.add_widget(label(
            rem_text, 11.5, rem_color, height=dp(21),
            halign="left", size_hint_x=0.42, shorten=True,
        ))
        company = trip["company"] + (f" • {trip['vehicle']}" if trip["vehicle"] else "")
        row2.add_widget(label(
            company, 12, "muted", height=dp(21),
            halign="right", size_hint_x=0.58, shorten=True,
        ))

        row3 = hbox(height=dp(26), spacing=dp(6))
        row3.add_widget(Badge(KIND_LABELS[kind], kbg, kfg))
        row3.add_widget(label(
            f"{jalali.format_short(trip['jdate'])} • ساعت {trip['time']}",
            12, "text", height=dp(26), halign="right", size_hint_x=1, shorten=True,
        ))

        card.add_widget(row1)
        card.add_widget(row2)
        card.add_widget(row3)

        if remaining > 0:
            btn = RButton(
                f"انتخاب صندلی • {fa.num(remaining)} جا آزاد",
                bg="bus" if kind == "bus" else "train", fg="white",
                height=dp(42), radius=dp(13), font_size=sp(13.5),
            )
            btn.bind(on_release=lambda *a, tid=trip["id"]: self.app.open_seat(tid))
        else:
            btn = RButton(
                "ظرفیت تکمیل شد", bg="surface2", fg="muted",
                height=dp(42), radius=dp(13), font_size=sp(13),
                disabled=True,
            )
        card.add_widget(btn)
        return card

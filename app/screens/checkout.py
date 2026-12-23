from kivy.clock import Clock
from kivy.metrics import dp, sp

from .. import fa, jalali
from ..db import KIND_LABELS, SeatTakenError
from ..widgets import (
    Card,
    RButton,
    RTextInput,
    Sheet,
    hbox,
    label,
    page_header,
    scroll_column,
    vspacer,
)
from .base import BaseScreen


class CheckoutScreen(BaseScreen):
    def __init__(self, **kw):
        super().__init__(**kw)
        self.trip = None
        self.seats = []
        self.inputs = {}

    def on_pre_enter(self, *args):
        app = self.app
        trip = self.db.get_trip(app.selected_trip_id) if app.selected_trip_id else None
        seats = sorted(int(s) for s in app.selected_seats)
        if not trip or not seats:
            Clock.schedule_once(lambda dt: app.goto("search"), 0)
            return
        self.trip = trip
        self.seats = [s for s in seats if 1 <= s <= trip["capacity"]]
        if not self.seats:
            Clock.schedule_once(lambda dt: app.goto("search"), 0)
            return
        self.build_ui()

    def build_ui(self):
        self.clear_widgets()
        self.inputs = {}
        trip = self.trip
        self.add_widget(page_header(
            "ثبت مسافر و صدور بلیت",
            subtitle="اطلاعات مسافران را وارد کنید",
            on_back=self._back,
        ))
        sv, col = scroll_column()

        summary = Card(bg="surface", padding=dp(13), spacing=dp(6))
        summary.add_widget(label(
            f"{trip['origin']} به {trip['destination']}", 15, "text", bold=True,
            height=dp(25), shorten=True,
        ))
        summary.add_widget(label(
            f"{KIND_LABELS[trip['kind']]} • {trip['company']} • "
            f"{jalali.format_short(trip['jdate'])} ساعت {trip['time']}",
            11.5, "muted", height=dp(21), shorten=True,
        ))
        row = hbox(height=dp(22), spacing=dp(6))
        row.add_widget(label(
            fa.money(trip["price"] * len(self.seats)), 13, "primary", bold=True,
            height=dp(22), size_hint_x=0.45, halign="left", shorten=True,
        ))
        row.add_widget(label(
            "صندلی‌ها: " + "، ".join(str(s) for s in self.seats), 12, "text",
            height=dp(22), size_hint_x=0.55, halign="right", shorten=True,
        ))
        summary.add_widget(row)
        col.add_widget(summary)

        for seat in self.seats:
            card = Card(bg="surface", padding=dp(13), spacing=dp(7))
            card.add_widget(label(f"مسافر صندلی {seat}", 13.5, "text", bold=True, height=dp(23)))
            name_in = RTextInput(hint="نام و نام خانوادگی")
            phone_in = RTextInput(hint="شماره تماس (اختیاری)", input_filter="int")
            phone_in.bind(text=self._limit_phone)
            card.add_widget(name_in)
            card.add_widget(phone_in)
            self.inputs[seat] = {"name": name_in, "phone": phone_in}
            col.add_widget(card)

        issue = RButton(
            "صدور بلیت", bg="success", fg="white",
            height=dp(52), radius=dp(16), font_size=sp(15.5),
        )
        issue.bind(on_release=lambda *a: self._issue())
        col.add_widget(issue)
        col.add_widget(vspacer(dp(8)))
        self.add_widget(sv)

    @staticmethod
    def _limit_phone(inst, value):
        if len(value) > 11:
            inst.text = value[:11]

    def _back(self, *args):
        self.app.selected_seats = list(self.seats)
        self.app.goto("seat")

    def _issue(self):
        passengers = []
        first_empty = None
        for seat in self.seats:
            fields = self.inputs[seat]
            name = fields["name"].text.strip()
            phone = fields["phone"].text.strip()
            if not name and first_empty is None:
                first_empty = fields["name"]
            passengers.append({"name": name, "phone": phone})
        if first_empty is not None:
            self.app.toast("نام و نام خانوادگی همه مسافران را وارد کنید")
            first_empty.focus = True
            return
        try:
            tickets = self.db.sell_tickets(self.trip["id"], self.seats, passengers)
        except SeatTakenError:
            self.app.toast("متاسفانه یکی از صندلی‌ها هم‌اکنون فروخته شد")
            self.app.open_seat(self.trip["id"])
            return
        except Exception as exc:
            self.app.toast(str(exc) or "خطا در صدور بلیت")
            return
        self.app.selected_seats = []
        self.show_success(tickets)

    def show_success(self, tickets):
        total = sum(t["price"] for t in tickets)
        n = len(tickets)
        panel = Card(bg="surface", radius=dp(20), padding=dp(16), spacing=dp(8), auto=False)
        panel.add_widget(label("بلیت با موفقیت صادر شد", 15.5, "success", bold=True, height=dp(28), halign="center"))
        for t in tickets:
            panel.add_widget(label(
                f"صندلی {t['seat']} • {t['passenger']} • کد {t['code']}",
                12, "text", height=dp(22), halign="center", shorten=True,
            ))
        panel.add_widget(label(
            "مبلغ کل: " + fa.money(total), 13, "primary", bold=True,
            height=dp(24), halign="center",
        ))
        view_btn = RButton("مشاهده بلیت‌ها", bg="primary", fg="white", height=dp(46), radius=dp(14))
        new_btn = RButton("فروش جدید", bg="primary_soft", fg="primary", height=dp(44), radius=dp(14))
        panel.add_widget(view_btn)
        panel.add_widget(new_btn)
        height = dp(16 * 2 + 28 + 24 + 46 + 44) + dp(22) * n + dp(8) * (n + 3) + dp(6)
        sheet = Sheet(panel, height=height)
        target = {"screen": "tickets"}

        def go_view(*args):
            target["screen"] = "tickets"
            sheet.dismiss()

        def go_new(*args):
            target["screen"] = "search"
            self.app.selected_seats = []
            sheet.dismiss()

        def after_dismiss(*args):
            self.app.goto(target["screen"])

        view_btn.bind(on_release=go_view)
        new_btn.bind(on_release=go_new)
        sheet.bind(on_dismiss=after_dismiss)
        sheet.open()

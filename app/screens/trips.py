from kivy.metrics import dp, sp
from kivy.uix.widget import Widget

from .. import fa, jalali
from ..db import CITIES, KIND_LABELS, TripHasTicketsError, ValidationError
from ..widgets import (
    Badge,
    Card,
    RButton,
    RTextInput,
    SelectField,
    confirm_popup,
    form_field,
    hbox,
    label,
    page_header,
    scroll_column,
    vspacer,
)
from .base import BaseScreen
from .common import empty_state, kind_colors


class TripsScreen(BaseScreen):
    def on_pre_enter(self, *args):
        self.build_ui()

    def build_ui(self):
        self.clear_widgets()
        trips = self.db.list_trips()
        add_btn = RButton(
            "+ سفر جدید", bg="primary", fg="white", font_size=sp(12.5),
            radius=dp(12), size_hint=(None, None), size=(dp(112), dp(40)),
        )
        add_btn.bind(on_release=lambda *a: self.app.open_trip_form(None))
        self.add_widget(page_header(
            "مدیریت سفرها", subtitle="تعریف، ویرایش و حذف سفرها", action=add_btn,
        ))
        sv, col = scroll_column(spacing=dp(10))
        if not trips:
            col.add_widget(empty_state(
                "هنوز سفری تعریف نشده است",
                "با دکمه «+ سفر جدید» اولین سفر را ایجاد کنید.",
            ))
        else:
            today = jalali.today_str()
            upcoming = [t for t in trips if t["jdate"] >= today]
            past = [t for t in trips if t["jdate"] < today]
            if upcoming:
                col.add_widget(label("سفرهای پیش رو", 13.5, "text", bold=True, height=dp(22)))
                for trip in upcoming:
                    col.add_widget(self.trip_card(trip))
            if past:
                col.add_widget(label("سفرهای گذشته", 13.5, "muted", bold=True, height=dp(22)))
                for trip in past:
                    col.add_widget(self.trip_card(trip))
        col.add_widget(vspacer(dp(8)))
        self.add_widget(sv)

    def trip_card(self, trip):
        kind = trip["kind"]
        kbg, kfg = kind_colors(kind)
        card = Card(bg="surface", padding=dp(13), spacing=dp(6))

        row1 = hbox(height=dp(25), spacing=dp(6))
        row1.add_widget(label(
            fa.money(trip["price"]), 13.5, "primary", bold=True, height=dp(25),
            halign="left", size_hint_x=0.4, shorten=True,
        ))
        row1.add_widget(label(
            f"{trip['origin']} به {trip['destination']}", 14.5, "text", bold=True,
            height=dp(25), halign="right", size_hint_x=0.6, shorten=True,
        ))

        row2 = hbox(height=dp(26), spacing=dp(6))
        row2.add_widget(Badge(KIND_LABELS[kind], kbg, kfg))
        row2.add_widget(label(
            f"{jalali.format_short(trip['jdate'])} • ساعت {trip['time']}",
            12, "text", height=dp(26), halign="right", size_hint_x=1, shorten=True,
        ))

        row3 = hbox(height=dp(20), spacing=dp(6))
        row3.add_widget(label(
            f"{fa.num(trip['sold'])} از {fa.num(trip['capacity'])} صندلی فروش‌رفته",
            11.5, "muted", height=dp(20), halign="left", size_hint_x=0.52, shorten=True,
        ))
        company = trip["company"] + (f" • {trip['vehicle']}" if trip["vehicle"] else "")
        row3.add_widget(label(
            company, 11.5, "muted", height=dp(20),
            halign="right", size_hint_x=0.48, shorten=True,
        ))

        row4 = hbox(height=dp(36), spacing=dp(6))
        del_btn = RButton(
            "حذف", bg="danger_soft", fg="danger", font_size=sp(11.5), radius=dp(10),
            size_hint=(None, None), size=(dp(64), dp(34)),
        )
        edit_btn = RButton(
            "ویرایش", bg="primary_soft", fg="primary", font_size=sp(11.5), radius=dp(10),
            size_hint=(None, None), size=(dp(64), dp(34)),
        )
        del_btn.bind(on_release=lambda *a, t=trip: self.confirm_delete(t))
        edit_btn.bind(on_release=lambda *a, t=trip: self.app.open_trip_form(t["id"]))
        row4.add_widget(del_btn)
        row4.add_widget(edit_btn)
        row4.add_widget(Widget())

        card.add_widget(row1)
        card.add_widget(row2)
        card.add_widget(row3)
        card.add_widget(row4)
        return card

    def confirm_delete(self, trip):
        if trip["sold"] > 0:
            self.app.toast("این سفر بلیت فروخته‌شده دارد و قابل حذف نیست")
            return
        confirm_popup(
            "حذف سفر",
            f"آیا از حذف سفر {trip['origin']} به {trip['destination']} در "
            f"{jalali.format_short(trip['jdate'])} مطمئن هستید؟",
            "بله، حذف کن",
            lambda: self._delete(trip["id"]),
            danger=True,
        )

    def _delete(self, trip_id):
        try:
            self.db.delete_trip(trip_id)
            self.app.toast("سفر حذف شد")
        except TripHasTicketsError:
            self.app.toast("این سفر بلیت فروخته‌شده دارد و قابل حذف نیست")
        except Exception:
            self.app.toast("خطا در حذف سفر")
        self.build_ui()


class TripFormScreen(BaseScreen):
    def __init__(self, **kw):
        super().__init__(**kw)
        self.trip = None
        self.kind = "bus"

    def on_pre_enter(self, *args):
        trip_id = self.app.editing_trip_id
        self.trip = self.db.get_trip(trip_id) if trip_id else None
        self.build_ui()

    @staticmethod
    def _day_options(jy, jm):
        try:
            count = jalali.month_len(int(jy), int(jm))
        except Exception:
            count = 31
        return [(d, str(d)) for d in range(1, count + 1)]

    def build_ui(self):
        self.clear_widgets()
        trip = self.trip
        editing = trip is not None
        self.kind = trip["kind"] if editing else "bus"
        today = jalali.today_str()
        jdate = trip["jdate"] if editing else today
        jy, jm, jd = jalali.parse(jdate)
        today_jy = jalali.parse(today)[0]
        time = trip["time"] if editing else "08:00"
        hh, mm = (int(x) for x in time.split(":"))
        mm = (mm // 5) * 5

        self.add_widget(page_header(
            "ویرایش سفر" if editing else "سفر جدید",
            subtitle="اطلاعات سفر را کامل کنید",
            on_back=lambda *a: self.app.goto("trips"),
        ))
        sv, col = scroll_column(spacing=dp(11))

        seg = hbox(spacing=dp(8), height=dp(42))
        self.bus_chip = RButton("اتوبوس", height=dp(42), radius=dp(13), font_size=sp(13.5))
        self.train_chip = RButton("قطار", height=dp(42), radius=dp(13), font_size=sp(13.5))
        self.bus_chip.bind(on_release=lambda *a: self.set_kind("bus"))
        self.train_chip.bind(on_release=lambda *a: self.set_kind("train"))
        seg.add_widget(self.train_chip)
        seg.add_widget(self.bus_chip)
        col.add_widget(form_field("نوع وسیله", seg))

        cities = [(c, c) for c in CITIES]
        self.origin_sel = SelectField(
            cities, value=trip["origin"] if editing else "تهران",
            title="انتخاب مبدا", height=dp(48),
        )
        self.dest_sel = SelectField(
            cities, value=trip["destination"] if editing else "مشهد",
            title="انتخاب مقصد", height=dp(48),
        )
        col.add_widget(form_field("مبدا", self.origin_sel))
        col.add_widget(form_field("مقصد", self.dest_sel))

        years = [(y, str(y)) for y in sorted({today_jy, today_jy + 1, jy})]
        months = [(m, jalali.PERSIAN_MONTHS[m - 1]) for m in range(1, 13)]
        self.day_sel = SelectField(
            self._day_options(jy, jm), value=str(jd), title="روز", height=dp(48),
        )
        self.month_sel = SelectField(
            months, value=str(jm), title="ماه", height=dp(48), on_select=self._on_ym_change,
        )
        self.year_sel = SelectField(
            years, value=str(jy), title="سال", height=dp(48), on_select=self._on_ym_change,
        )
        date_row = hbox(spacing=dp(6), height=dp(48))
        date_row.add_widget(self.year_sel)
        date_row.add_widget(self.month_sel)
        date_row.add_widget(self.day_sel)
        col.add_widget(form_field("تاریخ سفر", date_row))

        hours = [(h, f"{h:02d}") for h in range(24)]
        minutes = [(m, f"{m:02d}") for m in range(0, 60, 5)]
        self.hour_sel = SelectField(hours, value=str(hh), title="ساعت", height=dp(48))
        self.minute_sel = SelectField(minutes, value=str(mm), title="دقیقه", height=dp(48))
        time_row = hbox(spacing=dp(8), height=dp(48))
        time_row.add_widget(self.minute_sel)
        time_row.add_widget(self.hour_sel)
        col.add_widget(form_field("ساعت حرکت", time_row))

        self.company_in = RTextInput(hint="مثلا ایران‌پیما", text=trip["company"] if editing else "")
        self.vehicle_in = RTextInput(
            hint="مثلا VIP 2+1" if self.kind == "bus" else "مثلا کوپه ۴ تخته",
            text=trip["vehicle"] if editing else "",
        )
        self.price_in = RTextInput(
            hint="مثلا 950000", input_filter="int",
            text=str(trip["price"]) if editing else "",
        )
        default_capacity = "30" if self.kind == "bus" else "32"
        self.capacity_in = RTextInput(
            hint="بین ۴ تا ۶۰", input_filter="int",
            text=str(trip["capacity"]) if editing else default_capacity,
        )
        col.add_widget(form_field("شرکت حمل‌ونقل", self.company_in))
        col.add_widget(form_field("نوع وسیله (اختیاری)", self.vehicle_in))
        price_cap = hbox(spacing=dp(8), height=dp(72))
        price_cap.add_widget(form_field("ظرفیت (صندلی)", self.capacity_in))
        price_cap.add_widget(form_field("قیمت (تومان)", self.price_in))
        col.add_widget(price_cap)

        save = RButton(
            "ذخیره سفر", bg="primary", fg="white",
            height=dp(52), radius=dp(16), font_size=sp(15.5),
        )
        save.bind(on_release=lambda *a: self._save())
        col.add_widget(save)
        col.add_widget(vspacer(dp(8)))
        self.add_widget(sv)
        self._sync_kind_chips()

    # ------------------------------------------------------------------ helpers
    def _sync_kind_chips(self):
        for kind, chip in (("bus", self.bus_chip), ("train", self.train_chip)):
            active = kind == self.kind
            if active:
                chip.set_style("bus" if kind == "bus" else "train", "white")
            else:
                chip.set_style("surface", "muted")

    def set_kind(self, kind):
        if kind == self.kind:
            return
        self.kind = kind
        self._sync_kind_chips()
        if hasattr(self, "vehicle_in"):
            self.vehicle_in.hint_text = fa.shape(
                "مثلا VIP 2+1" if kind == "bus" else "مثلا کوپه ۴ تخته"
            )
        if hasattr(self, "capacity_in") and not self.capacity_in.text.strip():
            self.capacity_in.text = "30" if kind == "bus" else "32"

    def _on_ym_change(self, *args):
        try:
            jy = int(self.year_sel.value)
            jm = int(self.month_sel.value)
        except Exception:
            return
        count = jalali.month_len(jy, jm)
        try:
            cur = int(self.day_sel.value)
        except Exception:
            cur = 1
        cur = max(1, min(cur, count))
        self.day_sel.set_options(self._day_options(jy, jm), str(cur))

    def _save(self):
        try:
            jy = int(self.year_sel.value)
            jm = int(self.month_sel.value)
            jd = int(self.day_sel.value)
            if not jalali.valid(jy, jm, jd):
                raise ValueError
            jdate = f"{jy:04d}-{jm:02d}-{jd:02d}"
        except Exception:
            self.app.toast("تاریخ نامعتبر است")
            return
        try:
            hour = int(self.hour_sel.value)
            minute = int(self.minute_sel.value)
        except Exception:
            self.app.toast("ساعت نامعتبر است")
            return
        time = f"{hour:02d}:{minute:02d}"
        args = (
            self.kind,
            self.origin_sel.value,
            self.dest_sel.value,
            jdate,
            time,
            self.company_in.text,
            self.price_in.text.strip(),
            self.capacity_in.text.strip(),
            self.vehicle_in.text,
        )
        try:
            if self.trip:
                self.db.update_trip(self.trip["id"], *args)
                self.app.toast("سفر ویرایش شد")
            else:
                self.db.add_trip(*args)
                self.app.toast("سفر جدید ثبت شد")
        except ValidationError as exc:
            self.app.toast(str(exc))
            return
        except Exception:
            self.app.toast("خطا در ذخیره سفر")
            return
        self.app.goto("trips")

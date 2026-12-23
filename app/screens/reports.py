from kivy.graphics import Color, RoundedRectangle
from kivy.metrics import dp
from kivy.uix.gridlayout import GridLayout
from kivy.uix.widget import Widget

from .. import fa, jalali
from ..db import KIND_LABELS
from ..widgets import C, Card, hbox, label, page_header, scroll_column, vspacer
from .base import BaseScreen
from .common import empty_state, stat_card, ticket_card


class RatioBar(Widget):
    def __init__(self, ratio=0.0, fill="primary", **kw):
        kw.setdefault("size_hint_y", None)
        kw.setdefault("height", dp(8))
        super().__init__(**kw)
        self.ratio = max(0.0, min(1.0, float(ratio)))
        self.fill = C(fill)
        with self.canvas:
            self._bc = Color(*C("surface2"))
            self._br = RoundedRectangle(pos=self.pos, size=self.size, radius=[dp(4)] * 4)
            self._fc = Color(*self.fill)
            self._fr = RoundedRectangle(pos=self.pos, size=(0, self.height), radius=[dp(4)] * 4)
        self.bind(pos=self._sync, size=self._sync)
        self._sync()

    def _sync(self, *args):
        self._br.pos = self.pos
        self._br.size = self.size
        w = self.width * self.ratio
        self._fr.pos = (self.x + self.width - w, self.y)
        self._fr.size = (w, self.height)
        r = min(dp(4), w / 2.0, self.height / 2.0) if w > 0 else 0
        self._fr.radius = [r] * 4


class ReportsScreen(BaseScreen):
    def on_pre_enter(self, *args):
        self.build_ui()

    def build_ui(self):
        self.clear_widgets()
        today = jalali.today_str()
        self.add_widget(page_header("گزارش فروش", subtitle=jalali.format_full(today)))
        sv, col = scroll_column()
        st = self.db.stats()

        grid = GridLayout(cols=2, spacing=dp(10), size_hint_y=None)
        grid.bind(minimum_height=grid.setter("height"))
        grid.add_widget(stat_card("بلیت‌های فعال", fa.num(st["total_count"]), "بلیت", "accent"))
        grid.add_widget(stat_card("فروش کل", fa.num(st["total_revenue"]), "تومان", "primary"))
        grid.add_widget(stat_card("بلیت‌های امروز", fa.num(st["today_count"]), "بلیت", "warning"))
        grid.add_widget(stat_card("فروش امروز", fa.num(st["today_revenue"]), "تومان", "success"))
        col.add_widget(grid)

        col.add_widget(label("تفکیک بر اساس وسیله", 14, "text", bold=True, height=dp(24)))
        card = Card(bg="surface", padding=dp(14), spacing=dp(9))
        by_kind = st["by_kind"]
        total_revenue = st["total_revenue"]
        for kind, fill in (("bus", "bus"), ("train", "train")):
            info = by_kind[kind]
            row = hbox(height=dp(24), spacing=dp(6))
            row.add_widget(label(
                fa.money(info["revenue"]), 12.5, "text", bold=True, height=dp(24),
                size_hint_x=0.5, halign="left", shorten=True,
            ))
            row.add_widget(label(
                f"{KIND_LABELS[kind]} • {fa.num(info['count'])} بلیت", 12.5, "text",
                height=dp(24), size_hint_x=0.5, halign="right", shorten=True,
            ))
            card.add_widget(row)
            ratio = (info["revenue"] / total_revenue) if total_revenue else 0.0
            card.add_widget(RatioBar(ratio=ratio, fill=fill))
        col.add_widget(card)

        canceled = Card(bg="surface", padding=dp(13), spacing=dp(4))
        row = hbox(height=dp(24), spacing=dp(6))
        row.add_widget(label(
            f"{fa.num(st['canceled_count'])} بلیت", 13, "danger", bold=True,
            height=dp(24), size_hint_x=0.4, halign="left",
        ))
        row.add_widget(label(
            "بلیت‌های لغوشده", 12.5, "text", height=dp(24),
            size_hint_x=0.6, halign="right",
        ))
        canceled.add_widget(row)
        col.add_widget(canceled)

        col.add_widget(label("آخرین فروش‌ها", 14, "text", bold=True, height=dp(24)))
        recent = self.db.list_tickets(limit=5)
        if not recent:
            col.add_widget(empty_state("هنوز فروشی ثبت نشده است", "بلیت‌های فروخته‌شده اینجا نمایش داده می‌شوند."))
        else:
            for ticket in recent:
                col.add_widget(ticket_card(ticket))
        col.add_widget(vspacer(dp(8)))
        self.add_widget(sv)

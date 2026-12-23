from kivy.metrics import dp, sp

from .. import fa, jalali
from ..widgets import RButton, hbox, label, page_header, scroll_column, vspacer
from .base import BaseScreen
from .common import empty_state, stat_card, ticket_card


class DashboardScreen(BaseScreen):
    def on_pre_enter(self, *args):
        self.build_ui()

    def build_ui(self):
        self.clear_widgets()
        today = jalali.today_str()
        self.add_widget(page_header("بلیت‌فروش", subtitle=jalali.format_full(today)))

        sv, col = scroll_column()
        st = self.db.stats()

        from kivy.uix.gridlayout import GridLayout
        grid = GridLayout(cols=2, spacing=dp(10), size_hint_y=None)
        grid.bind(minimum_height=grid.setter("height"))
        grid.add_widget(stat_card("بلیت‌های امروز", fa.num(st["today_count"]), "بلیت", "accent"))
        grid.add_widget(stat_card("فروش امروز", fa.num(st["today_revenue"]), "تومان", "primary"))
        grid.add_widget(stat_card("بلیت‌های فعال", fa.num(st["total_count"]), "بلیت", "warning"))
        grid.add_widget(stat_card("فروش کل", fa.num(st["total_revenue"]), "تومان", "success"))
        col.add_widget(grid)

        col.add_widget(label("فروش سریع", 14.5, "text", bold=True, height=dp(24)))
        actions = hbox(spacing=dp(10), height=dp(76))
        bus_btn = RButton(
            "خرید بلیت\nاتوبوس", bg="bus", fg="white", radius=dp(16),
            font_size=sp(14), size_hint_y=1,
        )
        train_btn = RButton(
            "خرید بلیت\nقطار", bg="train", fg="white", radius=dp(16),
            font_size=sp(14), size_hint_y=1,
        )
        bus_btn.bind(on_release=lambda *a: self.app.open_search("bus"))
        train_btn.bind(on_release=lambda *a: self.app.open_search("train"))
        actions.add_widget(train_btn)
        actions.add_widget(bus_btn)
        col.add_widget(actions)

        recent = self.db.list_tickets(limit=3)
        head = hbox(height=dp(30), spacing=dp(6))
        view_all = RButton(
            "مشاهده همه", bg="primary_soft", fg="primary", font_size=sp(11.5),
            radius=dp(10), size_hint=(None, None), size=(dp(92), dp(30)),
        )
        view_all.bind(on_release=lambda *a: self.app.goto("tickets"))
        head.add_widget(view_all)
        head.add_widget(label("آخرین فروش‌ها", 14.5, "text", bold=True, height=dp(30), size_hint_x=1))
        col.add_widget(head)

        if recent:
            for ticket in recent:
                col.add_widget(ticket_card(ticket))
        else:
            col.add_widget(empty_state(
                "هنوز بلیتی فروخته نشده است",
                "از بخش «فروش سریع» اولین بلیت را صادر کنید.",
            ))

        col.add_widget(vspacer(dp(8)))
        self.add_widget(sv)

from kivy.metrics import dp, sp

from ..widgets import (
    RButton,
    confirm_popup,
    hbox,
    page_header,
    scroll_column,
    vspacer,
)
from .base import BaseScreen
from .common import empty_state, ticket_card


class TicketsScreen(BaseScreen):
    def __init__(self, **kw):
        super().__init__(**kw)
        self.filter = "all"

    def on_pre_enter(self, *args):
        self.build_ui()

    def build_ui(self):
        self.clear_widgets()
        status = None if self.filter == "all" else self.filter
        tickets = self.db.list_tickets(status=status, limit=300)
        self.add_widget(page_header("بلیت‌های فروخته‌شده", subtitle="مشاهده و لغو بلیت‌ها"))

        sv, col = scroll_column()
        seg = hbox(spacing=dp(8), height=dp(38))
        items = [("all", "همه"), ("sold", "فعال"), ("canceled", "لغوشده")]
        for key, text in reversed(items):
            active = self.filter == key
            chip = RButton(
                text, height=dp(38), radius=dp(12), font_size=sp(12.5),
                bg="primary" if active else "surface",
                fg="white" if active else "muted",
            )
            chip.bind(on_release=lambda *a, k=key: self.set_filter(k))
            seg.add_widget(chip)
        col.add_widget(seg)

        if not tickets:
            if self.filter == "all":
                msg = "هنوز بلیتی فروخته نشده است"
            elif self.filter == "sold":
                msg = "بلیت فعالی وجود ندارد"
            else:
                msg = "بلیت لغوشده‌ای وجود ندارد"
            col.add_widget(empty_state(msg, "برای صدور بلیت به بخش «خرید» بروید."))
        else:
            for ticket in tickets:
                col.add_widget(ticket_card(ticket, on_cancel=self.confirm_cancel))

        col.add_widget(vspacer(dp(8)))
        self.add_widget(sv)

    def set_filter(self, key):
        if key != self.filter:
            self.filter = key
            self.build_ui()

    def confirm_cancel(self, ticket):
        confirm_popup(
            "لغو بلیت",
            f"آیا از لغو بلیت «{ticket['passenger']}» برای صندلی {ticket['seat']} مطمئن هستید؟",
            "بله، لغو کن",
            lambda: self._cancel(ticket["id"]),
            danger=True,
        )

    def _cancel(self, ticket_id):
        if self.db.cancel_ticket(ticket_id):
            self.app.toast("بلیت با موفقیت لغو شد")
        else:
            self.app.toast("این بلیت قابل لغو نیست")
        self.build_ui()

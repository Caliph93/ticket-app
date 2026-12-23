from kivy.metrics import dp, sp

from .. import fa, jalali
from ..db import KIND_LABELS
from ..widgets import (
    Badge,
    Card,
    RButton,
    _line_count,
    hbox,
    label,
)


def kind_colors(kind):
    if kind == "bus":
        return "bus_soft", "bus"
    return "train_soft", "train"


def stat_card(title, value, unit, color="primary"):
    card = Card(bg="surface", padding=dp(12), spacing=dp(3), auto=False)
    card.size_hint = (1, None)
    card.height = dp(92)
    card.add_widget(label(title, 11.5, "muted", height=dp(18), shorten=True))
    card.add_widget(label(value, 16.5, color, bold=True, height=dp(28), shorten=True))
    card.add_widget(label(unit, 10.5, "muted", height=dp(16)))
    return card


def empty_state(title, subtitle=""):
    card = Card(bg="surface", padding=dp(18), spacing=dp(6))
    card.add_widget(label(title, 14, "text", bold=True, height=dp(26), halign="center", shorten=True))
    if subtitle:
        lines = _line_count(subtitle, 38)
        card.add_widget(label(subtitle, 12, "muted", height=dp(22) * lines, halign="center"))
    return card


def ticket_card(ticket, on_cancel=None):
    kind = ticket["kind"]
    kbg, kfg = kind_colors(kind)
    card = Card(bg="surface", padding=dp(13), spacing=dp(5))

    row1 = hbox(height=dp(24), spacing=dp(6))
    row1.add_widget(label(
        fa.money(ticket["price"]), 13.5, "primary", bold=True, height=dp(24),
        halign="left", size_hint_x=0.42, shorten=True,
    ))
    row1.add_widget(label(
        ticket["passenger"], 14, "text", bold=True, height=dp(24),
        halign="right", size_hint_x=0.58, shorten=True,
    ))

    row2 = hbox(height=dp(21), spacing=dp(6))
    row2.add_widget(label(
        f"صندلی {ticket['seat']}", 12, "muted", height=dp(21),
        halign="left", size_hint_x=0.32, shorten=True,
    ))
    row2.add_widget(label(
        f"{ticket['origin']} به {ticket['destination']}", 12.5, "text",
        height=dp(21), halign="right", size_hint_x=0.68, shorten=True,
    ))

    row3 = hbox(height=dp(26), spacing=dp(6))
    row3.add_widget(Badge(KIND_LABELS[kind], kbg, kfg))
    row3.add_widget(label(
        f"{jalali.format_short(ticket['jdate'])} • ساعت {ticket['time']}",
        11.5, "muted", height=dp(26), halign="right", size_hint_x=1, shorten=True,
    ))

    card.add_widget(row1)
    card.add_widget(row2)
    card.add_widget(row3)

    canceled = ticket["status"] == "canceled"
    if canceled or on_cancel is not None:
        row4 = hbox(height=dp(34), spacing=dp(6))
        if on_cancel is not None and not canceled:
            btn = RButton(
                "لغو بلیت", bg="danger_soft", fg="danger", font_size=sp(11.5),
                radius=dp(10), size_hint=(None, None), size=(dp(80), dp(32)),
            )
            btn.bind(on_release=lambda *a, t=ticket: on_cancel(t))
            row4.add_widget(btn)
        if canceled:
            row4.add_widget(Badge("لغوشده", "danger_soft", "danger"))
        row4.add_widget(label(
            f"کد {ticket['code']}", 11, "muted", height=dp(34),
            halign="right", size_hint_x=1, shorten=True,
        ))
        card.add_widget(row4)

    return card

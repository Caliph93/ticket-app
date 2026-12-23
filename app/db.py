"""SQLite storage for trips, tickets and reports."""

import os
import random
import sqlite3
import string
from datetime import datetime

from . import jalali

KINDS = ("bus", "train")
KIND_LABELS = {"bus": "اتوبوس", "train": "قطار"}

CITIES = [
    "تهران", "مشهد", "اصفهان", "شیراز", "تبریز", "اهواز", "قم", "کرمان",
    "رشت", "زاهدان", "بندرعباس", "یزد", "کرمانشاه", "ارومیه", "ساری", "گرگان",
]


class ValidationError(Exception):
    pass


class SeatTakenError(Exception):
    pass


class TripHasTicketsError(Exception):
    pass


SCHEMA = """
CREATE TABLE IF NOT EXISTS meta (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS trips (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    kind TEXT NOT NULL,
    origin TEXT NOT NULL,
    destination TEXT NOT NULL,
    jdate TEXT NOT NULL,
    time TEXT NOT NULL,
    company TEXT NOT NULL,
    vehicle TEXT NOT NULL DEFAULT '',
    price INTEGER NOT NULL,
    capacity INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS tickets (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    trip_id INTEGER NOT NULL REFERENCES trips(id) ON DELETE CASCADE,
    seat INTEGER NOT NULL,
    passenger TEXT NOT NULL,
    phone TEXT NOT NULL DEFAULT '',
    price INTEGER NOT NULL,
    sold_at TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'sold',
    code TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_tickets_trip ON tickets(trip_id);
CREATE UNIQUE INDEX IF NOT EXISTS idx_active_seat
    ON tickets(trip_id, seat) WHERE status = 'sold';
"""

_TRIP_SELECT = """
SELECT t.*,
       (SELECT COUNT(*) FROM tickets k
         WHERE k.trip_id = t.id AND k.status = 'sold') AS sold
FROM trips t
"""


class Database:
    def __init__(self, path=":memory:"):
        self.path = path
        if path and path != ":memory:" and not str(path).startswith("file:"):
            folder = os.path.dirname(os.path.abspath(path))
            if folder:
                os.makedirs(folder, exist_ok=True)
        self.conn = sqlite3.connect(path)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA foreign_keys = ON")
        with self.conn:
            self.conn.executescript(SCHEMA)
        self._seed()

    # ------------------------------------------------------------------ seeding
    def _seed(self):
        flag = self.conn.execute("SELECT value FROM meta WHERE key = 'seeded'").fetchone()
        if flag:
            return
        count = self.conn.execute("SELECT COUNT(*) AS c FROM trips").fetchone()["c"]
        if count == 0:
            today = jalali.today_str()
            d0 = today
            d1 = jalali.add_days(today, 1)
            d2 = jalali.add_days(today, 2)
            demo = [
                ("bus", "تهران", "مشهد", d0, "08:00", "ایران‌پیما", "VIP 2+1", 950000, 30),
                ("bus", "تهران", "اصفهان", d0, "09:30", "الوند", "VIP 2+2", 520000, 30),
                ("bus", "تهران", "شیراز", d0, "20:30", "سامان سفر", "VIP 2+2", 780000, 30),
                ("bus", "تهران", "تبریز", d1, "22:00", "پیک سعادت", "VIP 2+1", 720000, 30),
                ("bus", "اصفهان", "شیراز", d1, "09:00", "همسفر", "VIP 2+2", 380000, 30),
                ("bus", "مشهد", "تهران", d1, "22:30", "ایران‌پیما", "VIP 2+1", 950000, 30),
                ("bus", "تهران", "مشهد", d2, "21:00", "تندیس", "VIP 2+2", 900000, 30),
                ("train", "تهران", "مشهد", d0, "14:30", "رجا", "کوپه ۴ تخته", 1250000, 32),
                ("train", "تهران", "اصفهان", d0, "16:00", "رجا", "کوپه ۴ تخته", 720000, 32),
                ("train", "تهران", "شیراز", d0, "17:30", "رجا", "کوپه ۴ تخته", 1150000, 32),
                ("train", "تهران", "تبریز", d1, "18:00", "رجا", "کوپه ۴ تخته", 900000, 32),
                ("train", "مشهد", "تهران", d2, "15:00", "رجا", "کوپه ۴ تخته", 1250000, 32),
            ]
            with self.conn:
                self.conn.executemany(
                    "INSERT INTO trips (kind, origin, destination, jdate, time, company,"
                    " vehicle, price, capacity) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    demo,
                )
        with self.conn:
            self.conn.execute("INSERT OR REPLACE INTO meta (key, value) VALUES ('seeded', '1')")

    # ------------------------------------------------------------------ helpers
    @staticmethod
    def _with_remaining(row):
        data = dict(row)
        data["remaining"] = max(0, data["capacity"] - data["sold"])
        return data

    @staticmethod
    def _validate_trip(kind, origin, destination, jdate, time, company, price, capacity, vehicle):
        kind = (kind or "").strip()
        if kind not in KINDS:
            raise ValidationError("نوع سفر نامعتبر است")
        origin = (origin or "").strip()
        destination = (destination or "").strip()
        if not origin or not destination:
            raise ValidationError("مبدا و مقصد را وارد کنید")
        if origin == destination:
            raise ValidationError("مبدا و مقصد نباید یکسان باشند")
        if not jalali.valid_str(jdate):
            raise ValidationError("تاریخ نامعتبر است")
        try:
            parts = [int(x) for x in str(time).strip().split(":")]
            if len(parts) != 2:
                raise ValueError
            hh, mm = parts
            if not (0 <= hh <= 23 and 0 <= mm <= 59):
                raise ValueError
            time = f"{hh:02d}:{mm:02d}"
        except Exception:
            raise ValidationError("ساعت نامعتبر است")
        company = (company or "").strip()
        if not company:
            raise ValidationError("نام شرکت حمل‌ونقل را وارد کنید")
        vehicle = (vehicle or "").strip()
        try:
            price = int(str(price).strip())
        except Exception:
            raise ValidationError("قیمت نامعتبر است")
        if price <= 0:
            raise ValidationError("قیمت باید بیشتر از صفر باشد")
        try:
            capacity = int(str(capacity).strip())
        except Exception:
            raise ValidationError("ظرفیت نامعتبر است")
        if not (4 <= capacity <= 60):
            raise ValidationError("ظرفیت باید بین ۴ تا ۶۰ صندلی باشد")
        return kind, origin, destination, jdate, time, company, vehicle, price, capacity

    def _new_code(self, prefix):
        alphabet = "ABCDEFGHJKLMNPQRSTUVWXYZ"
        while True:
            code = prefix + "".join(random.choices(alphabet, k=7))
            exists = self.conn.execute("SELECT 1 FROM tickets WHERE code = ?", (code,)).fetchone()
            if not exists:
                return code

    # ------------------------------------------------------------------ trips
    def search_trips(self, kind, origin, destination, jdate):
        rows = self.conn.execute(
            _TRIP_SELECT
            + " WHERE t.kind = ? AND t.origin = ? AND t.destination = ? AND t.jdate = ?"
            " ORDER BY t.time, t.price, t.id",
            (kind, origin, destination, jdate),
        ).fetchall()
        return [self._with_remaining(r) for r in rows]

    def list_trips(self):
        rows = self.conn.execute(_TRIP_SELECT + " ORDER BY t.jdate, t.time, t.id").fetchall()
        return [self._with_remaining(r) for r in rows]

    def upcoming_trips(self, limit=5):
        rows = self.conn.execute(
            _TRIP_SELECT + " WHERE t.jdate >= ? ORDER BY t.jdate, t.time LIMIT ?",
            (jalali.today_str(), int(limit)),
        ).fetchall()
        return [self._with_remaining(r) for r in rows]

    def get_trip(self, trip_id):
        row = self.conn.execute(_TRIP_SELECT + " WHERE t.id = ?", (trip_id,)).fetchone()
        return self._with_remaining(row) if row else None

    def add_trip(self, kind, origin, destination, jdate, time, company, price, capacity, vehicle=""):
        values = self._validate_trip(
            kind, origin, destination, jdate, time, company, price, capacity, vehicle
        )
        kind, origin, destination, jdate, time, company, vehicle, price, capacity = values
        with self.conn:
            cur = self.conn.execute(
                "INSERT INTO trips (kind, origin, destination, jdate, time, company,"
                " vehicle, price, capacity) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (kind, origin, destination, jdate, time, company, vehicle, price, capacity),
            )
            return cur.lastrowid

    def update_trip(self, trip_id, kind, origin, destination, jdate, time, company,
                    price, capacity, vehicle=""):
        values = self._validate_trip(
            kind, origin, destination, jdate, time, company, price, capacity, vehicle
        )
        kind, origin, destination, jdate, time, company, vehicle, price, capacity = values
        trip = self.get_trip(trip_id)
        if not trip:
            raise ValidationError("سفر یافت نشد")
        if capacity < trip["sold"]:
            raise ValidationError("ظرفیت نمی‌تواند کمتر از صندلی‌های فروخته‌شده باشد")
        with self.conn:
            self.conn.execute(
                "UPDATE trips SET kind = ?, origin = ?, destination = ?, jdate = ?,"
                " time = ?, company = ?, vehicle = ?, price = ?, capacity = ? WHERE id = ?",
                (kind, origin, destination, jdate, time, company, vehicle, price, capacity, trip_id),
            )
        return True

    def delete_trip(self, trip_id):
        sold = self.conn.execute(
            "SELECT COUNT(*) AS c FROM tickets WHERE trip_id = ? AND status = 'sold'",
            (trip_id,),
        ).fetchone()["c"]
        if sold > 0:
            raise TripHasTicketsError("این سفر بلیت فروخته‌شده دارد و قابل حذف نیست")
        with self.conn:
            self.conn.execute("DELETE FROM trips WHERE id = ?", (trip_id,))
        return True

    # ------------------------------------------------------------------ tickets
    def sold_seats(self, trip_id):
        rows = self.conn.execute(
            "SELECT seat FROM tickets WHERE trip_id = ? AND status = 'sold'", (trip_id,)
        ).fetchall()
        return {r["seat"] for r in rows}

    def sell_tickets(self, trip_id, seats, passengers):
        trip = self.get_trip(trip_id)
        if not trip:
            raise ValidationError("سفر یافت نشد")
        try:
            seats = [int(s) for s in seats]
        except Exception:
            raise ValidationError("شماره صندلی نامعتبر است")
        if not seats:
            raise ValidationError("هیچ صندلی انتخاب نشده است")
        if len(set(seats)) != len(seats):
            raise ValidationError("صندلی تکراری انتخاب شده است")
        if len(passengers) != len(seats):
            raise ValidationError("اطلاعات مسافران کامل نیست")
        for seat in seats:
            if not (1 <= seat <= trip["capacity"]):
                raise ValidationError(f"صندلی {seat} برای این سفر تعریف نشده است")
        sold_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        prefix = "B" if trip["kind"] == "bus" else "T"
        created = []
        try:
            with self.conn:
                for seat, passenger in zip(seats, passengers):
                    name = (passenger.get("name") or "").strip()
                    phone = (passenger.get("phone") or "").strip()
                    if not name:
                        raise ValidationError("نام مسافر الزامی است")
                    code = self._new_code(prefix)
                    cur = self.conn.execute(
                        "INSERT INTO tickets (trip_id, seat, passenger, phone, price,"
                        " sold_at, status, code) VALUES (?, ?, ?, ?, ?, ?, 'sold', ?)",
                        (trip_id, seat, name, phone, trip["price"], sold_at, code),
                    )
                    created.append({
                        "id": cur.lastrowid,
                        "trip_id": trip_id,
                        "seat": seat,
                        "passenger": name,
                        "phone": phone,
                        "price": trip["price"],
                        "sold_at": sold_at,
                        "status": "sold",
                        "code": code,
                        "kind": trip["kind"],
                        "origin": trip["origin"],
                        "destination": trip["destination"],
                        "jdate": trip["jdate"],
                        "time": trip["time"],
                        "company": trip["company"],
                    })
        except sqlite3.IntegrityError:
            raise SeatTakenError("یکی از صندلی‌های انتخابی هم‌اکنون فروخته شد")
        return created

    def cancel_ticket(self, ticket_id):
        with self.conn:
            cur = self.conn.execute(
                "UPDATE tickets SET status = 'canceled' WHERE id = ? AND status = 'sold'",
                (ticket_id,),
            )
        return cur.rowcount > 0

    def get_ticket(self, ticket_id):
        row = self.conn.execute(
            "SELECT k.*, t.kind, t.origin, t.destination, t.jdate, t.time, t.company"
            " FROM tickets k JOIN trips t ON t.id = k.trip_id WHERE k.id = ?",
            (ticket_id,),
        ).fetchone()
        return dict(row) if row else None

    def list_tickets(self, status=None, limit=None):
        sql = (
            "SELECT k.*, t.kind, t.origin, t.destination, t.jdate, t.time, t.company"
            " FROM tickets k JOIN trips t ON t.id = k.trip_id"
        )
        params = []
        if status:
            sql += " WHERE k.status = ?"
            params.append(status)
        sql += " ORDER BY k.id DESC"
        if limit:
            sql += " LIMIT ?"
            params.append(int(limit))
        return [dict(r) for r in self.conn.execute(sql, params).fetchall()]

    # ------------------------------------------------------------------ reports
    def stats(self):
        today = datetime.now().strftime("%Y-%m-%d")
        sold = self.conn.execute(
            "SELECT COUNT(*) AS c, COALESCE(SUM(price), 0) AS s FROM tickets WHERE status = 'sold'"
        ).fetchone()
        canceled = self.conn.execute(
            "SELECT COUNT(*) AS c FROM tickets WHERE status = 'canceled'"
        ).fetchone()
        today_row = self.conn.execute(
            "SELECT COUNT(*) AS c, COALESCE(SUM(price), 0) AS s FROM tickets"
            " WHERE status = 'sold' AND sold_at LIKE ?",
            (today + "%",),
        ).fetchone()
        by_kind = {}
        for kind in KINDS:
            row = self.conn.execute(
                "SELECT COUNT(*) AS c, COALESCE(SUM(k.price), 0) AS s"
                " FROM tickets k JOIN trips t ON t.id = k.trip_id"
                " WHERE k.status = 'sold' AND t.kind = ?",
                (kind,),
            ).fetchone()
            by_kind[kind] = {"count": row["c"], "revenue": row["s"]}
        trip_count = self.conn.execute("SELECT COUNT(*) AS c FROM trips").fetchone()["c"]
        return {
            "total_count": sold["c"],
            "total_revenue": sold["s"],
            "canceled_count": canceled["c"],
            "today_count": today_row["c"],
            "today_revenue": today_row["s"],
            "by_kind": by_kind,
            "trip_count": trip_count,
        }

    def close(self):
        try:
            self.conn.close()
        except Exception:
            pass

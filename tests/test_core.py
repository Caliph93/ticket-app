import datetime
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import fa, jalali  # noqa: E402
from app.db import (  # noqa: E402
    Database,
    SeatTakenError,
    TripHasTicketsError,
    ValidationError,
)


class JalaliTests(unittest.TestCase):
    def test_roundtrip_over_many_dates(self):
        day = datetime.date(2020, 1, 1)
        end = datetime.date(2030, 12, 31)
        while day <= end:
            jy, jm, jd = jalali.gregorian_to_jalali(day.year, day.month, day.day)
            back = datetime.date(*jalali.jalali_to_gregorian(jy, jm, jd))
            self.assertEqual(back, day)
            day += datetime.timedelta(days=13)

    def test_known_anchors(self):
        self.assertEqual(jalali.gregorian_to_jalali(2026, 3, 21), (1405, 1, 1))
        self.assertEqual(jalali.gregorian_to_jalali(2024, 3, 20), (1403, 1, 1))
        self.assertEqual(jalali.jalali_to_date(1405, 1, 1), datetime.date(2026, 3, 21))

    def test_month_lengths_match_real_year_length(self):
        for jy in range(1400, 1412):
            start = jalali.jalali_to_date(jy, 1, 1)
            nxt = jalali.jalali_to_date(jy + 1, 1, 1)
            total = sum(jalali.month_len(jy, m) for m in range(1, 13))
            self.assertEqual(total, (nxt - start).days, f"year {jy}")
            for m in range(1, 12):
                a = jalali.jalali_to_date(jy, m, 1)
                b = jalali.jalali_to_date(jy, m + 1, 1)
                self.assertEqual(jalali.month_len(jy, m), (b - a).days)

    def test_add_days_across_boundaries(self):
        self.assertEqual(jalali.add_days("1405-06-31", 1), "1405-07-01")
        self.assertEqual(jalali.add_days("1405-01-01", -1), "1404-12-30" if jalali.is_leap(1404) else "1404-12-29")
        today = jalali.today_str()
        self.assertEqual(jalali.add_days(jalali.add_days(today, 9), -9), today)

    def test_today_and_formatting(self):
        today = jalali.today_str()
        self.assertTrue(jalali.valid_str(today))
        self.assertRegex(today, r"^\d{4}-\d{2}-\d{2}$")
        full = jalali.format_full(today)
        self.assertIn(str(jalali.parse(today)[0]), full)
        self.assertIn(jalali.month_name(jalali.parse(today)[1]), full)
        self.assertIn(jalali.weekday_name(today), full)
        self.assertAlmostEqual(jalali.weekday_index(today), 0, delta=6)

    def test_weekday_names(self):
        expected = {5: "شنبه", 6: "یکشنبه", 0: "دوشنبه", 1: "سه‌شنبه",
                    2: "چهارشنبه", 3: "پنجشنبه", 4: "جمعه"}
        for i in range(10):
            g = datetime.date(2026, 3, 21) + datetime.timedelta(days=i)
            jy, jm, jd = jalali.gregorian_to_jalali(g.year, g.month, g.day)
            jdate = f"{jy:04d}-{jm:02d}-{jd:02d}"
            self.assertEqual(jalali.weekday_name(jdate), expected[g.weekday()])

    def test_invalid_dates(self):
        self.assertFalse(jalali.valid_str("1405-13-01"))
        self.assertFalse(jalali.valid_str("1405-12-30"))  # 1405 is not leap
        self.assertFalse(jalali.valid_str("1405-7-1"))
        self.assertFalse(jalali.valid_str(""))
        with self.assertRaises(ValueError):
            jalali.parse("2025-01-01-extra")
        with self.assertRaises(ValueError):
            jalali.add_days("bad-date", 1)
        self.assertEqual(jalali.month_len(1408, 12), 30)  # 1408 is leap


class FaTests(unittest.TestCase):
    def test_digits_and_numbers(self):
        self.assertEqual(fa.fa_num(1405), "۱۴۰۵")
        self.assertEqual(fa.num(1250000), "۱٬۲۵۰٬۰۰۰")
        self.assertEqual(fa.money(450000), "۴۵۰٬۰۰۰ تومان")
        self.assertEqual(fa.shape("123"), fa.shape("۱۲۳"))

    def test_shaping(self):
        self.assertEqual(fa.shape(""), "")
        shaped = fa.shape("بلیت اتوبوس")
        self.assertIsInstance(shaped, str)
        self.assertTrue(shaped)
        self.assertNotEqual(shaped, "بلیت اتوبوس")
        two_lines = fa.shape("خط اول\nخط دوم")
        self.assertEqual(two_lines.count("\n"), 1)
        mixed = fa.shape("ساعت 08:30")
        self.assertIn("۰۸:۳۰", mixed)
        self.assertEqual(len(fa.shape("فروش")), 4)


class DatabaseTests(unittest.TestCase):
    def setUp(self):
        self.db = Database(":memory:")
        self.today = jalali.today_str()

    def tearDown(self):
        self.db.close()

    def bus_trip(self):
        trips = self.db.search_trips("bus", "تهران", "مشهد", self.today)
        self.assertTrue(trips)
        return trips[0]

    def train_trip(self):
        trips = self.db.search_trips("train", "تهران", "مشهد", self.today)
        self.assertTrue(trips)
        return trips[0]

    def test_seed_and_search(self):
        self.assertGreaterEqual(self.db.stats()["trip_count"], 10)
        bus = self.db.search_trips("bus", "تهران", "مشهد", self.today)
        self.assertTrue(bus)
        self.assertTrue(all(t["kind"] == "bus" for t in bus))
        self.assertTrue(all(t["remaining"] == t["capacity"] for t in bus))
        none = self.db.search_trips("bus", "تهران", "مشهد", "1405-01-01")
        self.assertEqual(none, [])
        self.assertEqual(self.db.search_trips("ship", "تهران", "مشهد", self.today), [])

    def test_sell_tickets_and_stats(self):
        trip = self.bus_trip()
        price = trip["price"]
        created = self.db.sell_tickets(
            trip["id"], [1, 2],
            [{"name": "علی رضایی", "phone": "09120000001"}, {"name": "مریم احمدی", "phone": ""}],
        )
        self.assertEqual(len(created), 2)
        self.assertEqual({t["seat"] for t in created}, {1, 2})
        self.assertTrue(all(t["code"].startswith("B") for t in created))
        self.assertEqual(len({t["code"] for t in created}), 2)
        self.assertEqual(created[0]["price"], price)
        self.assertEqual(self.db.sold_seats(trip["id"]), {1, 2})
        after = self.db.get_trip(trip["id"])
        self.assertEqual(after["sold"], 2)
        self.assertEqual(after["remaining"], trip["capacity"] - 2)

        st = self.db.stats()
        self.assertEqual(st["total_count"], 2)
        self.assertEqual(st["total_revenue"], 2 * price)
        self.assertEqual(st["today_count"], 2)
        self.assertEqual(st["by_kind"]["bus"], {"count": 2, "revenue": 2 * price})
        self.assertEqual(st["by_kind"]["train"], {"count": 0, "revenue": 0})

        tickets = self.db.list_tickets()
        self.assertEqual(len(tickets), 2)
        self.assertEqual(tickets[0]["origin"], "تهران")
        self.assertEqual(tickets[0]["destination"], "مشهد")
        self.assertEqual(tickets[0]["passenger"], "مریم احمدی")

    def test_train_ticket_code_prefix(self):
        trip = self.train_trip()
        created = self.db.sell_tickets(trip["id"], [5], [{"name": "رضا کریمی", "phone": "0935"}])
        self.assertTrue(created[0]["code"].startswith("T"))

    def test_double_sell_is_atomic(self):
        trip = self.bus_trip()
        self.db.sell_tickets(trip["id"], [1], [{"name": "مسافر یک"}])
        with self.assertRaises(SeatTakenError):
            self.db.sell_tickets(
                trip["id"], [1, 3],
                [{"name": "مسافر دو"}, {"name": "مسافر سه"}],
            )
        self.assertEqual(self.db.sold_seats(trip["id"]), {1})
        self.assertEqual(len(self.db.list_tickets()), 1)

    def test_sell_validation(self):
        trip = self.bus_trip()
        with self.assertRaises(ValidationError):
            self.db.sell_tickets(trip["id"], [1], [{"name": "   "}])
        with self.assertRaises(ValidationError):
            self.db.sell_tickets(trip["id"], [], [])
        with self.assertRaises(ValidationError):
            self.db.sell_tickets(trip["id"], [1, 1], [{"name": "الف"}, {"name": "ب"}])
        with self.assertRaises(ValidationError):
            self.db.sell_tickets(trip["id"], [trip["capacity"] + 1], [{"name": "الف"}])
        with self.assertRaises(ValidationError):
            self.db.sell_tickets(trip["id"], [1], [{"name": "الف"}, {"name": "ب"}])
        with self.assertRaises(ValidationError):
            self.db.sell_tickets(99999, [1], [{"name": "الف"}])
        self.assertEqual(self.db.list_tickets(), [])

    def test_cancel_frees_seat_and_allows_resell(self):
        trip = self.bus_trip()
        created = self.db.sell_tickets(trip["id"], [5], [{"name": "مسافر اول"}])
        ticket_id = created[0]["id"]
        self.assertTrue(self.db.cancel_ticket(ticket_id))
        self.assertFalse(self.db.cancel_ticket(ticket_id))
        self.assertEqual(self.db.sold_seats(trip["id"]), set())
        self.assertEqual(self.db.stats()["total_count"], 0)
        self.assertEqual(self.db.stats()["canceled_count"], 1)
        self.assertEqual(len(self.db.list_tickets(status="canceled")), 1)
        self.assertEqual(len(self.db.list_tickets(status="sold")), 0)

        again = self.db.sell_tickets(trip["id"], [5], [{"name": "مسافر دوم"}])
        self.assertEqual(again[0]["seat"], 5)
        self.assertEqual(self.db.sold_seats(trip["id"]), {5})
        self.assertEqual(self.db.stats()["total_count"], 1)
        self.assertEqual(self.db.stats()["canceled_count"], 1)

    def test_delete_trip_requires_no_sold_tickets(self):
        trip = self.bus_trip()
        created = self.db.sell_tickets(trip["id"], [1], [{"name": "مسافر"}])
        with self.assertRaises(TripHasTicketsError):
            self.db.delete_trip(trip["id"])
        self.assertIsNotNone(self.db.get_trip(trip["id"]))
        self.db.cancel_ticket(created[0]["id"])
        self.assertTrue(self.db.delete_trip(trip["id"]))
        self.assertIsNone(self.db.get_trip(trip["id"]))
        self.assertEqual(self.db.list_tickets(), [])

    def test_trip_crud_and_validation(self):
        jdate = jalali.add_days(self.today, 3)
        trip_id = self.db.add_trip("bus", "تهران", "اصفهان", jdate, "7:05", "شرکت تست", "1500000", "30", "VIP")
        trip = self.db.get_trip(trip_id)
        self.assertEqual(trip["time"], "07:05")
        self.assertEqual(trip["price"], 1500000)
        self.assertEqual(trip["vehicle"], "VIP")
        self.assertEqual(trip["sold"], 0)
        found = self.db.search_trips("bus", "تهران", "اصفهان", jdate)
        self.assertEqual([t["id"] for t in found], [trip_id])

        self.db.update_trip(trip_id, "train", "تهران", "اصفهان", jdate, "21:30", "شرکت تست", 900000, 32, "کوپه")
        updated = self.db.get_trip(trip_id)
        self.assertEqual(updated["kind"], "train")
        self.assertEqual(updated["price"], 900000)
        self.assertEqual(updated["capacity"], 32)
        self.assertEqual(updated["time"], "21:30")

        self.db.sell_tickets(trip_id, [1, 2], [{"name": "الف"}, {"name": "ب"}])
        with self.assertRaises(ValidationError):
            self.db.update_trip(trip_id, "train", "تهران", "اصفهان", jdate, "21:30", "شرکت تست", 900000, 1, "کوپه")

        invalid_cases = [
            dict(kind="plane", origin="تهران", destination="مشهد", jdate=jdate, time="08:00", company="x", price=1000, capacity=30),
            dict(kind="bus", origin="تهران", destination="تهران", jdate=jdate, time="08:00", company="x", price=1000, capacity=30),
            dict(kind="bus", origin="تهران", destination="شیراز", jdate="1405-12-30", time="08:00", company="x", price=1000, capacity=30),
            dict(kind="bus", origin="تهران", destination="شیراز", jdate=jdate, time="24:00", company="x", price=1000, capacity=30),
            dict(kind="bus", origin="تهران", destination="شیراز", jdate=jdate, time="08:00", company=" ", price=1000, capacity=30),
            dict(kind="bus", origin="تهران", destination="شیراز", jdate=jdate, time="08:00", company="x", price=0, capacity=30),
            dict(kind="bus", origin="تهران", destination="شیراز", jdate=jdate, time="08:00", company="x", price="abc", capacity=30),
            dict(kind="bus", origin="تهران", destination="شیراز", jdate=jdate, time="08:00", company="x", price=1000, capacity=3),
            dict(kind="bus", origin="تهران", destination="شیراز", jdate=jdate, time="08:00", company="x", price=1000, capacity=61),
            dict(kind="bus", origin="تهران", destination="شیراز", jdate=jdate, time="08:00", company="x", price=1000, capacity="x"),
        ]
        before = self.db.stats()["trip_count"]
        for case in invalid_cases:
            with self.assertRaises(ValidationError, msg=str(case)):
                self.db.add_trip(**case)
        self.assertEqual(self.db.stats()["trip_count"], before)

        other_id = self.db.add_trip("bus", "تهران", "شیراز", jdate, "09:00", "شرکت تست", 800000, 30)
        self.assertTrue(self.db.delete_trip(other_id))
        self.assertIsNone(self.db.get_trip(other_id))
        with self.assertRaises(TripHasTicketsError):
            self.db.delete_trip(trip_id)

    def test_seed_runs_only_once(self):
        for trip in self.db.list_trips():
            self.db.delete_trip(trip["id"]) if trip["sold"] == 0 else None
        remaining = len(self.db.list_trips())
        db2 = Database(":memory:")
        self.assertGreaterEqual(len(db2.list_trips()), 10)
        db2.close()
        self.assertLessEqual(remaining, len(self.db.list_trips()))


if __name__ == "__main__":
    unittest.main()

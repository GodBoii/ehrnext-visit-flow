import unittest

from ehrnext_flow import Day, VisitError

A, B, C = "DEMO-0001", "DEMO-0002", "DEMO-0003"


class DayTests(unittest.TestCase):
    def setUp(self):
        self.day = Day()
        self.addCleanup(self.day.close)
        self.first = self.day.book(A, "CT-1", 540, 30)

    def test_adjacent_slots_and_separate_rooms(self):
        self.day.book(B, "CT-1", 570, 20)
        self.day.book(C, "CT-2", 540, 30)
        self.assertEqual(len(self.day.history()), 3)

    def test_overlap_in_all_directions(self):
        for start, duration in [(530, 11), (540, 30), (550, 5), (530, 80), (569, 3)]:
            with self.subTest(start=start), self.assertRaises(VisitError):
                self.day.book(B, "CT-1", start, duration)
        self.assertEqual(len(self.day.history()), 1)

    def test_move_failure_preserves_booking(self):
        second = self.day.book(B, "CT-1", 570, 20)
        with self.assertRaisesRegex(VisitError, "reserved"):
            self.day.move(B, 1, "CT-1", 555, 20)
        self.assertEqual(self.day.get(B), second)
        self.assertEqual(len(self.day.history()), 2)

    def test_move_releases_old_slot_and_keeps_history(self):
        self.day.move(A, 1, "CT-2", 570, 30)
        self.day.book(B, "CT-1", 540, 30)
        self.assertEqual(self.day.history()[0].visit, self.first)
        self.assertEqual(self.day.get(A).revision, 2)

    def test_cancel_releases_slot_without_reusing_ticket(self):
        self.day.advance(A, 1, "cancel")
        self.day.book(B, "CT-1", 540, 30)
        with self.assertRaisesRegex(VisitError, "already used"):
            self.day.book(A, "CT-2", 540, 30)

    def test_no_skips_or_duplicate_arrival(self):
        for action in ["start", "finish", "move", "unknown"]:
            with self.assertRaises(VisitError):
                self.day.advance(A, 1, action)
        self.day.advance(A, 1, "arrive")
        with self.assertRaisesRegex(VisitError, "Stale"):
            self.day.advance(A, 1, "arrive")
        self.assertEqual(len(self.day.history()), 2)

    def test_endpoints(self):
        self.day.book(B, "CT-1", 0, 540)
        self.day.book(C, "CT-1", 570, 870)
        self.assertEqual(self.day.get(C).end, 1440)

    def test_bad_values(self):
        for start, minutes in [(True, 1), (-1, 5), (1, 0), (0, 1.1), (1439, 2)]:
            with self.assertRaises(VisitError):
                self.day.book(B, "CT-2", start, minutes)
        with self.assertRaises(VisitError):
            self.day.advance(A, True, "cancel")

    def test_no_double_service_or_reopening(self):
        self.day.book(B, "CT-1", 570, 30)
        for ticket in [A, B]:
            self.day.advance(ticket, 1, "arrive")
        self.day.advance(A, 2, "start")
        with self.assertRaisesRegex(VisitError, "in service"):
            self.day.advance(B, 2, "start")
        self.day.advance(A, 3, "finish")
        self.day.advance(B, 2, "start")
        with self.assertRaises(VisitError):
            self.day.advance(A, 4, "cancel")
        self.assertEqual(self.day.waiting(), ())

    def test_waiting_order(self):
        self.day.book(B, "MR-1", 540, 30)
        self.day.book(C, "MR-1", 510, 30)
        for ticket in [B, A, C]:
            self.day.advance(ticket, 1, "arrive")
        self.assertEqual([v.ticket for v in self.day.waiting()], [C, A, B])

    def test_unknown_values_do_not_appear_in_errors(self):
        for ticket, room in [("marker", "CT-1"), (B, "marker")]:
            with self.assertRaises(VisitError) as err:
                self.day.book(ticket, room, 540, 30)
            self.assertNotIn("marker", str(err.exception))

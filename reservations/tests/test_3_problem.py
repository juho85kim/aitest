"""문제 3 재현 테스트 — 휴무 요일 판단과 하루 합계 한도. 고치기 전에는 실패가 정상이다."""

from django.test import TestCase

from catalog.tests.factories import make_category, make_product
from reservations.models import DailyCapacity
from reservations.tests.flow import frozen_now, make_pickup_store, reserve, saved_counts

NOW = "2026-12-01 14:00"
SLUG = "walnut-campagne"


class PickupProblemTests(TestCase):
    def setUp(self):
        self.store = make_pickup_store("본점", opens=8, closes=20, closed_weekday=0)
        self.product = make_product("호두 깜빠뉴", make_category(), slug=SLUG)

    def book(self, quantity, pickup_date, pickup_time):
        with frozen_now(NOW):
            return reserve(self.client, self.store, SLUG, quantity, pickup_date, pickup_time)

    # 기능: 휴무 요일에는 거절하고 휴무가 아닌 요일에는 받는다 (C1) · F-PICKUP-008 · T-PICKUP-008-REG-001
    def test_c1_closed_weekday_rejected_other_days_accepted(self):
        closed = "선택한 날(월요일)은 본점 휴무일입니다."
        rows = [
            ("2026-12-07", closed),  # 월요일 → 휴무 안내로 거절
            ("2026-12-06", None),  # 일요일 → 휴무 아님, 받는다
            ("2026-12-02", None),  # 수요일 → 받는다
        ]
        for pickup_date, expected in rows:  # Given: 11:00, 2개
            with self.subTest(pickup_date=pickup_date):
                before = saved_counts()
                result = self.book(2, pickup_date, "11:00")  # When
                if expected is None:  # Then
                    self.assertTrue(result["ok"], result["message"])
                else:
                    self.assertEqual(result["message"], expected)
                    self.assertFalse(result["ok"])
                    self.assertEqual(saved_counts(), before)

    # 기능: 하루 한도는 시각이 달라도 그날 합계로 센다 (C2) · F-PICKUP-009 · T-PICKUP-009-REG-001
    def test_c2_daily_limit_sums_across_times(self):
        # Given: 하루 한도 12개, 수요일 11:00에 10개가 이미 있다
        DailyCapacity.objects.create(store=self.store, product=self.product, daily_limit=12)
        self.assertTrue(self.book(10, "2026-12-02", "11:00")["ok"])
        rows = [
            (3, "선택한 날의 예약 가능 수량을 넘었습니다(남은 수량 2개)."),
            (2, None),
        ]
        for quantity, expected in rows:
            with self.subTest(quantity=quantity):
                before = saved_counts()
                result = self.book(quantity, "2026-12-02", "12:00")  # When: 다른 시각(12:00)에 예약
                if expected is None:  # Then
                    self.assertTrue(result["ok"], result["message"])
                else:
                    self.assertEqual(result["message"], expected)
                    self.assertFalse(result["ok"])
                    self.assertEqual(saved_counts(), before)

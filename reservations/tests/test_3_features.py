"""문제 3 회귀 테스트 — 픽업 예약 규칙 중 지금도 맞게 동작하는 기능. 고치기 전후 모두 통과해야 한다.

공통 조건: 본점 08:00~20:00, 월요일 휴무, 상품 호두 깜빠뉴, 지금 = 2026-12-01(화) 14:00 서울 시각.
픽업 날짜는 화~토요일로 잡는다(월 · 일요일은 재현 테스트 C1이 맡는다).
"""

from django.test import TestCase

from catalog.tests.factories import make_category, make_product
from reservations.models import DailyCapacity
from reservations.tests.flow import frozen_now, make_pickup_store, reserve, saved_counts

NOW = "2026-12-01 14:00"
SLUG = "walnut-campagne"
MSG_QTY = "한 번에 1~10개까지 예약할 수 있습니다."
MSG_DAYS = "픽업은 오늘부터 7일 이내로만 예약할 수 있습니다."
MSG_HOURS = "픽업 시각은 08:00~19:30 사이여야 합니다."
MSG_LEAD = "픽업은 지금부터 2시간 뒤부터 예약할 수 있습니다."


class PickupRuleTests(TestCase):
    def setUp(self):
        self.store = make_pickup_store("본점", opens=8, closes=20, closed_weekday=0)
        self.product = make_product("호두 깜빠뉴", make_category(), slug=SLUG)

    def book(self, quantity, pickup_date, pickup_time):
        with frozen_now(NOW):
            return reserve(self.client, self.store, SLUG, quantity, pickup_date, pickup_time)

    # 기능: 규칙을 모두 지킨 예약은 받고, 예약 1건과 매장 알림 1건을 저장한다 (OK) · F-PICKUP-001 · T-PICKUP-001-FUNC-001
    def test_ok_valid_reservation_saved_with_notification(self):
        # Given: 수요일 11:00, 2개 (규칙을 모두 지킨 예약)
        # When: 예약하기
        result = self.book(2, "2026-12-02", "11:00")
        # Then: 예약 완료 문구, 예약 1건 · 알림 1건
        self.assertEqual(result["message"], "예약 완료: 확인 번호 P00001")
        self.assertEqual(saved_counts(), {"reservations": 1, "notifications": 1})

    # 기능: 픽업 시각은 영업시간 안, 마감 30분 전까지만 받는다 (RP2) · F-PICKUP-002 · T-PICKUP-002-FUNC-001
    def test_rp2_pickup_time_within_business_hours(self):
        rows = [("19:30", None), ("19:31", MSG_HOURS), ("08:00", None), ("07:59", MSG_HOURS)]
        for pickup_time, expected in rows:  # Given: 정답 데이터셋 한 줄 = 한 행 (수요일, 2개)
            with self.subTest(pickup_time=pickup_time):
                before = saved_counts()
                result = self.book(2, "2026-12-02", pickup_time)  # When
                if expected is None:  # Then
                    self.assertTrue(result["ok"], result["message"])
                else:
                    self.assertEqual(result["message"], expected)
                    self.assertFalse(result["ok"])
                    self.assertEqual(saved_counts(), before)

    # 기능: 픽업은 지금부터 2시간 뒤부터 받는다 (RP3) · F-PICKUP-003 · T-PICKUP-003-FUNC-001
    def test_rp3_pickup_two_hours_after_now(self):
        rows = [("16:00", None), ("15:59", MSG_LEAD)]
        for pickup_time, expected in rows:  # Given: 지금 14:00, 오늘(화요일) 픽업, 2개
            with self.subTest(pickup_time=pickup_time):
                before = saved_counts()
                result = self.book(2, "2026-12-01", pickup_time)  # When
                if expected is None:  # Then
                    self.assertTrue(result["ok"], result["message"])
                else:
                    self.assertEqual(result["message"], expected)
                    self.assertFalse(result["ok"])
                    self.assertEqual(saved_counts(), before)

    # 기능: 픽업 날짜는 오늘부터 7일 이내만 받는다 (RP4) · F-PICKUP-004 · T-PICKUP-004-FUNC-001
    def test_rp4_pickup_date_within_seven_days(self):
        rows = [("2026-12-08", None), ("2026-12-09", MSG_DAYS)]  # 7일째(화) · 8일째(수)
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

    # 기능: 한 번에 1~10개만 받는다 (RP5) · F-PICKUP-005 · T-PICKUP-005-FUNC-001
    def test_rp5_quantity_one_to_ten(self):
        rows = [(1, None), (10, None), (0, MSG_QTY), (11, MSG_QTY)]
        for quantity, expected in rows:  # Given: 수요일 11:00 (하루 한도 20 이내)
            with self.subTest(quantity=quantity):
                before = saved_counts()
                result = self.book(quantity, "2026-12-02", "11:00")  # When
                if expected is None:  # Then
                    self.assertTrue(result["ok"], result["message"])
                else:
                    self.assertEqual(result["message"], expected)
                    self.assertFalse(result["ok"])
                    self.assertEqual(saved_counts(), before)

    # 기능: 같은 시각에 몰린 예약이 하루 한도를 넘으면 남은 수량을 안내하고 거절한다 (RP6) · F-PICKUP-006 · T-PICKUP-006-FUNC-001
    def test_rp6_same_time_over_daily_limit(self):
        # Given: 본점 · 호두 깜빠뉴 하루 한도 12개, 수요일 11:00에 10개가 이미 있다
        DailyCapacity.objects.create(store=self.store, product=self.product, daily_limit=12)
        self.assertTrue(self.book(10, "2026-12-02", "11:00")["ok"])
        rows = [
            (3, "선택한 날의 예약 가능 수량을 넘었습니다(남은 수량 2개)."),
            (2, None),
        ]
        for quantity, expected in rows:
            with self.subTest(quantity=quantity):
                before = saved_counts()
                result = self.book(quantity, "2026-12-02", "11:00")  # When: 같은 시각에 예약
                if expected is None:  # Then
                    self.assertTrue(result["ok"], result["message"])
                else:
                    self.assertEqual(result["message"], expected)
                    self.assertFalse(result["ok"])
                    self.assertEqual(saved_counts(), before)

    # 기능: 여러 규칙을 함께 어기면 우선순위가 가장 높은 안내 하나만 보인다 (PRIO) · F-PICKUP-007 · T-PICKUP-007-FUNC-001
    def test_prio_highest_priority_message_only(self):
        rows = [
            (11, "2026-12-09", "07:59", MSG_QTY),  # 수량 + 8일째 + 07:59 → 수량
            (2, "2026-12-09", "07:59", MSG_DAYS),  # 8일째 + 07:59 → 날짜
            (2, "2026-12-01", "07:59", MSG_HOURS),  # 07:59(오늘, 2시간도 안 됨) → 영업시간
        ]
        for quantity, pickup_date, pickup_time, expected in rows:  # Given
            with self.subTest(quantity=quantity, pickup_date=pickup_date, pickup_time=pickup_time):
                result = self.book(quantity, pickup_date, pickup_time)  # When
                self.assertEqual(result["message"], expected)  # Then: 안내 하나만, 저장 0건
                self.assertFalse(result["ok"])
                self.assertEqual(saved_counts(), {"reservations": 0, "notifications": 0})

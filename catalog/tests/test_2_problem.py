"""문제 2 재현 테스트 — 골드 회원 금액이 화면마다 다르다. 고치기 전에는 실패가 정상이다."""

from django.test import TestCase, override_settings

from catalog.tests.factories import make_category, make_product
from catalog.tests.pricing_flow import screen_prices
from harness.problems.p2_member_price import describe_follow, follow_report, source_report


class MemberPriceProblemTests(TestCase):
    def setUp(self):
        bread = make_category("식빵", "bread", display_order=1)
        self.walnut = make_product("호두 깜빠뉴", bread, price=4350, slug="walnut-campagne")

    # 문제: 장바구니 단가도 상세 화면의 회원가와 같다 (C1) · F-PRICING-005 · T-PRICING-005-REG-001
    def test_c1_cart_unit_matches_detail_price(self):
        # Given: 골드 등급, 호두 깜빠뉴(4,350원) 2개
        # When: 상세 → 장바구니 → 주문 완료를 연다
        seen = screen_prices(self.client, "walnut-campagne", quantity=2, tier="gold")
        # Then: 장바구니 단가 = 상세 회원가, 장바구니 합계 = 주문 금액 (규칙: 3,910원 / 7,820원)
        self.assertEqual(seen["cart_unit"], seen["detail"], f"장바구니 단가 {seen['cart_unit']} · 상세 {seen['detail']}")
        self.assertEqual(seen["cart_total"], seen["order_total"], f"장바구니 합계 {seen['cart_total']} · 주문 {seen['order_total']}")

    # 문제: 할인율 설정만 바꾸면 다섯 화면이 모두 따라간다 (G1) · F-PRICING-006 · T-PRICING-006-REG-001
    def test_g1_setting_change_reaches_all_five_screens(self):
        # Given: 테스트 안에서만 골드 할인율을 15%로 덮어쓴다 (4,350 x 85 / 100 = 3,697.5 → 3,690원)
        with override_settings(MEMBER_DISCOUNT_RATES={"basic": 0, "gold": 15}):
            # When: 다섯 곳(목록 · 상세 · 장바구니 · 주문 · 배너)을 연다
            report = follow_report(screen_prices(self.client, "walnut-campagne", quantity=2, tier="gold"))
        # Then: 다섯 곳 모두 규칙값을 따른다
        following = sum(ok for ok, _ in report.values())
        self.assertEqual(following, len(report), describe_follow(report))

    # 문제: 할인율은 설정 한 곳에서만 읽고 화면 코드에 숫자를 적지 않는다 (G2) · F-PRICING-007 · T-PRICING-007-REG-001
    def test_g2_rate_read_from_one_setting_without_literals(self):
        # Given: 앱 코드(catalog/*.py · templates/*.html)
        # When: 설정 참조 곳과 할인 숫자 · 문구를 직접 적은 곳을 센다
        found = source_report()
        # Then: 설정 참조 1곳, 하드코딩 0곳
        self.assertEqual(len(found["setting_reads"]), 1, f"설정 참조: {found['setting_reads']}")
        self.assertEqual(found["literals"], [], f"하드코딩: {found['literals']}")

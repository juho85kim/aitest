"""문제 2 회귀 테스트 — 회원가의 지킬 기능. 고치기 전후 모두 통과해야 한다.

맞다고 볼 값은 업무 규칙(docs/rules-2.md)으로 계산한 값이다. 지금 화면 값을 베끼지 않는다.
"""

from django.test import TestCase

from catalog.tests.factories import make_category, make_product
from catalog.tests.pricing_flow import screen_prices, set_tier


class MemberPriceFeatureTests(TestCase):
    def setUp(self):
        self.bread = make_category("식빵", "bread", display_order=1)

    def seen(self, price, tier, quantity=2):
        product = make_product(f"테스트빵 {price}", self.bread, price=price)
        return screen_prices(self.client, product.slug, quantity=quantity, tier=tier)

    # 기능: 일반 등급에는 모든 화면에서 정가가 보인다 (P1) · F-PRICING-001 · T-PRICING-001-FUNC-001
    def test_p1_basic_tier_sees_list_price(self):
        # Given: 정가 4,350원 상품, 일반 등급
        # When: 목록 · 상세 · 장바구니 · 주문 완료를 연다
        seen = self.seen(4350, "basic")
        # Then: 모든 화면에 정가 4,350원이 보인다 (P1: 정가 그대로)
        for key in ["list", "detail", "cart_unit", "order_unit"]:
            with self.subTest(screen=key):
                self.assertEqual(seen[key], "4,350원")

    # 기능: 일반 등급에는 모든 화면에서 정가가 보인다 (P1) · F-PRICING-001 · T-PRICING-001-FUNC-002
    def test_p1_gold_tier_same_product_gets_member_price(self):
        # Given: 같은 정가 4,350원 상품, 골드 등급
        # When: 목록 · 상세 · 주문 완료를 연다
        seen = self.seen(4350, "gold")
        # Then: 4,350 x 90 / 100 = 3,915 → 10원 미만 버림 3,910원 (일반 등급과 달리 깎여 보인다)
        for key in ["list", "detail", "order_unit"]:
            with self.subTest(screen=key):
                self.assertEqual(seen[key], "3,910원")

    # 기능: 일반 등급에는 모든 화면에서 정가가 보인다 (P1) · F-PRICING-001 · T-PRICING-001-FUNC-003
    def test_p1_basic_tier_line_total_and_no_banner(self):
        # Given: 일반 등급, 정가 2,995원 상품 3개
        # When: 담아서 장바구니 · 주문까지 간다
        seen = self.seen(2995, "basic", quantity=3)
        # Then: 단가 2,995원, 줄 금액 8,985원(2,995 x 3), 배너 없음
        self.assertEqual(seen["cart_unit"], "2,995원")
        self.assertEqual(seen["order_unit"], "2,995원")
        self.assertEqual(seen["cart_line"], "8,985원")
        self.assertEqual(seen["cart_total"], "8,985원")
        self.assertEqual(seen["order_total"], "8,985원")
        self.assertEqual(seen["banner"], "")

    # 기능: 골드 회원가는 정가에서 할인율만큼 깎고 10원 미만을 버린 값이다 (P2) · F-PRICING-002 · T-PRICING-002-FUNC-001
    def test_p2_gold_price_floors_to_10won(self):
        # 입력: (정가, 목록·상세·주문에서 볼 정답). 장바구니는 아래 C1이 맡는다(5,000원은 끝자리가 없어 함께 본다)
        rows = [
            (4350, "3,910원"),  # 4,350 x 90 / 100 = 3,915 → 버림 3,910 (버릴 끝자리가 있다)
            (5000, "4,500원"),  # 5,000 x 90 / 100 = 4,500 (버릴 끝자리가 없다)
            (2990, "2,690원"),  # 2,990 x 90 / 100 = 2,691 → 버림 2,690 (규칙 예시)
        ]
        for price, expected in rows:  # Given: 정답 데이터셋 한 줄 = 한 행
            with self.subTest(price=price):
                # When: 골드 등급으로 목록 · 상세 · 주문 완료를 연다
                seen = self.seen(price, "gold")
                # Then: 화면에 보이는 회원가
                for key in ["list", "detail", "order_unit"]:
                    self.assertEqual(seen[key], expected, f"{key} 화면")
                if price == 5000:
                    self.assertEqual(seen["cart_unit"], expected, "cart_unit 화면")

    # 기능: 줄 금액은 단가 × 수량이고, 합계는 줄 금액을 더한 값이다 (P3) · F-PRICING-003 · T-PRICING-003-FUNC-001
    def test_p3_line_amount_is_unit_times_quantity(self):
        # 입력: (정가, 수량, 단가, 줄 금액). 장바구니 값은 끝자리가 없는 5,000원 행으로 본다
        rows = [
            (4350, 2, "3,910원", "7,820원"),  # 3,910 x 2 = 7,820 (주문 완료)
            (5000, 2, "4,500원", "9,000원"),  # 4,500 x 2 = 9,000 (장바구니 · 주문 완료)
        ]
        for price, quantity, unit, line in rows:  # Given
            with self.subTest(price=price):
                # When: 골드 등급으로 담아 장바구니 · 주문까지 간다
                seen = self.seen(price, "gold", quantity=quantity)
                # Then: 주문 금액(한 상품이라 줄 금액과 같다)
                self.assertEqual(seen["order_unit"], unit)
                self.assertEqual(seen["order_total"], line)
                if price == 5000:
                    self.assertEqual(seen["cart_line"], line)
                    self.assertEqual(seen["cart_total"], line)

    # 기능: 줄 금액은 단가 × 수량이고, 합계는 줄 금액을 더한 값이다 (P3) · F-PRICING-003 · T-PRICING-003-FUNC-002
    def test_p3_order_total_is_sum_of_lines(self):
        # Given: 골드 등급, 3,910원(정가 4,350원) 2개 + 4,500원(정가 5,000원) 1개
        a = make_product("합계빵 A", self.bread, price=4350)
        b = make_product("합계빵 B", self.bread, price=5000)
        set_tier(self.client, "gold")
        self.client.post("/cart/clear/")
        self.client.post(f"/cart/add/{a.slug}/", {"quantity": 2})
        self.client.post(f"/cart/add/{b.slug}/", {"quantity": 1})
        # When: 주문한다
        response = self.client.post("/order/", follow=True)
        # Then: 합계 = 7,820 + 4,500 = 12,320원
        self.assertContains(response, "12,320원")

    # 기능: 헤더 배너의 할인율은 실제로 적용하는 할인율과 같다 (P4) · F-PRICING-004 · T-PRICING-004-FUNC-001
    def test_p4_banner_shows_applied_rate(self):
        # Given: 할인율 10%(운영 설정)인 골드 등급
        # When: 상세 화면을 연다
        seen = self.seen(4350, "gold")
        # Then: 배너에 「골드 회원 10% 할인」
        self.assertEqual(seen["banner"], "골드 회원 10% 할인")

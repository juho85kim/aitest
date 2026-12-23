"""문제 1 회귀 테스트 — 상품 목록의 지킬 기능. 고치기 전후 모두 통과해야 한다.

맞다고 볼 값은 업무 규칙(docs/rules-1.md)으로 계산한 값이다. 화면 값은 read_rows로 보이는 글자 그대로 읽는다.
"""

import re

from django.test import TestCase

from catalog.models import Review, Stock
from catalog.tests.factories import make_category, make_product, make_store
from catalog.tests.pages import by_name, names, read_rows

RATING_HEAD = re.compile(r"<h2>리뷰\s*<span[^>]*>(.*?)</span>", re.S)


def list_rows(client, url="/products/"):
    return read_rows(client.get(url).content)


class ProductListFeatureTests(TestCase):
    def setUp(self):
        self.cake = make_category("케이크", "cake", display_order=1)
        self.bread = make_category("식빵", "bread", display_order=2)
        self.open1 = make_store("본점")
        self.open2 = make_store("강남점")
        self.closed = make_store("수원점", is_open=False)

    # 기능: 판매 중인 상품만 목록에 보인다
    def test_r1_only_active_products_shown(self):
        for i in range(5):
            make_product(f"판매 상품 {i}", self.cake)
        make_product("중지 상품", self.cake, is_active=False)
        shown = names(list_rows(self.client))
        self.assertEqual(len(shown), 5, f"판매 중 5개 + 판매 중지 1개 → {len(shown)}줄(정답 5줄)")
        self.assertNotIn("중지 상품", shown)

    # 기능: 종류 순서대로, 같은 종류 안에서는 상품명 가나다순으로 나열한다
    def test_r2_order_by_category_then_name(self):
        # 일부러 정답과 다른 순서로 등록한다(이름순만 보는 코드나 등록순 코드가 틀리게)
        make_product("우유 식빵", self.bread)
        make_product("호두 롤", self.cake)
        make_product("녹차 롤", self.cake)
        self.assertEqual(names(list_rows(self.client)), ["녹차 롤", "호두 롤", "우유 식빵"])

    # 기능: 종류 순서대로, 같은 종류 안에서는 상품명 가나다순으로 나열한다
    def test_r2_category_column(self):
        make_product("호두 롤", self.cake)
        make_product("우유 식빵", self.bread)
        rows = by_name(list_rows(self.client))
        self.assertEqual(rows["호두 롤"]["category"], "케이크")
        self.assertEqual(rows["우유 식빵"]["category"], "식빵")

    # 기능: 주요 재료는 가나다순 3개까지 보이고, 더 있으면 「외 N개」로 줄인다
    def test_r3_ingredients_boundary_3_and_4(self):
        make_product("재료 셋", self.cake, ingredients=["호두", "밀가루", "버터"])
        make_product("재료 넷", self.cake, ingredients=["설탕", "달걀", "버터", "밀가루"])
        make_product("재료 다섯", self.cake, ingredients=["호두", "버터", "밀가루", "설탕", "달걀"])
        rows = by_name(list_rows(self.client))
        self.assertEqual(rows["재료 셋"]["ingredients"], "밀가루, 버터, 호두")
        self.assertEqual(rows["재료 넷"]["ingredients"], "달걀, 밀가루, 버터 외 1개")
        self.assertEqual(rows["재료 다섯"]["ingredients"], "달걀, 밀가루, 버터 외 2개")

    # 기능: 주요 재료는 가나다순 3개까지 보이고, 더 있으면 「외 N개」로 줄인다
    def test_r3_ingredients_sorted_by_name(self):
        make_product("재료 순서", self.cake, ingredients=["호두", "달걀", "밀가루"])
        rows = by_name(list_rows(self.client))
        self.assertEqual(rows["재료 순서"]["ingredients"], "달걀, 밀가루, 호두")

    # 기능: 재고는 영업 중인 매장만 더하고, 0이면 「품절」로 보인다
    def test_r4_stock_open_stores_only(self):
        # 리뷰 3개를 함께 넣는다: 재고와 리뷰를 한 쿼리로 JOIN하면 재고 합이 리뷰 수만큼 부풀려지는 실수를 잡는다
        make_product("재고 합", self.cake, stocks=[(self.open1, 3), (self.open2, 4), (self.closed, 10)],
                     reviews=[4, 5, (1, True)])
        make_product("재고 하나", self.cake, stocks=[(self.open1, 1)])
        rows = by_name(list_rows(self.client))
        self.assertEqual(rows["재고 합"]["stock"], "7개", "영업 매장 3 + 4, 휴업 매장 10 → 정답 7개")
        self.assertEqual(rows["재고 하나"]["stock"], "1개")

    # 기능: 재고는 영업 중인 매장만 더하고, 0이면 「품절」로 보인다
    def test_r4_soldout_when_zero_open_stock(self):
        make_product("휴업 재고만", self.cake, stocks=[(self.closed, 5)])
        make_product("영업 재고 0", self.cake, stocks=[(self.open1, 0)])
        make_product("재고 없음", self.cake)
        rows = by_name(list_rows(self.client))
        for name in ["휴업 재고만", "영업 재고 0", "재고 없음"]:
            self.assertEqual(rows[name]["stock"], "품절", name)

    # 기능: 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다
    def test_r5_rating_excludes_hidden_and_rounds_half_up(self):
        make_product("별점 넷", self.cake, reviews=[4, 4, 5, 4, (1, True)])  # 보이는 4 · 4 · 5 · 4 → 평균 4.25 → 4.3
        make_product("별점 없음", self.cake)
        make_product("별점 하나", self.cake, reviews=[5])
        make_product("숨김만", self.cake, reviews=[(1, True)])
        rows = by_name(list_rows(self.client))
        self.assertEqual(rows["별점 넷"]["rating"], "4.3 (4)")
        self.assertEqual(rows["별점 없음"]["rating"], "리뷰 없음")
        self.assertEqual(rows["별점 하나"]["rating"], "5.0 (1)")
        self.assertEqual(rows["숨김만"]["rating"], "리뷰 없음")

    # 기능: 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다
    def test_r5_rating_in_detail(self):
        with_reviews = make_product("상세 별점", self.cake, reviews=[4, 4, 5, 4, (1, True)])
        without = make_product("상세 리뷰 없음", self.cake)
        for product, expected in [(with_reviews, "4.3 (4)"), (without, "리뷰 없음")]:
            html = self.client.get(f"/products/{product.slug}/").content.decode("utf-8")
            found = RATING_HEAD.search(html)
            self.assertIsNotNone(found, "상세 화면에 리뷰 머리가 없다")
            self.assertEqual(" ".join(found.group(1).split()), expected, product.name)

    # 기능: 상품명을 누르면 그 상품의 상세 화면으로 간다
    def test_r6_name_links_to_detail(self):
        product = make_product("링크 상품", self.cake, slug="cake-001")
        row = by_name(list_rows(self.client))["링크 상품"]
        self.assertEqual(row["href"], "/products/cake-001/")
        detail = self.client.get(row["href"])
        self.assertEqual(detail.status_code, 200)
        self.assertContains(detail, product.name)

    # 기능: 재고 · 리뷰를 바꾸면 다음 요청에 바로 보인다
    def test_r7_stock_and_review_changes_show_immediately(self):
        product = make_product("바로 반영", self.cake, stocks=[(self.open1, 3), (self.open2, 4)], reviews=[5])
        first = by_name(list_rows(self.client))["바로 반영"]
        self.assertEqual((first["stock"], first["rating"]), ("7개", "5.0 (1)"))
        Stock.objects.filter(product=product, store=self.open1).update(quantity=8)
        Review.objects.create(product=product, rating=1)
        second = by_name(list_rows(self.client))["바로 반영"]
        self.assertEqual(second["stock"], "12개", "본점 재고 3 → 8로 바꾼 뒤 새로 고침 → 8 + 4 = 12개")
        self.assertEqual(second["rating"], "3.0 (2)", "5점 + 1점 → 평균 3.0, 리뷰 2개")

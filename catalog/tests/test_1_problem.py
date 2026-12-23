"""문제 1 재현 테스트 — 목록을 여는 쿼리 수가 상품 수와 무관해야 한다. 고치기 전에는 실패가 정상이다."""

from django.db import connection
from django.test import TestCase
from django.test.utils import CaptureQueriesContext

from catalog.tests.factories import make_products

MAX_QUERIES = 8


class QueryCountTests(TestCase):
    def count_queries(self):
        with CaptureQueriesContext(connection) as captured:
            response = self.client.get("/products/")
        self.assertEqual(response.status_code, 200)
        return len(captured.captured_queries)

    # 문제: 목록을 여는 쿼리 수가 상품 수와 무관하다
    def test_g1_query_count_independent_of_product_count(self):
        first = make_products(5)
        category = first[0].category
        self.client.get("/products/")  # 첫 요청의 준비 쿼리가 섞이지 않게 한 번 연다
        few = self.count_queries()
        make_products(20, category=category)
        many = self.count_queries()
        self.assertEqual(
            few, many,
            f"상품 5개 → 쿼리 {few}개, 상품 25개 → 쿼리 {many}개({many - few}개 증가)",
        )
        self.assertLessEqual(many, MAX_QUERIES, f"상품 25개 → 쿼리 {many}개(기준 {MAX_QUERIES}개 이하)")

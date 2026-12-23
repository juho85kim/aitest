# 원인 분석 1 — 상품 목록이 상품 수에 비례해 느려진다

코드는 고치지 않았다. 근거는 `notes/problems.md` · `harness/CONTRACT-1.md` 「문제 기록」의 측정값 · `docs/request-1.md` · `docs/rules-1.md`와 직접 읽은 코드다.

## 1. 왜 느린가 (원인)

요청 `/products/` → `catalog/urls.py` → 뷰 `catalog.views.product_list`(`catalog/views.py:27`) → 템플릿 `templates/catalog/product_list.html` 순서로 따라갔다.

- 뷰는 `Product.objects.filter(is_active=True).order_by("category__display_order", "name")`(`views.py:29`)로 상품 쿼리 1번만 만든다. 종류 · 재료 · 재고 · 리뷰는 미리 가져오지 않는다.
- 템플릿이 상품마다 아래를 부르고, 부를 때마다 쿼리가 나간다(N+1).

| 줄 | 부르는 것 | 쿼리 | 근거 |
|---|---|---|---|
| `product_list.html:20` | `product.category.name` | 종류 1번 | 종류를 `select_related`하지 않음 |
| `product_list.html:23` | `product.ingredient_names` | 재료 1번 | `models.py:54` `self.ingredients.order_by("name")` |
| `product_list.html:24` | `product.stock_total` | 재고 1번 | `models.py:62` `self.stocks.filter(...).aggregate(...)` |
| `product_list.html:27` | `product.rating_summary` ×2 | 별점 2번 | `models.py:68` `self.reviews.filter(...).aggregate(...)` — 템플릿이 조건 검사와 출력으로 두 번 부른다 |

상품 1개당 1 + 1 + 1 + 2 = 5번이다.

- 전체 목록: 기본 쿼리 2번(상품 1 + 종류 필터 `category_nav` 1) + 600 × 5 = 3,002 → 측정 3,002와 같다.
- 케이크 목록: 기본 쿼리 3번(종류 조회 `get_object_or_404` 1 + 상품 1 + `category_nav` 1) + 20 × 5 = 103 → 측정 103과 같다.
- 식빵·하드빵: 3 + 120 × 5 = 603 → 측정 603과 같다.

세 목록 모두 계산값이 측정값과 정확히 같으므로 원인으로 채택한다.

## 2. 어떻게 고칠까 (두 방법 비교)

| | 방법 A: 미리 가져오기(`select_related` · `prefetch_related`) | 방법 B: 쿼리에서 한꺼번에 계산(`annotate` + 서브쿼리) |
|---|---|---|
| 내용 | 뷰에서 종류는 `select_related`, 재료 · 재고(+매장) · 리뷰는 `prefetch_related`로 4개 이하 쿼리에 가져오고, 모델 속성은 가져온 데이터를 파이썬에서 계산한다 | 재고 합계와 별점 합 · 개수를 `annotate`(서브쿼리)로 계산하고, 템플릿이 그 값을 읽는다. 재료는 어차피 `prefetch`가 필요하다 |
| 쿼리 수 | 케이크 6 · 전체 5 정도(상품 수와 무관) | 비슷하거나 약간 적다 |
| 바꾸는 파일 | `catalog/views.py` · `catalog/models.py` (2개) | `catalog/views.py` · `catalog/models.py` · `templates/catalog/product_list.html` (3개) |
| 위험 | 속성이 `.all()`로 읽으므로 가져오지 않은 곳(상세)에서도 같은 값이 나오는지만 확인하면 된다 | 규칙 R5의 「소수 둘째 자리에서 반올림(5 이상 올림)」과 R4 · R5의 계산을 SQL로 옮겨야 한다. 재고와 리뷰를 한 쿼리에서 JOIN하면 행이 곱해져 합이 부풀려진다(서브쿼리로 피해야 한다). 화면 값이 바뀔 위험이 더 크다 |

**추천: 방법 A.** 화면에 보이는 값을 계산하는 코드(`ingredient_names` · `stock_total` · `rating_summary`)의 규칙을 그대로 두고 가져오는 방식만 바꾸므로 R1~R7이 유지되기 쉽고, 바꾸는 파일도 2개로 적다. 제약 1(페이지 나누기 금지) · 제약 2(결과 저장 금지)도 지킨다 — 미리 가져오기는 요청마다 새로 읽으므로 R7(바뀐 재고 · 리뷰가 다음 요청에 바로 보임)도 지켜진다.

방법 A에서 지킬 점(수정 단계에 참고):
- 모델 속성은 `self.ingredients.all()` · `self.stocks.all()` · `self.reviews.all()`처럼 가져온 값을 읽어, 상세 화면처럼 미리 가져오지 않은 곳에서도 같은 값이 나오게 한다.
- 재료 정렬은 가나다순(R3), 재고는 `store.is_open`인 매장만(R4), 별점은 `is_hidden=False`만 · 반올림은 `ROUND_HALF_UP`(R5)이다.
- 템플릿이 `rating_summary`를 두 번 부르지만, 가져온 데이터를 읽으면 쿼리가 늘지 않는다(템플릿은 안 바꿔도 된다).

## 3. 영향 범위

바꿀 코드를 쓰는 곳을 검색했다(`ingredient_names` · `stock_total` · `rating_summary` · `Product.objects`, 템플릿과 `.py` 전체).

| 바꿀 코드 | 쓰는 곳 | 영향을 받는 기능 |
|---|---|---|
| `views.py:product_list` | `urls.py` → `/products/` | 목록에 나오는 상품과 정렬 순서(R1 · R2), 종류 칸, 재고 · 리뷰 변경 즉시 반영(R7) |
| `models.py:Product.ingredient_names` | `product_list.html:23`만 | 목록의 「주요 재료」 칸(R3) |
| `models.py:Product.stock_total` | `product_list.html:24`만 | 목록의 「재고」 칸(R4) |
| `models.py:Product.rating_summary` | `product_list.html:27` · `product_detail.html:21` | 목록의 평균 별점 칸(R5), **상품 상세의 리뷰 머리 별점(R5)** |

- 상품 상세 화면은 `catalog/shop_views.py:14`의 자체 쿼리(재료 · 재고 · 리뷰 목록)를 쓰고 이번에 바꾸지 않지만, 상세 템플릿이 `product.rating_summary`를 읽으므로 속성 변경의 영향을 받는다. 화면만 봐서는 드러나지 않는 영향이다.
- 장바구니 · 주문 화면(`shop_views.py:62 · 82`)은 `Product.objects.in_bulk`만 쓰고 위 세 속성을 쓰지 않는다. 영향 없음.
- 홈(`views.py:16`)의 `category_nav`는 바꾸지 않는다.

## 4. 범위

- 수정 파일: `catalog/views.py` · `catalog/models.py`
- 건드리지 않을 파일: `templates/catalog/product_list.html` · `templates/catalog/product_detail.html` · `catalog/shop_views.py` · `catalog/seeding.py` · `catalog/tests/` · `harness/` · `docs/`
- 함께 영향받는 화면: 상품 상세(별점)
- 지킬 기능 후보: 판매 중 상품만 보임(R1) · 종류 순서 + 이름순(R2) · 재료 3개까지 + 「외 N개」(R3) · 영업 매장 재고 합과 「품절」(R4) · 숨김 리뷰를 뺀 별점과 「리뷰 없음」(R5) · 상품명 링크(R6) · 재고 · 리뷰 변경 즉시 반영(R7) · 상품 상세의 별점(새 기능, `notes/keep-1.md`에 없음 — 체크리스트에 추가해야 한다)

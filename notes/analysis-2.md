# 문제 2 원인 분석

결론: 장바구니(`cart_view`)만 반올림(`ROUND_HALF_UP`)을 쓴다. 3,915원이 3,920원이 된다. 나머지 화면은 모두 버림이다. 할인율과 버림 규칙은 여러 곳에 따로 적혀 있고, 설정을 읽는 곳은 상세 · 목록뿐이다.

## 원인 (파일:줄)

- 장바구니 단가: `catalog/shop_views.py:68-70` — `Decimal(product.price * 0.9).quantize(Decimal("1E1"), rounding=ROUND_HALF_UP)`로 **반올림**. 규칙 P2(10원 미만 버림)와 다르고, 할인율도 `0.9`로 직접 적었다.
- 상세: `catalog/shop_views.py:17-19` — 설정 `MEMBER_DISCOUNT_RATES`를 읽고 **버림**. 규칙과 같다.
- 목록: `catalog/templatetags/member.py:16-18` — 설정을 읽고 **버림**. 규칙과 같다.
- 주문: `catalog/shop_views.py:91-92` — `int(product.price * 0.9) // 10 * 10`으로 버림하지만 할인율 `0.9`를 직접 적었다.
- 배너: `templates/partials/header_extra.html:11` — 「골드 회원 10% 할인」 문구를 직접 적었다.
- 설정: `bakery/settings.py:69` — `MEMBER_DISCOUNT_RATES = {"basic": 0, "gold": 10}`.

## 계산

| 화면 | 계산 | 결과 |
|---|---|---|
| 상세 · 목록 | 4,350 × 90 // 100 = 3,915 → 3,915 − 3,915 % 10 | 3,910원 |
| 장바구니 | `Decimal(3915.0).quantize(1E1, ROUND_HALF_UP)` — 정확히 반이라 올림 | 3,920원 (합계 7,840원) |
| 주문 | `int(3915.0) // 10 * 10` | 3,910원 (합계 7,820원) |
| 규칙(P2 · P3) | 3,915 → 버림 3,910, × 2 | 3,910원 / 7,820원 |

끝자리가 정확히 5인 값에서만 드러난다. 부동소수점 오차 가설은 `4350*0.9 == 3915.0`이라 기각했다.

## 15%로 바꿀 때 고칠 곳

설정 1곳 + 코드 3곳 = **4곳**: `bakery/settings.py:69`, `catalog/shop_views.py:70`, `catalog/shop_views.py:92`, `templates/partials/header_extra.html:11`. 상세와 목록은 설정을 읽으므로 따라간다.
버림 규칙(`- % 10`)도 `shop_views.py:19`, `member.py:18`, `shop_views.py:70`, `shop_views.py:92` 4곳에 따로 있다.

## 추천안

수정 파일 3개: `catalog/templatetags/member.py`, `catalog/shop_views.py`, `templates/partials/header_extra.html`.
`member.py`에 설정을 읽고 버림하는 계산을 한 함수로 모으고, `shop_views.py`의 상세 · 장바구니 · 주문이 그 함수를 부른다. 배너는 템플릿 태그(방법 B)로 설정의 할인율을 받아 `context_processors.py`를 건드리지 않는다.
건드리지 않을 것: `bakery/settings.py`(할인율 값), `context_processors.py`, 표시 템플릿(cart · order_complete · product_detail · product_list), `harness/`, `reservations/`.

## 영향 범위

| 바꿀 코드 | 영향을 받는 기능 | 기능 ID |
|---|---|---|
| `catalog/templatetags/member.py:member_price` | 목록의 골드 회원가 | F-PRICING-002 |
| `catalog/shop_views.py:product_detail` | 상세의 회원가 | F-PRICING-002 |
| `catalog/shop_views.py:cart_view` | 장바구니 단가 · 줄 금액 · 합계 | F-PRICING-003 |
| `catalog/shop_views.py:order_create` | 주문 완료 단가 · 줄 금액 · 주문 금액 | F-PRICING-003 |
| `templates/partials/header_extra.html` (공용) | 헤더 배너 할인율 문구 | F-PRICING-004 |
| `catalog/shop_views.py` 일반 등급 분기 | 일반 등급은 정가 | F-PRICING-001 |

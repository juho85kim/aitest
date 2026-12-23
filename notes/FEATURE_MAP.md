# 기능–코드–테스트 매핑

고칠 때마다 바뀐 파일을 이 표의 「코드」 칸에서 찾아, 그 행의 테스트만 먼저 돌린다(`manage.py test <라벨>`). 끝에는 늘 `check.py all`을 돌린다.
- 파일이 「코드」 칸에 없거나 「공용」 표에 있으면 테스트를 전부 돌린다.
- 수정이 생길 때마다 이 파일을 갱신한다. 문제 2 · 3 담당은 직접 쓰지 않고 보고하면 메인 대화가 한 번에 적는다(「공통 규칙」 병렬 처리 규칙 4).
- ID 규칙은 CLAUDE.md 「ID 규칙」을 따른다. 문제 1 테스트는 `baseline-1`에 묶여 있어 테스트 주석에는 ID를 붙이지 않고, 이 표에만 ID를 적는다.

## 공용 — 모든 화면이 실행하는 파일 (바뀌면 테스트 전부)

| 파일 | 이유 |
|---|---|
| `templates/base.html` | 모든 화면의 뼈대. 헤더 · 메뉴 · 디버그 바 |
| `templates/partials/header_extra.html` | `base.html`이 포함 — 모든 화면의 헤더 오른쪽(회원 등급 · 할인 배너) |
| `templates/partials/nav_extra.html` | `base.html`이 포함 — 모든 화면의 메뉴 |
| `catalog/context_processors.py` | 모든 템플릿에 값을 준다 |
| `bakery/settings.py` · `bakery/urls.py` | 앱 설정과 주소 |

## 기능

| 기능 ID | 기능 | 코드(파일:함수) | 테스트(ID → 이름) | 검증 기준 번호 |
|---|---|---|---|---|
| F-CATALOG-001 | 판매 중인 상품만 목록에 보인다 | catalog/views.py:product_list | T-CATALOG-001-FUNC-001 → test_r1_only_active_products_shown | R1 |
| F-CATALOG-002 | 종류 순서대로, 같은 종류 안에서는 상품명 가나다순으로 나열한다 (종류 칸 포함) | catalog/views.py:product_list · templates/catalog/product_list.html | T-CATALOG-002-FUNC-001 → test_r2_order_by_category_then_name · T-CATALOG-002-FUNC-002 → test_r2_category_column | R2 |
| F-CATALOG-003 | 주요 재료는 가나다순 3개까지 보이고, 더 있으면 「외 N개」로 줄인다 | catalog/models.py:Product.ingredient_names · templates/catalog/product_list.html | T-CATALOG-003-FUNC-001 → test_r3_ingredients_boundary_3_and_4 · T-CATALOG-003-FUNC-002 → test_r3_ingredients_sorted_by_name | R3 |
| F-CATALOG-004 | 재고는 영업 중인 매장만 더하고, 0이면 「품절」로 보인다 | catalog/models.py:Product.stock_total · templates/catalog/product_list.html | T-CATALOG-004-FUNC-001 → test_r4_stock_open_stores_only · T-CATALOG-004-FUNC-002 → test_r4_soldout_when_zero_open_stock | R4 |
| F-CATALOG-005 | 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다 (목록 · 상세) | catalog/models.py:Product.rating_summary · templates/catalog/product_list.html · templates/catalog/product_detail.html | T-CATALOG-005-FUNC-001 → test_r5_rating_excludes_hidden_and_rounds_half_up · T-CATALOG-005-FUNC-002 → test_r5_rating_in_detail | R5 |
| F-CATALOG-006 | 상품명을 누르면 그 상품의 상세 화면으로 간다 | templates/catalog/product_list.html · catalog/shop_views.py:product_detail | T-CATALOG-006-FUNC-001 → test_r6_name_links_to_detail | R6 |
| F-CATALOG-007 | 재고 · 리뷰를 바꾸면 다음 요청에 바로 보인다 | catalog/views.py:product_list | T-CATALOG-007-FUNC-001 → test_r7_stock_and_review_changes_show_immediately | R7 |
| F-CATALOG-008 | 목록을 여는 쿼리 수가 상품 수와 무관하다 (재현) | catalog/views.py:product_list · catalog/models.py:Product | T-CATALOG-008-REG-001 → test_g1_query_count_independent_of_product_count | G1 |
| F-PRICING-001 | 일반 등급에는 모든 화면에서 정가가 보인다 | catalog/shop_views.py:product_detail · catalog/shop_views.py:cart_view · catalog/shop_views.py:order_create · catalog/templatetags/member.py:member_unit_price · catalog/templatetags/member.py:member_price · templates/catalog/product_list.html | T-PRICING-001-FUNC-001 → test_p1_basic_tier_sees_list_price · T-PRICING-001-FUNC-002 → test_p1_gold_tier_same_product_gets_member_price · T-PRICING-001-FUNC-003 → test_p1_basic_tier_line_total_and_no_banner | P1 |
| F-PRICING-002 | 골드 회원가는 정가에서 할인율만큼 깎고 10원 미만을 버린 값이다 (목록 · 상세 · 장바구니 · 주문) | catalog/templatetags/member.py:member_unit_price · catalog/templatetags/member.py:member_price · catalog/shop_views.py:product_detail · catalog/shop_views.py:cart_view · catalog/shop_views.py:order_create | T-PRICING-002-FUNC-001 → test_p2_gold_price_floors_to_10won | P2 |
| F-PRICING-003 | 줄 금액은 단가 × 수량이고 합계는 줄 금액을 더한 값이다 (장바구니 · 주문 완료) | catalog/shop_views.py:cart_view · catalog/shop_views.py:order_create · catalog/templatetags/member.py:member_unit_price · templates/catalog/cart.html · templates/catalog/order_complete.html | T-PRICING-003-FUNC-001 → test_p3_line_amount_is_unit_times_quantity · T-PRICING-003-FUNC-002 → test_p3_order_total_is_sum_of_lines | P3 |
| F-PRICING-004 | 헤더 배너의 할인율은 실제로 적용하는 할인율과 같다 | templates/partials/header_extra.html (공용) · catalog/templatetags/member.py:member_rate · bakery/settings.py:MEMBER_DISCOUNT_RATES | T-PRICING-004-FUNC-001 → test_p4_banner_shows_applied_rate | P4 |
| F-PRICING-005 | 장바구니 단가도 상세 화면의 회원가와 같다 (재현) | catalog/shop_views.py:cart_view · catalog/shop_views.py:product_detail · catalog/templatetags/member.py:member_unit_price | T-PRICING-005-REG-001 → test_c1_cart_unit_matches_detail_price | C1 |
| F-PRICING-006 | 할인율 설정만 바꾸면 다섯 화면이 모두 따라간다 (재현) | catalog/shop_views.py:cart_view · catalog/shop_views.py:order_create · catalog/templatetags/member.py:member_unit_price · catalog/templatetags/member.py:member_rate · templates/partials/header_extra.html · bakery/settings.py:MEMBER_DISCOUNT_RATES | T-PRICING-006-REG-001 → test_g1_setting_change_reaches_all_five_screens | G1 |
| F-PRICING-007 | 할인율은 설정 한 곳에서만 읽고 화면 코드에 숫자를 적지 않는다 (재현) | catalog/shop_views.py · catalog/templatetags/member.py · templates/partials/header_extra.html | T-PRICING-007-REG-001 → test_g2_rate_read_from_one_setting_without_literals | G2 |
| F-PICKUP-001 | 규칙을 모두 지킨 예약은 받고, 예약 1건과 매장 알림 1건을 저장한다 | reservations/views.py:reservation_new | T-PICKUP-001-FUNC-001 → test_ok_valid_reservation_saved_with_notification | OK |
| F-PICKUP-002 | 픽업 시각은 영업시간 안, 마감 30분 전까지만 받는다 | reservations/views.py:reservation_new | T-PICKUP-002-FUNC-001 → test_rp2_pickup_time_within_business_hours | RP2 |
| F-PICKUP-003 | 픽업은 지금부터 2시간 뒤부터 받는다 | reservations/views.py:reservation_new | T-PICKUP-003-FUNC-001 → test_rp3_pickup_two_hours_after_now | RP3 |
| F-PICKUP-004 | 픽업 날짜는 오늘부터 7일 이내만 받는다 | reservations/views.py:reservation_new | T-PICKUP-004-FUNC-001 → test_rp4_pickup_date_within_seven_days | RP4 |
| F-PICKUP-005 | 한 번에 1~10개만 받는다 | reservations/views.py:reservation_new | T-PICKUP-005-FUNC-001 → test_rp5_quantity_one_to_ten | RP5 |
| F-PICKUP-006 | 같은 시각에 몰린 예약이 하루 한도를 넘으면 남은 수량을 안내하고 거절한다 | reservations/views.py:reservation_new · reservations/models.py:DailyCapacity | T-PICKUP-006-FUNC-001 → test_rp6_same_time_over_daily_limit | RP6 |
| F-PICKUP-007 | 여러 규칙을 함께 어기면 우선순위가 가장 높은 안내 하나만 보인다 | reservations/views.py:reservation_new | T-PICKUP-007-FUNC-001 → test_prio_highest_priority_message_only | PRIO |
| F-PICKUP-008 | 휴무 요일에는 거절하고 휴무가 아닌 요일에는 받는다 (재현) | reservations/views.py:reservation_new | T-PICKUP-008-REG-001 → test_c1_closed_weekday_rejected_other_days_accepted | C1 |
| F-PICKUP-009 | 하루 한도는 시각이 달라도 그날 합계로 센다 (재현) | reservations/views.py:reservation_new | T-PICKUP-009-REG-001 → test_c2_daily_limit_sums_across_times | C2 |

문제 2(PRICING) · 문제 3(PICKUP) 행은 CONTRACT-N.md의 「지킬 기능」 → 「재현 테스트」 표 순서로 번호를 매겼다. 테스트 칸은 3단계 테스트를 만든 뒤 메인 대화가 채웠다.

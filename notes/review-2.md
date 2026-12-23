# 문제 2 코드 리뷰 (review-diff)

결론: 필수 수정 없음.

| 구분 | 항목 | 결과 | 근거 |
|---|---|---|---|
| 범위 | 수정 파일 안에서만 변경 | 통과 | `git status`의 앱 코드 변경은 `catalog/shop_views.py` · `catalog/templatetags/member.py` · `templates/partials/header_extra.html` 3개이고 CONTRACT-2 「수정 파일」과 같다. `notes/FEATURE_MAP.md`는 매핑 유지 규칙에 따른 갱신이다. `[범위]` 통과(`check.py 2 --label after`) |
| 범위 | 테스트 · 검증 도구 · docs · bakery · reservations | 그대로 | `git diff baseline-2 --stat -- harness catalog/tests reservations bakery docs` 출력 없음 |
| 기능 | 회귀 테스트 | `[회귀 테스트] 4개 중 4개 통과` | `check.py 2` |
| 기능 | 그 밖의 테스트 · Django 점검 | `test_2_ids.py — 3개 중 3개 통과` · 이상 없음 | `check.py 2` · `manage.py check` |
| 요청 | 재현 테스트(C1 · G1 · G2) | `[재현 테스트] 3개 중 3개 통과` | 장바구니 단가 3,920 → 3,910원, 설정 반영 화면 2/5 → 5/5, 설정 참조 1곳 · 하드코딩 0곳 |
| 원인 | 장바구니 반올림 | 해결 | `shop_views.py`: `ROUND_HALF_UP` · float 0.9 곱을 없애고 상세 · 장바구니 · 주문이 `member_unit_price` 한 곳을 부른다 |
| 제약 | 제약 1(설정 한 곳) | 지킴 | 읽는 곳은 `member.py:20` 하나. `bakery/settings.py` 그대로(제약 3도 지킴) |
| 제약 | 제약 2(화면 코드에 숫자 · 버림 규칙 금지) | 지킴 | 뷰에서 `0.9` · `Decimal` · `% 10` 제거, 배너는 `{% member_rate member_tier %}`. 버림 규칙은 계산 모듈 `member.py:23-30`에만 있다 |
| 제약 | 제약 4(표시 형식 · 화면 구성) | 지킴 | `won` 필터 · 템플릿 구조 그대로, 배너 문구는 「골드 회원 N% 할인」(N만 설정 값) |
| 호환 | 일반 등급(할인율 0) | 같음 | `member.py:26`의 `rate == 0` 분기가 정가를 그대로 돌려준다. 이 분기가 없으면 2,995원이 2,990원이 된다 |
| 호환 | 정가가 10원 단위가 아닌 골드 2,995원 | 같은 값 | 목록 · 상세 · 장바구니 · 주문 모두 2,690원. 이전 장바구니는 2,700원이었다(고친 버그) |

## 필수 수정
없음.

## 참고
- 뷰(`catalog/shop_views.py:12`)가 `templatetags.member`의 `member_unit_price`를 가져다 쓴다. 템플릿 태그 모듈에 뷰용 계산을 두는 구조라 이름과 위치가 어긋난다. 추천안이 정한 구조이고 수정 파일 안이라 이번에는 지적하지 않는다. 파일을 분리하려면 수정 파일 범위부터 다시 정해야 한다.
- 알 수 없는 등급 값이 세션에 있으면 장바구니 · 주문도 `KeyError`가 난다(이전에는 정가). `set_tier`가 `TIERS`로 거르므로 정상 경로에서는 나오지 않는다(추측: 직접 실행해 보지는 않았다).
- `header_extra.html:11`에 `{% load member %}`가 배너 줄 앞에 인라인으로 들어 있다. 동작에는 문제가 없다.
- 이 리뷰에서는 `--label after`와 `check.py all`을 돌리지 않았다. 해당 출력은 수정 직후 메인 대화에서 돌린 것이다(`check.py all`: 문제 2 회귀 4/4 · 재현 3/3).

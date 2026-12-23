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

---

# 문제 2 두 번째 리뷰 (code-review: Standards · Spec)

결론: 필수 수정 없음. 새로 보이는 것은 참고 3건이다. 범위는 `git diff baseline-2...fixed-2`(`0387fec` → `42db082`, 5개 파일).

## Standards
- 필수 수정: 없음. CLAUDE.md 「공통 규칙」 · 「이름 규칙」 · 「스킬 규칙」을 어긴 곳이 없다. 앱 코드 변경 3개는 `notes/analysis-2.md`의 수정 파일과 같고, `FEATURE_MAP.md`는 `member_unit_price` · `member_rate`를 반영해 갱신됐다(헤더 배너 행의 「공용」 표기 유지). 테스트와 `harness/`는 diff에 없다.
- 참고(smell baseline, 판단이지 위반이 아니다):
  - 가능한 Middle Man: `member_price` 필터(`member.py:32-35`)가 `member_unit_price`를 그대로 부르기만 한다. `product_list.html`이 쓰는 필터이고 표시 템플릿을 건드리지 않는 제약 때문에 남긴 것으로 보인다. 고치지 않아도 된다.
  - 가능한 Divergent Change: `member.py`가 템플릿 태그 등록과 뷰용 계산을 함께 맡는다. 첫 리뷰의 「참고」와 같은 구조 문제라 새 지적으로 세지 않는다. 추천안과 수정 파일 제한이 허용하는 구조라 억제한다.

## Spec
- 필수 수정: 없음. P2(버림) · P3(줄 금액 = 단가 × 수량) · P4(배너 숫자 = 설정) · 제약 1~4를 하나씩 대조했고 모두 충족한다.
- 참고:
  - 일반 등급 정가(P1)가 등급이 아니라 `rate == 0` 분기(`member.py:26`)로 구현돼 있다. 운영팀이 골드 할인율을 0으로 두면 골드도 정가가 되고 10원 미만 버림이 적용되지 않는다(예: 2,995원 → 2,995원). 제약 3(설정값은 운영팀이 정한다) 때문에 지금은 문제가 없다. 등급 기준 분기가 더 의도에 맞지만, `TIERS`가 `shop_views.py`에 있어 `member.py`가 가져오면 순환 참조가 생긴다. 수정 파일 범위를 다시 정해야 하므로 이번에는 지적만 한다.
  - 할인율이 정수가 아닌 값(예: 12.5)이면 `price*(100-rate)//100`과 `% 10`이 float로 계산돼 금액이 float로 나올 수 있다(추측: 직접 실행해 보지 않았다). `rules-2.md`는 단위를 %로만 정의하고 정수라고 못 박지 않았다. 지금 설정값(10)과 예시(15)는 정수라 영향이 없다.
  - 배너 줄의 `{% load member %}`가 한 줄 안에 인라인이다(`header_extra.html:11`). 첫 리뷰에 이미 있는 지적이다.

## 추측 · 확인하지 못한 것
- 이 리뷰에서는 `manage.py test` · `check.py`를 돌리지 않았다. 코드와 규칙을 대조한 읽기 검토다.
- 알 수 없는 등급 값의 `KeyError`, 뷰가 `templatetags`를 import하는 구조는 첫 리뷰에 있어 반복하지 않는다.

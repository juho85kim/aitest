# 문제 1 코드 리뷰 (review-diff)

결론: 필수 수정 없음.

| 구분 | 항목 | 결과 | 근거 |
|---|---|---|---|
| 범위 | 수정 파일 안에서만 변경 | 통과 | `git diff baseline-1`: `catalog/models.py` · `catalog/views.py` 2개. `[범위]` 통과 |
| 범위 | 테스트 · 검증 도구 | 그대로 | `git status`에 변경 없음 |
| 기능 | 회귀 테스트 | `[회귀 테스트] 7개 중 7개 통과` | `check.py 1 --label after` |
| 요청 | 재현 테스트(G1) | `[재현 테스트] 1개 중 1개 통과` | 쿼리 수 전체 3,002 → 5, 케이크 103 → 6, 식빵·하드빵 603 → 6 |
| 요청 | 화면 값 | `[화면] 표 해시 4곳 중 4곳 같음` | `check.py 1 --label after` |
| 제약 | 제약 1(페이지 나누기 금지) · 제약 2(결과 저장 금지) | 지킴 | `catalog/views.py:29`: 페이지 나누기 · 캐시 없음, R7 통과 |
| 점검 | `manage.py check` · 마이그레이션 | 이상 없음 | `makemigrations --check`: No changes detected |

## 필수 수정
없음.

## 참고
- `catalog/models.py`의 `stock_total`은 `open_stocks`가 있으면 그것을, 없으면 기존 조회를 쓴다. `catalog/shop_views.py`의 `open_stocks`는 뷰 컨텍스트 변수라 이름만 같고 충돌하지 않는다.
- `rating_summary`는 `self.reviews.all()`에서 숨김 리뷰를 파이썬으로 거른다. 상세 화면은 쿼리 1번으로 같은 값을 낸다(R5 목록 · 상세 통과).
- 측정은 커밋 전(`baseline-1-dirty`)에 했다. 커밋 뒤 `--label after`를 다시 돌리면 기록이 깔끔하다(추측: 결과는 같다).

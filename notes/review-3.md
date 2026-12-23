# 문제 3 코드 리뷰 (review-diff)

결론: 필수 수정 없음.

| 구분 | 항목 | 결과 | 근거 |
|---|---|---|---|
| 범위 | 수정 파일 안에서만 변경 | 통과 | `git status --short`: `M reservations/views.py` 1개. CONTRACT-3 「수정 파일」과 같다. `[범위]` 통과(`check.py 3 --label after --base fixed-2`) |
| 범위 | 테스트 · 검증 도구 | 그대로 | `git diff baseline-3 --stat -- reservations/tests harness` 출력 없음 |
| 범위 | diff 크기 | 2곳 2줄 | `git diff fixed-2`: `views.py` 휴무 분기 · 한도 합계 조건만 바뀜 |
| 기능 | 회귀 테스트 | `[회귀 테스트] 7개 중 7개 통과` | `check.py 3` (영향 범위: 테스트가 없는 기능 0개) |
| 기능 | 그 밖의 테스트 · Django 점검 | `test_3_ids.py — 3개 중 3개 통과` · 이상 없음 | `check.py 3` · `manage.py check` |
| 요청 | 재현 테스트 C1(휴무 요일) | 통과 | `strftime("%w")`(일요일 = 0) → `weekday()`(월요일 = 0). 규칙과 같은 경우 휴무 2/2 |
| 요청 | 재현 테스트 C2(하루 한도) | 통과 | `pickup_at=pickup_at` → `pickup_at__date=pickup_date`. 규칙과 같은 경우 한도 3/3 |
| 제약 | 제약 1(우선순위) | 지킴 | if/elif 순서(수량 → 날짜 → 휴무 → 영업시간 → 2시간 → 한도) 그대로, PRIO 통과 |
| 제약 | 제약 2(저장 · 알림) · 제약 3(문구 · 숫자) | 지킴 | 저장 블록 · 문구 · 상수는 diff에 없다. OK 통과 |
| 점검 | 시간대 | 같은 기준 | `TIME_ZONE="Asia/Seoul"`, `USE_TZ=True`, `timezone.activate` 없음. `__date`는 서울 날짜로 자르고 `status.py:25`의 `localtime(...).date()`와 같은 기준이다 |
| 점검 | 요일 번호 | 같은 정의 | `models.py:14` 「0=월 … 6=일」, `status.py`의 `weekday()`와 같다 |
| 점검 | 한도 합계에 자기 예약 중복 | 없음 | 합계 조회가 저장(`create`)보다 앞이다 |
| 점검 | 테스트 값에 맞춘 분기 · 무관한 코드 | 없음 | 규칙 RP1 · RP6의 일반 형태로 고침 |

## 필수 수정
없음.

## 참고
- 66행의 `pickup_at__date`는 현재 시간대(Asia/Seoul)에 의존한다. 나중에 요청별로 `timezone.activate`를 도입하면 상태표와 기준이 달라질 수 있다. 지금은 문제없다.
- 00:00 · 23:59 경계는 코드 읽기로만 따졌고 그 값을 넣은 테스트는 없다(추측: 결과는 같다). 테스트는 `baseline-3`에 고정이라 수정 단계 밖이다. 필요하면 다음 라운드에서 경계 테스트를 더한다.
- DB 엔진이 sqlite 밖으로 바뀔 때의 `__date` 변환은 확인하지 못했다(추측).
- 다른 매장의 `closed_weekday` seed 값은 직접 확인하지 못했다(추측). 일요일(6)이 휴무인 매장이 있다면 이제 맞게 거절된다.
- 이 리뷰에서는 `--label after`와 `check.py all`을 돌리지 않았다. 해당 출력은 수정 직후 메인 대화에서 돌린 것이다(`check.py all`: 문제 3 회귀 7/7 · 재현 2/2).

---

# 문제 3 두 번째 리뷰 (code-review: Standards · Spec)

결론: 새로 적을 필수 수정 없음. 범위는 `fixed-2` 뒤 작업 트리 변경(`reservations/views.py` 2줄 추가 · 2줄 삭제)이다.

## Standards
- 필수 수정: 없음. 참고: 없음.
- CLAUDE.md 「공통 규칙」: 수정 파일 1개만 바뀌었고, RP1 · RP6의 일반형으로 고쳤다(값에 맞춘 분기 · 상수 없음). `git diff fixed-2`에 테스트 · `harness/` · seed가 없다.
- 「매핑 유지」: `notes/FEATURE_MAP.md`가 `reservations/views.py:reservation_new`를 F-PICKUP-001~009에 이미 연결하고 있어 고칠 곳이 없다.
- smell baseline(Mysterious Name · Duplicated Code · Speculative Generality 등): 해당 없음. `int(strftime("%w"))`가 `weekday()`로 바뀌어 `reservations/status.py`의 요일 읽는 방식과 같아졌다.

## Spec (docs/request-3.md · docs/rules-3.md · CONTRACT-3.md · analysis-3.md)
- 필수 수정: 없음.
- RP1 / E2 / E3: `weekday()`(월 = 0)와 `closed_weekday`(0 = 월)가 같은 체계라 월요일은 거절, 일요일은 받는다. 안내 문구는 그대로다.
- RP6 / E8 / E9: 같은 날 다른 시각의 예약을 더한다. 10 + 3 > 12는 「남은 수량 2개」로 거절, 10 + 2 = 12는 `>` 비교라 완료. 다른 날 예약은 세지 않는다. 저장되는 `pickup_at`과 `__date`가 같은 서울 날짜 기준이라 자정 근처에서도 어긋나지 않는다.
- 제약 1 · 2 · 3: if/elif 우선순위 · 안내 문구와 상수 · 저장과 알림 블록이 diff에 없다. 합계 조회가 저장보다 앞이라 자기 예약이 중복 합산되지 않는다.

## 추측 · 확인하지 못한 것
- 이 리뷰에서는 `manage.py test` · `check.py`를 돌리지 않았다. 통과 여부는 위 첫 리뷰의 값(회귀 7/7 · 재현 2/2)을 따랐고 코드와 규칙을 대조한 읽기 검토다.
- 시간대 의존과 경계 · 다른 DB 엔진 · 다른 매장 seed 값은 첫 리뷰의 「참고」와 같아 반복하지 않는다.

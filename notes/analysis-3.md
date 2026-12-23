# 문제 3 원인 분석

결론: **원인은 서로 다른 두 개**다. 둘 다 `reservations/views.py`의 `reservation_new` 안에 있고, 규칙 판단 블록의 서로 다른 두 줄이다. 한쪽을 고쳐도 다른 쪽은 그대로다.

## 원인 A — 휴무 요일 번호 체계가 어긋난다 (RP1 · C1)

- `reservations/views.py:52` — `int(pickup_date.strftime("%w")) == setting.closed_weekday`
  - `%w`는 일요일 = 0, 월요일 = 1 … 토요일 = 6.
  - 저장값 `closed_weekday`는 월요일 = 0 … 일요일 = 6 (`reservations/models.py:14`, `docs/rules-3.md` RP1).
- 안내 문구(`views.py:53`)는 `WEEKDAYS[closed_weekday]`라서 올바른 월요일 체계다. 그래서 일요일이 걸리면 「월요일」이라고 나온다.
- 같은 요일을 읽는 `reservations/status.py:31`은 `pickup_date.weekday()`를 써서 맞다.

## 원인 B — 하루 한도가 같은 시각의 예약만 더한다 (RP6 · C2)

- `reservations/views.py:68-69` — `Reservation.objects.filter(store=store, product=product, pickup_at=pickup_at)`는 `pickup_at` 정확 일치다.
- 규칙은 「그날 하루」 합계(픽업 날짜, 서울 시각)인데 코드는 「같은 시각」 합계를 센다. 시각이 다르면 `already`가 0이 된다.
- 계산식 `already + quantity > daily_limit`(`views.py:70`)과 안내 문구는 맞다. 합계를 구하는 필터만 틀렸다.

## 세 결과가 나오는 과정

| 결과 | 계산 |
|---|---|
| 월요일(12-07) 예약이 받아진다 | `%w` = 1, `closed_weekday` = 0 → `1 == 0` 거짓 → 휴무 분기를 건너뛰고 저장 |
| 일요일(12-06)이 「월요일 휴무」로 거절된다 | `%w` = 0, `closed_weekday` = 0 → `0 == 0` 참, 문구는 `WEEKDAYS[0]` = 월 |
| 한도 12개인데 20개까지 받아진다 | 11:00에 10개 저장 후 12:00에 10개 요청 → `pickup_at`이 달라 `already` = 0 → `0 + 10 > 12` 거짓 → 저장 |

채택하지 않은 후보: 시간대(UTC · 서울) 문제 — 요일 판단은 입력 날짜 `pickup_date`로, 날짜 범위는 `localtime`으로 하므로 A · B와 무관하다. 설정값 · seed 오류 — `RESERVATION_*`와 `models.py`는 규칙과 일치한다.
(코드를 읽어 계산한 것이며 이 분석에서 실행하지는 않았다. 재현 표는 `harness/CONTRACT-3.md` 「재현」과 일치한다.)

## 추천안

- 수정 파일: `reservations/views.py` 1개
- A: `pickup_date.weekday() == setting.closed_weekday`
- B: 합계 필터를 `pickup_at__date=pickup_date`로 (`USE_TZ=True`, `TIME_ZONE=Asia/Seoul`이라 서울 날짜로 비교된다)
- 안내 문구 · 우선순위 · 저장 · 알림은 그대로 둔다.
- 대안: B를 서울 자정 ~ 다음 날 자정의 `pickup_at__gte` / `__lt` 범위로(결과 같고 코드가 길다). `status.daily_status()` 재사용은 화면 표시용이라 판단에 쓰지 않는다.
- 건드리지 않을 파일: `reservations/status.py` · `models.py` · `seeding.py` · `urls.py` · `bakery/settings.py` · `bakery/diagnostics.py` · `templates/reservations/` · `catalog/` · `harness/`

## 영향 범위

`reservation_new`는 `/reservations/new/` 한 곳에서만 쓴다. 「예약 현황」 표(`status.py`)는 저장된 예약을 읽기만 하며 판단 로직을 공유하지 않는다. 고친 뒤에는 표에 「한도 초과」 행이 새로 생기지 않는다.

체크리스트(`notes/keep-3.md`)에 없는 기능: 「휴무가 아닌 요일은 받는다」(C1의 일부), 「입력이 잘못되면 400」, 「예약 현황 표」. 3단계에서 지킬 기능으로 더할지 정한다.

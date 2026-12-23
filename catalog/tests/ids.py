"""ID 검사 공통 로직: notes/FEATURE_MAP.md와 테스트 주석의 기능 ID · 테스트 ID가 서로 맞는지 본다.

문제 N의 검사 파일(test_N_ids.py)이 이 모듈을 불러 쓴다. 규칙은 CLAUDE.md 「ID 규칙」.
테스트 칸이 빈 행(테스트를 만들기 전인 기능)은 건너뛴다.
"""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MAP_FILE = ROOT / "notes" / "FEATURE_MAP.md"

DOMAINS = {"CATALOG", "PRICING", "PICKUP", "COMMON"}
TYPES = {"FUNC", "REG", "INT", "PERF"}
FEATURE_RE = re.compile(r"^F-([A-Z]+)-(\d{3})$")
TEST_RE = re.compile(r"^T-([A-Z]+)-(\d{3})-([A-Z]+)-(\d{3})$")
TEST_PAIR_RE = re.compile(r"(T-[A-Z]+-\d{3}-[A-Z]+-\d{3})\s*→\s*(\w+)")
COMMENT_IDS_RE = re.compile(r"(F-[A-Z]+-\d{3})\s*·\s*(T-[A-Z]+-\d{3}-[A-Z]+-\d{3})")


def read_map():
    """매핑의 기능 행 → [{"feature": F-ID, "tests": [(T-ID, 테스트 이름)], "raw_tests": 칸 글자}]"""
    rows = []
    for line in MAP_FILE.read_text(encoding="utf-8").splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) < 5 or not cells[0].startswith("F-"):
            continue
        rows.append({"feature": cells[0], "tests": TEST_PAIR_RE.findall(cells[3]), "raw_tests": cells[3]})
    return rows


def read_test_comments(paths):
    """테스트 파일들 → {테스트 함수 이름: (F-ID, T-ID)}  (바로 위 주석에 두 ID가 있는 것만)"""
    found = {}
    for path in paths:
        lines = Path(path).read_text(encoding="utf-8").splitlines()
        for i, line in enumerate(lines):
            m = re.match(r"\s*def (test_\w+)\(", line)
            if not m:
                continue
            above = lines[i - 1] if i else ""
            ids = COMMENT_IDS_RE.search(above)
            if ids:
                found[m.group(1)] = ids.groups()
    return found


def problems_in_ids(domain, test_files):
    """어긋난 곳을 문장 목록으로 돌려준다. 비어 있으면 통과."""
    errors = []
    rows = read_map()
    mine = [r for r in rows if FEATURE_RE.match(r["feature"]) and r["feature"].split("-")[1] == domain]
    comments = read_test_comments(test_files)

    # 1) 형식
    for row in rows:
        m = FEATURE_RE.match(row["feature"])
        if not m or m.group(1) not in DOMAINS:
            errors.append(f"기능 ID 형식 오류: {row['feature']}")
        for tid, _ in row["tests"]:
            t = TEST_RE.match(tid)
            if not t or t.group(1) not in DOMAINS or t.group(3) not in TYPES:
                errors.append(f"테스트 ID 형식 오류: {tid}")
            elif f"F-{t.group(1)}-{t.group(2)}" != row["feature"]:
                errors.append(f"테스트 ID {tid}가 기능 {row['feature']}의 행에 있다")
    for name, (fid, tid) in comments.items():
        if not FEATURE_RE.match(fid) or not TEST_RE.match(tid):
            errors.append(f"{name} 주석의 ID 형식 오류: {fid} · {tid}")
    return mine, comments, errors


def problems_duplicates():
    """매핑 전체에서 기능 ID · 테스트 ID가 겹치는 곳."""
    errors, seen_f, seen_t = [], set(), set()
    for row in read_map():
        if row["feature"] in seen_f:
            errors.append(f"기능 ID 중복: {row['feature']}")
        seen_f.add(row["feature"])
        for tid, _ in row["tests"]:
            if tid in seen_t:
                errors.append(f"테스트 ID 중복: {tid}")
            seen_t.add(tid)
    return errors


def problems_mismatch(domain, test_files):
    """매핑의 (T-ID → 테스트 이름)과 테스트 파일 주석이 어긋나는 곳. 테스트 칸이 빈 행은 건너뛴다."""
    errors = []
    mine, comments, _ = problems_in_ids(domain, test_files)
    in_map = {}
    for row in mine:
        for tid, name in row["tests"]:  # 테스트 칸이 비어 있으면 tests가 비어 건너뛴다
            in_map[name] = (row["feature"], tid)
    for name, (fid, tid) in in_map.items():
        if name not in comments:
            errors.append(f"매핑의 {tid} → {name}: 테스트 파일에 그 함수나 주석이 없다")
        elif comments[name] != (fid, tid):
            errors.append(f"{name}: 매핑은 {fid} · {tid}, 주석은 {comments[name][0]} · {comments[name][1]}")
    for name, (fid, tid) in comments.items():
        if fid.split("-")[1] == domain and name not in in_map:
            errors.append(f"{name}: 주석의 {fid} · {tid}가 매핑에 없다")
    return errors

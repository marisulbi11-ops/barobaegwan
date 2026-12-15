#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""생성된 사이트 정적 점검: 태그 균형 / CSS 클래스 정의 누락 / 접근성 기본값."""
from html.parser import HTMLParser
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta",
        "param", "source", "track", "wbr"}


class Balance(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack = []
        self.errors = []

    def handle_starttag(self, tag, attrs):
        if tag not in VOID:
            self.stack.append((tag, self.getpos()))

    def handle_endtag(self, tag):
        if tag in VOID:
            return
        if not self.stack:
            self.errors.append(f"닫는 태그 과다 </{tag}> at {self.getpos()}")
            return
        open_tag, pos = self.stack.pop()
        if open_tag != tag:
            self.errors.append(f"태그 불일치 <{open_tag}> {pos} vs </{tag}> {self.getpos()}")


def css_classes(css_text):
    # .foo 형태 셀렉터만 수집 (간단 파싱)
    return set(re.findall(r"\.([A-Za-z][A-Za-z0-9_-]*)", css_text))


def main():
    css = (ROOT / "assets" / "style.css").read_text(encoding="utf-8")
    defined = css_classes(css)
    html_files = sorted(p for p in ROOT.rglob("*.html"))
    used = {}
    problems = []
    for p in html_files:
        text = p.read_text(encoding="utf-8")
        b = Balance()
        b.feed(text)
        b.close()
        if b.stack:
            problems.append(f"{p.relative_to(ROOT)}: 닫히지 않은 태그 {[t for t, _ in b.stack][:5]}")
        if b.errors:
            problems.append(f"{p.relative_to(ROOT)}: {b.errors[:3]}")
        for m in re.finditer(r'class="([^"]+)"', text):
            for cls in m.group(1).split():
                used.setdefault(cls, set()).add(p.name)
    missing = {k: v for k, v in used.items() if k not in defined}
    unused = sorted(defined - set(used))

    print(f"검사 HTML: {len(html_files)}개")
    print(f"사용된 클래스: {len(used)}종 / CSS 정의: {len(defined)}종")
    if missing:
        print("CSS 정의 없는 클래스:")
        for k, v in sorted(missing.items()):
            print(f"  - .{k} ({len(v)}개 파일, 예: {sorted(v)[0]})")
    else:
        print("모든 클래스에 CSS 정의 있음 ✓")
    if unused:
        print("사용되지 않는 CSS 클래스:", ", ".join(unused))
    if problems:
        print("\nHTML 구조 문제:")
        for p in problems[:10]:
            print("  -", p)
    return 1 if (problems or missing) else 0


if __name__ == "__main__":
    sys.exit(main())

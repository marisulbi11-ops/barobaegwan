#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""네이버 블로그(chaco21 · 마리오설비) 시공 글에서 사진을 내려받는다.

- RSS(https://rss.blog.naver.com/chaco21.xml)로 글 목록 수집
- '마리오설비' 카테고리(시공 글)만 대상, 창업교육 글 제외
- blog.naver.com/PostView.naver HTML에서 postfiles.pstatic.net 이미지 추출 → cases-raw/
- 결과: cases-raw/posts.json, cases-raw/raw_manifest.json

사용: python3 cases_crawl.py
"""
import json
import re
import subprocess
import time
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
RAW = TOOLS / "cases-raw"
RAW.mkdir(exist_ok=True)
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36")
RSS = "https://rss.blog.naver.com/chaco21.xml"


def get(url: str, timeout=45) -> bytes:
    r = subprocess.run(["curl", "-sL", "--max-time", str(timeout), "-A", UA, url],
                       capture_output=True)
    return r.stdout


def clean(m):
    if not m:
        return ""
    t = m.group(1).strip()
    t = re.sub(r"^<!\[CDATA\[(.*)\]\]>$", r"\1", t, flags=re.S)
    return t.strip()


def collect_posts():
    raw = get(RSS).decode("utf-8", "ignore")
    posts = []
    for it in re.findall(r"<item>(.*?)</item>", raw, re.S):
        url = clean(re.search(r"<link>(.*?)</link>", it, re.S))
        log_no = re.search(r"/(\d{6,})", url)
        posts.append({
            "logNo": log_no.group(1) if log_no else "",
            "url": url,
            "title": clean(re.search(r"<title>(.*?)</title>", it, re.S)),
            "date": clean(re.search(r"<pubDate>(.*?)</pubDate>", it, re.S)),
            "category": clean(re.search(r"<category>(.*?)</category>", it, re.S)),
        })
    return posts


def main():
    posts = collect_posts()
    json.dump(posts, open(RAW / "posts.json", "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    targets = [p for p in posts if p["category"] == "마리오설비"]
    print(f"글 {len(posts)}개 중 시공 글 {len(targets)}개")

    mf = RAW / "raw_manifest.json"
    manifest = json.load(open(mf, encoding="utf-8")) if mf.exists() else {}
    for post in targets:
        log = post["logNo"]
        if manifest.get(log, {}).get("images"):
            print(f"{log} 이미 있음 ({len(manifest[log]['images'])}장)")
            continue
        text = get(f"https://blog.naver.com/PostView.naver?blogId=chaco21&logNo={log}&redirect=Dlog") \
            .decode("utf-8", "ignore")
        cands = re.findall(r"https://postfiles\.pstatic\.net/[^\"'\s<>\\]+", text)
        files, seen = [], set()
        for c in cands:
            base = c.split("?")[0]
            name = base.rsplit("/", 1)[-1]
            if re.search(r"\.(jpe?g|png)$", name, re.I) and base not in seen:
                seen.add(base)
                files.append(base)
        got = []
        for i, u in enumerate(files[:14], 1):
            dest = RAW / f"{log}_{i:02d}.jpg"
            if not dest.exists() or dest.stat().st_size < 8000:
                data = get(u + "?type=w966")
                if len(data) < 8000:
                    continue
                dest.write_bytes(data)
            got.append({"file": dest.name, "src": u, "bytes": dest.stat().st_size})
            time.sleep(0.1)
        manifest[log] = {"title": post["title"], "date": post["date"], "images": got}
        json.dump(manifest, open(mf, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print(f"{log} {len(got):2d}장 | {post['title'][:52]}")
        time.sleep(0.25)

    print("총", sum(len(v["images"]) for v in manifest.values()), "장")


if __name__ == "__main__":
    main()

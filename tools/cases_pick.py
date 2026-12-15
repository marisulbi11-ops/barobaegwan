#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""내려받은 시공 사진을 골라 사이트용으로 재가공한다.

- 얼굴 검출(YuNet, yunet.onnx) → 얼굴이 잡히면 제외
- 하단 5% 크롭(워터마크 여지 제거) → 가로 최대 900px → JPEG q80, EXIF 제거
- 포스트 제목 기반 업종 분류(업종별 14장), 새 파일명 case-{업종}-{번호}.jpg
- 결과: ../assets/cases/*.jpg + ../assets/cases/cases.json

사용: python3 cases_pick.py
필요: pip install pillow opencv-python-headless numpy  +  같은 폴더에 yunet.onnx
"""
import json
import shutil
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

TOOLS = Path(__file__).resolve().parent
RAW = TOOLS / "cases-raw"
OUT = TOOLS.parent / "assets" / "cases"
MODEL = TOOLS / "yunet.onnx"

# 포스트별 업종 라벨 (첫 번째가 대표 업종). 창업교육 글·학교 촬영 글은 제외.
POST_CATS = {
    "224484647829": ["sinseol", "bangsu"], "224450906505": ["bangsu"],
    "224425070912": ["sinseol"], "224412093042": ["suri", "sinseol"],
    "224412084368": ["suri"], "224406836892": ["bangsu", "suri"],
    "224405815573": ["suri"], "224405787718": ["suri", "sinseol"],
    "224405762723": ["suri"], "224383143868": ["sinseol", "bangsu"],
    "224383109638": ["sinseol"], "224341471928": ["sinseol"],
    "224341455877": ["hasugu", "suri"], "224341424483": ["sinseol", "suri"],
    "224334403627": ["suri", "bangsu"], "224327805257": ["hasugu"],
    "224323111528": ["nusu", "bangsu"], "224321562175": ["nusu", "bangsu"],
    "224313725249": ["suri"], "224306923540": ["hasugu", "sinseol"],
    "224306898237": ["hasugu"], "224298720811": ["sinseol", "suri"],
    "224296738857": ["sinseol", "hasugu", "bangsu"], "224296642907": ["sinseol", "hasugu", "bangsu"],
    "224292095353": ["hasugu", "suri"], "224281487770": ["suri", "bangsu"],
    "224277468107": ["suri"], "224274823189": ["sinseol", "hasugu"],
}
# 육안 검수에서 뺀 사진(작업자 신체가 크게 잡히거나 흐린 컷)
EXCLUDE = {
    "224323111528_05.jpg", "224341455877_02.jpg", "224296738857_01.jpg",
    "224296738857_02.jpg", "224296738857_03.jpg", "224405787718_02.jpg",
    "224405787718_08.jpg", "224425070912_03.jpg", "224425070912_04.jpg",
    "224306923540_01.jpg", "224484647829_04.jpg",
}

MAX_PER_CAT = 14
MAX_PER_POST_CAT = 3
MAX_W = 900
CROP_BOTTOM = 0.05

_det = cv2.FaceDetectorYN_create(str(MODEL), "", (320, 320), 0.55)


def has_face(arr) -> int:
    h, w = arr.shape[:2]
    _det.setInputSize((w, h))
    total = 0
    for img in (arr, cv2.flip(arr, 1)):
        _, faces = _det.detect(img)
        if faces is not None:
            total += len(faces)
    return total


def usable(path: Path):
    try:
        im = Image.open(path).convert("RGB")
    except Exception:
        return None
    w, h = im.size
    if w < 640 or h < 420 or not (0.75 <= w / h <= 2.0):
        return None
    arr = np.array(im)
    if has_face(arr) or float(cv2.cvtColor(arr, cv2.COLOR_RGB2GRAY).std()) < 22:
        return None
    return im


def main():
    manifest = json.load(open(RAW / "raw_manifest.json", encoding="utf-8"))
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir(parents=True)

    buckets = {c: [] for c in ("nusu", "hasugu", "bangsu", "suri", "sinseol")}
    per = {}
    for log, meta in manifest.items():
        cats = POST_CATS.get(log)
        if not cats:
            continue
        for img in meta["images"]:
            if img["file"] in EXCLUDE:
                continue
            p = RAW / img["file"]
            if not p.exists():
                continue
            for cat in cats:
                key = (log, cat)
                if per.get(key, 0) >= MAX_PER_POST_CAT or len(buckets[cat]) >= MAX_PER_CAT:
                    continue
                im = usable(p)
                if not im:
                    break
                per[key] = per.get(key, 0) + 1
                buckets[cat].append({"src": img["file"], "post": log, "im": im})
                break

    out = {}
    for cat, items in buckets.items():
        saved = []
        for n, it in enumerate(items, 1):
            im = it["im"]
            w, h = im.size
            im = im.crop((0, 0, w, h - int(h * CROP_BOTTOM)))
            w2, h2 = im.size
            if w2 > MAX_W:
                im = im.resize((MAX_W, int(h2 * MAX_W / w2)), Image.LANCZOS)
            clean = Image.new("RGB", im.size)
            clean.paste(im)
            name = f"case-{cat}-{n:02d}.jpg"
            clean.save(OUT / name, "JPEG", quality=80, optimize=True, progressive=True)
            saved.append({"file": name, "w": clean.size[0], "h": clean.size[1], "post": it["post"]})
        out[cat] = saved
        print(f"{cat:8s} {len(saved):2d}장")

    json.dump(out, open(OUT / "cases.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("저장 위치:", OUT)


if __name__ == "__main__":
    main()

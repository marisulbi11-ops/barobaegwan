#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
바로배관 정적 사이트 빌더
================================================================
실제 외부 배포용 SEO/AEO/GEO 정적 사이트를 생성합니다.

  python3 build.py                        # https://barobaegwan.com 기준 전체 생성
  python3 build.py --domain https://barobaegwan.com
  python3 build.py --verify               # 생성 후 검증만 (파일 수·URL 수·링크·JSON-LD)
  python3 build.py --ga4 G-XXXXXXXXXX     # GA4 측정 ID 삽입
  python3 build.py --gsc  abc123...       # 구글 서치콘솔 소유 확인 메타
  python3 build.py --naver abcd1234...    # 네이버 서치어드바이저 소유 확인 메타

도메인을 바꿀 때는 위 --domain 인자만 주거나 아래 DEFAULT_DOMAIN 한 줄만 고친 뒤
다시 실행하면 canonical, og:url, sitemap.xml, robots.txt가 한 번에 갱신됩니다.

생성 결과
  index.html                 메인 (5대 분야 / 투명 견적 4단계 / 빠른 견적 폼 / FAQ)
  services/{slug}.html       분야별 상세 5개
  area/index.html            지역별 안내 허브 (40개 지역 × 5개 업종 링크)
  area/{지역}-{업종}.html    지역×증상 페이지 200개
  privacy.html               개인정보처리방침
  404.html                   오류 페이지
  sitemap.xml, robots.txt
  assets/style.css, assets/main.js, assets/favicon.svg

배포 전 채워야 하는 값은 아래 [배포 설정] 구역에 모아 두었습니다.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import date
from html import escape
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parent

# ══════════════════════════════════════════════════════════════
# [배포 설정] 배포 전에 이 구역만 확인하면 됩니다.
# ══════════════════════════════════════════════════════════════
DEFAULT_DOMAIN = "https://barobaegwan.com"   # 확정 도메인 (또는 --domain 인자)
BRAND = "바로배관"
BRAND_TAGLINE = "누수 · 하수구 · 방수 · 배관 전문"
PHONE = "010-9802-7755"   # 대표 상담 번호 (비우면 전화 버튼이 자동으로 숨겨집니다)

# ── 검색·분석 연동 슬롯 (값을 채우면 전 페이지 <head>에 자동 삽입) ──
GA4_ID = ""              # 예: "G-XXXXXXXXXX"  (Google Analytics 4 측정 ID)
GSC_VERIFICATION = ""    # 예: "abc123..."  (Google Search Console 소유 확인 코드)
NAVER_VERIFICATION = ""  # 예: "abcd1234..."  (네이버 서치어드바이저 소유 확인 코드)
KAKAO_URL = ""        # 예: "https://pf.kakao.com/_xxxxxxxx"
FORM_ENDPOINT = ""    # 예: "https://formspree.io/f/xxxxxxxx" (비우면 문자 전송/복사 안내로 동작)

# 사업자 정보 — 값이 있는 항목만 푸터에 표시됩니다. (전자상거래법상 표시 항목)
BIZ = {
    "상호": BRAND,
    "대표": "",
    "사업자등록번호": "",
    "주소": "",
    "고객센터": "",
    "이메일": "",
}

SIDO_META = {
    "서울": {"code": "KR-11", "order": 0, "full": "서울특별시"},
    "경기": {"code": "KR-41", "order": 1, "full": "경기도"},
    "인천": {"code": "KR-28", "order": 2, "full": "인천광역시"},
}

# ══════════════════════════════════════════════════════════════
# 5대 전문 분야
# ══════════════════════════════════════════════════════════════
SERVICES = [
    {
        "slug": "nusu",
        "name": "누수탐지",
        "full": "정밀 누수탐지",
        "emoji": "💧",
        "icon": "M12 3s6 6.6 6 11a6 6 0 0 1-12 0c0-4.4 6-11 6-11z",
        "tag": "원인부터 찾아 최소 개방으로",
        "meta": "청음·열화상·공기압·가스식 탐지로 누수 지점을 먼저 특정하고, 필요한 구간만 열어 수리합니다.",
        "home_desc": "아랫집 천장 물 자국, 계량기 미세 회전, 보일러 압력 저하. 계통을 분리해 누수 지점을 먼저 특정합니다.",
        "lead": [
            "벽과 천장에 물 자국이 번지거나 아랫집에서 누수 연락이 오면, 원인을 모른 채 뜯는 것이 가장 큰 손실입니다. "
            "바로배관은 계통을 분리해 누수 지점을 먼저 특정하고, 수리에 꼭 필요한 구간만 최소한으로 개방합니다.",
            "급수·온수·난방·배수 계통을 나눠 점검해 배관 누수인지, 방수층 파손인지, 결로인지 구분한 뒤 "
            "작업 범위와 비용을 작업 전에 확정합니다.",
        ],
        "equip": [
            ("청음식 탐지", "벽체·바닥 속 누수음을 증폭해 위치를 좁힙니다."),
            ("열화상 카메라", "온도 차로 물이 스며든 면적과 방향을 확인합니다."),
            ("공기압 테스트", "콤프레샤로 계통을 가압해 미세 누설을 잡아냅니다."),
            ("가스식 탐지", "물 대신 추적 가스로 누설 지점을 정밀 확인합니다."),
            ("배관 내시경", "관 내부 부식과 이음부 상태를 직접 확인합니다."),
        ],
        "check": [
            "아랫집 천장에 물 자국이나 물방울이 생겼다",
            "물을 쓰지 않는데 수도 계량기가 조금씩 돈다",
            "보일러 압력이 자주 떨어져 보충수를 넣게 된다",
            "벽지·몰탈이 젖고 곰팡이 냄새가 올라온다",
            "온수를 틀 때만 특정 구간에서 물이 배어 나온다",
            "화장실 바닥 줄눈이나 문지방 밑이 축축하다",
        ],
        "steps": [
            ("접수·사진 확인", "증상 사진과 계량기 상태, 아래층 피해 여부를 먼저 확인해 필요한 장비와 방문 시간을 정합니다."),
            ("계통 분리·탐지", "급수·온수·난방·배수를 각각 분리해 어느 계통에서 새는지부터 좁힙니다."),
            ("지점 특정·견적 확정", "탐지 결과와 사진을 보여 드리고 보수 범위·마감 포함 여부를 작업 전에 확정합니다."),
            ("최소 개방 보수", "필요한 구간만 열어 보수하고 미장·타일·도배 복구 후 가압·담수 테스트로 확인합니다."),
        ],
        "price": [
            ("출장·진단", "탐지 실패 시 정산 기준과 재방문 조건을 방문 전에 안내합니다."),
            ("탐지 장비·범위", "청음·열화상·가스식 중 어떤 장비를 쓰는지, 추가 비용이 붙는지 명시합니다."),
            ("보수 범위", "부분 보수와 구간 교체를 나눠 자재 규격과 함께 제시합니다."),
            ("마감 복구", "미장·타일·도배 포함 여부와 하자 보증 기간을 구분해 안내합니다."),
        ],
        "faq": [
            ("{name} 누수탐지 비용은 어떻게 정해지나요?",
             "출장·진단비와 탐지 범위, 보수 범위, 마감 복구비를 나눠 안내합니다. {short} 방문 전에 증상 사진을 보내 주시면 예상 범위를 먼저 알려 드리고, 탐지 후 확정 견적을 드립니다."),
            ("탐지만 하고 수리는 나중에 해도 되나요?",
             "가능합니다. 누수 지점과 원인, 계통을 정리한 탐지 결과와 사진을 드리기 때문에 보험 청구나 관리사무소 협의, 다른 업체 비교에도 그대로 쓰실 수 있습니다."),
            ("{name} 아파트 층간 누수는 어디까지 제 책임인가요?",
             "세대 내부 급수·난방 배관은 세대주 책임인 경우가 많고, 공용 배관과 입상관은 관리사무소 협의가 필요합니다. 탐지 결과로 책임 구간을 먼저 구분해 드립니다."),
        ],
        "local_angle": "이런 {short} 환경에서는 세대 내부 배관과 공용 입상관을 먼저 구분해야 층간 누수 책임 구간을 정확히 잡을 수 있습니다.",
    },
    {
        "slug": "hasugu",
        "name": "하수구·고압세척",
        "full": "하수구 막힘·고압세척",
        "emoji": "🌀",
        "icon": "M4 9h16M4 9a8 8 0 0 0 16 0M8 9v6a4 4 0 0 0 8 0V9",
        "tag": "내시경으로 확인하고 고압세척으로",
        "meta": "막힘 위치를 배관 내시경으로 확인하고 엔진 고압세척으로 뚫은 뒤 구배·트랩까지 점검합니다.",
        "home_desc": "수동 스프링으로 뚫어도 다시 막히는 기름 슬러지·이물질을 내시경으로 확인하고 고압세척합니다.",
        "lead": [
            "수동 스프링으로 뚫어도 며칠 만에 다시 막히는 하수구는 기름 슬러지나 이물질이 관벽에 붙어 있는 경우가 많습니다. "
            "바로배관은 배관 내시경으로 막힘 위치와 원인을 먼저 확인하고, 엔진 고압세척기로 관경에 맞춰 세척합니다.",
            "싱크대·화장실·베란다부터 상가 주방 메인 횡주관까지, 작업 전후 내부 영상을 비교해 드리고 "
            "재발 방지를 위한 구배·트랩 상태도 함께 점검합니다.",
        ],
        "equip": [
            ("배관 내시경", "관 내부를 직접 보며 막힘 원인과 위치를 확인합니다."),
            ("엔진 고압세척기", "관경에 맞는 압력과 노즐로 관벽 기름때를 밀어냅니다."),
            ("플렉스 샤프트", "고압세척으로 풀리지 않는 이물질을 기계적으로 걷어냅니다."),
            ("트랩·횡주관 점검", "냄새 역류와 반복 막힘의 원인을 함께 봅니다."),
            ("통수 테스트", "작업 전후 배수 속도를 비교해 결과를 확인합니다."),
        ],
        "check": [
            "싱크대·세면대 물이 천천히 빠지거나 올라온다",
            "화장실 바닥 배수구에서 냄새가 올라온다",
            "상가 주방 메인 하수구가 반복해서 막힌다",
            "스프링으로 뚫어도 며칠 안에 다시 막힌다",
            "세탁실·베란다 배수구에 물이 고인다",
            "비가 오면 오수가 역류하거나 냄새가 심해진다",
        ],
        "steps": [
            ("접수·증상 확인", "막힌 위치와 반복 여부, 건물 층수와 관경을 확인해 필요한 장비를 정합니다."),
            ("내시경 확인", "배관 내부를 직접 보며 기름 슬러지·이물질·관 파손·구배 문제를 구분합니다."),
            ("고압세척·관통", "관경에 맞는 노즐과 압력으로 세척하고 필요하면 샤프트로 잔여물을 걷어냅니다."),
            ("통수 확인·점검", "작업 전후 내부 영상과 통수 테스트로 결과를 확인하고 트랩·구배를 점검합니다."),
        ],
        "price": [
            ("출장·기본 작업", "막힘 위치와 소요 시간 기준, 추가 연장 시 시간당 기준을 미리 안내합니다."),
            ("내시경·장비", "내시경 확인과 고압세척 장비 사용료 포함 여부를 구분합니다."),
            ("관통 범위", "싱크대 단일 배수인지 메인 횡주관인지에 따라 작업 범위와 비용이 달라집니다."),
            ("재발 대응", "구배 보정이나 관 교체가 필요한 경우 별도 견적으로 안내합니다."),
        ],
        "faq": [
            ("{name} 하수구 막힘 비용은 얼마인가요?",
             "막힌 위치와 관경, 작업 시간에 따라 달라집니다. {short} 방문 전에 배수구 사진과 반복 여부를 알려 주시면 예상 범위를 먼저 안내하고, 현장 확인 후 확정 견적을 드립니다."),
            ("내시경 촬영은 꼭 필요한가요?",
             "반복 막힘이라면 권합니다. 관 내부를 보지 않으면 기름 슬러지인지 관 파손·구배 문제인지 알 수 없어 같은 곳을 다시 뚫게 되는 경우가 많습니다."),
            ("상가 주방 하수구는 얼마나 자주 관리해야 하나요?",
             "기름 사용량이 많은 주방은 6~12개월 간격 고압세척을 권합니다. {short}에서 배수 사용이 많은 현장은 정기 세척만으로 긴급 막힘 비용을 줄일 수 있습니다."),
        ],
        "local_angle": "이런 {short} 환경에서는 반복 막힘의 원인을 내시경으로 먼저 확인해 관경·구배·기름 슬러지 중 무엇이 문제인지 나눠야 재발을 줄일 수 있습니다.",
    },
    {
        "slug": "bangsu",
        "name": "방수공사",
        "full": "화장실·베란다·옥상 방수",
        "emoji": "🛡️",
        "icon": "M12 3l7 3v6c0 4.2-2.9 7.6-7 9-4.1-1.4-7-4.8-7-9V6l7-3z",
        "tag": "철거가 필요한지부터 구분합니다",
        "meta": "배관 누수와 방수층 파손을 구분해, 전체 철거 없이 잡을 수 있는 범위와 시공 기간을 먼저 안내합니다.",
        "home_desc": "전체 철거가 필요한 경우와 부분 방수·코킹으로 잡히는 경우를 구분해 불필요한 공사비를 줄입니다.",
        "lead": [
            "화장실·베란다·옥상 누수는 배관 문제와 방수층 문제가 겉으로 비슷하게 보입니다. "
            "바로배관은 먼저 원인을 구분해 전체 철거가 필요한 경우와 부분 보수·코킹으로 해결되는 경우를 나눠, 불필요한 공사비가 나가지 않게 합니다.",
            "도막·침투성 방수와 줄눈·코킹, 옥상 우레탄까지 현장 상태에 맞춰 시공하고 "
            "철거 면적·방수 횟수·양생 기간을 작업 전에 문서로 안내합니다.",
        ],
        "equip": [
            ("욕실 도막방수", "바탕 정리 후 도막을 여러 회 겹쳐 시공합니다."),
            ("침투성 방수", "모체에 스며들어 균열을 막는 방식입니다."),
            ("줄눈·코킹", "타일 줄눈과 배관 관통부를 탄성 실링으로 보강합니다."),
            ("옥상 우레탄 방수", "물이 고이는 부위의 구배와 배수구를 함께 정리합니다."),
            ("담수 테스트", "물을 채워 누수 여부를 최종 확인합니다."),
        ],
        "check": [
            "화장실 문지방 밑으로 물이 새어 나온다",
            "아래층 천장 물 자국이 화장실 위치와 겹친다",
            "옥상·테라스 바닥에 물이 고이고 방수층이 들떴다",
            "베란다 배수구 주변으로 물이 스며든다",
            "타일 줄눈이 벌어지고 곰팡이가 반복된다",
            "리모델링 후 1~2년 안에 같은 곳에서 누수가 다시 생겼다",
        ],
        "steps": [
            ("원인 구분", "배관 누수인지 방수층 파손인지 먼저 확인해 공사 범위를 정합니다."),
            ("범위·기간 확정", "철거 면적, 방수 재료와 횟수, 양생 기간을 작업 전에 안내합니다."),
            ("방수 시공", "바탕 정리와 구배 확인 후 도막·침투성 방수를 정해진 횟수만큼 시공합니다."),
            ("마감·테스트", "타일·위생도기 마감 후 담수 테스트로 누수 여부를 확인합니다."),
        ],
        "price": [
            ("진단", "배관 누수와 방수층 파손을 구분하는 진단 범위와 비용을 먼저 안내합니다."),
            ("철거·면적", "철거 범위와 폐기물 처리 포함 여부를 면적 기준으로 제시합니다."),
            ("방수 재료·횟수", "도막·침투성·우레탄 중 어떤 재료를 몇 회 시공하는지 명시합니다."),
            ("마감·보증", "타일·위생도기 재설치와 하자 보증 기간을 구분해 안내합니다."),
        ],
        "faq": [
            ("{name} 화장실 방수, 전체 철거가 꼭 필요한가요?",
             "아닙니다. 배관 누수이거나 줄눈·코킹 문제라면 부분 보수로 해결되는 경우가 많습니다. {short} 현장에서는 원인을 먼저 구분한 뒤 철거가 필요한지 판단해 드립니다."),
            ("공사 기간과 양생은 얼마나 걸리나요?",
             "부분 코킹은 반나절, 화장실 전체 방수는 철거·방수·양생·타일 마감까지 보통 4~7일이 걸립니다. 양생 중에 물을 쓰면 재시공이 필요하므로 일정을 미리 안내합니다."),
            ("방수 후 보증은 어떻게 되나요?",
             "사용 재료와 시공 범위에 따라 보증 기간을 문서로 안내하고, 하자 발생 시 무상 재시공 또는 보수로 처리합니다."),
        ],
        "local_angle": "이런 {short} 환경에서는 배관 누수와 방수층 파손을 먼저 구분해야 불필요한 전체 철거를 피할 수 있습니다.",
    },
    {
        "slug": "suri",
        "name": "배관 수리",
        "full": "배관 수리·동파·기구 교체",
        "emoji": "🔧",
        "icon": "M14 4a4 4 0 0 0-5.2 5.2L4 14v6h6l4.8-4.8A4 4 0 0 0 20 10l-3 3-3-3 3-3a4 4 0 0 0-3-3z",
        "tag": "당일 수리, 자재 규격까지 맞춰서",
        "meta": "수전·밸브·변기·분배기·배수펌프 고장과 겨울철 동파를 현장 배관 재질에 맞춰 당일 수리합니다.",
        "home_desc": "노후 배관 부식, 겨울철 동파, 매립 수전·밸브·변기·배수펌프 고장까지 당일 교체·수리합니다.",
        "lead": [
            "수도꼭지와 밸브에서 물이 새고, 겨울이면 동파로 물이 나오지 않고, 변기 물탱크가 계속 물을 흘리는 일은 "
            "작아 보여도 수도요금과 피해로 이어집니다. 바로배관은 현장 배관 재질을 확인해 규격이 맞는 부속으로 수리합니다.",
            "PB·XL·동관·PVC 등 배관 종류에 따라 이음 방식이 달라 규격이 맞지 않으면 같은 곳을 다시 뜯게 됩니다. "
            "부속 규격과 정품 여부를 먼저 확인하고 작업 후 누수 테스트까지 진행합니다.",
        ],
        "equip": [
            ("동파 해빙·교체", "얼어붙은 관을 손상 없이 해빙하고 교체 여부를 판단합니다."),
            ("수전·밸브 교체", "매립 수전과 앵글밸브, 샤워 밸브까지 교체합니다."),
            ("분배기 교체", "난방 분배기 누수와 유량 불균형을 함께 잡습니다."),
            ("배수펌프", "오수·배수펌프 작동 이상과 소음 원인을 확인합니다."),
            ("압력 테스트", "교체 후 가압해 이음부 누수를 확인합니다."),
        ],
        "check": [
            "수도꼭지·샤워기·밸브에서 물이 한 방울씩 샌다",
            "겨울철에 물이 나오지 않거나 관이 얼었다",
            "변기 물탱크에서 물이 계속 흘러 요금이 늘었다",
            "분배기·매립 배관 주변 벽이 젖어 있다",
            "배수펌프가 작동하지 않거나 소음이 심하다",
            "수전을 새것으로 바꾸고 싶은데 규격을 모르겠다",
        ],
        "steps": [
            ("접수·사진 확인", "고장 부위 사진과 배관 재질, 사용 연수를 확인해 필요한 부속을 준비합니다."),
            ("현장 확인", "밸브 차단과 누수 지점 확인 후 교체·보수 방법을 정합니다."),
            ("수리·교체", "규격에 맞는 정품 부속으로 교체하고 이음부를 조여 마감합니다."),
            ("통수·누수 테스트", "물을 통수해 압력과 누수, 배수 상태를 확인하고 뒷정리합니다."),
        ],
        "price": [
            ("출장·기본 수리", "방문 기본 작업 범위와 추가 작업 시 기준을 미리 안내합니다."),
            ("부속·자재", "수전·밸브·분배기 등 부속 가격과 정품 여부를 구분해 제시합니다."),
            ("배관 교체 범위", "부분 보수와 구간 교체를 나눠 자재 규격과 함께 안내합니다."),
            ("동파·긴급", "야간·휴일 여부와 해빙 후 교체 필요성에 따라 달라집니다."),
        ],
        "faq": [
            ("{name} 배관 수리, 오늘 바로 가능한가요?",
             "{short} 지역은 당일 방문이 대부분 가능합니다. 부속 재고가 필요한 교체 건은 사진을 보내 주시면 규격을 미리 확인해 방문 횟수를 줄입니다."),
            ("수전만 교체해도 되나요?",
             "가능합니다. 다만 매립 배관과 연결부가 노후했다면 교체 후 누수가 생길 수 있어 연결 상태를 함께 확인합니다."),
            ("겨울철 동파는 어떻게 대응해야 하나요?",
             "밸브를 잠그고 급히 데우지 말고 먼저 문의해 주세요. 토치로 직접 녹이면 관이 터질 수 있어, 해빙 후 교체 여부를 판단해야 합니다."),
        ],
        "local_angle": "이런 {short} 환경에서는 노후 배관 재질(PB·XL·동관·PVC)을 확인해 부속 규격을 맞춰야 재수리 없이 마무리됩니다.",
    },
    {
        "slug": "sinseol",
        "name": "배관 신설",
        "full": "배관 신설·증설·상가 설비",
        "emoji": "🏗️",
        "icon": "M4 20V9l8-5 8 5v11M4 20h16M9 20v-6h6v6",
        "tag": "도면 기준으로 구배까지 설계",
        "meta": "상가 주방·화장실 증설에 따른 급배수 신설과 바닥 홈파기, 분배기·펌프까지 도면 기준으로 시공합니다.",
        "home_desc": "식당·카페·사무실 리모델링의 급배수 신설, 바닥 홈파기, 배관 이설을 도면 기준으로 시공합니다.",
        "lead": [
            "식당·카페·사무실 리모델링에서 배관 신설은 인테리어 일정과 맞물려 늦어지면 전체 공정이 밀립니다. "
            "바로배관은 도면과 기존 설비 위치를 먼저 검토해 급수·배수 구배와 통기까지 계산한 뒤 시공합니다.",
            "상가 주방 신설, 화장실·욕실 증설, 바닥 홈파기(컷팅), 배관 이설, 분배기·펌프 설치까지 한 흐름으로 진행하고 "
            "완공 전 통수·누수 테스트를 반드시 거칩니다.",
        ],
        "equip": [
            ("상가 주방 급배수", "조리대·식기세척기·그리스트랩 위치에 맞춰 배관을 잡습니다."),
            ("화장실 증설", "대변기·소변기·세면기 배수와 통기 계획을 함께 세웁니다."),
            ("바닥 홈파기", "구조와 마감 두께를 확인해 깊이와 노선을 정합니다."),
            ("분배기·펌프", "급수 분배와 배수 양정을 계산해 용량을 선정합니다."),
            ("도면 검토", "기존 설비 도면과 실측을 대조해 간섭을 줄입니다."),
        ],
        "check": [
            "식당·카페 주방에 급수·배수 배관을 새로 넣어야 한다",
            "화장실이나 욕실을 하나 더 만들 계획이다",
            "사무실·상가 배관 위치를 옮겨야 한다",
            "인테리어 일정에 맞춰 배관 공정 순서를 정해야 한다",
            "기존 배수관으로 용량이 감당이 안 될 것 같다",
            "신설 후 검사·테스트 자료가 필요하다",
        ],
        "steps": [
            ("현장·도면 검토", "기존 설비 용량과 배관 위치, 구배 가능성을 도면과 실측으로 확인합니다."),
            ("설계·견적 확정", "관경·구배·통기 계획과 자재, 홈파기 범위를 정리해 견적을 확정합니다."),
            ("시공", "바닥 홈파기와 배관 신설, 분배기·펌프 설치를 인테리어 공정에 맞춰 진행합니다."),
            ("테스트·마감", "통수·가압 테스트로 누수를 확인하고 몰탈·마감 복구까지 진행합니다."),
        ],
        "price": [
            ("현장·도면 검토", "도면 유무와 실측 필요 범위를 먼저 안내합니다."),
            ("관경·자재", "급수·배수 관경과 자재 등급, 분배기·펌프 포함 여부를 명시합니다."),
            ("홈파기·복구", "바닥 컷팅 면적과 몰탈·마감 복구 범위를 구분합니다."),
            ("일정·검사", "인테리어 공정 연동 일정과 통수·누수 테스트, 검사 자료 제공 여부를 안내합니다."),
        ],
        "faq": [
            ("도면 없이도 {name} 배관 신설이 가능한가요?",
             "가능합니다. 현장 실측으로 기존 배관 위치와 구배를 확인해 계획을 세웁니다. {short}처럼 기존 설비가 복잡한 현장은 실측 후 관경과 통기 계획을 먼저 정리해 드립니다."),
            ("인테리어와 공사 순서는 어떻게 맞추나요?",
             "철거 후 바닥 홈파기와 배관 신설을 먼저 하고, 몰탈 복구 뒤 타일·마감 공정으로 넘어가는 순서가 일반적입니다. 공정표를 함께 맞춰 일정 지연을 줄입니다."),
            ("신설 후 누수 테스트는 어떻게 하나요?",
             "가압 테스트와 통수 테스트를 진행하고 결과를 사진으로 남겨 드립니다. 검사나 인테리어 업체 확인에 필요하면 자료로 정리해 드립니다."),
        ],
        "local_angle": "이런 {short} 환경에서는 기존 설비 용량과 구배, 통기관 조건을 먼저 확인해야 증설 후 역류·배수 지연이 생기지 않습니다.",
    },
]

# ══════════════════════════════════════════════════════════════
# 지역 (서울 25 + 경기 10 + 인천 5 = 40)
# ══════════════════════════════════════════════════════════════
REGIONS = [
    # ── 서울 25개 자치구
    ("seoul-gangnam-gu", "강남구", "서울", "대형 아파트와 오피스텔, 상가가 밀집해 층간 누수와 상가 주방 배수 문의가 꾸준합니다."),
    ("seoul-gangdong-gu", "강동구", "서울", "고덕·암사 일대 신축 아파트와 노후 빌라가 섞여 있어 배관 상태 편차가 큰 지역입니다."),
    ("seoul-gangbuk-gu", "강북구", "서울", "수유·미아 일대 다세대·단독주택이 많아 노후 급수관 교체와 동파 수리가 자주 발생합니다."),
    ("seoul-gangseo-gu", "강서구", "서울", "마곡 신축 오피스텔·아파트와 화곡동 빌라촌이 함께 있어 증상별로 필요한 장비가 크게 갈립니다."),
    ("seoul-gwanak-gu", "관악구", "서울", "봉천·신림 대학가 원룸과 다세대가 밀집해 하수구 막힘과 소규모 배관 수리가 많은 지역입니다."),
    ("seoul-gwangjin-gu", "광진구", "서울", "건대입구 상가·오피스텔과 자양·구의 아파트가 인접해 상가 배수와 세대 배관 문의가 함께 들어옵니다."),
    ("seoul-guro-gu", "구로구", "서울", "구로디지털단지 업무용 건물과 개봉·고척 주거지가 섞여 있어 건물마다 배관 노후도가 다릅니다."),
    ("seoul-geumcheon-gu", "금천구", "서울", "시흥대로변 상가·공장형 건물과 독산동 주택이 밀집해 배수관 용량과 구배 문제가 자주 나옵니다."),
    ("seoul-nowon-gu", "노원구", "서울", "상계·중계 대단지 아파트가 많아 노후 급수관 교체와 층간 누수 상담이 꾸준합니다."),
    ("seoul-dobong-gu", "도봉구", "서울", "쌍문·방학의 노후 아파트와 빌라가 많아 겨울철 동파와 배관 수리 문의가 집중됩니다."),
    ("seoul-dongdaemun-gu", "동대문구", "서울", "장안·전농 재개발 신축과 청량리 상가가 섞여 있어 신설 공사와 누수 진단이 함께 필요합니다."),
    ("seoul-dongjak-gu", "동작구", "서울", "사당·노량진 역세권 원룸·상가 비중이 높아 배수구 막힘과 소규모 교체가 잦습니다."),
    ("seoul-mapo-gu", "마포구", "서울", "공덕 업무지구와 망원·연남의 다세대·상가가 섞여 있어 상가 주방 배관과 주거 누수 문의가 다양합니다."),
    ("seoul-seodaemun-gu", "서대문구", "서울", "신촌·홍제 일대 노후 주택과 아파트가 혼재해 배관 재질이 제각각인 경우가 많습니다."),
    ("seoul-seocho-gu", "서초구", "서울", "반포·서초 고층 아파트와 방배 단독·빌라가 함께 있어 마감까지 신경 써야 하는 누수 보수가 자주 있습니다."),
    ("seoul-seongdong-gu", "성동구", "서울", "성수동 카페·상가 신설과 옥수·금호 아파트 수리가 함께 들어오는 지역입니다."),
    ("seoul-seongbuk-gu", "성북구", "서울", "길음·정릉 아파트와 노후 주택이 섞여 있어 동파와 노후 배관 교체 문의가 많습니다."),
    ("seoul-songpa-gu", "송파구", "서울", "잠실 대단지 아파트와 문정·가락 상가가 밀집해 층간 누수와 상가 배수 문제가 모두 발생합니다."),
    ("seoul-yangcheon-gu", "양천구", "서울", "목동 아파트 단지와 신월동 빌라가 함께 있어 세대 배관과 공용 배관 구분이 중요한 지역입니다."),
    ("seoul-yeongdeungpo-gu", "영등포구", "서울", "여의도 오피스와 대림·신길 노후 주택이 섞여 있어 업무용 배관과 주거 배관 문의가 함께 옵니다."),
    ("seoul-yongsan-gu", "용산구", "서울", "이촌·한남 고급 주거와 원효로 오피스텔이 섞여 있어 마감 복구까지 포함한 상담이 많은 지역입니다."),
    ("seoul-eunpyeong-gu", "은평구", "서울", "응암·불광 노후 다세대와 새절 신축이 함께 있어 배관 상태 차이가 큰 지역입니다."),
    ("seoul-jongno-gu", "종로구", "서울", "도심 상가와 한옥·노후 건물이 많아 배관 위치 확인이 까다로운 현장이 자주 있습니다."),
    ("seoul-jung-gu", "중구", "서울", "을지로·명동 상가와 오래된 업무용 건물이 밀집해 배관 도면이 없는 현장이 많습니다."),
    ("seoul-jungnang-gu", "중랑구", "서울", "면목·상봉 노후 주택과 아파트가 섞여 있어 하수구 막힘과 동파 수리가 꾸준합니다."),
    # ── 경기 10개 시
    ("gyeonggi-bucheon-si", "부천시", "경기", "원미·상동 아파트와 노후 빌라, 상가가 함께 있어 배수와 누수 문의가 모두 많은 지역입니다."),
    ("gyeonggi-seongnam-si", "성남시", "경기", "분당 아파트 단지와 수정구 노후 주택이 나뉘어 있어 단지별 배관 연식 차이가 큽니다."),
    ("gyeonggi-suwon-si", "수원시", "경기", "영통·광교 신축 아파트와 매산 노후 상가가 함께 있어 신설과 보수 수요가 같이 있습니다."),
    ("gyeonggi-yongin-si", "용인시", "경기", "수지·기흥 대단지 아파트와 처인 단독·전원주택이 섞여 있어 현장 조건이 크게 다릅니다."),
    ("gyeonggi-goyang-si", "고양시", "경기", "일산 아파트 단지와 화정·원당 상가가 함께 있어 층간 누수와 상가 배수 문의가 꾸준합니다."),
    ("gyeonggi-anyang-si", "안양시", "경기", "평촌 아파트와 만안 노후 주택이 나뉘어 있어 노후 배관 교체 수요가 많습니다."),
    ("gyeonggi-gwangmyeong-si", "광명시", "경기", "철산·하안 아파트와 광명역세권 신축이 함께 있어 신축 하자와 노후 보수가 같이 들어옵니다."),
    ("gyeonggi-gimpo-si", "김포시", "경기", "장기·구래 신축 아파트와 한강신도시 단지가 많아 입주 초기 배관 점검 문의가 잦습니다."),
    ("gyeonggi-hanam-si", "하남시", "경기", "미사·위례 신축 단지와 덕풍 노후 주택이 섞여 있어 배관 상태가 크게 갈립니다."),
    ("gyeonggi-namyangju-si", "남양주시", "경기", "다산·별내 신축과 호평·평내 기존 단지가 함께 있어 단지별로 다른 대응이 필요합니다."),
    # ── 인천 5개 구
    ("incheon-bupyeong-gu", "부평구", "인천", "부평역 상가·원룸과 부개·삼산 아파트가 섞여 있어 배수 막힘과 세대 누수 문의가 함께 옵니다."),
    ("incheon-namdong-gu", "남동구", "인천", "구월·논현 아파트와 남동공단 배관이 함께 있어 상가·공장형 배수 문의가 많은 지역입니다."),
    ("incheon-seo-gu", "서구", "인천", "검단 신축 아파트와 가정·석남 노후 주택이 나뉘어 있어 신축 점검과 노후 교체가 같이 필요합니다."),
    ("incheon-yeonsu-gu", "연수구", "인천", "송도 고층 아파트·오피스와 옥련 노후 주택이 섞여 있어 층간 누수와 배관 교체 문의가 꾸준합니다."),
    ("incheon-yeongjong-gu", "영종구", "인천", "영종하늘도시 아파트와 공항 배후 상가가 많아 입주 초기 점검과 상가 배관 신설 수요가 있습니다."),
]

REGIONS = [
    {"slug": s, "short": short, "sido": sido, "name": f"{sido} {short}", "profile": profile}
    for (s, short, sido, profile) in REGIONS
]
REGION_BY_SLUG = {r["slug"]: r for r in REGIONS}
REGION_INDEX = {r["slug"]: i for i, r in enumerate(REGIONS)}
SERVICE_BY_SLUG = {s["slug"]: s for s in SERVICES}

# 지역별 주요 현장 유형 (지역마다 실제로 많이 만나는 건물 형태)
REGION_TYPES = {
    "seoul-gangnam-gu": ["아파트", "오피스텔", "상가·근린"],
    "seoul-gangdong-gu": ["아파트", "빌라·다세대"],
    "seoul-gangbuk-gu": ["빌라·다세대", "단독주택"],
    "seoul-gangseo-gu": ["아파트", "오피스텔", "빌라·다세대"],
    "seoul-gwanak-gu": ["빌라·다세대", "단독주택", "상가·근린"],
    "seoul-gwangjin-gu": ["아파트", "상가·근린", "오피스텔"],
    "seoul-guro-gu": ["오피스텔", "빌라·다세대", "공장·물류"],
    "seoul-geumcheon-gu": ["상가·근린", "공장·물류", "빌라·다세대"],
    "seoul-nowon-gu": ["아파트", "빌라·다세대"],
    "seoul-dobong-gu": ["아파트", "빌라·다세대", "단독주택"],
    "seoul-dongdaemun-gu": ["아파트", "상가·근린", "빌라·다세대"],
    "seoul-dongjak-gu": ["빌라·다세대", "상가·근린", "아파트"],
    "seoul-mapo-gu": ["오피스텔", "상가·근린", "빌라·다세대"],
    "seoul-seodaemun-gu": ["빌라·다세대", "단독주택", "아파트"],
    "seoul-seocho-gu": ["아파트", "단독주택", "상가·근린"],
    "seoul-seongdong-gu": ["상가·근린", "아파트", "오피스텔"],
    "seoul-seongbuk-gu": ["아파트", "빌라·다세대", "단독주택"],
    "seoul-songpa-gu": ["아파트", "상가·근린"],
    "seoul-yangcheon-gu": ["아파트", "빌라·다세대"],
    "seoul-yeongdeungpo-gu": ["오피스텔", "빌라·다세대", "상가·근린"],
    "seoul-yongsan-gu": ["아파트", "오피스텔", "단독주택"],
    "seoul-eunpyeong-gu": ["빌라·다세대", "아파트", "단독주택"],
    "seoul-jongno-gu": ["상가·근린", "단독주택"],
    "seoul-jung-gu": ["상가·근린", "오피스텔"],
    "seoul-jungnang-gu": ["빌라·다세대", "아파트", "단독주택"],
    "gyeonggi-bucheon-si": ["아파트", "빌라·다세대", "상가·근린"],
    "gyeonggi-seongnam-si": ["아파트", "단독주택", "상가·근린"],
    "gyeonggi-suwon-si": ["아파트", "상가·근린", "빌라·다세대"],
    "gyeonggi-yongin-si": ["아파트", "단독주택"],
    "gyeonggi-goyang-si": ["아파트", "상가·근린", "단독주택"],
    "gyeonggi-anyang-si": ["아파트", "빌라·다세대"],
    "gyeonggi-gwangmyeong-si": ["아파트", "빌라·다세대", "상가·근린"],
    "gyeonggi-gimpo-si": ["아파트", "단독주택"],
    "gyeonggi-hanam-si": ["아파트", "단독주택", "빌라·다세대"],
    "gyeonggi-namyangju-si": ["아파트", "단독주택", "빌라·다세대"],
    "incheon-bupyeong-gu": ["상가·근린", "빌라·다세대", "아파트"],
    "incheon-namdong-gu": ["아파트", "공장·물류", "상가·근린"],
    "incheon-seo-gu": ["아파트", "빌라·다세대", "단독주택"],
    "incheon-yeonsu-gu": ["아파트", "오피스텔"],
    "incheon-yeongjong-gu": ["아파트", "상가·근린", "오피스텔"],
}

# 현장 유형별 대응 포인트 (분야 × 유형)
TYPE_NOTES = {
    "nusu": {
        "아파트": "세대 내부 배관과 공용 입상관 경계에서 원인이 갈리는 경우가 많아, 관리사무소와 책임 구간을 먼저 확인합니다.",
        "빌라·다세대": "옥상 물탱크와 옥외 급수관 노후가 겹치기 쉬워, 세대 내부와 옥외 계통을 나눠 확인합니다.",
        "단독주택": "마당·외벽 매립 배관과 오래된 이음부에서 새는 경우가 많아 구간별로 가압해 좁혀 갑니다.",
        "오피스텔": "층별로 배관이 몰려 있어 위층·아래층 계통을 함께 봐야 원인을 빨리 찾습니다.",
        "상가·근린": "주방과 화장실이 급수를 함께 쓰는 구조라, 영업 시간을 피해 탐지 일정을 잡습니다.",
        "공장·물류": "넓은 면적에 배관이 분산돼 있어 구역별 밸브 차단과 계통 분리로 범위를 좁힙니다.",
    },
    "hasugu": {
        "아파트": "입상관과 세대 횡주관 중 어디가 막혔는지에 따라 관리 주체가 달라, 내시경으로 위치부터 확인합니다.",
        "빌라·다세대": "관경이 작고 구배가 부족한 곳이 많아, 세척 후 구배까지 점검해야 재발을 줄일 수 있습니다.",
        "단독주택": "오래된 PVC관과 트랩 구조가 얽혀 있어 고압세척 전에 관 상태를 먼저 확인합니다.",
        "오피스텔": "배수 소음과 냄새 문제가 함께 오기 쉬워 트랩과 통기 상태를 같이 봅니다.",
        "상가·근린": "기름 슬러지가 관벽에 붙어 반복 막힘이 생기므로 정기 고압세척이 효과적입니다.",
        "공장·물류": "배수관 이물질 유입이 잦아 스크린과 집수정 상태까지 함께 확인합니다.",
    },
    "bangsu": {
        "아파트": "욕실 방수층과 배관을 구분해야 하며, 아래층 피해 범위를 함께 확인해 공사 범위를 정합니다.",
        "빌라·다세대": "옥상 방수와 외벽 균열이 함께 문제가 되는 경우가 많아 부분 보수 범위를 먼저 정합니다.",
        "단독주택": "옥상·테라스 배수 구배와 방수층 노후가 겹쳐, 배수 정리부터 손보는 편이 효과적입니다.",
        "오피스텔": "세대 면적이 작아 철거·양생 일정이 짧게 잡히고, 마감 복구까지 함께 계획합니다.",
        "상가·근린": "영업 중단을 줄이기 위해 공사 시간대를 나눠 부분 시공으로 진행합니다.",
        "공장·물류": "바닥 하중과 배수 구배를 함께 봐야 방수층이 다시 들뜨지 않습니다.",
    },
    "suri": {
        "아파트": "세대 분배기와 입상관 밸브까지 함께 확인해야 같은 곳을 다시 뜯지 않습니다.",
        "빌라·다세대": "옥상 탱크와 노후 급수관이 원인인 경우가 많아 수전 교체만으로는 해결되지 않을 수 있습니다.",
        "단독주택": "오래된 동관·PVC 이음부가 약해져 있어 부속 규격을 실측해 준비합니다.",
        "오피스텔": "매립 수전과 소형 보일러 부속이 많아 규격 확인 후 방문합니다.",
        "상가·근린": "영업 전 이른 시간이나 마감 후 작업으로 영업 지장을 줄입니다.",
        "공장·물류": "대형 밸브·펌프 고장은 부속 재고를 확인한 뒤 일정을 잡습니다.",
    },
    "sinseol": {
        "아파트": "관리사무소 협의가 필요한 공용 배관 구간을 먼저 확인해 승인 절차를 함께 안내합니다.",
        "빌라·다세대": "기존 관경이 작은 경우가 많아 증설 전에 용량 계산이 필요합니다.",
        "단독주택": "정화조와 배수 구배로 이어지는 구조라 외부 배관까지 함께 계획합니다.",
        "오피스텔": "층별 구조와 마감 두께에 맞춰 홈파기 깊이를 정합니다.",
        "상가·근린": "주방 설비 위치와 그리스트랩, 환기 조건까지 맞춰 배관 노선을 잡습니다.",
        "공장·물류": "대용량 급수와 집수정, 펌프 용량을 함께 설계합니다.",
    },
}
DEFAULT_TYPE_NOTES = {
    "nusu": "증상과 배관 재질을 먼저 확인한 뒤 필요한 탐지 장비를 정합니다.",
    "hasugu": "막힘 위치와 관경을 확인한 뒤 세척 장비와 노즐을 정합니다.",
    "bangsu": "배관 누수와 방수층 파손을 구분한 뒤 공사 범위를 정합니다.",
    "suri": "배관 재질과 부속 규격을 확인한 뒤 필요한 자재를 준비합니다.",
    "sinseol": "기존 설비 용량과 구배를 확인한 뒤 신설 계획을 세웁니다.",
}

# ══════════════════════════════════════════════════════════════
# 지역 공공데이터 — 관할 수도사업소 · 대표 전화 · 누수 요금 감면
#   출처: 서울아리수본부, 경기 각 시 상하수도 부서, 인천시 상수도사업본부 공식 안내
#   확인일 2026-12-16. 공식 안내로 확인한 번호만 넣고, 확인하지 못한 번호는 넣지 않았습니다.
# ══════════════════════════════════════════════════════════════
DATA_CHECKED = "2026-12-16"

# 서울 8개 수도사업소 (서울아리수본부)
SEOUL_OFFICES = {
    "중부수도사업소": {"phone": "02-3146-2000", "covers": "종로구·중구·용산구·성북구"},
    "서부수도사업소": {"phone": "02-3146-3500", "covers": "은평구·서대문구·마포구"},
    "동부수도사업소": {"phone": "02-3146-2600", "covers": "성동구·광진구·중랑구·동대문구"},
    "북부수도사업소": {"phone": "02-3146-3200", "covers": "노원구·강북구·도봉구"},
    "강서수도사업소": {"phone": "02-3146-3800", "covers": "양천구·강서구·구로구"},
    "남부수도사업소": {"phone": "02-3146-4400", "covers": "관악구·동작구·영등포구·금천구"},
    "강남수도사업소": {"phone": "02-3146-4700", "covers": "서초구·강남구"},
    "강동수도사업소": {"phone": "02-3146-5000", "covers": "송파구·강동구"},
}
SEOUL_REGION_OFFICE = {
    "종로구": "중부수도사업소", "중구": "중부수도사업소", "용산구": "중부수도사업소", "성북구": "중부수도사업소",
    "은평구": "서부수도사업소", "서대문구": "서부수도사업소", "마포구": "서부수도사업소",
    "성동구": "동부수도사업소", "광진구": "동부수도사업소", "중랑구": "동부수도사업소", "동대문구": "동부수도사업소",
    "노원구": "북부수도사업소", "강북구": "북부수도사업소", "도봉구": "북부수도사업소",
    "양천구": "강서수도사업소", "강서구": "강서수도사업소", "구로구": "강서수도사업소",
    "관악구": "남부수도사업소", "동작구": "남부수도사업소", "영등포구": "남부수도사업소", "금천구": "남부수도사업소",
    "서초구": "강남수도사업소", "강남구": "강남수도사업소",
    "송파구": "강동수도사업소", "강동구": "강동수도사업소",
}

RELIEF_SEOUL = ("지하·벽체 안 누수만 대상(양변기·수도꼭지 등 눈에 보이는 배관 제외). "
                "누수량에 대해 상수도·물이용부담금 50%, 하수도 100%를 감면하며, 누수량이 반영된 고지서를 처음 받은 날부터 "
                "90일 이내에 관할 수도사업소에 신청합니다.")
CONTACT_SEOUL = ("누수 신고·문의는 120 다산콜센터(휴대폰 02-120) 또는 관할 수도사업소. "
                 "주택은 신청하면 옥내누수 무상 진단을 받을 수 있고, 상수도관 누수를 처음 신고하면 3만 원 상당 "
                 "서울사랑상품권을 지급합니다.")
SOURCE_SEOUL = ("서울아리수본부 수도사업소 안내", "https://arisu.seoul.go.kr/home/sub?menukey=8261")
SOURCE_SEOUL_RELIEF = ("아리수 요금고객센터 누수요금 감면", "https://i121.seoul.go.kr/cs/cyber/front/cgcalc/NR_chargeReduceInfo.do")

RELIEF_GYEONGGI = {
    "gyeonggi-bucheon-si": ("지하(땅속) 매설 급수관 누수만 대상(양변기·수도꼭지·물탱크·보일러 등 노출 배관 제외). "
                            "누수 전 4개월 평균 사용량을 넘는 누수량의 2분의 1을 경감하며, 고지서를 받은 날부터 90일 이내 "
                            "수도행정과에 신청합니다. 누수공사 영수증과 수리 사진(전·중·후)이 필요합니다."),
    "gyeonggi-seongnam-si": ("지하·벽체 등 눈에 보이지 않는 배관 누수만 대상(변기·보일러 등 식별 가능한 곳 제외). "
                             "직전 3개월 평균 사용량을 넘는 누수량의 50%를 감면하며(공사비 제외), 고지서를 받은 날부터 "
                             "90일 이내 신청합니다. 맑은물관리사업소는 주택에 한해 옥내 누수 여부를 무상으로 진단합니다."),
    "gyeonggi-suwon-si": ("고의·과실이 없는 지하·벽체·층간 매설 급수관 누수만 대상. 누수량의 상수도 50%·하수도 100%를 "
                          "최대 3개월 감면하며, 누수가 있었던 시기부터 90일 이내 서면 신청합니다. 수리 영수증과 공사 사진이 필요합니다."),
    "gyeonggi-yongin-si": ("지하 매설 급수관 누수만 대상(변기·수도꼭지·보일러·물탱크 등 관리 책임 구간 제외). "
                           "누수량의 상수도 50%·하수도 100%를 최대 3개월 감면하며, 누수 복구 후 90일 이내 신청합니다."),
    "gyeonggi-goyang-si": ("벽·천장·바닥에 매립된 수도관 파열만 대상(양변기·수도꼭지·보일러·눈에 보이는 배관 제외). "
                           "고지서를 받은 날부터 90일 이내 상하수도사업소에 신청하고, 누수 복구 전·중·후 사진과 영수증을 첨부합니다."),
    "gyeonggi-anyang-si": ("지하 땅속 부분 누수에 한해 대상. 직전 4개월 평균 사용량을 넘는 누수량의 2분의 1을 감액하며, "
                           "고지서를 받은 날부터 90일 이내 수도행정과 수도요금팀에 신청합니다. 사진 3매(전·중·후)와 공사 확인서가 필요합니다."),
    "gyeonggi-gwangmyeong-si": ("사용자 책임이 없는 지하 누수와 가정용·일반용 옥내 누수를 대상으로, 누수 전 3개월(격월검침 4개월) "
                                "평균 사용량을 넘는 누수량에 1단계 요율을 적용해 조정합니다. 이의신청 기간 내 시 수도과에 신청하며, "
                                "누수를 발견해 신고하면 2만 원 상당 상품권을 지급할 수 있습니다."),
    "gyeonggi-gimpo-si": ("지하·벽체에 매설된 수도관 누수만 대상(양변기·물탱크 볼탑·모터·옥외 배관 제외). "
                          "평균 사용량을 넘는 누수량의 50%를 감면하며, 팩스·온라인으로도 신청할 수 있습니다(연 2회 제한)."),
    "gyeonggi-hanam-si": ("지하 누수 등 눈에 보이지 않는 곳의 누수만 대상(변기·물탱크·보일러 배관 제외). "
                          "상수도는 누수 전 3개월 평균을 넘는 누수량의 50%, 하수도는 100%를 감면하며, "
                          "청구서를 받은 날부터 60일 이내 시청 민원실 8번 창구에 신청합니다."),
    "gyeonggi-namyangju-si": ("지하 급수관 노후 등 사용자 책임이 없는 누수만 대상(변기·수도꼭지·노출 배관·물탱크 자동개폐장치 제외). "
                              "옥내 누수 사실을 알게 된 날부터 90일 이내 신청하며, 감면 개월 수는 최대 2개월입니다."),
}

OFFICE_GYEONGGI = {
    "gyeonggi-bucheon-si": ("부천시 수도행정과 수도민원실", "032-320-3000",
                            "부천시 365콜센터 연결",
                            "도로누수 신고 032-625-3311 · 계량기 동파 032-625-3321~4 · 누수감면 032-625-3246",
                            ("부천시 상하수도 수도민원실", "https://water.bucheon.go.kr/site/main/index174")),
    "gyeonggi-seongnam-si": ("성남시 맑은물관리사업소", "031-729-4066",
                             "대표 031-729-4066~8",
                             "누수탐사 031-729-4101~6 · 누수·수도관 관리 031-729-4111~6 · 시 콜센터 1577-3100",
                             ("성남시 상하수도요금 온라인 창구", "https://www.seongnam.go.kr/waterpay/ncoe/info/virAccNapbuInfo.do")),
    "gyeonggi-suwon-si": ("수원시 상수도사업소", "031-5191-1900",
                          "민원실(수도요금·감면 상담)",
                          "도로누수 신고 031-5191-1991 · 단수·저수압 031-5191-1983~4 · 시 휴먼콜센터 1899-3300",
                          ("수원시 상수도사업소", "https://water.suwon.go.kr/")),
    "gyeonggi-yongin-si": ("용인시 상하수도사업소", "1577-1122",
                           "용인시 민원상담콜센터(누수·단수 031-6193-9208, 연중무휴)",
                           "누수감면 031-6193-9174 · 누수안내 031-6193-9232~3",
                           ("용인시 상하수도사업소 누수감면 안내", "https://www.yongin.go.kr/home/water/cvSvc/cvSvcIf/cvSvcIf06.jsp")),
    "gyeonggi-goyang-si": ("고양시 상하수도사업소", "031-909-9000",
                           "고양시 민원콜센터",
                           "누수 신고 덕양 031-8075-4501~5 · 일산 031-8075-4506~10 · 감면 문의 덕양 031-8075-4443 / 일산 031-8075-4464",
                           ("고양시 상하수도사업소 옥내누수 안내", "http://water.goyang.go.kr/cosense/leakage.do")),
    "gyeonggi-anyang-si": ("안양시 상하수도사업소 수도행정과", "031-8045-5160",
                           "수도요금·누수감면 담당",
                           "옥외 누수복구·누수탐사 031-8045-5664 · 수도요금 031-8045-2445~6",
                           ("안양시 상하수도 누수감면 안내", "https://water.anyang.go.kr/cyber/cyber01_02.jsp")),
    "gyeonggi-gwangmyeong-si": ("광명시 수도과", "02-2680-2950",
                                "수도행정 담당(시 대표 1688-3399)",
                                "시 대표·민원 1688-3399 · 누수 신고 포상 2만 원 상당 상품권",
                                ("광명시청", "https://www.gm.go.kr/")),
    "gyeonggi-gimpo-si": ("김포시 맑은물사업본부 수도과", "031-5186-4405",
                          "수도과 대표(시 콜센터 031-980-2114)",
                          "누수 신고 031-5186-4425 · 누수감면 031-5186-4440(팩스 031-5186-4449)",
                          ("김포시 맑은물사업본부 누수 감면", "https://gimpo.go.kr/water/contents.do?key=12202")),
    "gyeonggi-hanam-si": ("하남시 상수도과", "031-790-6446",
                          "요금·감면 담당(시 콜센터 031-790-6114)",
                          "하수도 감면 031-790-5569 · 누수 감면은 시청 민원실 8번 창구",
                          ("하남시 상수도 요금·감면 안내", "https://www.hanam.go.kr/www/contents.do?key=5301")),
    "gyeonggi-namyangju-si": ("남양주시 상하수도관리센터", "031-590-4648",
                              "계량기관리팀(누수감면 담당)",
                              "급수팀 031-590-4765 · 시 콜센터 031-590-2114",
                              ("남양주시 누수감면 안내", "https://www.nyj.go.kr/www/contents.do?key=3153")),
}

RELIEF_INCHEON = ("고의·과실이 없는 지하·벽체 속 관노후 누수만 대상(수도꼭지·양변기·물탱크 자동개폐장치 제외). "
                  "누수 확인 전 3개월 평균 사용량을 넘는 누수량의 상수도 50%를 감면하고, 하수도는 평균 사용량만 부과합니다. "
                  "고지서를 받은 날부터 90일 이내 관할 수도사업소에 신청합니다.")
OFFICE_INCHEON = {
    "incheon-bupyeong-gu": ("북부수도사업소", "032-720-3600", "부평구·계양구 관할"),
    "incheon-namdong-gu": ("남동부수도사업소", "032-720-3500", "남동구·연수구·옹진군 영흥면 관할"),
    "incheon-seo-gu": ("서부수도사업소", "032-720-3800", "2026.7.1. 서해구·검단구 분구, 서부수도사업소 관할"),
    "incheon-yeonsu-gu": ("남동부수도사업소", "032-720-3500", "남동구·연수구·옹진군 영흥면 관할"),
    "incheon-yeongjong-gu": ("영종옹진수도사업소", "032-720-3700", "영종구·옹진군 관할"),
}
SOURCE_INCHEON = ("인천시 상수도사업본부 옥내누수 안내", "https://minwon.waterworksh.incheon.kr/cvpl/guid/CCS01021.do")


def water_info(region) -> dict:
    """지역별 관할 수도사업소·전화·누수 감면·출처"""
    slug, short = region["slug"], region["short"]
    if region["sido"] == "서울":
        office = SEOUL_REGION_OFFICE[short]
        info = SEOUL_OFFICES[office]
        return {
            "org": "서울아리수본부",
            "office": office,
            "phone": info["phone"],
            "phone_note": f"{office} 대표({info['covers']} 관할)",
            "relief": RELIEF_SEOUL,
            "contact": CONTACT_SEOUL,
            "sources": [SOURCE_SEOUL, SOURCE_SEOUL_RELIEF],
        }
    if region["sido"] == "경기":
        name, phone, note, contact, src = OFFICE_GYEONGGI[slug]
        return {
            "org": "경기도",
            "office": name,
            "phone": phone,
            "phone_note": note,
            "relief": RELIEF_GYEONGGI[slug],
            "contact": contact,
            "sources": [src],
        }
    name, phone, note = OFFICE_INCHEON[slug]
    return {
        "org": "인천광역시 상수도사업본부",
        "office": name,
        "phone": phone,
        "phone_note": note,
        "relief": RELIEF_INCHEON,
        "contact": "인천콜센터 032-120 · 관할 수도사업소",
        "sources": [SOURCE_INCHEON],
    }


# 동작 확인용 상수
TODAY = date.today().isoformat()
BASE_URL = DEFAULT_DOMAIN.rstrip("/")

# ══════════════════════════════════════════
# 시공 사례 사진 (assets/cases/cases.json = 업종별 목록)
#   실제 시공 사진을 업종별로 돌려 배치합니다. 사진을 지역 현장처럼 쓰지 않습니다.
# ══════════════════════════════════════════
CASE_DIR = ROOT / "assets" / "cases"


def load_cases() -> dict:
    p = CASE_DIR / "cases.json"
    if not p.exists():
        return {}
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return {}
    return {k: v for k, v in data.items() if v}


CASES = load_cases()


def case_pool(svc_slug: str) -> list:
    return CASES.get(svc_slug, [])


def og_pick(pool: list) -> dict | None:
    """공유 썸네일용 — 가능하면 가로 사진(1.2 이상)을 고른다"""
    for it in pool:
        if it["h"] and it["w"] / it["h"] >= 1.2:
            return it
    return pool[0] if pool else None


def og_rotating(pool: list, i: int) -> dict | None:
    """가로에 가까운 사진을 우선으로 지역 순서를 돌려 og:image 배정"""
    for min_ratio in (1.2, 1.0, 0.0):
        cand = [it for it in pool if it["h"] and it["w"] / it["h"] >= min_ratio]
        if cand:
            return cand[i % len(cand)]
    return pool[0] if pool else None


def case_figure(item: dict, svc: dict, root: str, no: int) -> str:
    """실제 시공 사례 figure — 지역명을 붙이지 않고 업종 기준으로만 표기"""
    alt = f"{BRAND} 실제 {svc['name']} 시공 사례 {no} — {svc['full']}"
    cap = f"{BRAND} 실제 {svc['name']} 시공 현장 · 업종 대표 사례"
    return (f'<figure class="case-figure">'
            f'<img src="{root}assets/cases/{item["file"]}" alt="{e(alt)}" '
            f'width="{item["w"]}" height="{item["h"]}" loading="lazy" decoding="async">'
            f'<figcaption>{e(cap)}</figcaption></figure>')

# ══════════════════════════════════════════════════════════════
# 공통 자산 (CSS / JS / 아이콘)
# ══════════════════════════════════════════════════════════════
CSS = r"""
*,*::before,*::after{box-sizing:border-box}
:root{
  --bg:#f4f7fb;--surface:#fff;--surface-soft:#eef3fa;
  --ink:#0f172a;--ink-muted:#475569;--navy:#0c2238;--navy-2:#153c66;
  --blue:#1665d8;--blue-soft:#e6f0ff;--amber:#f59e0b;--amber-soft:#fef3c7;
  --line:#dbe4f0;--ok:#059669;--radius:16px;
  --shadow:0 1px 2px rgba(12,34,56,.06),0 10px 30px rgba(12,34,56,.07);
  --font:'Pretendard',-apple-system,BlinkMacSystemFont,'Apple SD Gothic Neo','Malgun Gothic',sans-serif;
  --display:'Do Hyeon','Pretendard',-apple-system,sans-serif;
}
@media (prefers-color-scheme:dark){
  :root{
    --bg:#0b1320;--surface:#131f33;--surface-soft:#1a2942;
    --ink:#f1f5f9;--ink-muted:#94a3b8;--navy:#091628;--navy-2:#122c4a;
    --blue:#63a0ff;--blue-soft:#1a3357;--amber:#fbbf24;--amber-soft:#3a2b0d;
    --line:#233552;--ok:#34d399;--shadow:none;
  }
}
html{-webkit-text-size-adjust:100%;scroll-behavior:smooth}
body{margin:0;background:var(--bg);color:var(--ink);font-family:var(--font);line-height:1.62;
  -webkit-font-smoothing:antialiased;font-size:16px}
img,svg{max-width:100%}
a{color:var(--blue);text-decoration:none}
a:hover{text-decoration:underline}
h1,h2,h3,h4{margin:0;line-height:1.3;letter-spacing:-.02em}
p{margin:0 0 12px}
ul{margin:0;padding:0;list-style:none}
.wrap{max-width:1080px;margin:0 auto;padding:0 18px}
.skip{position:absolute;left:-9999px}
.skip:focus{left:12px;top:12px;z-index:99;background:#fff;color:#0c2238;padding:10px 14px;border-radius:8px}
.sr-only{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap}

/* ── 헤더 ─────────────────────────────── */
.topbar{position:sticky;top:0;z-index:40;background:rgba(12,34,56,.97);backdrop-filter:blur(8px);
  border-bottom:1px solid rgba(255,255,255,.08);color:#fff}
.topbar-in{max-width:1080px;margin:0 auto;display:flex;align-items:center;gap:14px;padding:11px 18px}
.brand{display:flex;align-items:center;gap:9px;color:#fff;font-weight:800;font-size:17px;letter-spacing:-.02em}
.brand:hover{text-decoration:none}
.brand-mark{width:28px;height:28px;border-radius:9px;background:linear-gradient(140deg,#f59e0b,#d97706);
  display:grid;place-items:center;flex:0 0 auto}
.brand-mark svg{width:17px;height:17px;fill:none;stroke:#0f172a;stroke-width:2.4;stroke-linecap:round;stroke-linejoin:round}
.brand-badge{background:rgba(255,255,255,.14);border:1px solid rgba(255,255,255,.2);font-size:11px;font-weight:700;
  padding:2px 8px;border-radius:999px;color:#fff;white-space:nowrap}
.nav{display:none;gap:18px;margin-left:auto;font-size:14px;font-weight:600}
.nav a{color:rgba(255,255,255,.86)}
.nav a:hover{color:#fff;text-decoration:none}
.top-cta{margin-left:auto;background:var(--blue);color:#fff;font-size:13px;font-weight:800;padding:8px 14px;
  border-radius:10px;white-space:nowrap}
.top-cta:hover{text-decoration:none;filter:brightness(1.08)}
@media(min-width:820px){.nav{display:flex}.top-cta{margin-left:0}}
@media(max-width:400px){.brand-badge{display:none}.topbar-in{gap:8px}}

/* ── 히어로 ────────────────────────────── */
.hero{background:linear-gradient(158deg,#0c2238 0%,#153c66 62%,#1665d8 100%);color:#fff;padding:34px 0 36px}
.hero-tag{display:inline-block;background:rgba(255,255,255,.14);border:1px solid rgba(255,255,255,.24);
  font-size:12.5px;font-weight:700;padding:5px 11px;border-radius:999px;margin-bottom:14px}
.hero h1{font-family:var(--display);font-weight:400;font-size:30px;line-height:1.26;margin-bottom:12px}
.hero h1 .accent{color:#fbbf24}
.hero .sub{font-size:14.5px;color:rgba(255,255,255,.9);max-width:62ch;margin-bottom:20px}
.hero-points{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px;margin-bottom:22px}
.hero-pt{background:rgba(255,255,255,.1);border:1px solid rgba(255,255,255,.12);border-radius:10px;
  padding:9px 11px;font-size:12.5px;font-weight:600;line-height:1.4}
.hero-actions{display:flex;gap:10px;flex-wrap:wrap}
@media(min-width:760px){
  .hero h1{font-size:40px}
  .hero-points{grid-template-columns:repeat(4,minmax(0,1fr))}
}

/* ── 버튼 ─────────────────────────────── */
.btn{display:inline-flex;align-items:center;justify-content:center;gap:7px;border:0;border-radius:12px;
  padding:13px 18px;font-size:15px;font-weight:800;cursor:pointer;font-family:inherit;text-align:center}
.btn:hover{text-decoration:none}
.btn-amber{background:var(--amber);color:#0f172a}
.btn-amber:hover{filter:brightness(1.06)}
.btn-blue{background:var(--blue);color:#fff}
.btn-ghost{background:rgba(255,255,255,.13);color:#fff;border:1px solid rgba(255,255,255,.3)}
.btn-line{background:var(--surface);color:var(--ink);border:1px solid var(--line)}
.btn-sm{padding:10px 14px;font-size:13.5px}

/* ── 섹션 ─────────────────────────────── */
.section{padding:38px 0}
.section.tight{padding:26px 0}
.section.soft{background:var(--surface-soft)}
.kicker{font-size:12px;font-weight:800;color:var(--blue);letter-spacing:.08em;text-transform:uppercase;margin-bottom:6px}
.sec-title{font-size:23px;font-weight:800;margin-bottom:8px}
.sec-sub{color:var(--ink-muted);font-size:14.5px;margin-bottom:22px;max-width:70ch}
.lead{font-size:15.5px;color:var(--ink-muted)}
.card{background:var(--surface);border:1px solid var(--line);border-radius:var(--radius);padding:20px;box-shadow:var(--shadow)}

/* ── 전문분야 카드 ─────────────────────── */
.svc-grid{display:grid;gap:14px;grid-template-columns:1fr}
@media(min-width:640px){.svc-grid{grid-template-columns:repeat(2,minmax(0,1fr))}}
@media(min-width:980px){.svc-grid{grid-template-columns:repeat(3,minmax(0,1fr))}}
.svc-card{display:flex;flex-direction:column;background:var(--surface);border:1px solid var(--line);
  border-radius:var(--radius);padding:18px;box-shadow:var(--shadow);transition:transform .15s,border-color .15s}
.svc-card:hover{transform:translateY(-2px);border-color:var(--blue);text-decoration:none}
.svc-head{display:flex;align-items:center;gap:10px;margin-bottom:10px}
.svc-ico{width:38px;height:38px;border-radius:11px;background:var(--blue-soft);display:grid;place-items:center;flex:0 0 auto}
.svc-ico svg{width:20px;height:20px;fill:none;stroke:var(--blue);stroke-width:2.1;stroke-linecap:round;stroke-linejoin:round}
.svc-card h3{font-size:17px;font-weight:800;color:var(--ink)}
.svc-card p{font-size:13.5px;color:var(--ink-muted);margin:0 0 12px}
.svc-more{margin-top:auto;font-size:13px;font-weight:800;color:var(--blue)}

/* ── 칩 / 목록 ─────────────────────────── */
.chips{display:flex;flex-wrap:wrap;gap:7px;margin-bottom:16px}
.chip{background:var(--blue-soft);color:var(--blue);font-size:12.5px;font-weight:700;padding:5px 11px;border-radius:8px}
.check-list{display:grid;gap:9px}
.check-list li{position:relative;padding-left:26px;font-size:14.5px;color:var(--ink)}
.check-list li::before{content:"";position:absolute;left:0;top:4px;width:16px;height:16px;border-radius:50%;
  background:var(--blue-soft);border:1px solid var(--blue)}
@media(min-width:760px){.check-list.two{grid-template-columns:repeat(2,minmax(0,1fr))}}

/* ── 장비 그리드 ───────────────────────── */
.equip-grid{display:grid;gap:10px}
@media(min-width:720px){.equip-grid{grid-template-columns:repeat(2,minmax(0,1fr))}}
.equip{background:var(--surface);border:1px solid var(--line);border-radius:12px;padding:14px}
.equip strong{display:block;font-size:14px;margin-bottom:3px}
.equip span{font-size:13px;color:var(--ink-muted)}

/* ── 절차 ─────────────────────────────── */
.steps{display:grid;gap:12px;counter-reset:step}
@media(min-width:720px){.steps{grid-template-columns:repeat(2,minmax(0,1fr))}}
@media(min-width:1000px){.steps{grid-template-columns:repeat(4,minmax(0,1fr))}}
.step{background:var(--surface);border:1px solid var(--line);border-radius:14px;padding:16px;position:relative}
.step-no{display:inline-grid;place-items:center;width:26px;height:26px;border-radius:50%;background:var(--navy);
  color:#fff;font-size:12.5px;font-weight:800;margin-bottom:9px}
.step h4{font-size:14.5px;font-weight:800;margin-bottom:5px}
.step p{font-size:13px;color:var(--ink-muted);margin:0}

/* ── 표 ───────────────────────────────── */
.table-card{background:var(--surface);border:1px solid var(--line);border-radius:var(--radius);overflow:hidden;box-shadow:var(--shadow)}
table{width:100%;border-collapse:collapse;font-size:14px}
th,td{padding:13px 15px;text-align:left;border-bottom:1px solid var(--line);vertical-align:top}
th{background:var(--surface-soft);font-weight:800;width:32%;font-size:13.5px}
tr:last-child th,tr:last-child td{border-bottom:0}
@media(max-width:560px){th{width:38%}th,td{padding:11px 12px;font-size:13.5px}}

/* ── FAQ ──────────────────────────────── */
.faq{display:grid;gap:9px}
details{background:var(--surface);border:1px solid var(--line);border-radius:12px;padding:14px 16px}
summary{font-weight:700;font-size:15px;cursor:pointer;list-style:none}
summary::-webkit-details-marker{display:none}
summary::after{content:"+";float:right;color:var(--blue);font-weight:800}
details[open] summary::after{content:"–"}
details p{margin:10px 0 0;font-size:14px;color:var(--ink-muted)}

/* ── 폼 ───────────────────────────────── */
.form-card{background:var(--surface);border:1px solid var(--line);border-radius:var(--radius);padding:20px;
  display:grid;gap:14px;box-shadow:var(--shadow)}
.form-row{display:grid;gap:14px}
@media(min-width:700px){.form-row{grid-template-columns:repeat(2,minmax(0,1fr))}}
.field label{display:block;font-size:13px;font-weight:800;margin-bottom:6px}
.field .hint{font-size:12px;color:var(--ink-muted);font-weight:500}
input[type=text],input[type=tel],input[type=file],select,textarea{width:100%;border:1px solid var(--line);
  background:var(--surface-soft);color:var(--ink);border-radius:10px;padding:12px;font-size:15px;font-family:inherit}
input:focus,select:focus,textarea:focus{outline:2px solid var(--blue);outline-offset:1px}
textarea{resize:vertical;min-height:88px}
.agree{display:flex;gap:9px;align-items:flex-start;font-size:12.5px;color:var(--ink-muted)}
.agree input{width:18px;height:18px;margin-top:2px;flex:0 0 auto}
.agree a{font-weight:700}
.submit-btn{background:var(--blue);color:#fff;border:0;border-radius:12px;padding:15px;font-size:16px;
  font-weight:800;cursor:pointer;font-family:inherit}
.submit-btn:hover{filter:brightness(1.06)}
.form-note{font-size:12.5px;color:var(--ink-muted)}
.form-result{display:none;background:var(--amber-soft);border:1px solid var(--amber);border-radius:12px;
  padding:14px 16px;font-size:14px;color:var(--ink);white-space:pre-wrap;word-break:break-word}
.form-result.show{display:block}
.copy-btn{margin-top:10px;background:var(--navy);color:#fff;border:0;border-radius:10px;padding:10px 14px;
  font-size:13px;font-weight:800;cursor:pointer;font-family:inherit}
.err{color:#dc2626;font-size:13px;font-weight:700;display:none}
.err.show{display:block}

/* ── CTA 밴드 ─────────────────────────── */
.cta-band{background:linear-gradient(150deg,#0c2238,#153c66 70%,#1a5490);color:#fff;border-radius:20px;
  padding:28px 24px;display:grid;gap:16px;align-items:center}
@media(min-width:860px){.cta-band{grid-template-columns:1.4fr 1fr}}
.cta-band h2{font-family:var(--display);font-weight:400;font-size:25px;margin-bottom:6px}
.cta-band p{color:rgba(255,255,255,.86);font-size:14px;margin:0}
.cta-actions{display:flex;gap:10px;flex-wrap:wrap}

/* ── 지역 링크 ─────────────────────────── */
.area-groups{display:grid;gap:20px}
.area-group h3{font-size:15px;font-weight:800;margin-bottom:10px;display:flex;align-items:center;gap:8px}
.area-group h3 .dot{width:8px;height:8px;border-radius:50%;background:var(--amber)}
.area-strip{display:flex;flex-wrap:wrap;gap:7px}
.area-link{display:inline-block;background:var(--surface);border:1px solid var(--line);border-radius:999px;
  padding:7px 13px;font-size:13px;font-weight:600;color:var(--ink)}
.area-link:hover{border-color:var(--blue);color:var(--blue);text-decoration:none}
.area-cards{display:grid;gap:12px;grid-template-columns:1fr}
@media(min-width:640px){.area-cards{grid-template-columns:repeat(2,minmax(0,1fr))}}
@media(min-width:1000px){.area-cards{grid-template-columns:repeat(3,minmax(0,1fr))}}
.area-card{background:var(--surface);border:1px solid var(--line);border-radius:14px;padding:16px}
.area-card h4{font-size:16px;font-weight:800;margin-bottom:9px}
.area-card ul{display:flex;flex-wrap:wrap;gap:6px}
.area-card li a{display:inline-block;font-size:12.5px;font-weight:600;color:var(--ink-muted);
  background:var(--surface-soft);border-radius:7px;padding:4px 9px}
.area-card li a:hover{color:var(--blue);text-decoration:none}

/* ── 브레드크럼 ───────────────────────── */
.crumbs{padding:12px 0 0;font-size:12.5px;color:var(--ink-muted);display:flex;flex-wrap:wrap;gap:6px;align-items:center}
.crumbs a{color:var(--ink-muted)}
.crumbs span.sep{opacity:.5}
.crumbs strong{color:var(--ink);font-weight:700}

/* ── 지역 페이지 상단 ──────────────────── */
.area-hero{background:linear-gradient(158deg,#0c2238 0%,#153c66 70%,#1665d8 100%);color:#fff;padding:26px 0 30px}
.area-hero .pin{font-size:12.5px;font-weight:700;color:#fbbf24;margin-bottom:8px;display:flex;align-items:center;gap:6px}
.area-hero h1{font-family:var(--display);font-weight:400;font-size:29px;margin-bottom:10px}
.area-hero p{font-size:14.5px;color:rgba(255,255,255,.88);max-width:64ch;margin-bottom:18px}
@media(min-width:760px){.area-hero h1{font-size:38px}}
.quick-facts{display:flex;flex-wrap:wrap;gap:8px;margin-bottom:18px}
.quick-facts span{background:rgba(255,255,255,.12);border:1px solid rgba(255,255,255,.16);border-radius:999px;
  padding:5px 12px;font-size:12.5px;font-weight:600}

/* ── 관련 링크 ─────────────────────────── */
.related{display:grid;gap:14px}
@media(min-width:700px){.related{grid-template-columns:repeat(2,minmax(0,1fr))}}
.related-card{background:var(--surface);border:1px solid var(--line);border-radius:14px;padding:16px}
.related-card h3{font-size:14px;font-weight:800;margin-bottom:10px;color:var(--ink-muted)}
.related-card ul{display:grid;gap:8px}
.related-card li a{font-size:14px;font-weight:600;display:flex;justify-content:space-between;gap:8px}
.related-card li a:hover{color:var(--blue)}

/* ── 공지 ─────────────────────────────── */
.notice{background:var(--blue-soft);border-left:4px solid var(--blue);border-radius:10px;padding:14px 16px;
  font-size:13.5px;color:var(--ink)}
.notice strong{color:var(--blue)}

/* ── 시공 사례 사진 ───────────────────── */
.case-figure{margin:0;background:var(--surface);border:1px solid var(--line);border-radius:14px;overflow:hidden}
.case-figure img{display:block;width:100%;height:auto;aspect-ratio:4/3;object-fit:cover}
.case-figure figcaption{padding:10px 12px;font-size:12.5px;color:var(--ink-muted);line-height:1.5}
.case-grid{display:grid;gap:14px}
@media(min-width:700px){.case-grid{grid-template-columns:repeat(2,minmax(0,1fr)}}}
@media(min-width:960px){.case-grid.three{grid-template-columns:repeat(3,minmax(0,1fr)}}}
.case-hero{margin:0 0 18px}
.case-hero img{width:100%;max-height:420px;object-fit:cover;border-radius:16px}

/* ── 공공데이터(수도사업소) 카드 ──────────── */
.pub-badge{display:inline-block;background:var(--amber-soft);color:#7c4a03;border-radius:999px;
  padding:2px 9px;font-size:11.5px;font-weight:800;margin-left:6px;vertical-align:middle}
.pub-src{font-size:12.5px;color:var(--ink-muted);margin-top:10px;line-height:1.7}
.pub-src a{font-weight:600}
.pub-tel{font-weight:800;font-size:15px}

/* ── 푸터 ─────────────────────────────── */
.footer{background:var(--navy);color:rgba(255,255,255,.72);margin-top:44px;padding:34px 0 calc(28px + env(safe-area-inset-bottom))}
.footer-in{max-width:1080px;margin:0 auto;padding:0 18px;display:grid;gap:22px}
@media(min-width:820px){.footer-in{grid-template-columns:1.3fr 1fr 1fr}}
.footer h4{color:#fff;font-size:15px;font-weight:800;margin-bottom:10px}
.footer p{font-size:13px;margin:0 0 6px;line-height:1.65}
.footer a{color:rgba(255,255,255,.78);font-size:13px}
.footer-links{display:grid;gap:7px;align-content:start}
.footer-biz{font-size:12.5px;line-height:1.8;color:rgba(255,255,255,.6)}
.footer-copy{max-width:1080px;margin:22px auto 0;padding:16px 18px 0;border-top:1px solid rgba(255,255,255,.1);
  font-size:12px;color:rgba(255,255,255,.5)}

/* ── 하단 고정 바 ──────────────────────── */
.bottom-bar{position:fixed;left:0;right:0;bottom:0;z-index:45;display:flex;gap:9px;
  background:var(--surface);border-top:1px solid var(--line);
  padding:9px 12px calc(9px + env(safe-area-inset-bottom));box-shadow:0 -6px 18px rgba(12,34,56,.08)}
.bottom-bar a{flex:1;text-align:center;padding:12px;border-radius:12px;font-size:14px;font-weight:800;color:#fff}
.bottom-bar a:hover{text-decoration:none}
.bar-call{background:var(--navy)}
.bar-form{background:var(--blue)}
body{padding-bottom:76px}
@media(min-width:820px){.bottom-bar{display:none}body{padding-bottom:0}}
"""

MAIN_JS = r"""
(function () {
  var cfgEl = document.getElementById('site-config');
  var cfg = {};
  try { cfg = JSON.parse(cfgEl.textContent || '{}'); } catch (e) { cfg = {}; }

  // GA4 전환 이벤트 — 접수 폼이 정상 처리되면 generate_lead 1회 발화
  var leadSent = false;
  function trackLead(area, task, method) {
    if (leadSent) return;
    leadSent = true;
    if (typeof window.gtag !== 'function') return;
    window.gtag('event', 'generate_lead', {
      currency: 'KRW',
      value: 0,
      lead_source: 'website_form',
      form_id: 'reqForm',
      area: area || '',
      task: task || '',
      send_method: method
    });
  }

  // 접수 폼
  var form = document.getElementById('reqForm');
  if (form) {
    var fArea = document.getElementById('fArea');
    var fType = document.getElementById('fType');
    var fDesc = document.getElementById('fDesc');
    var fPhone = document.getElementById('fPhone');
    var fAgree = document.getElementById('fAgree');
    var fFile = document.getElementById('fPhoto');
    var result = document.getElementById('formResult');
    var err = document.getElementById('formErr');
    var copyBtn = document.getElementById('copyBtn');
    var lastText = '';

    var q = new URLSearchParams(location.search);
    if (q.get('area') && fArea) fArea.value = q.get('area');
    if (q.get('task') && fType) {
      for (var i = 0; i < fType.options.length; i++) {
        if (fType.options[i].value === q.get('task')) fType.selectedIndex = i;
      }
    }

    function show(text, isError) {
      if (!result) return;
      result.textContent = text;
      result.classList.add('show');
      if (err) { err.classList.toggle('show', !!isError); err.textContent = isError ? '입력하지 않은 항목이 있습니다.' : ''; }
    }

    form.addEventListener('submit', function (e) {
      e.preventDefault();
      var area = (fArea.value || '').trim();
      var desc = (fDesc.value || '').trim();
      var phone = (fPhone.value || '').trim();
      if (!area || !desc || !phone) { show('', true); return; }
      if (fAgree && !fAgree.checked) { show('', true); if (err) err.textContent = '개인정보 수집·이용에 동의해 주세요.'; return; }
      if (err) err.classList.remove('show');

      var payload = {
        area: area, task: fType.value, desc: desc, phone: phone,
        page: location.href, at: new Date().toISOString()
      };
      lastText = '[바로배관 견적 접수]\n지역: ' + area + '\n작업: ' + fType.value +
                 '\n증상: ' + desc + '\n연락처: ' + phone +
                 (fFile && fFile.files.length ? '\n사진: ' + fFile.files.length + '장 (문자로 함께 보내주세요)' : '');

      if (cfg.endpoint) {
        fetch(cfg.endpoint, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify(payload)
        }).then(function (r) {
          if (!r.ok) throw new Error('http ' + r.status);
          trackLead(area, fType.value, 'endpoint');
          show('✅ 접수가 완료되었습니다. 담당 기사가 확인 후 연락드립니다.');
        }).catch(function () {
          show('전송이 지연되고 있습니다. 아래 내용을 복사해 문자로 보내주시면 바로 확인합니다.');
          if (copyBtn) copyBtn.style.display = 'inline-block';
        });
        return;
      }

      if (cfg.phone) {
        var p = cfg.phone.replace(/[^0-9]/g, '');
        trackLead(area, fType.value, 'sms');
        show('문자 앱으로 접수 내용을 전달합니다.\n\n' + lastText);
        location.href = 'sms:' + p + '?body=' + encodeURIComponent(lastText);
        return;
      }

      trackLead(area, fType.value, 'copy');
      show('아래 접수 내용을 복사해 문자·카카오톡으로 보내주세요.\n\n' + lastText);
      if (copyBtn) copyBtn.style.display = 'inline-block';
    });

    if (copyBtn) {
      copyBtn.addEventListener('click', function () {
        var text = lastText || (result ? result.textContent : '');
        if (navigator.clipboard && navigator.clipboard.writeText) {
          navigator.clipboard.writeText(text).then(function () {
            copyBtn.textContent = '복사되었습니다 ✓';
            setTimeout(function () { copyBtn.textContent = '접수 내용 복사'; }, 2000);
          });
        }
      });
    }

    if (fFile) {
      fFile.addEventListener('change', function () {
        var hint = document.getElementById('photoHint');
        if (hint) hint.textContent = fFile.files.length ? fFile.files.length + '장 선택됨' : '선택된 파일 없음';
      });
    }
  }
})();
"""

FAVICON = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">
<rect width="64" height="64" rx="16" fill="#0c2238"/>
<path d="M18 42V22h8a8 8 0 0 1 0 16h-8" fill="none" stroke="#f59e0b" stroke-width="6" stroke-linecap="round" stroke-linejoin="round"/>
<path d="M34 42V22h6a8 8 0 0 1 0 16h-6" fill="none" stroke="#1665d8" stroke-width="6" stroke-linecap="round" stroke-linejoin="round"/>
</svg>
"""

BRAND_MARK_SVG = (
    '<svg viewBox="0 0 24 24" aria-hidden="true">'
    '<path d="M5 18V6h4a4 4 0 0 1 0 8H5"/><path d="M14 18V6h3.5a4 4 0 0 1 0 8H14"/></svg>'
)

# ══════════════════════════════════════════════════════════════
# 유틸
# ══════════════════════════════════════════════════════════════
def e(text: str) -> str:
    return escape(str(text), quote=False)


def url_for(path: str) -> str:
    path = path.lstrip("/")
    return f"{BASE_URL}/{path}" if path else BASE_URL + "/"


def rel(depth: int, path: str = "") -> str:
    return "../" * depth + path


def phone_link():
    if not PHONE:
        return None
    return "tel:" + re.sub(r"[^0-9+]", "", PHONE)


def tel_href(number: str) -> str:
    return "tel:" + re.sub(r"[^0-9]", "", number)


def jsonld_block(obj) -> str:
    return ('<script type="application/ld+json">'
            + json.dumps(obj, ensure_ascii=False, separators=(",", ":"))
            + "</script>")


def plumber_ld(area_name: str | None = None) -> dict:
    d = {
        "@context": "https://schema.org",
        "@type": "Plumber",
        "@id": url_for("") + "#organization",
        "name": BRAND,
        "url": url_for(""),
        "description": "서울·경기·인천 누수탐지, 하수구 고압세척, 방수공사, 배관 수리, 배관 신설 전문 시공",
        "areaServed": [{"@type": "AdministrativeArea", "name": f"{k} {v['full']}"} for k, v in SIDO_META.items()],
        "serviceType": [s["name"] for s in SERVICES],
        "knowsLanguage": "ko",
    }
    if PHONE:
        d["telephone"] = PHONE
    if KAKAO_URL:
        d["sameAs"] = [KAKAO_URL]
    if area_name:
        d["areaServed"] = [{"@type": "AdministrativeArea", "name": area_name}]
    return d


def faq_ld(pairs) -> dict:
    return {
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "mainEntity": [
            {
                "@type": "Question",
                "name": q,
                "acceptedAnswer": {"@type": "Answer", "text": a},
            }
            for q, a in pairs
        ],
    }


def breadcrumb_ld(items) -> dict:
    return {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": i + 1, "name": name, "item": url_for(path)}
            for i, (name, path) in enumerate(items)
        ],
    }


# ══════════════════════════════════════════════════════════════
# 레이아웃
# ══════════════════════════════════════════════════════════════
def header_html(root: str) -> str:
    call = phone_link()
    top_cta = (
        f'<a class="top-cta" href="{call}">📞 전화 상담</a>'
        if call else
        f'<a class="top-cta" href="{root}index.html#apply">빠른 접수</a>'
    )
    return f"""<a class="skip" href="#main">본문 바로가기</a>
<header class="topbar">
  <div class="topbar-in">
    <a class="brand" href="{root}index.html">
      <span class="brand-mark">{BRAND_MARK_SVG}</span>
      <span>{BRAND}</span>
      <span class="brand-badge">배관·누수 전문</span>
    </a>
    <nav class="nav" aria-label="주요 메뉴">
      <a href="{root}index.html#services">전문 분야</a>
      <a href="{root}area/index.html">지역별 안내</a>
      <a href="{root}index.html#estimate">견적 기준</a>
      <a href="{root}index.html#faq">자주 묻는 질문</a>
    </nav>
    {top_cta}
  </div>
</header>"""


def footer_html(root: str) -> str:
    biz_rows = []
    for key, val in BIZ.items():
        if val:
            biz_rows.append(f"{key} {e(val)}")
    biz_html = ""
    if biz_rows:
        biz_html = '<div class="footer-biz">' + "<br>".join(biz_rows) + "</div>"

    call = phone_link()
    contact = ""
    if call:
        contact = f'<p><a href="{call}">📞 {e(PHONE)}</a></p>'
    if KAKAO_URL:
        contact += f'<p><a href="{e(KAKAO_URL)}">💬 카카오톡 상담</a></p>'

    return f"""<footer class="footer">
  <div class="footer-in">
    <div>
      <h4>{BRAND}</h4>
      <p>서울 · 경기 · 인천 배관 전문<br>누수탐지 · 하수구·고압세척 · 방수공사 · 배관 수리 · 배관 신설</p>
      {contact}
    </div>
    <div class="footer-links">
      <h4>전문 분야</h4>
      <a href="{root}services/nusu.html">누수탐지</a>
      <a href="{root}services/hasugu.html">하수구·고압세척</a>
      <a href="{root}services/bangsu.html">방수공사</a>
      <a href="{root}services/suri.html">배관 수리</a>
      <a href="{root}services/sinseol.html">배관 신설</a>
    </div>
    <div class="footer-links">
      <h4>이용 안내</h4>
      <a href="{root}area/index.html">지역별 안내</a>
      <a href="{root}index.html#estimate">투명 견적 기준</a>
      <a href="{root}index.html#apply">빠른 견적 접수</a>
      <a href="{root}privacy.html">개인정보처리방침</a>
    </div>
  </div>
  {biz_html}
  <p class="footer-copy">© {date.today().year} {BRAND}. All rights reserved.</p>
</footer>"""


def bottom_bar(root: str) -> str:
    call = phone_link()
    first = (
        f'<a class="bar-call" href="{call}">📞 전화 상담</a>'
        if call else
        f'<a class="bar-call" href="{root}area/index.html">📍 지역 찾기</a>'
    )
    return f"""<div class="bottom-bar">
  {first}
  <a class="bar-form" href="{root}index.html#apply">📝 빠른 접수</a>
</div>"""


def crumbs_html(items, root: str) -> str:
    """items: [(label, href or None)] — href는 root 기준 상대경로(파일명) 또는 절대경로"""
    parts = []
    for i, (label, href) in enumerate(items):
        if href is None:
            parts.append(f"<strong>{e(label)}</strong>")
        else:
            full = href if href.startswith("http") else root + href
            parts.append(f'<a href="{full}">{e(label)}</a>')
    sep = '<span class="sep">›</span>'
    return '<div class="wrap"><nav class="crumbs" aria-label="현재 위치">' + sep.join(parts) + "</nav></div>"


def page(*, title, description, canonical_path, depth, body, jsonld=None,
         og_type="website", geo_placename=None, geo_region=None, extra_head="",
         og_image=None):
    root = rel(depth)
    ld_tags = ""
    for obj in (jsonld or []):
        if obj:
            ld_tags += "  " + jsonld_block(obj) + "\n"
    geo_meta = ""
    if geo_placename:
        geo_meta += f'  <meta name="geo.placename" content="{e(geo_placename)}">\n'
    if geo_region:
        geo_meta += f'  <meta name="geo.region" content="{geo_region}">\n'

    # ── 검색 소유 확인 메타 (값이 있을 때만) ──
    verify_meta = ""
    if GSC_VERIFICATION:
        verify_meta += f'  <meta name="google-site-verification" content="{e(GSC_VERIFICATION)}">\n'
    if NAVER_VERIFICATION:
        verify_meta += f'  <meta name="naver-site-verification" content="{e(NAVER_VERIFICATION)}">\n'

    # ── GA4 (값이 있을 때만) ──
    ga_tags = ""
    if GA4_ID:
        ga_tags = (
            f'  <script async src="https://www.googletagmanager.com/gtag/js?id={e(GA4_ID)}"></script>\n'
            "  <script>window.dataLayer=window.dataLayer||[];"
            "function gtag(){dataLayer.push(arguments);}"
            "gtag('js',new Date());"
            f"gtag('config','{e(GA4_ID)}');</script>\n"
        )

    # ── 공유/검색 썸네일 ──
    og_img_tags = ""
    if og_image:
        og_img_tags = (f'  <meta property="og:image" content="{og_image}">\n'
                       f'  <meta property="og:image:alt" content="{e(title)}">\n')
    twitter_card = ('  <meta name="twitter:card" content="summary_large_image">\n'
                    if og_image else '  <meta name="twitter:card" content="summary">\n')

    site_cfg = json.dumps(
        {"brand": BRAND, "phone": PHONE, "kakao": KAKAO_URL, "endpoint": FORM_ENDPOINT,
         "ga4": GA4_ID},
        ensure_ascii=False, separators=(",", ":"),
    )
    return f"""<!DOCTYPE html>
<html lang="ko">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
  <title>{e(title)}</title>
  <meta name="description" content="{e(description)}">
  <link rel="canonical" href="{url_for(canonical_path)}">
  <meta name="robots" content="index,follow,max-image-preview:large">
{verify_meta}{geo_meta}  <meta property="og:type" content="{og_type}">
  <meta property="og:site_name" content="{e(BRAND)}">
  <meta property="og:title" content="{e(title)}">
  <meta property="og:description" content="{e(description)}">
  <meta property="og:url" content="{url_for(canonical_path)}">
  <meta property="og:locale" content="ko_KR">
{og_img_tags}{twitter_card}  <meta name="theme-color" content="#0c2238">
  <link rel="icon" href="{root}assets/favicon.svg" type="image/svg+xml">
  <link rel="preconnect" href="https://cdn.jsdelivr.net" crossorigin>
  <link rel="stylesheet" href="https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/static/pretendard.min.css">
  <link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Do+Hyeon&display=swap">
  <link rel="stylesheet" href="{root}assets/style.css">
{ld_tags}{extra_head}{ga_tags}  <script type="application/json" id="site-config">{site_cfg}</script>
</head>
<body>
{header_html(root)}
<main id="main">
{body}
</main>
{footer_html(root)}
{bottom_bar(root)}
<script src="{root}assets/main.js" defer></script>
</body>
</html>
"""


def service_icon(svc) -> str:
    return f'<svg viewBox="0 0 24 24" aria-hidden="true"><path d="{svc["icon"]}"/></svg>'


def svc_card(svc, root: str) -> str:
    return f"""<a class="svc-card" href="{root}services/{svc['slug']}.html">
  <div class="svc-head">
    <span class="svc-ico">{service_icon(svc)}</span>
    <h3>{e(svc['name'])}</h3>
  </div>
  <p>{e(svc['home_desc'])}</p>
  <span class="svc-more">{e(svc['tag'])} →</span>
</a>"""


def area_groups_html(depth: int, link_fn) -> str:
    """link_fn(region) -> href 문자열"""
    root = rel(depth)
    blocks = []
    for sido in sorted(SIDO_META, key=lambda k: SIDO_META[k]["order"]):
        items = [r for r in REGIONS if r["sido"] == sido]
        links = "".join(
            f'<a class="area-link" href="{link_fn(r)}">{e(r["name"])}</a>' for r in items
        )
        blocks.append(
            f'<div class="area-group"><h3><span class="dot"></span>{e(SIDO_META[sido]["full"])} '
            f'<span style="font-weight:600;color:var(--ink-muted);font-size:13px">{len(items)}개 지역</span></h3>'
            f'<div class="area-strip">{links}</div></div>'
        )
    return '<div class="area-groups">' + "".join(blocks) + "</div>"


# ══════════════════════════════════════════════════════════════
# 1) 메인 페이지
# ══════════════════════════════════════════════════════════════
HOME_FAQ = [
    ("누수탐지 후 수리와 마감 복구까지 한 번에 되나요?",
     "네. 청음·열화상·가스식 탐지부터 배관 보수, 바닥 미장·타일 마감 복구까지 한 흐름으로 진행합니다. "
     "탐지 전에 비용 포함 범위를 먼저 안내하고, 탐지만 원하시면 탐지 결과와 사진만 정리해 드립니다."),
    ("상가·식당 주방 배관 신설이나 바닥 홈파기 공사도 가능한가요?",
     "가능합니다. 급수·배수 배관 신설, 분배기 교체, 바닥 컷팅과 몰탈 마감까지 현장 도면과 실측을 확인한 뒤 "
     "공정과 견적을 확정합니다. 인테리어 일정에 맞춰 순서를 조율합니다."),
    ("방문하는 기사는 어떻게 검증하나요?",
     "배관 시공 경력과 실제 현장 이력을 확인한 기사만 배정하며, 방문 전에 담당 기사 정보를 미리 안내합니다. "
     "작업 범위와 견적은 기사가 임의로 바꾸지 않고 접수 시 확정한 기준대로 진행합니다."),
    ("견적은 작업 전에 확정되나요? 총액만 부르지 않나요?",
     "출장·진단, 원인 확인, 배관 시공, 마감·A/S 네 항목으로 나눠 안내합니다. 현장 확인 후 작업 전에 "
     "포함·별도 항목을 확정하고, 추가 작업이 필요하면 먼저 승인을 받습니다."),
    ("서울·경기·인천 어디까지 방문하나요?",
     "서울 25개 자치구, 경기 10개 시(부천·성남·수원·용인·고양·안양·광명·김포·하남·남양주), "
     "인천 5개 구(부평·남동·서·연수·영종)를 기본 방문 지역으로 합니다. 그 밖의 지역은 접수 후 가능 여부를 안내합니다."),
]


def build_home():
    root = ""
    services_cards = "".join(svc_card(s, root) for s in SERVICES)

    area_links = area_groups_html(
        0, lambda r: f"area/{r['slug']}-nusu.html"
    )

    # 메인 시공 사례 (업종별 첫 사진 3장)
    home_pairs = [(s, case_pool(s["slug"])[0]) for s in SERVICES if case_pool(s["slug"])]
    home_cases = "".join(case_figure(p, s, root, 1) for s, p in home_pairs[:3])
    home_og = url_for(f"assets/cases/{og_pick([p for _, p in home_pairs[:3]])['file']}") if home_pairs else None

    faq_html = "".join(
        f'<details{" open" if i == 0 else ""}><summary>{e(q)}</summary><p>{e(a)}</p></details>'
        for i, (q, a) in enumerate(HOME_FAQ)
    )

    estimate_rows = "".join(
        f"<tr><th>{e(k)}</th><td>{e(v)}</td></tr>"
        for k, v in [
            ("1단계 · 방문·진단", "출장·진단 범위와 탐지 실패 시 정산 기준을 방문 전에 안내합니다."),
            ("2단계 · 원인·위치 확인", "청음·열화상·내시경 등 사용 장비와 포함 여부를 명시합니다."),
            ("3단계 · 배관 시공", "부분 보수와 구간 교체·신설을 나눠 자재 규격과 함께 제시합니다."),
            ("4단계 · 마감·A/S", "미장·타일 복구 포함 여부와 시공 후 하자 보증 기간을 안내합니다."),
        ]
    )

    form = f"""<form class="form-card" id="reqForm" novalidate>
  <div class="form-row">
    <div class="field">
      <label for="fArea">지역 (시·구·동)</label>
      <input type="text" id="fArea" name="area" placeholder="예: 서울 강서구 화곡동" autocomplete="address-level2" required>
    </div>
    <div class="field">
      <label for="fType">필요한 작업</label>
      <select id="fType" name="task">
        <option value="누수탐지">누수탐지 · 천장/바닥 물 샘</option>
        <option value="하수구·고압세척">하수구 막힘 · 고압세척</option>
        <option value="방수공사">화장실 · 베란다 · 옥상 방수</option>
        <option value="배관 수리">배관 수리 · 동파 · 수전/변기 교체</option>
        <option value="배관 신설">배관 신설 · 상가 주방/욕실 증설</option>
      </select>
    </div>
  </div>
  <div class="field">
    <label for="fDesc">증상 설명 <span class="hint">— 언제부터, 어디서, 어느 정도인지</span></label>
    <textarea id="fDesc" name="desc" rows="3" placeholder="예: 아랫집 천장에 물이 떨어지고 계량기가 조금씩 돕니다. 3일 전부터 시작됐습니다." required></textarea>
  </div>
  <div class="field">
    <label for="fPhoto">현장 사진 <span class="hint">— 선택, 1~2장이면 충분합니다 (<span id="photoHint">선택된 파일 없음</span>)</span></label>
    <input type="file" id="fPhoto" name="photo" accept="image/*" multiple>
  </div>
  <div class="field">
    <label for="fPhone">연락처</label>
    <input type="tel" id="fPhone" name="phone" placeholder="010-0000-0000" autocomplete="tel" required>
  </div>
  <label class="agree">
    <input type="checkbox" id="fAgree" required>
    <span>개인정보 수집·이용에 동의합니다. (항목: 연락처·지역·증상 / 목적: 견적 상담 및 방문 안내 / 보유: 상담 완료 후 3개월)
    <a href="{root}privacy.html">자세히</a></span>
  </label>
  <div class="err" id="formErr"></div>
  <button class="submit-btn" type="submit">무료 방문·견적 문의 접수하기</button>
  <p class="form-note">접수 후 담당 기사가 확인해 방문 가능 시간과 예상 견적 범위를 안내합니다. 방문 전 상담은 무료입니다.</p>
  <noscript><p class="form-note">브라우저에서 자바스크립트를 켜 주시면 접수 내용이 정리됩니다. 켜기 어려우시면 전화로 문의해 주세요.</p></noscript>
  <div class="form-result" id="formResult" role="status" aria-live="polite"></div>
  <button class="copy-btn" id="copyBtn" type="button" style="display:none">접수 내용 복사</button>
</form>"""

    body = f"""
<section class="hero">
  <div class="wrap">
    <span class="hero-tag">서울·경기·인천 배관 전문 · 방문 전 담당 기사 안내</span>
    <h1>누수·하수구·방수·배관,<br><span class="accent">원인부터 찾고</span> 견적 확정 후 시공합니다</h1>
    <p class="sub">아무 기사나 연결하는 중개가 아니라, 배관 계통을 직접 다뤄 온 기사가 진단부터 시공·A/S까지 맡습니다.
    증상 사진 한 장이면 방문 가능 시간과 예상 범위를 먼저 안내합니다.</p>
    <div class="hero-points">
      <div class="hero-pt">✓ 방문 전 담당 기사 정보 사전 안내</div>
      <div class="hero-pt">✓ 작업 전 포함·별도 견적 확정</div>
      <div class="hero-pt">✓ 서울·경기·인천 당일 방문</div>
      <div class="hero-pt">✓ 시공 후 하자 보증</div>
    </div>
    <div class="hero-actions">
      <a class="btn btn-amber" href="#apply">📸 사진 보내고 빠른 견적</a>
      <a class="btn btn-ghost" href="#estimate">📋 투명 견적 기준 보기</a>
    </div>
  </div>
</section>

<section class="section" id="services">
  <div class="wrap">
    <p class="kicker">Core services</p>
    <h2 class="sec-title">배관 계통 5가지, 한 팀이 끝까지</h2>
    <p class="sec-sub">누수부터 신설까지 서로 이어지는 작업이라, 한 번 맡긴 기사가 다음 공정까지 책임질 수 있습니다.
    분야를 눌러 작업 범위와 장비 구성을 확인해 보세요.</p>
    <div class="svc-grid">{services_cards}</div>
  </div>
</section>

<section class="section" id="work-photos">
  <div class="wrap">
    <p class="kicker">Work photos</p>
    <h2 class="sec-title">실제 시공 사진으로 보는 작업 범위</h2>
    <p class="sec-sub">아래는 {BRAND}에서 실제로 진행한 시공 현장입니다. 사진은 업종 대표 사례이며, 방문 전 상담에서 지역·증상에 맞는 범위를 다시 안내합니다.</p>
    <div class="case-grid three">{home_cases}</div>
  </div>
</section>

<section class="section soft" id="areas">
  <div class="wrap">
    <p class="kicker">Local pages</p>
    <h2 class="sec-title">우리 지역 배관 페이지</h2>
    <p class="sec-sub">서울 25개 자치구 · 경기 10개 시 · 인천 5개 구, 지역마다 증상별 안내를 따로 정리했습니다.
    지역을 누르면 그 동네 기준 누수탐지 안내로 이동합니다.</p>
    {area_links}
    <p style="margin-top:20px"><a class="btn btn-line btn-sm" href="area/index.html">지역별 안내 전체 보기 (40개 지역 × 5개 분야) →</a></p>
  </div>
</section>

<section class="section" id="estimate">
  <div class="wrap">
    <p class="kicker">Transparent estimate</p>
    <h2 class="sec-title">총액만 부르지 않고 항목별로 나눕니다</h2>
    <p class="sec-sub">현장 확인 후 작업 전에 아래 네 가지 기준을 분명히 안내합니다.
    추가 작업이 필요하면 진행 전에 먼저 승인을 받습니다.</p>
    <div class="table-card">
      <table>
        <caption class="sr-only">바로배관 투명 견적 4단계</caption>
        <tbody>{estimate_rows}</tbody>
      </table>
    </div>
    <div class="notice" style="margin-top:16px">
      <strong>왜 4단계로 나누나요?</strong> 누수는 <b>탐지</b>와 <b>보수</b>, 방수는 <b>철거</b>와 <b>방수·마감</b>이
      다른 작업입니다. 한 덩어리로 견적을 내면 어디까지 포함됐는지 확인할 수 없어, 항목을 나눠 안내합니다.
    </div>
  </div>
</section>

<section class="section soft" id="apply">
  <div class="wrap">
    <p class="kicker">Fast request</p>
    <h2 class="sec-title">증상과 지역만 남기시면 바로 연결됩니다</h2>
    <p class="sec-sub">현장 사진 1~2장을 함께 올리시면 방문 가능 시간과 예상 범위를 더 정확히 안내할 수 있습니다.
    급한 누수·역류는 사진 없이 접수하셔도 됩니다.</p>
    {form}
  </div>
</section>

<section class="section" id="faq">
  <div class="wrap">
    <p class="kicker">AEO · FAQ</p>
    <h2 class="sec-title">자주 묻는 질문</h2>
    <div class="faq">{faq_html}</div>
  </div>
</section>
"""
    return page(
        title=f"{BRAND} | 누수탐지·하수구·방수·배관 수리·신설 전문",
        description="서울·경기·인천 누수탐지, 하수구 고압세척, 화장실·옥상 방수, 배관 수리 및 배관 신설 전문 바로배관. "
                    "원인 진단부터 시공·마감·A/S까지 한 팀이 책임지고, 작업 전 항목별 견적을 확정합니다.",
        canonical_path="",
        depth=0,
        body=body,
        og_image=home_og,
        jsonld=[
            plumber_ld(),
            {
                "@context": "https://schema.org",
                "@type": "WebSite",
                "name": BRAND,
                "url": url_for(""),
                "inLanguage": "ko-KR",
                "publisher": {"@type": "Organization", "name": BRAND},
            },
            faq_ld(HOME_FAQ),
        ],
    )


# ══════════════════════════════════════════════════════════════
# 2) 분야 상세 페이지
# ══════════════════════════════════════════════════════════════
def build_service(svc):
    root = "../"
    others = [s for s in SERVICES if s["slug"] != svc["slug"]]

    equip_html = "".join(
        f'<div class="equip"><strong>{e(t)}</strong><span>{e(d)}</span></div>' for t, d in svc["equip"]
    )
    check_html = "".join(f"<li>{e(c)}</li>" for c in svc["check"])
    steps_html = "".join(
        f'<div class="step"><span class="step-no">{i+1}</span><h4>{e(t)}</h4><p>{e(d)}</p></div>'
        for i, (t, d) in enumerate(svc["steps"])
    )
    price_html = "".join(f"<tr><th>{e(k)}</th><td>{e(v)}</td></tr>" for k, v in svc["price"])
    faq = [(q.replace("{name}", "우리 동네").replace("{short}", "우리 동네"), a.replace("{short}", "우리 동네"))
           for q, a in svc["faq"]]
    faq_html = "".join(
        f'<details{" open" if i == 0 else ""}><summary>{e(q)}</summary><p>{e(a)}</p></details>'
        for i, (q, a) in enumerate(faq)
    )
    lead_html = "".join(f"<p>{e(p)}</p>" for p in svc["lead"])

    # 시공 사례 사진 (업종 대표 사례)
    pool = case_pool(svc["slug"])
    hero_fig, case_html, og_img = "", "", None
    if pool:
        cover = pool[0]
        picks = pool[1:4] if len(pool) > 3 else pool[:3]
        hero_fig = (f'<figure class="case-hero"><img src="{root}assets/cases/{cover["file"]}" '
                    f'alt="{e(BRAND)} 실제 {e(svc["name"])} 시공 사례 — {e(svc["full"])}" '
                    f'width="{cover["w"]}" height="{cover["h"]}" decoding="async"></figure>')
        figs = "".join(case_figure(p, svc, root, n + 1) for n, p in enumerate(picks))
        case_html = f'''<section class="section">
  <div class="wrap">
    <p class="kicker">Work photos</p>
    <h2 class="sec-title">{e(svc['name'])} 실제 시공 사례</h2>
    <p class="sec-sub">아래는 {BRAND}에서 실제로 진행한 {e(svc['name'])} 시공 현장입니다. 같은 증상이라도 현장마다 범위가 달라, 작업 전에 무엇을 확인하는지 사진으로 보여 드립니다.</p>
    <div class="case-grid three">{figs}</div>
  </div>
</section>

'''
        og_img = url_for(f"assets/cases/{og_pick(pool)['file']}")


    region_links = "".join(
        f'<a class="area-link" href="../area/{r["slug"]}-{svc["slug"]}.html">{e(r["name"])}</a>'
        for r in REGIONS
    )
    other_cards = "".join(
        f'<a class="svc-card" href="{other["slug"]}.html"><div class="svc-head">'
        f'<span class="svc-ico">{service_icon(other)}</span><h3>{e(other["name"])}</h3></div>'
        f'<p>{e(other["home_desc"])}</p><span class="svc-more">{e(other["tag"])} →</span></a>'
        for other in others
    )

    crumbs = crumbs_html([("홈", "index.html"), ("전문 분야", "index.html#services"), (svc["name"], None)], root)

    body = f"""{crumbs}
<section class="area-hero">
  <div class="wrap">
    <p class="pin">🛠 {e(BRAND)} · {e(svc['full'])}</p>
    <h1>{e(svc['name'])}, {e(svc['tag'])}</h1>
    <p>{e(svc['meta'])}</p>
    <div class="quick-facts">
      <span>서울 25개 구 · 경기 10개 시 · 인천 5개 구</span>
      <span>방문 전 담당 기사 안내</span>
      <span>작업 전 견적 확정</span>
    </div>
    <div class="hero-actions">
      <a class="btn btn-amber" href="../index.html?task={quote(svc['name'])}#apply">📸 사진 보내고 빠른 견적</a>
      <a class="btn btn-ghost" href="#work">작업 범위 보기</a>
    </div>
  </div>
</section>

<section class="section">
  <div class="wrap">
    <p class="kicker">Overview</p>
    <h2 class="sec-title">{e(svc['name'])} 작업 범위</h2>
    {hero_fig}
    <div class="lead">{lead_html}</div>
  </div>
</section>

<section class="section soft" id="signs">
  <div class="wrap">
    <p class="kicker">Checklist</p>
    <h2 class="sec-title">이런 증상이라면 {e(svc['name'])} 상담이 필요합니다</h2>
    <p class="sec-sub">하나만 해당해도 원인은 여러 가지일 수 있습니다. 사진과 함께 알려 주시면 필요한 장비를 미리 준비해 방문합니다.</p>
    <ul class="check-list two">{check_html}</ul>
  </div>
</section>

<section class="section">
  <div class="wrap">
    <p class="kicker">Equipment</p>
    <h2 class="sec-title">현장에 가져가는 장비</h2>
    <p class="sec-sub">증상만으로 장비를 정하면 헛방문이 생깁니다. 접수 단계에서 증상을 확인해 필요한 장비를 먼저 정합니다.</p>
    <div class="equip-grid">{equip_html}</div>
  </div>
</section>

{case_html}<section class="section soft" id="work">
  <div class="wrap">
    <p class="kicker">Process</p>
    <h2 class="sec-title">접수부터 마무리까지 4단계</h2>
    <div class="steps">{steps_html}</div>
  </div>
</section>

<section class="section">
  <div class="wrap">
    <p class="kicker">Estimate</p>
    <h2 class="sec-title">{e(svc['name'])} 견적 기준</h2>
    <p class="sec-sub">아래 항목을 나눠 안내합니다. 포함·별도 여부는 작업 전에 확정합니다.</p>
    <div class="table-card"><table><tbody>{price_html}</tbody></table></div>
  </div>
</section>

<section class="section soft">
  <div class="wrap">
    <p class="kicker">Local</p>
    <h2 class="sec-title">{e(svc['name'])} 지역별 안내</h2>
    <p class="sec-sub">지역마다 주거 형태와 배관 상태가 달라, 지역 기준으로 정리한 페이지를 따로 두었습니다.</p>
    <div class="area-strip">{region_links}</div>
  </div>
</section>

<section class="section">
  <div class="wrap">
    <p class="kicker">FAQ</p>
    <h2 class="sec-title">{e(svc['name'])} 자주 묻는 질문</h2>
    <div class="faq">{faq_html}</div>
  </div>
</section>

<section class="section tight">
  <div class="wrap">
    <div class="cta-band">
      <div>
        <h2>{e(svc['name'])}, 지금 상태부터 확인하세요</h2>
        <p>지역과 증상만 남겨 주시면 방문 가능 시간과 예상 견적 범위를 먼저 안내합니다.</p>
      </div>
      <div class="cta-actions">
        <a class="btn btn-amber" href="../index.html?task={quote(svc['name'])}#apply">📸 빠른 견적 접수</a>
        <a class="btn btn-ghost" href="../area/index.html">📍 지역 찾기</a>
      </div>
    </div>
  </div>
</section>

<section class="section tight">
  <div class="wrap">
    <h2 class="sec-title">다른 전문 분야</h2>
    <div class="svc-grid">{other_cards}</div>
  </div>
</section>
"""

    return page(
        title=f"{svc['name']} 전문 | {svc['tag']} · {BRAND}",
        description=f"{svc['meta']} 서울·경기·인천 방문, 작업 전 항목별 견적 확정. {BRAND} {svc['name']} 상담.",
        canonical_path=f"services/{svc['slug']}.html",
        depth=1,
        body=body,
        og_image=og_img,
        jsonld=[
            plumber_ld(),
            breadcrumb_ld([("홈", "index.html"), ("전문 분야", "index.html#services"), (svc["name"], f"services/{svc['slug']}.html")]),
            {
                "@context": "https://schema.org",
                "@type": "Service",
                "name": svc["name"],
                "serviceType": svc["full"],
                "description": svc["meta"],
                "provider": {"@type": "Plumber", "name": BRAND, "url": url_for("")},
                "areaServed": [{"@type": "AdministrativeArea", "name": r["name"]} for r in REGIONS],
                "url": url_for(f"services/{svc['slug']}.html"),
            },
            faq_ld(faq),
        ],
    )


# ══════════════════════════════════════════════════════════════
# 3) 지역×증상 페이지 (40 × 5 = 200)
# ══════════════════════════════════════════════════════════════
def nearby_regions(region, n=4):
    same = [r for r in REGIONS if r["sido"] == region["sido"]]
    idx = same.index(region)
    order = same[idx + 1:] + same[:idx]
    return order[:n]


def water_section(region, short: str) -> str:
    """관할 수도사업소·대표 전화·누수 요금 감면 안내 (지역 공공데이터)"""
    w = water_info(region)
    tel = tel_href(w["phone"])
    src_links = " · ".join(
        f'<a href="{e(u)}" target="_blank" rel="noopener">{e(t)}</a>' for t, u in w["sources"]
    )
    return f'''<section class="section soft" id="public-data">
  <div class="wrap">
    <p class="kicker">Public data</p>
    <h2 class="sec-title">{e(short)} 관할 수도사업소·누수 요금 감면</h2>
    <p class="sec-sub">수도 요금과 누수 신고는 지자체 수도사업소 업무입니다. {e(short)} 기준 공식 안내를 그대로 정리했습니다
      <span class="pub-badge">확인일 {DATA_CHECKED}</span></p>
    <div class="table-card" style="margin-top:16px">
      <table><tbody>
        <tr><th>관할 수도사업소</th><td>{e(w["org"])} {e(w["office"])}</td></tr>
        <tr><th>대표 전화</th><td><a class="pub-tel" href="{tel}">{e(w["phone"])}</a>
          <span style="color:var(--ink-muted);font-size:13px"> · {e(w["phone_note"])}</span></td></tr>
        <tr><th>누수 요금 감면</th><td>{e(w["relief"])}</td></tr>
        <tr><th>신고·문의</th><td>{e(w["contact"])}</td></tr>
      </tbody></table>
    </div>
    <p class="pub-src">출처(확인일 {DATA_CHECKED}) — {src_links}</p>
    <div class="notice" style="margin-top:14px">
      <strong>감면은 자동이 아닙니다.</strong> 수도계량기 별침으로 누수를 확인하고 → 관할 수도사업소에 신고 → 수리 후 영수증과 전·후 사진을 갖춰 기한 안에 감면을 신청합니다.
      감면 대상과 금액은 수도사업소 심사로 정해지며, 이 부분은 업체(시공사)가 대신 결정할 수 없습니다.
    </div>
  </div>
</section>

'''


def build_area(region, svc):
    root = "../"
    name, short = region["name"], region["short"]
    task_slug = svc["slug"]
    water_section_html = water_section(region, short)

    check_html = "".join(f"<li>{e(c)}</li>" for c in svc["check"])
    steps_html = "".join(
        f'<div class="step"><span class="step-no">{i+1}</span><h4>{e(t)}</h4><p>{e(d)}</p></div>'
        for i, (t, d) in enumerate(svc["steps"])
    )
    price_html = "".join(f"<tr><th>{e(k)}</th><td>{e(v)}</td></tr>" for k, v in svc["price"])

    faq = [
        (q.format(name=name, short=short), a.format(name=name, short=short))
        for q, a in svc["faq"]
    ]
    faq_html = "".join(
        f'<details{" open" if i == 0 else ""}><summary>{e(q)}</summary><p>{e(a)}</p></details>'
        for i, (q, a) in enumerate(faq)
    )

    intro = f"{region['profile']} {svc['local_angle'].format(short=short)}"

    # 시공 사례 사진 — 업종 풀에서 지역 순서로 돌려 배치(지역 촬영본으로 표기하지 않음)
    pool = case_pool(task_slug)
    area_figs, og_img, case_section = "", None, ""
    if pool:
        i = REGION_INDEX[region["slug"]]
        picks = [pool[i % len(pool)]]
        if len(pool) > 1:
            picks.append(pool[(i + 5) % len(pool)])
        area_figs = "".join(case_figure(p, svc, root, n + 1) for n, p in enumerate(picks))
        og_img = url_for(f"assets/cases/{og_rotating(pool, i)['file']}")
        case_section = f'''<section class="section">
  <div class="wrap">
    <p class="kicker">Work photos</p>
    <h2 class="sec-title">{e(svc['name'])} 실제 시공 사례</h2>
    <p class="sec-sub">아래 사진은 {BRAND}에서 실제로 시공한 {e(svc['name'])} 현장입니다. {e(short)}에서 찍은 사진이 아니라
      업종 대표 사례이며, {e(short)} 현장에서 무엇을 확인하는지 보여 드리기 위해 실었습니다.</p>
    <div class="case-grid">{area_figs}</div>
  </div>
</section>

'''

    types = REGION_TYPES.get(region["slug"], [])
    notes = TYPE_NOTES.get(task_slug, {})
    type_cards = "".join(
        f'<div class="equip"><strong>{e(t)}</strong><span>{e(notes.get(t, DEFAULT_TYPE_NOTES[task_slug]))}</span></div>'
        for t in types
    )
    field_section = ""
    if type_cards:
        field_section = f'''<section class="section">
  <div class="wrap">
    <p class="kicker">Field notes</p>
    <h2 class="sec-title">{e(short)}에서 자주 만나는 현장</h2>
    <p class="sec-sub">같은 증상이라도 건물 형태에 따라 확인 순서가 달랐습니다. {e(short)} 기준으로 자주 만나는 유형입니다.</p>
    <div class="equip-grid">{type_cards}</div>
  </div>
</section>

'''

    same_region = "".join(
        f'<li><a href="{region["slug"]}-{other["slug"]}.html"><span>{e(other["name"])}</span><span>→</span></a></li>'
        for other in SERVICES if other["slug"] != task_slug
    )
    near = "".join(
        f'<li><a href="{r["slug"]}-{task_slug}.html"><span>{e(r["name"])} {e(svc["name"])}</span><span>→</span></a></li>'
        for r in nearby_regions(region)
    )

    crumbs = crumbs_html(
        [("홈", "index.html"), ("지역별 안내", "area/index.html"), (f"{name} {svc['name']}", None)],
        root,
    )

    apply_href = f"../index.html?area={quote(name)}&task={quote(svc['name'])}#apply"
    call = phone_link()
    call_btn = f'<a class="btn btn-ghost" href="{call}">📞 전화 상담</a>' if call else ""

    body = f"""{crumbs}
<section class="area-hero">
  <div class="wrap">
    <p class="pin">📍 {e(name)} · {e(svc['name'])}</p>
    <h1>{e(name)} {e(svc['name'])},<br>{e(svc['tag'])}</h1>
    <p>{e(name)} 전 지역 방문. {e(svc['meta'])}</p>
    <div class="quick-facts">
      <span>{e(svc['full'])}</span>
      <span>방문 전 담당 기사 안내</span>
      <span>작업 전 견적 확정</span>
      <span>{e(short)} 당일 방문 상담</span>
    </div>
    <div class="hero-actions">
      <a class="btn btn-amber" href="{apply_href}">📸 {e(short)} 사진 보내고 빠른 견적</a>
      {call_btn}
    </div>
  </div>
</section>

<section class="section">
  <div class="wrap">
    <p class="kicker">Local insight</p>
    <h2 class="sec-title">{e(short)} {e(svc['name'])}, 이런 점부터 확인합니다</h2>
    <p class="lead">{e(intro)}</p>
    <div class="table-card" style="margin-top:18px">
      <table>
        <tbody>
          <tr><th>방문 지역</th><td>{e(name)} 일대 (동 단위까지 확인 후 방문 시간 안내)</td></tr>
          <tr><th>상담 시간</th><td>평일·주말 접수 가능, 방문 시간은 접수 후 조율</td></tr>
          <tr><th>작업 원칙</th><td>원인 확인 → 작업 범위·견적 확정 → 시공 → 테스트</td></tr>
          <tr><th>상담 연결</th><td><a href="{apply_href}">{e(short)} {e(svc['name'])} 접수 바로가기</a></td></tr>
        </tbody>
      </table>
    </div>
  </div>
</section>

{water_section_html}{field_section}{case_section}<section class="section soft">
  <div class="wrap">
    <p class="kicker">Checklist</p>
    <h2 class="sec-title">{e(short)}에서 이런 증상이면 {e(svc['name'])} 상담</h2>
    <p class="sec-sub">하나만 해당해도 원인은 여러 가지일 수 있습니다. 사진과 함께 알려 주시면 필요한 장비를 미리 준비해 방문합니다.</p>
    <ul class="check-list two">{check_html}</ul>
  </div>
</section>

<section class="section">
  <div class="wrap">
    <p class="kicker">Process</p>
    <h2 class="sec-title">{e(short)} {e(svc['name'])} 진행 순서</h2>
    <div class="steps">{steps_html}</div>
  </div>
</section>

<section class="section soft">
  <div class="wrap">
    <p class="kicker">Estimate</p>
    <h2 class="sec-title">{e(name)} {e(svc['name'])} 견적 기준</h2>
    <p class="sec-sub">아래 항목을 나눠 안내합니다. 포함·별도 여부는 작업 전에 확정하고, 추가 작업은 진행 전에 승인을 받습니다.</p>
    <div class="table-card"><table><tbody>{price_html}</tbody></table></div>
    <div class="notice" style="margin-top:16px">
      <strong>금액이 궁금하실 때</strong> 증상 사진과 {e(short)} 기준 위치(동까지)를 알려 주시면
      방문 전에 예상 범위를 먼저 안내합니다. 방문·상담은 무료이며, 현장 확인 후 확정 견적을 드립니다.
    </div>
  </div>
</section>

<section class="section">
  <div class="wrap">
    <p class="kicker">FAQ</p>
    <h2 class="sec-title">{e(name)} {e(svc['name'])} 자주 묻는 질문</h2>
    <div class="faq">{faq_html}</div>
  </div>
</section>

<section class="section tight">
  <div class="wrap">
    <div class="cta-band">
      <div>
        <h2>{e(name)} {e(svc['name'])} 접수</h2>
        <p>지역과 증상만 남겨 주시면 {e(short)} 방문 가능 시간과 예상 견적 범위를 먼저 안내합니다.</p>
      </div>
      <div class="cta-actions">
        <a class="btn btn-amber" href="{apply_href}">📸 빠른 견적 접수</a>
        <a class="btn btn-ghost" href="../area/index.html">📍 다른 지역 보기</a>
      </div>
    </div>
  </div>
</section>

<section class="section tight">
  <div class="wrap">
    <div class="related">
      <div class="related-card">
        <h3>{e(name)} 다른 증상</h3>
        <ul>{same_region}</ul>
      </div>
      <div class="related-card">
        <h3>인근 지역 {e(svc['name'])}</h3>
        <ul>{near}</ul>
      </div>
    </div>
  </div>
</section>
"""

    return page(
        title=f"{name} {svc['name']} | {svc['tag']} · {BRAND}",
        description=f"{name} {svc['name']} 전문. {svc['meta']} {short} 방문 전 예상 범위 안내, 작업 전 항목별 견적 확정.",
        canonical_path=f"area/{region['slug']}-{task_slug}.html",
        depth=1,
        body=body,
        geo_placename=name,
        geo_region=SIDO_META[region["sido"]]["code"],
        og_image=og_img,
        jsonld=[
            plumber_ld(area_name=name),
            breadcrumb_ld([
                ("홈", "index.html"),
                ("지역별 안내", "area/index.html"),
                (f"{name} {svc['name']}", f"area/{region['slug']}-{task_slug}.html"),
            ]),
            {
                "@context": "https://schema.org",
                "@type": "Service",
                "name": f"{name} {svc['name']}",
                "serviceType": svc["full"],
                "description": f"{name} {svc['name']}. {svc['meta']}",
                "provider": {"@type": "Plumber", "name": BRAND, "url": url_for("")},
                "areaServed": {"@type": "AdministrativeArea", "name": name},
                "url": url_for(f"area/{region['slug']}-{task_slug}.html"),
            },
            faq_ld(faq),
        ],
    )


# ══════════════════════════════════════════════════════════════
# 4) 지역 허브
# ══════════════════════════════════════════════════════════════
def build_area_hub():
    root = "../"
    groups = []
    for sido in sorted(SIDO_META, key=lambda k: SIDO_META[k]["order"]):
        cards = []
        for r in [x for x in REGIONS if x["sido"] == sido]:
            links = "".join(
                f'<li><a href="{r["slug"]}-{s["slug"]}.html">{e(s["name"])}</a></li>' for s in SERVICES
            )
            cards.append(f'<div class="area-card"><h4>{e(r["name"])}</h4><ul>{links}</ul></div>')
        groups.append(
            f'<section class="section tight">'
            f'<h2 class="sec-title">{e(SIDO_META[sido]["full"])} <span style="font-size:14px;color:var(--ink-muted);font-weight:600">'
            f'{len([x for x in REGIONS if x["sido"] == sido])}개 지역</span></h2>'
            f'<div class="area-cards">{"".join(cards)}</div></section>'
        )

    crumbs = crumbs_html([("홈", "index.html"), ("지역별 안내", None)], root)
    pub_rows = "".join(
        f'<tr><td><a href="{r["slug"]}-nusu.html">{e(r["name"])}</a></td>'
        f'<td>{e(water_info(r)["office"])}</td>'
        f'<td><a href="{tel_href(water_info(r)["phone"])}">{e(water_info(r)["phone"])}</a></td></tr>'
        for r in REGIONS
    )
    pub_table = f'''<section class="section tight">
  <div class="wrap">
    <p class="kicker">Public data</p>
    <h2 class="sec-title">지역별 관할 수도사업소·대표 전화</h2>
    <p class="sec-sub">수도 요금과 누수 신고는 지자체 수도사업소 업무입니다. 40개 지역 기준으로 공식 안내를 정리했습니다(확인일 {DATA_CHECKED}).
      지역을 누르면 해당 지역 누수탐지 안내로 이동합니다.</p>
    <div class="table-card"><table>
      <thead><tr><th>지역</th><th>관할 수도사업소</th><th>대표 전화</th></tr></thead>
      <tbody>{pub_rows}</tbody>
    </table></div>
  </div>
</section>
'''
    body = f"""{crumbs}
<section class="area-hero">
  <div class="wrap">
    <p class="pin">📍 지역별 안내</p>
    <h1>우리 동네 배관, 지역 기준으로 안내합니다</h1>
    <p>서울 25개 자치구 · 경기 10개 시 · 인천 5개 구, 총 40개 지역의 누수탐지·하수구·방수·배관 수리·배관 신설 안내입니다.
    지역마다 주거 형태와 배관 상태가 달라 증상 대응이 다릅니다.</p>
  </div>
</section>
<div class="wrap">
{''.join(groups)}
{pub_table}
</div>
"""
    return page(
        title=f"지역별 배관 안내 — 서울·경기·인천 40개 지역 | {BRAND}",
        description="서울 25개 자치구, 경기 10개 시, 인천 5개 구의 누수탐지·하수구·방수·배관 수리·배관 신설 지역별 안내. "
                    "지역을 선택하면 증상별 페이지로 이동합니다.",
        canonical_path="area/index.html",
        depth=1,
        body=body,
        og_image=url_for(f"assets/cases/{og_pick(CASES['nusu'])['file']}") if CASES.get("nusu") else None,
        jsonld=[
            plumber_ld(),
            breadcrumb_ld([("홈", "index.html"), ("지역별 안내", "area/index.html")]),
        ],
    )


# ══════════════════════════════════════════════════════════════
# 5) 개인정보처리방침 / 404
# ══════════════════════════════════════════════════════════════
def build_privacy():
    root = ""
    biz_line = BRAND
    if BIZ.get("사업자등록번호"):
        biz_line += f" (사업자등록번호 {BIZ['사업자등록번호']})"
    crumbs = crumbs_html([("홈", "index.html"), ("개인정보처리방침", None)], root)
    body = f"""{crumbs}
<section class="section">
  <div class="wrap" style="max-width:820px">
    <h1 class="sec-title" style="font-size:28px;margin-bottom:6px">개인정보처리방침</h1>
    <p class="sec-sub">시행일 {TODAY} · {e(biz_line)}</p>

    <div class="card" style="margin-bottom:14px">
      <h2 style="font-size:17px;margin-bottom:8px">1. 수집하는 개인정보 항목</h2>
      <p class="lead">견적 상담 접수 시 아래 항목을 수집합니다.</p>
      <ul class="check-list">
        <li>필수: 연락처, 지역(시·구·동), 증상 설명, 필요한 작업</li>
        <li>선택: 현장 사진</li>
        <li>자동 수집: 접수 경로(페이지 주소), 접수 시각</li>
        <li>통계 도구(Google Analytics 4)를 통한 방문 기록: 접속 기기·브라우저, 방문 페이지, 유입 경로, 대략적인 지역. 쿠키를 사용하며 개인을 식별하는 데 쓰지 않습니다.</li>
      </ul>
    </div>

    <div class="card" style="margin-bottom:14px">
      <h2 style="font-size:17px;margin-bottom:8px">2. 개인정보의 수집·이용 목적</h2>
      <ul class="check-list">
        <li>견적 상담, 방문 일정 안내, 작업 범위 확인</li>
        <li>시공 후 하자 접수 및 A/S 대응</li>
        <li>상담 이력 관리 (재문의 시 이전 상담 내용 확인)</li>
      </ul>
    </div>

    <div class="card" style="margin-bottom:14px">
      <h2 style="font-size:17px;margin-bottom:8px">3. 보유 및 이용 기간</h2>
      <p class="lead">상담 완료 후 3개월간 보관하며, 기간이 지나면 지체 없이 파기합니다.
      다만 시공이 진행된 경우 하자 보증 기간 동안 최소한의 정보(연락처, 시공 내역)를 보관합니다.
      법령에서 보존을 요구하는 경우 해당 기간 동안 보관합니다.</p>
    </div>

    <div class="card" style="margin-bottom:14px">
      <h2 style="font-size:17px;margin-bottom:8px">4. 개인정보의 제3자 제공</h2>
      <p class="lead">방문 시공을 위해 해당 지역 담당 기사에게 상담에 필요한 최소 정보(지역, 증상, 연락처)를 전달합니다.
      그 밖의 목적으로 제3자에게 제공하지 않으며, 제공이 필요한 경우 사전에 동의를 받습니다.</p>
    </div>

    <div class="card" style="margin-bottom:14px">
      <h2 style="font-size:17px;margin-bottom:8px">5. 정보주체의 권리</h2>
      <p class="lead">언제든지 자신의 개인정보 열람·정정·삭제·처리정지를 요구할 수 있습니다.
      접수한 상담 내용의 삭제를 원하시면 아래 연락처로 알려 주시면 지체 없이 처리합니다.</p>
    </div>

    <div class="card" style="margin-bottom:14px">
      <h2 style="font-size:17px;margin-bottom:8px">6. 개인정보 보호를 위한 조치</h2>
      <ul class="check-list">
        <li>상담 접수 내용은 담당자만 확인할 수 있도록 접근을 제한합니다.</li>
        <li>현장 사진은 상담·시공 목적 외로 사용하지 않으며, 홍보에 사용할 경우 별도 동의를 받습니다.</li>
        <li>보유 기간이 지난 자료는 정기적으로 파기합니다.</li>
      </ul>
    </div>

    <div class="card">
      <h2 style="font-size:17px;margin-bottom:8px">7. 개인정보 관련 문의</h2>
      <p class="lead">{e(BRAND)} 고객 상담 채널로 문의해 주시면 확인 후 답변드립니다.</p>
    </div>
  </div>
</section>
"""
    return page(
        title=f"개인정보처리방침 | {BRAND}",
        description=f"{BRAND} 견적 상담 시 수집하는 개인정보 항목과 이용 목적, 보유 기간, 제3자 제공 범위를 안내합니다.",
        canonical_path="privacy.html",
        depth=0,
        body=body,
        jsonld=[breadcrumb_ld([("홈", "index.html"), ("개인정보처리방침", "privacy.html")])],
    )


def build_404():
    root = ""
    body = f"""
<section class="area-hero">
  <div class="wrap">
    <p class="pin">404</p>
    <h1>찾으시는 페이지가 없습니다</h1>
    <p>주소가 바뀌었거나 삭제된 페이지입니다. 지역별 안내에서 다시 찾으시거나 바로 접수해 주세요.</p>
    <div class="hero-actions">
      <a class="btn btn-amber" href="index.html#apply">📸 빠른 견적 접수</a>
      <a class="btn btn-ghost" href="area/index.html">📍 지역별 안내</a>
    </div>
  </div>
</section>
"""
    return page(
        title=f"페이지를 찾을 수 없습니다 | {BRAND}",
        description="요청하신 페이지를 찾을 수 없습니다. 지역별 배관 안내 또는 빠른 견적 접수로 이동해 주세요.",
        canonical_path="404.html",
        depth=0,
        body=body,
        extra_head='  <meta name="robots" content="noindex,follow">\n',
    )


# ══════════════════════════════════════════════════════════════
# 6) sitemap / robots
# ══════════════════════════════════════════════════════════════
def sitemap_paths():
    paths = [("", "1.0", "weekly")]
    paths.append(("area/index.html", "0.9", "weekly"))
    for s in SERVICES:
        paths.append((f"services/{s['slug']}.html", "0.9", "monthly"))
    for r in REGIONS:
        for s in SERVICES:
            paths.append((f"area/{r['slug']}-{s['slug']}.html", "0.7", "monthly"))
    paths.append(("privacy.html", "0.2", "yearly"))
    return paths


def build_sitemap():
    rows = []
    for path, prio, freq in sitemap_paths():
        rows.append(
            "  <url>\n"
            f"    <loc>{url_for(path)}</loc>\n"
            f"    <lastmod>{TODAY}</lastmod>\n"
            f"    <changefreq>{freq}</changefreq>\n"
            f"    <priority>{prio}</priority>\n"
            "  </url>"
        )
    return ('<?xml version="1.0" encoding="UTF-8"?>\n'
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
            + "\n".join(rows) + "\n</urlset>\n")


def build_robots():
    return (
        "User-agent: *\n"
        "Allow: /\n"
        "Disallow: /404.html\n"
        "\n"
        f"Sitemap: {url_for('sitemap.xml')}\n"
    )


# ══════════════════════════════════════════════════════════════
# 빌드
# ══════════════════════════════════════════════════════════════
def write(rel_path: str, content: str, out_root: Path, written: list):
    p = out_root / rel_path
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(content, encoding="utf-8")
    written.append(rel_path)


def build(out_root: Path):
    written = []
    write("assets/style.css", CSS, out_root, written)
    write("assets/main.js", MAIN_JS, out_root, written)
    write("assets/favicon.svg", FAVICON, out_root, written)
    # 시공 사례 사진: 사이트 폴더 안 assets/cases 를 그대로 함께 배포
    if CASE_DIR.exists():
        dest_dir = out_root / "assets" / "cases"
        dest_dir.mkdir(parents=True, exist_ok=True)
        for f in sorted(CASE_DIR.glob("*.jpg")):
            target = dest_dir / f.name
            if target.resolve() != f.resolve():
                target.write_bytes(f.read_bytes())
            written.append(f"assets/cases/{f.name}")
        mf = CASE_DIR / "cases.json"
        if mf.exists():
            mt = dest_dir / "cases.json"
            if mt.resolve() != mf.resolve():
                mt.write_text(mf.read_text(encoding="utf-8"), encoding="utf-8")
            written.append("assets/cases/cases.json")
    write("index.html", build_home(), out_root, written)
    write("privacy.html", build_privacy(), out_root, written)
    write("404.html", build_404(), out_root, written)
    write("area/index.html", build_area_hub(), out_root, written)
    for s in SERVICES:
        write(f"services/{s['slug']}.html", build_service(s), out_root, written)
    for r in REGIONS:
        for s in SERVICES:
            write(f"area/{r['slug']}-{s['slug']}.html", build_area(r, s), out_root, written)
    write("sitemap.xml", build_sitemap(), out_root, written)
    write("robots.txt", build_robots(), out_root, written)
    return written


# ══════════════════════════════════════════════════════════════
# 검증
# ══════════════════════════════════════════════════════════════
def verify(out_root: Path) -> int:
    problems = []
    html_files = sorted(p.relative_to(out_root).as_posix() for p in out_root.rglob("*.html"))
    area_files = [f for f in html_files if f.startswith("area/") and f != "area/index.html"]
    service_files = [f for f in html_files if f.startswith("services/")]

    print(f"[파일] HTML {len(html_files)}개 "
          f"(지역 {len(area_files)} + 분야 {len(service_files)} + 메인·허브·약관·404 "
          f"{len(html_files)-len(area_files)-len(service_files)})")

    if len(area_files) != len(REGIONS) * len(SERVICES):
        problems.append(f"지역 페이지 수 불일치: {len(area_files)} != {len(REGIONS)*len(SERVICES)}")
    if len(service_files) != len(SERVICES):
        problems.append(f"분야 페이지 수 불일치: {len(service_files)}")

    # sitemap
    sm = (out_root / "sitemap.xml").read_text(encoding="utf-8")
    locs = re.findall(r"<loc>(.*?)</loc>", sm)
    print(f"[사이트맵] URL {len(locs)}개")
    expected = len(sitemap_paths())
    if len(locs) != expected:
        problems.append(f"sitemap URL 수 불일치: {len(locs)} != {expected}")
    if len(set(locs)) != len(locs):
        problems.append("sitemap에 중복 URL이 있습니다")
    for loc in locs:
        if not loc.startswith(BASE_URL + "/"):
            problems.append(f"sitemap URL 도메인 불일치: {loc}")
            break

    # 내부 링크
    missing = set()
    href_re = re.compile(r'(?:href|src)="([^"#:]+?)(?:#[^"]*)?"')
    og_re = re.compile(r'<meta property="og:image" content="([^"]+)">')
    jsonld_count = 0
    titles = {}
    descriptions = {}
    og_missing = []
    area_no_public = []
    og_ok = 0
    for rel_path in html_files:
        text = (out_root / rel_path).read_text(encoding="utf-8")
        base = (out_root / rel_path).parent
        # og:image 파일 존재 확인
        m_og = og_re.search(text)
        if m_og:
            og_ok += 1
        if rel_path.startswith(("area/", "services/")) and not m_og:
            og_missing.append(rel_path)
        if m_og:
            og_path = m_og.group(1)
            if og_path.startswith(BASE_URL + "/"):
                og_local = out_root / og_path[len(BASE_URL) + 1:]
                if not og_local.exists():
                    problems.append(f"og:image 파일 없음 {rel_path}: {og_path}")
        # 지역 페이지 공공데이터(수도사업소·누수 감면) 확인
        if rel_path.startswith("area/") and rel_path != "area/index.html":
            if 'id="public-data"' not in text or "pub-tel" not in text or "관할 수도사업소" not in text:
                area_no_public.append(rel_path)
        for href in href_re.findall(text):
            href = href.split("?")[0]
            if href.startswith(("http", "//", "mailto:", "tel:", "data:", "javascript:")):
                continue
            target = (base / href).resolve()
            if href.endswith("/"):
                target = target / "index.html"
            if not target.exists():
                missing.add(f"{rel_path} -> {href}")
        # JSON-LD
        for block in re.findall(r'<script type="application/ld\+json">(.*?)</script>', text, re.S):
            jsonld_count += 1
            try:
                json.loads(block)
            except json.JSONDecodeError as exc:
                problems.append(f"JSON-LD 오류 {rel_path}: {exc}")
        # title/description 중복
        m = re.search(r"<title>(.*?)</title>", text, re.S)
        if m:
            t = m.group(1)
            titles.setdefault(t, []).append(rel_path)
        m = re.search(r'<meta name="description" content="(.*?)">', text, re.S)
        if m:
            descriptions.setdefault(m.group(1), []).append(rel_path)
        # canonical
        if 'rel="canonical"' not in text:
            problems.append(f"canonical 누락: {rel_path}")

    print(f"[JSON-LD] 블록 {jsonld_count}개 파싱 확인")
    print(f"[시공 사례] og:image {og_ok}개 페이지 · "
          f"사진 파일 {len(list((out_root / 'assets' / 'cases').glob('*.jpg'))) if (out_root / 'assets' / 'cases').exists() else 0}장")
    print(f"[공공데이터] 지역 페이지 {len(area_files)-len(area_no_public)}/{len(area_files)}개에 수도사업소·누수 감면 안내")
    if og_missing:
        problems.append(f"og:image 누락 {len(og_missing)}건 (예: {og_missing[:3]})")
    if area_no_public:
        problems.append(f"공공데이터 누락 {len(area_no_public)}건 (예: {area_no_public[:3]})")
    if missing:
        problems.append(f"깨진 내부 링크 {len(missing)}건: " + ", ".join(sorted(missing)[:6]))

    dup_titles = {k: v for k, v in titles.items() if len(v) > 1}
    dup_desc = {k: v for k, v in descriptions.items() if len(v) > 1}
    print(f"[고유성] title {len(titles)}종 / description {len(descriptions)}종 (HTML {len(html_files)}개)")
    if dup_titles:
        problems.append(f"중복 title {len(dup_titles)}종 (예: {list(dup_titles.values())[0][:3]})")
    if dup_desc:
        problems.append(f"중복 description {len(dup_desc)}종 (예: {list(dup_desc.values())[0][:3]})")

    # 지역 페이지 필수 요소
    for rel_path in area_files[:]:
        text = (out_root / rel_path).read_text(encoding="utf-8")
        for needle, label in [
            ("FAQPage", "FAQPage JSON-LD"),
            ('"@type":"Plumber"', "Plumber JSON-LD"),
            ("index.html?area=", "메인 접수 폼 링크"),
            ('class="crumbs"', "브레드크럼"),
        ]:
            if needle not in text:
                problems.append(f"{rel_path}: {label} 누락")

    print(f"[robots.txt] {len((out_root / 'robots.txt').read_text(encoding='utf-8').splitlines())}줄")
    print(f"[파일 크기] {(sum(p.stat().st_size for p in out_root.rglob('*') if p.is_file())/1024/1024):.2f} MB")

    if problems:
        print("\n❌ 문제 발견:")
        for p in problems:
            print("  -", p)
        return 1
    print("\n✅ 검증 통과")
    return 0


def main():
    global BASE_URL, GA4_ID, GSC_VERIFICATION, NAVER_VERIFICATION
    ap = argparse.ArgumentParser(description="바로배관 정적 사이트 빌더")
    ap.add_argument("--domain", help="배포 도메인 (예: https://barobaegwan.com)")
    ap.add_argument("--out", help="출력 폴더 (기본: build.py와 같은 폴더)")
    ap.add_argument("--verify", action="store_true", help="생성 후 검증")
    ap.add_argument("--ga4", help="GA4 측정 ID (예: G-XXXXXXXXXX)")
    ap.add_argument("--gsc", help="Google Search Console 소유 확인 코드")
    ap.add_argument("--naver", help="네이버 서치어드바이저 소유 확인 코드")
    args = ap.parse_args()

    if args.domain:
        BASE_URL = args.domain.rstrip("/")
    if args.ga4:
        GA4_ID = args.ga4
    if args.gsc:
        GSC_VERIFICATION = args.gsc
    if args.naver:
        NAVER_VERIFICATION = args.naver

    out_root = Path(args.out).resolve() if args.out else ROOT
    written = build(out_root)
    html_n = sum(1 for w in written if w.endswith(".html"))
    print(f"생성 완료: 파일 {len(written)}개 (HTML {html_n}개) → {out_root}")
    print(f"기준 도메인: {BASE_URL}")
    if PHONE:
        print(f"전화 상담: {PHONE}")
    else:
        print("전화 상담 번호 미설정 — build.py 상단 PHONE 값을 채우면 헤더·하단바·접수 문자가 연결됩니다.")
    if not FORM_ENDPOINT:
        print("폼 수신 endpoint 미설정 — FORM_ENDPOINT를 채우면 접수 내용이 서버로 전송됩니다.")
    print(f"연동 상태: GA4 {'설정 ' + GA4_ID if GA4_ID else '미설정(--ga4)'} | "
          f"서치콘솔 {'설정' if GSC_VERIFICATION else '미설정(--gsc)'} | "
          f"네이버 {'설정' if NAVER_VERIFICATION else '미설정(--naver)'}")
    print("시공 사례 사진: " + (" ".join(f"{k} {len(v)}장" for k, v in CASES.items()) or "없음"))
    return verify(out_root) if args.verify else 0


if __name__ == "__main__":
    sys.exit(main())

# 바로배관 정적 사이트

서울·경기·인천 40개 지역 × 5개 업종 = **지역×증상 페이지 200개**를 포함한 배포용 정적 사이트입니다.
`build.py` 하나로 전체 HTML·sitemap·robots를 다시 만들 수 있습니다.

- 기준 도메인: `https://barobaegwan.com` (확정)
- 대표 전화: `010-9802-7755`
- 생성일: 2026-12-16

## 구성

```
index.html                    메인 (첫 화면 대형 전화 버튼 / 전문 분야 6종 카드 / 고단가 4종 강조 /
                              접수 폼 / 쉬운 말 설명 / 견적 기준 / 신뢰 안내 / 지역 링크 / FAQ)
services/nusu.html            💧 누수탐지
services/hasugu.html          🌀 하수구·고압세척
services/bangsu.html          🛡️ 방수공사
services/suri.html            🔧 배관 수리
services/sinseol.html         🏗️ 배관 신설
area/index.html               지역별 안내 허브 (40개 지역 × 5개 분야 링크)
area/{지역}-{업종}.html        지역×증상 페이지 200개
privacy.html                  개인정보처리방침 (접수 폼 수집 항목 기준)
404.html                      오류 페이지 (noindex)
sitemap.xml                   URL 208개
robots.txt                    Sitemap 안내
assets/style.css              공통 디자인 (네이비 #123556 / 노랑 #FFC107, 모바일 우선)
assets/cases/thumbs/          카드·지역 페이지용 520px 썸네일 (build.py가 자동 생성)
assets/main.js                접수 폼 동작 (3항목 검증, 문자 앱 호출 + 원클릭 복사, GA4 이벤트)
assets/favicon.svg            파비콘
assets/cases/                 실제 시공 사진 70장 (업종별 14장) + cases.json 목록
build.py                      생성 스크립트
tools/whois43.py              도메인 등록 여부 조회 (WHOIS 43번 포트)
tools/audit.py                생성 결과 정적 점검 (태그 균형·CSS 클래스)
tools/cases_crawl.py          네이버 블로그(chaco21) 시공 사진 수집
tools/cases_pick.py           사진 필터(얼굴·품질) → 리사이즈·EXIF 제거·업종 분류
```

## 다시 만들기

```bash
cd site/barobaegwan
python3 build.py --verify                    # 전체 재생성 + 검증
python3 build.py --domain https://barobaegwan.com
python3 build.py --ga4 G-XXXXXXXXXX          # GA4 측정 ID 삽입
python3 build.py --gsc  abc123...            # 구글 서치콘솔 소유 확인 메타
python3 build.py --naver abcd1234...         # 네이버 서치어드바이저 소유 확인 메타
```

도메인이 다시 바뀌면 `build.py` 위쪽 `DEFAULT_DOMAIN` 한 줄만 고쳐도 됩니다.
canonical, og:url, og:image, sitemap.xml, robots.txt가 함께 갱신됩니다.

## 검색·분석 연동 (`build.py` 상단)

| 상수 | 설명 | 없을 때 동작 |
|---|---|---|
| `PHONE` | 대표 상담 번호 (`010-9802-7755` 기본값) | 전화 버튼이 사라지고 "빠른 접수"로 대체 |
| `GA4_ID` | 예: `G-XXXXXXXXXX` | `gtag.js` 미삽입, `generate_lead` 이벤트도 발화하지 않음 |
| `GSC_VERIFICATION` | 구글 서치콘솔 소유 확인 코드 | `google-site-verification` 메타 미삽입 |
| `NAVER_VERIFICATION` | 네이버 서치어드바이저 소유 확인 코드 | `naver-site-verification` 메타 미삽입 |
| `KAKAO_URL` | 카카오톡 채널 주소 | 카카오 링크 미표시 |
| `FORM_ENDPOINT` | 폼 수신 주소 (Formspree·Google Apps Script 등) | 접수 내용을 문자로 보내거나 복사하는 방식으로 동작 |
| `BIZ` | 상호·대표·사업자등록번호·주소·고객센터·이메일 | 푸터 사업자 정보 블록 미표시 |

값을 채우면 **모든 HTML `<head>`**에 자동으로 들어갑니다. GA4는 `assets/main.js`의
접수 폼 제출 처리에서 `gtag('event','generate_lead', {lead_source, form_id, area, task, send_method})`를
정상 접수 시 1회 발화합니다(Endpoint 성공 / 문자 전송 / 복사 안내 각 경로).

## 모바일 전환(CRO) 규칙 — 수정할 때 지킬 것

- 첫 화면에 대표 번호 `010-9802-7755`가 대형 노란 버튼(`.call-big`)으로 보여야 합니다. 버튼 높이 88px 이상, 번호 29~38px.
- 모든 페이지 하단에 고정 상담 바(`.bottom-bar`, 높이 58px 버튼 2개: 전화 / 사진 상담)를 둡니다. `position:fixed`, `body` 하단 여백 92px.
- 본문 글자는 모바일에서 16px 이상, 버튼·터치 영역은 48px 이상을 유지합니다.
- 영문 섹션 소제목(kicker)은 쓰지 않습니다.
- 전문 분야 카드는 2열(모바일)·3열(760px 이상), 각 카드에 실제 시공 사진 썸네일을 넣습니다.
- 접수 폼 필수 항목은 **지역·증상·연락처 3개**입니다. 작업 종류는 숨은 필드(`#fType`)로 넘기고, 제출 시 `sms:01098027755?body=` 로 문자 앱을 열며 원클릭 복사 버튼을 함께 제공합니다.
- 무료 범위 문구는 **"전화·사진 사전 상담은 무료 / 현장 점검·시공 비용은 작업 전 안내"** 로 통일합니다. "무료 방문"처럼 출장비까지 무료로 읽히는 표현은 쓰지 않습니다.
- 웹폰트(Pretendard CDN 등)는 쓰지 않습니다. 약 3.8MB를 차지해 모바일 첫 로딩을 크게 늦춥니다(시스템 한글 폰트 사용).

## 지역 공공데이터 (복제 페이지 차별화)

지역 페이지마다 그 지자체 **관할 수도사업소·대표 전화·누수 요금 감면 안내**를 공식 안내 기준으로 넣었습니다
(확인일 2026-12-16, `build.py`의 `water_info()`).

- 서울 25개 구: 서울아리수본부 8개 수도사업소(02-3146-2000~5000) + 누수 감면(상수도·물이용 50%, 하수도 100%, 90일)
- 경기 10개 시: 시별 상하수도 부서·콜센터 + 시별 감면 기준(기한·비율이 시마다 다름)
- 인천 5개 구: 북부·남동부·서부·영종옹진수도사업소 + 인천콜센터(032-120)
- 확인하지 못한 번호는 넣지 않았고, 각 페이지에 출처 링크와 확인일을 표기합니다.

## 시공 사례 사진 (`assets/cases/`)

네이버 블로그 `chaco21`(마리오설비)의 실제 시공 글에서 사진을 받아 업종별로 재가공했습니다.

- 사람 얼굴 검출(YuNet)로 얼굴이 잡히는 사진 제외, 학교 교실 등 장소가 특정되는 글 제외
- 하단 5% 크롭(워터마크 여지 제거), 가로 최대 900px 리사이즈, EXIF 제거, `case-{업종}-{번호}.jpg` 새 파일명
- **지역명을 붙이지 않습니다.** 사진은 업종 대표 사례이며, 페이지에는 "바로배관 실제 ○○ 시공 사례"로만 표기
- 배치: 업종 일치 우선 → 40개 지역 순서로 회전, `<img>`(alt·캡션)와 `og:image`(가로 사진 우선)에 연결

사진을 새로 받으려면:

```bash
cd site/barobaegwan/tools
python3 cases_crawl.py     # RSS + 포스트에서 원본 내려받기 (raw/)
python3 cases_pick.py      # 필터·리사이즈 → assets/cases/ + cases.json
```

`cases_pick.py`는 얼굴 검출 모델(`yunet.onnx`)이 같은 폴더에 있어야 합니다.

## 배포

정적 파일이라 어디든 올릴 수 있습니다. 이 폴더 전체를 그대로 업로드하세요.

- **Cloudflare Pages / Netlify / Vercel**: 저장소 연결 후 빌드 명령 없이 루트를 `site/barobaegwan`으로 지정 (또는 `python3 build.py`를 빌드 명령으로 지정)
- **가비아·카페24 웹호스팅**: FTP로 `index.html`이 최상위에 오도록 업로드
- 배포 후 `https://도메인/sitemap.xml` 접속이 되는지 확인

## 도메인 확인 결과 (2026-12-16, WHOIS 직접 조회)

| 도메인 | 상태 |
|---|---|
| `barobaegwan.kr` | **등록 가능** (KRNIC: 등록되어 있지 않음) |
| `barobaegwan.com` | **등록 가능** (Verisign: No match) → 사용 확정 |
| `barobaegwan.co.kr` | **등록됨 (사용 불가)** — 2024-07-23 등록, 2027-07-23 만료, 가비아, 타인 소유 |
| `barobaegwan.net` / `.shop` | 등록 가능 (참고) |

## 배포 후 할 일

1. 네이버 서치어드바이저 · Google Search Console에 도메인 등록 후 `sitemap.xml` 제출, 소유 확인 코드를 `--gsc`·`--naver`로 넣어 재빌드
2. GA4 속성 생성 후 `--ga4`로 측정 ID 삽입, 전환 이벤트 `generate_lead` 확인
3. 네이버 플레이스(비즈니스) 등록과 사이트 주소 연결
4. 사업자 정보(상호·대표·사업자등록번호·주소) 푸터 반영
5. 접수 폼 서버 수신 연결 — 현재 `FORM_ENDPOINT`가 비어 있어 문자 앱 호출 + 복사 방식으로만 동작합니다.
   Formspree 등 수신 주소를 넣고 재빌드하면 서버 전송으로 바뀝니다(테스트 접수 1건으로 확인 필요).
6. 출장비·무료 범위와 당일 방문 가능 기준(지역·시간대)을 정해 문구에 반영

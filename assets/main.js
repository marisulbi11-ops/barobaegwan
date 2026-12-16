
(function () {
  var cfgEl = document.getElementById('site-config');
  var cfg = {};
  try { cfg = JSON.parse(cfgEl.textContent || '{}'); } catch (e) { cfg = {}; }

  // GA4 이벤트 (측정 ID가 설정된 경우에만 실제 전송)
  function track(name, params) {
    if (typeof window.gtag !== 'function') return;
    window.gtag('event', name, params || {});
  }

  // ── 첫 유입 UTM 보존 (sessionStorage) ──
  // 랜딩 URL의 utm_*를 세션 저장소에 보존해, 사이트 내에서 다른 페이지로
  // 이동한 뒤 전화·폼·복사 이벤트가 나가도 외부 유입 출처가 함께 전송되게 합니다.
  var UTM_KEYS = ['utm_source', 'utm_medium', 'utm_campaign', 'utm_content', 'utm_term'];
  var UTM_STORE = 'baro_utm';

  function readStoredUtm() {
    try {
      var v = sessionStorage.getItem(UTM_STORE);
      return v ? (JSON.parse(v) || {}) : {};
    } catch (e) { return {}; }
  }

  (function saveFirstTouchUtm() {
    var q, stored, changed = false, i, k, v;
    try {
      q = new URLSearchParams(location.search);
      stored = readStoredUtm();
      for (i = 0; i < UTM_KEYS.length; i++) {
        k = UTM_KEYS[i]; v = q.get(k);
        if (v && !stored[k]) { stored[k] = v; changed = true; }
      }
      if (changed) sessionStorage.setItem(UTM_STORE, JSON.stringify(stored));
    } catch (e) { /* 저장 불가 환경에서는 추적만 건너뜀 */ }
  })();

  function utmParams() {
    var stored = readStoredUtm(), out = {}, i, k;
    for (i = 0; i < UTM_KEYS.length; i++) {
      k = UTM_KEYS[i];
      if (stored[k]) out[k] = stored[k];
    }
    return out;
  }

  function withUtm(params) {
    var u = utmParams(), k;
    for (k in u) params[k] = u[k];
    return params;
  }

  // 접수 문자 본문에는 utm_*가 섞이지 않도록 URL에서 추적 파라미터를 제거
  function cleanPageUrl() {
    try {
      var u = new URL(location.href), i;
      for (i = 0; i < UTM_KEYS.length; i++) u.searchParams.delete(UTM_KEYS[i]);
      return u.toString();
    } catch (e) { return location.href; }
  }

  // ── 이벤트 구분 ──
  // contact_attempt: 전화 걸기·문자 앱 열기·접수 내용 복사처럼 "연락을 시도"한 행동.
  //   실제 문의 접수·유효 문의·견적·계약·수금이 아니므로 GA4 주요 이벤트로 쓰지 않습니다.
  // generate_lead: 서버 접수 endpoint가 접수를 확인(HTTP 2xx)한 경우에만 전송.
  //   문자 앱이 열리기만 한 경우에는 전송하지 않습니다.
  var attemptSeen = {};
  function trackContactAttempt(channel, extra) {
    var key = channel + '|' + location.pathname;
    if (attemptSeen[key]) return;
    attemptSeen[key] = 1;
    var p = withUtm({
      brand: 'barobaegwan', customer_type: 'new', lead_stage: 'contact_attempt',
      contact_channel: channel, page: location.pathname
    });
    if (extra) for (var k in extra) p[k] = extra[k];
    track('contact_attempt', p);
  }

  var leadSent = false;
  function trackLead(area, task, method) {
    if (leadSent) return;
    leadSent = true;
    track('generate_lead', withUtm({
      currency: 'KRW', value: 0, lead_source: 'website_form', lead_stage: 'inquiry_received',
      brand: 'barobaegwan', customer_type: 'new',
      form_id: 'reqForm', area: area || '', task: task || '', send_method: method
    }));
  }

  // 전화 걸기 버튼 클릭 추적 (연락 시도 — 통화 연결·문의 완료 아님)
  document.addEventListener('click', function (ev) {
    var a = ev.target && ev.target.closest ? ev.target.closest('a[href^="tel:"]') : null;
    if (a) trackContactAttempt('phone_tel', { link_text: (a.textContent || '').trim().slice(0, 40) });
  }, true);

  // 사진 상담(#apply) 버튼 클릭 추적
  document.addEventListener('click', function (ev) {
    var a = ev.target && ev.target.closest ? ev.target.closest('a[href$="#apply"]') : null;
    if (a) track('photo_click', withUtm({ page: location.pathname, link_text: (a.textContent || '').trim().slice(0, 40) }));
  }, true);

  var form = document.getElementById('reqForm');
  if (!form) return;

  var fArea = document.getElementById('fArea');
  var fDesc = document.getElementById('fDesc');
  var fPhone = document.getElementById('fPhone');
  var fAgree = document.getElementById('fAgree');
  var fType = document.getElementById('fType');
  var fFile = document.getElementById('fPhoto');
  var result = document.getElementById('formResult');
  var err = document.getElementById('formErr');
  var copyBtn = document.getElementById('copyBtn');
  var smsBtn = document.getElementById('smsBtn');
  var lastText = '';

  // 폼 입력 시작 추적 (세션당 첫 1회)
  var formStarted = false;
  form.addEventListener('focusin', function () {
    if (formStarted) return;
    formStarted = true;
    track('form_start', withUtm({ page: location.pathname }));
  });

  // 지역·작업 안내 링크에서 넘어온 값 채우기
  var q = new URLSearchParams(location.search);
  if (q.get('area') && fArea && !fArea.value) fArea.value = q.get('area');
  if (q.get('task') && fType) fType.value = q.get('task');

  function showErr(text) {
    if (!err) return;
    err.textContent = text || '';
    err.classList.toggle('show', !!text);
  }

  function sendText() {
    var p = (cfg.phone || '010-9802-7755').replace(/[^0-9]/g, '');
    if (!p) return false;
    location.href = 'sms:' + p + '?body=' + encodeURIComponent(lastText);
    return true;
  }

  form.addEventListener('submit', function (ev) {
    ev.preventDefault();
    var area = (fArea && fArea.value || '').trim();
    var desc = (fDesc && fDesc.value || '').trim();
    var phone = (fPhone && fPhone.value || '').trim();
    var task = (fType && fType.value || '').trim();

    if (!area || !desc || !phone) {
      showErr('지역, 증상, 연락처를 모두 입력해 주세요.');
      (!area ? fArea : !desc ? fDesc : fPhone).focus();
      return;
    }
    if (fAgree && !fAgree.checked) {
      showErr('개인정보 수집·이용에 동의해 주세요.');
      fAgree.focus();
      return;
    }
    showErr('');

    var photos = fFile && fFile.files ? fFile.files.length : 0;
    lastText = '[바로배관 견적 문의]'
      + '\n연락처: ' + phone
      + '\n지역: ' + area
      + '\n증상: ' + desc
      + (task ? '\n작업: ' + task : '')
      + (photos ? '\n사진: ' + photos + '장 (문자로 함께 보내주세요)' : '')
      + '\n접수 페이지: ' + cleanPageUrl();

    var payload = { area: area, task: task, desc: desc, phone: phone, page: location.href, at: new Date().toISOString() };

    if (cfg.endpoint) {
      fetch(cfg.endpoint, {
        method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(payload)
      }).then(function (r) {
        if (!r.ok) throw new Error('http ' + r.status);
        trackLead(area, task, 'endpoint');
        if (result) {
          result.textContent = '접수가 완료되었습니다. 담당 기사가 확인 후 연락드립니다.\n\n' + lastText;
          result.classList.add('show');
        }
      }).catch(function () {
        trackContactAttempt('sms_app_open', { area: area, task: task });
        if (result) {
          result.textContent = '전송이 지연되고 있습니다. 아래 내용을 복사해 문자로 보내주시면 바로 확인합니다.\n\n' + lastText;
          result.classList.add('show');
        }
        if (copyBtn) copyBtn.hidden = false;
      });
      return;
    }

    trackContactAttempt('sms_app_open', { area: area, task: task });
    if (result) {
      result.textContent = '문자 앱이 열리면 그대로 보내주세요. 열리지 않으면 아래 [접수 내용 복사] 후 010-9802-7755로 보내주시면 됩니다.\n\n' + lastText;
      result.classList.add('show');
    }
    if (copyBtn) copyBtn.hidden = false;
    sendText();
    if (result) result.scrollIntoView({ block: 'center', behavior: 'smooth' });
  });

  if (smsBtn) {
    smsBtn.addEventListener('click', function () {
      if (!lastText) { form.requestSubmit ? form.requestSubmit() : form.submit(); return; }
      trackContactAttempt('sms_app_open', { area: (fArea && fArea.value || '').trim(), task: (fType && fType.value || '').trim() });
      sendText();
    });
  }

  if (copyBtn) {
    copyBtn.addEventListener('click', function () {
      var text = lastText || (result ? result.textContent : '');
      if (!text) return;
      function done() {
        copyBtn.textContent = '복사되었습니다 ✓';
        setTimeout(function () { copyBtn.textContent = '접수 내용 복사'; }, 2200);
        trackContactAttempt('copy_text');
      }
      if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(text).then(done, function () { legacyCopy(text, done); });
      } else {
        legacyCopy(text, done);
      }
    });
  }

  function legacyCopy(text, cb) {
    var ta = document.createElement('textarea');
    ta.value = text;
    ta.setAttribute('readonly', '');
    ta.style.position = 'fixed';
    ta.style.top = '-1000px';
    document.body.appendChild(ta);
    ta.select();
    try { document.execCommand('copy'); cb(); } catch (e) { /* noop */ }
    document.body.removeChild(ta);
  }

  if (fFile) {
    fFile.addEventListener('change', function () {
      var hint = document.getElementById('photoHint');
      if (hint) hint.textContent = fFile.files.length ? fFile.files.length + '장 선택됨' : '선택된 파일 없음';
    });
  }
})();

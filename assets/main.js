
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

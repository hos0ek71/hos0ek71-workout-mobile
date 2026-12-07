// This module is served only on the authenticated, review-enabled Workout page.
const web = window.workoutWeb;
const element = (tag, text) => {
  const node = document.createElement(tag);
  if (text != null) node.textContent = text;
  return node;
};

const toggle = element('button', '이 루틴 점검하기');
toggle.id = 'routineReviewToggle';
toggle.type = 'button';
toggle.hidden = true;
toggle.setAttribute('aria-controls', 'routineReview');
toggle.setAttribute('aria-expanded', 'false');
const panel = element('section');
panel.id = 'routineReview';
panel.hidden = true;
panel.setAttribute('aria-labelledby', 'routineReviewTitle');
panel.innerHTML = `
  <header class="row"><h3 id="routineReviewTitle"></h3>
    <button type="button" id="reviewClose">점검 닫기</button></header>
  <form id="reviewForm"><fieldset id="reviewProfile">
    <div class="review-goals"><label>운동 목표
      <select id="reviewGoal" aria-label="운동 목표" required><option value="">선택하세요</option>
        <option value="strength">근력 향상</option><option value="hypertrophy">근육 발달</option>
        <option value="maintenance">현재 수준 유지</option></select></label>
      <label>우선 부위<select id="reviewPriority" aria-label="우선 부위"><option value="balanced">전체 균형</option>
        <option value="chest">가슴</option><option value="shoulders">어깨</option><option value="back">등</option>
        <option value="legs">하체</option><option value="arms">팔</option><option value="core">코어</option>
      </select></label></div>
    <details><summary>주간 루틴 계획 (선택)</summary>
      <p class="muted">각 루틴을 일주일에 몇 번 계획하는지 선택하세요. 계획을 모르면 비워 두세요.</p>
      <div class="review-goals" id="reviewWeek"></div></details>
    <button type="submit" class="primary">분석하기</button>
  </fieldset></form>
  <section id="reviewReport" hidden>
    <div id="reviewFindings"></div><div id="reviewCandidates"></div>
    <div class="review-actions">
      <button type="button" class="primary" id="reviewPreview">선택한 변경 미리보기</button>
      <button type="button" id="reviewRestart">조건 다시 선택</button></div>
  </section>
  <section id="reviewFinal" aria-label="선택한 변경 확인" hidden>
    <h4>선택한 변경 확인</h4><ul id="reviewChanges"></ul>
    <details id="reviewWarningDetails" hidden><summary id="reviewWarningLabel"></summary>
      <ul class="warning" id="reviewWarnings"></ul></details>
    <div class="review-actions"><button type="button" class="primary" id="reviewApply">이 변경 적용</button>
      <button type="button" id="reviewEdit">선택 다시 하기</button></div>
  </section>
  <p role="status" id="routineReviewStatus"></p>
  <button type="button" id="reviewReload" hidden>최신 루틴 다시 조회</button>`;
document.getElementById('routineTitle').closest('.row').after(toggle, panel);
const byId = id => document.getElementById(id);
const form = byId('reviewForm'), report = byId('reviewReport'), final = byId('reviewFinal');
const status = byId('routineReviewStatus');
let context = null, active = false, pending = null;
let analysis = null, selectionRevision = 0, token = null;
// If the connection breaks, resend exactly the previous operation and revision.
let retry = null;

function say(message) { status.textContent = message; }
function list(texts) {
  const ul = element('ul');
  ul.append(...texts.map(text => element('li', text)));
  return ul;
}
function selected() {
  return [...byId('reviewCandidates').querySelectorAll('input:checked')].map(input => input.value);
}
function updateControls() {
  const busy = Boolean(pending);
  byId('reviewProfile').disabled = busy;
  byId('reviewClose').disabled = busy || Boolean(token || retry);
  byId('reviewRestart').disabled = busy || Boolean(retry);
  byId('reviewPreview').disabled = busy || !selected().length;
  byId('reviewCandidates').querySelectorAll('input').forEach(input => {
    input.disabled = busy || Boolean(token || retry);
  });
  byId('reviewEdit').disabled = busy || retry === 'confirm';
  byId('reviewApply').disabled = busy || retry === 'cancel';
  byId('reviewReload').disabled = busy;
}
function clearReport() {
  analysis = null;
  selectionRevision = 0;
  token = null;
  retry = null;
  report.hidden = final.hidden = byId('reviewReload').hidden = true;
  form.hidden = false;
  for (const id of ['reviewFindings', 'reviewCandidates', 'reviewChanges', 'reviewWarnings']) {
    byId(id).replaceChildren();
  }
}
function resetView() {
  pending?.controller.abort();
  pending = null;
  panel.hidden = true;
  toggle.setAttribute('aria-expanded', 'false');
  clearReport();
  form.reset();
  byId('routineReviewTitle').textContent = '';
  byId('reviewWeek').replaceChildren();
  say('');
  updateControls();
}
function changeContext(next) {
  // The editor refreshes its plan while finishing our own confirm request.
  const applying = ['confirm', 'reload', 'cancel'].includes(pending?.action) &&
    next && context && next.routine === context.routine && next.date === context.date;
  if (!applying && (!next || next.plan !== context?.plan || next.date !== context?.date)) resetView();
  context = next;
  toggle.hidden = !active || !context || (Array.isArray(web.reviewProfiles) &&
    !web.reviewProfiles.some(profile => profile.routine === context.routine));
}
web.onReviewContext = changeContext;
web.addSessionListener(signedIn => {
  active = signedIn;
  resetView();
  changeContext(active ? web.agentWorkout?.reviewContext() : null);
});

function open() {
  if (toggle.hidden || !context || !panel.hidden) return;
  byId('routineReviewTitle').textContent = context.routine + ' 루틴 점검';
  const options = context.routines.map(routine => {
    const label = element('label', routine.label);
    const count = element('select');
    count.dataset.routine = routine.id;
    count.setAttribute('aria-label', routine.label + ' 주간 계획 횟수');
    for (let n = 0; n <= 7; n++) count.add(new Option(n === 0 ? '미지정' : n + '회', String(n)));
    label.append(count);
    return label;
  });
  byId('reviewWeek').replaceChildren(...options);
  if (Array.isArray(web.reviewProfiles)) {
    const profiles = web.reviewProfiles.filter(p => p.routine === context.routine);
    const goal = byId('reviewGoal');
    for (const option of goal.options) option.disabled = !profiles.some(p => p.goal === option.value);
    const useProfile = () => {
      const profile = profiles.find(p => p.goal === goal.value);
      if (!profile) return;
      byId('reviewPriority').value = profile.priority;
      byId('reviewPriority').disabled = true;
      for (const select of byId('reviewWeek').querySelectorAll('select')) {
        select.value = String(profile.weekly_plan.filter(id => id === select.dataset.routine).length);
        select.disabled = true;
      }
    };
    goal.value = profiles[0].goal;
    goal.onchange = useProfile;
    useProfile();
  }
  panel.hidden = false;
  toggle.setAttribute('aria-expanded', 'true');
  byId('reviewGoal').focus();
}
toggle.onclick = () => {
  if (panel.hidden) open();
  else if (!byId('reviewClose').disabled) byId('reviewClose').click();
};
byId('reviewClose').onclick = () => { resetView(); toggle.focus(); };
byId('reviewRestart').onclick = () => { clearReport(); say(''); byId('reviewGoal').focus(); };

function start(action) {
  if (!active || !context || panel.hidden || pending) return null;
  pending = {action, epoch: web.sessionEpoch(), controller: new AbortController()};
  updateControls();
  return pending;
}
const current = request => request === pending && request.epoch === web.sessionEpoch();
function finish(request) {
  if (current(request)) { pending = null; updateControls(); }
}

class ReviewError extends Error {
  constructor(code, httpStatus) { super(code); this.status = httpStatus; }
}
async function post(path, body, request) {
  const bearer = await web.token();
  if (!current(request)) throw Error('context changed');
  if (!bearer) { web.unauthorized(); throw Error('signed out'); }
  const response = await fetch(path, {method: 'POST', cache: 'no-store', signal: request.controller.signal,
    headers: {'Content-Type': 'application/json', Authorization: 'Bearer ' + bearer},
    body: JSON.stringify(body)});
  if (!current(request)) throw Error('context changed');
  if (response.status === 401) { web.unauthorized(); throw Error('signed out'); }
  const data = await response.json();
  if (!current(request)) throw Error('context changed');
  if (data?.schema_version !== 1) throw Error('invalid response');
  if (!response.ok || data.state === 'error') throw new ReviewError(data.error, response.status);
  return data;
}
function failure(error, action) {
  if (error instanceof ReviewError) {
    if ([404, 409, 410].includes(error.status)) {
      clearReport();
      say('점검이 만료되었거나 루틴 또는 기록이 바뀌었습니다. 다시 분석해 주세요.');
      return;
    }
    if (error.status === 400 || error.status === 422) {
      retry = null;
      say(action === 'preview' ? '함께 적용할 수 없는 선택입니다. 변경안을 다시 골라 주세요.' :
        '입력한 목표와 주간 계획을 확인해 주세요.');
      return;
    }
  }
  if (action !== 'analyze') retry = action;
  const hints = {analyze: '분석 결과를 받지 못했습니다. 다시 분석해 주세요.',
    preview: '미리보기 결과를 받지 못했습니다. 같은 선택으로 다시 시도해 주세요.',
    cancel: '취소 결과를 받지 못했습니다. 선택 다시 하기를 눌러 확인해 주세요.',
    confirm: '적용 결과를 받지 못했습니다. 같은 변경으로 다시 시도해 주세요.'};
  say(hints[action]);
}
function itemSection(parent, heading, texts) {
  if (texts.length) parent.append(element('h4', heading), list(texts));
}
function displayValue(kind, value) {
  if (kind === 'reps') return value.join('~') + '회';
  return String(value) + ({sets: '세트', rest_seconds: '초', position: '번째'}[kind] || '');
}
function recommendation(data) {
  if (!Object.hasOwn(data, 'recommendation') && data.source === 'local') {
    return {label: '서버 분석', selectable: true};
  }
  const detail = data.recommendation;
  const labels = {gemma_mock: 'Gemma 모의 추천', gemma_live: 'Gemma 실제 추천',
    python: 'Python 추천', none: '서버 분석'};
  if (!detail || !Object.hasOwn(labels, detail.source)) throw Error('invalid recommendation source');
  const model = ['gemma_mock', 'gemma_live'].includes(detail.source);
  const states = {recommended: '', no_change: '이번 점검에서 변경을 제안하지 않았습니다.',
    insufficient_data: '비교할 기록이 부족해 변경 판단을 보류했습니다.',
    analysis_only: '추천을 끄고 여섯 항목만 분석했습니다.',
    model_error: '모델에서 추천을 받지 못했습니다.', validation_error: '추천 응답을 검증할 수 없습니다.'};
  if (data.source !== (model ? 'model' : 'local') || !Object.hasOwn(states, detail.status) ||
      (detail.source === 'none') !== (detail.status === 'analysis_only') ||
      (!model && ['model_error', 'validation_error'].includes(detail.status))) throw Error('invalid recommendation state');
  const reasons = {model_timeout: '추천 생성 시간이 초과되었습니다.', model_quota: '모델 사용 한도에 도달했습니다.',
    model_rate_limited: '요청이 많아 추천을 받지 못했습니다.', model_truncated: '모델 응답이 중간에 끊겼습니다.',
    invalid_evidence: '추천의 기록 또는 연구 근거를 확인할 수 없습니다.',
    invalid_change: '제안한 변경이 적용 조건을 충족하지 않습니다.', invalid_dependency: '제안한 변경이 적용 조건을 충족하지 않습니다.'};
  return {label: labels[detail.source], selectable: detail.status === 'recommended',
    message: Object.hasOwn(reasons, detail.error_code) ? reasons[detail.error_code] : states[detail.status]};
}
function paperLink(card) {
  let url;
  try { url = new URL(card.url); } catch { return element('span', card.title); }
  if (url.protocol !== 'https:' || url.username || url.password || url.port ||
      !['doi.org', 'pubmed.ncbi.nlm.nih.gov', 'acsm.org'].includes(url.hostname)) return element('span', card.title);
  const link = element('a', card.title);
  link.href = url.href;
  link.target = '_blank';
  link.rel = 'noopener noreferrer';
  return link;
}
function showReport(data) {
  if (!data.analysis_id || !Number.isInteger(data.selection_revision) ||
      !Array.isArray(data.axes) || !Array.isArray(data.candidates)) throw Error('invalid report');
  const recommendationInfo = recommendation(data);
  const candidates = recommendationInfo.selectable ? data.candidates : [];
  analysis = data;
  selectionRevision = data.selection_revision;
  const findings = byId('reviewFindings');
  findings.replaceChildren();
  findings.append(element('h4', '점검 결과'), element('small', recommendationInfo.label + ' · 루틴 버전 ' + data.base_version));
  const choiceLabel = (id, value) => [...byId(id).options].find(o => o.value === (value ?? byId(id).value))?.textContent;
  findings.append(element('p', '운동 목표 · ' + choiceLabel('reviewGoal', data.goal) +
    ' / 우선 부위 · ' + choiceLabel('reviewPriority', data.priority)));
  if (recommendationInfo.message) findings.append(element('p', recommendationInfo.message));
  const evidence = new Map();
  const papers = new Map((data.science_evidence || []).map(card => [card.evidence_id, card]));
  for (const axis of data.axes) {
    const details = element('details');
    details.append(element('summary', axis.title), element('p', axis.summary));
    const entries = axis.evidence || [];
    for (const item of entries) evidence.set(item.id, item.text);
    if (entries.length) details.append(list(entries.map(item => item.text)));
    findings.append(details);
  }
  for (const [section, legacy, heading] of [['keep', 'keep', '유지할 점'], ['directions', 'advice', '개선 방향'],
                                           ['defer', 'uncertain', '판단을 보류한 점']]) {
    const entries = data.findings?.[section] || [];
    const notes = (data[legacy] || []).filter(line => !entries.some(row => row.reason === line));
    itemSection(findings, heading, [...notes, ...entries.map(row => [row.reason, row.uncertainty,
      ...(row.evidence_ids || []).map(id => evidence.get(id)),
      ...(row.science_ids || []).map(id => papers.get(id)?.title)].filter(Boolean).join(' · '))]);
  }
  if (papers.size) {
    const details = element('details');
    details.append(element('summary', '운동과학 근거'));
    for (const card of papers.values()) {
      details.append(paperLink(card), element('p', card.finding), element('p', card.limitations));
    }
    findings.append(details);
  }
  const choices = byId('reviewCandidates');
  choices.replaceChildren(element('h4', '적용할 변경 선택'));
  const options = element('div');
  options.className = 'review-options';
  const names = new Map(candidates.map(c => [c.id, c.exercise]));
  for (const candidate of candidates) {
    const label = element('label');
    label.className = 'review-choice';
    const check = element('input');
    check.type = 'checkbox';
    check.value = candidate.id;
    check.onchange = updateControls;
    const kind = {sets: '세트 수', reps: '반복 범위', rest_seconds: '계획 휴식', position: '종목 순서'}[candidate.kind];
    const wording = candidate.exercise + ' · ' + kind + ' ' + displayValue(candidate.kind, candidate.before) +
      ' → ' + displayValue(candidate.kind, candidate.after);
    const description = element('span', wording);
    if (Number.isInteger(candidate.priority)) description.append(element('small', '추천 순위 · ' + candidate.priority));
    description.append(element('small', candidate.reason));
    if (candidate.uncertainty) description.append(element('small', candidate.uncertainty));
    for (const warning of candidate.validation?.warnings || []) {
      description.append(element('small', '검토 시 주의 · ' + warning));
    }
    const citations = (candidate.evidence_ids || []).map(id => evidence.get(id)).filter(Boolean);
    if (citations.length) description.append(element('small', citations.join(' · ')));
    for (const id of candidate.validation?.server_evidence_ids || []) {
      if (evidence.has(id)) description.append(element('small', '서버가 대조한 기록 · ' + evidence.get(id)));
    }
    for (const id of candidate.science_ids || []) {
      const card = papers.get(id);
      if (card) description.append(paperLink(card));
    }
    if (candidate.requires?.length) {
      description.append(element('small', '함께 선택할 변경 · ' + candidate.requires.map(id => names.get(id)).join(', ')));
    }
    label.append(check, description);
    options.append(label);
  }
  if (options.childElementCount) choices.append(options);
  else choices.append(element('p', '현재 적용할 변경 제안이 없습니다.'));
  form.hidden = true;
  report.hidden = false;
  byId('reviewPreview').hidden = !candidates.length;
  say('');
}
form.onsubmit = async event => {
  event.preventDefault();
  const weeklyPlan = [];
  for (const select of byId('reviewWeek').querySelectorAll('select')) {
    for (let i = 0; i < Number(select.value); i++) weeklyPlan.push(select.dataset.routine);
  }
  if (weeklyPlan.length > 7) { say('주간 루틴 계획을 7회 이내로 선택해 주세요.'); return; }
  const request = start('analyze');
  if (!request) return;
  say('루틴과 확정 기록을 분석하는 중…');
  try {
    const data = await post('/api/routine-review/analyze', {routine: context.routine,
      profile: {goal: byId('reviewGoal').value, priority: byId('reviewPriority').value, weekly_plan: weeklyPlan}}, request);
    showReport(data);
  } catch (error) {
    if (current(request)) failure(error, 'analyze');
  } finally { finish(request); }
};

byId('reviewPreview').onclick = async () => {
  if (!analysis || !selected().length) return;
  const request = start('preview');
  if (!request) return;
  say('선택한 변경을 확인하는 중…');
  try {
    const data = await post('/api/routine-review/preview', {
      analysis_id: analysis.analysis_id, selected_ids: selected(), selection_revision: selectionRevision,
    }, request);
    if (!Number.isInteger(data.selection_revision)) throw Error('invalid revision');
    if (data.state === 'unchanged') {
      clearReport();
      say('선택한 내용은 이미 현재 루틴과 같습니다.');
    } else {
      if (data.state !== 'awaiting_approval' || !/^[a-f0-9]{32}$/.test(data.result?.token) ||
          !Array.isArray(data.result.lines)) throw Error('invalid preview');
      token = data.result.token;
      selectionRevision = data.selection_revision;
      retry = null;
      byId('reviewChanges').replaceChildren(...data.result.lines.map(line => element('li', line)));
      const warnings = data.result.warnings || [];
      const details = byId('reviewWarningDetails');
      details.hidden = warnings.length === 0;
      details.open = false;
      byId('reviewWarningLabel').textContent = `확인할 사항 ${warnings.length}개`;
      byId('reviewWarnings').replaceChildren(...warnings.map(line => element('li', line)));
      report.hidden = true;
      final.hidden = false;
      say('아직 적용되지 않았습니다.');
    }
  } catch (error) {
    if (current(request)) failure(error, 'preview');
  } finally { finish(request); }
};
function done(message, refreshFailed = false) {
  clearReport();
  form.hidden = true;
  say(message);
  byId('reviewReload').hidden = !refreshFailed;
}
byId('reviewEdit').onclick = async () => {
  if (!analysis || !token) return;
  const request = start('cancel');
  if (!request) return;
  try {
    const data = await post('/api/routine-review/cancel', {
      analysis_id: analysis.analysis_id, selection_revision: selectionRevision,
    }, request);
    if (data.state === 'applied') {
      const result = await web.agentWorkout.syncRoutine(null, () => current(request));
      if (current(request)) done('이미 적용된 변경입니다.', result.refreshFailed || result.editor);
    } else {
      if (data.state !== 'cancelled' || !Number.isInteger(data.selection_revision)) throw Error('invalid revision');
      token = retry = null;
      selectionRevision = data.selection_revision;
      final.hidden = true;
      report.hidden = false;
      say('미리보기를 취소했습니다. 적용할 변경을 다시 선택하세요.');
    }
  } catch (error) {
    if (current(request)) failure(error, 'cancel');
  } finally { finish(request); }
};
byId('reviewApply').onclick = async () => {
  if (!token) return;
  const request = start('confirm');
  if (!request) return;
  say('임시 기록을 저장하고 변경을 적용하는 중…');
  try {
    const outcome = await web.agentWorkout.syncRoutine(
      () => post('/api/agent/confirm', {proposal_token: token}, request), () => current(request));
    if (!current(request)) return;
    if (outcome.editor === 'draft_failed') say('임시 기록을 저장하지 못했습니다. 운동 화면에서 저장을 다시 시도해 주세요.');
    else if (outcome.editor === 'busy') say('운동 기록 처리가 끝난 뒤 다시 적용해 주세요.');
    else if (outcome.reply?.state === 'applied') {
      done(outcome.refreshFailed ? '변경을 적용했습니다. 최신 루틴을 다시 조회해 주세요.' :
        '선택한 변경을 적용했습니다.', outcome.refreshFailed);
    } else throw Error('invalid confirmation');
  } catch (error) {
    if (current(request)) failure(error, 'confirm');
  } finally { finish(request); }
};
byId('reviewReload').onclick = async () => {
  const request = start('reload');
  if (!request) return;
  try {
    const result = await web.agentWorkout.syncRoutine(null, () => current(request));
    if (current(request)) done(result.refreshFailed || result.editor ? '최신 루틴을 불러오지 못했습니다.' :
      '최신 루틴을 표시했습니다.', result.refreshFailed || result.editor);
  } finally { finish(request); }
};

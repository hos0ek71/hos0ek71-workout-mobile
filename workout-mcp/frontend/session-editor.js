// Included only by the authenticated browser shell, never in the MCP widget.
async function openSessionEditor(routine) {
  const root=make('section'), notice=make('p','','muted'), body=make('fieldset');
  root.id='sessionEditor';
  $('selector').hidden=true;
  $('selector').after(root);
  root.append(make('h2',routine.label),notice,body);
  const current=()=>root.isConnected;
  const uid=()=>crypto.randomUUID();
  const api=(action,data={})=>call('workout_session',{action,...data},current);
  const local=t=>t?new Date(t).toLocaleTimeString('ko-KR',{timeZone:'Asia/Seoul',hour:'2-digit',minute:'2-digit'}):'시각 미상';
  let s,plan,version,targets=[],available=[],pending=null;
  let dirty=()=>false, flush=async()=>false;
  const warn=e=>{if(current()&&dirty()){e.preventDefault();e.returnValue=true}};
  window.addEventListener('beforeunload',warn);
  function leave(){window.removeEventListener('beforeunload',warn);root.remove()}
  const ids=()=>({id:s.id,revision:s.revision,draft_revision:s.draft_revision});
  async function run(fn){
    if(body.disabled || !current())return;
    body.disabled=true;notice.textContent='';
    try{await fn()}catch(e){notice.textContent=e.message}finally{body.disabled=false}
  }
  function button(label,fn,cls){
    const b=make('button',label,cls);
    b.type='button';b.onclick=()=>run(fn);
    return b;
  }
  function input(type,label){
    const e=make('input');e.type=type;e.setAttribute('aria-label',label);return e;
  }
  function picker(label,options){
    const e=make('select');e.setAttribute('aria-label',label);
    for(const [value,text] of options)e.add(new Option(text,value));
    return e;
  }
  function home(message){
    leave();$('selector').hidden=false;
    void refreshChoices().then(ok=>{if(ok && message)status(message)});
  }
  async function menu(){
    const list=await api('list');
    version=list.version;
    available=list.sessions.filter(x=>x.routine===routine.id);
    const startKey=uid(),pastKey=uid();
    let attempted=false;
    dirty=()=>false;flush=async()=>false;
    body.replaceChildren();
    if(!routine.recovery)body.append(button('운동 시작',async()=>{const delayed=attempted;attempted=true;await enter(await api('start',{routine:routine.id,start_key:startKey,delayed}))},'primary wide'),
      make('p','운동일과 시작 시각은 자동으로 기록됩니다.','muted'));
    for(const row of available){
      body.append(button('이어하기 · '+(row.day||'날짜 미정')+' · '+local(row.started_at)+' · 초안 '+row.items.length+'개',()=>enter(row),'wide'));
    }
    if(!routine.recovery)body.append(button('과거 운동 입력',async()=>enter(await api('start',{routine:routine.id,mode:'retrospective',start_key:pastKey})),'wide'),
      button('기존 날짜별 기록 열기',()=>{leave();return select(routine.id)}));body.append(
      button('루틴 선택',()=>home()));
  }
  async function enter(row){
    s=row; pending=null;
    if(s.version!==version){draw();return}
    plan=await call('get_routine',{routine:routine.id},current);
    targets=s.day && s.mode==='live' && s.version===version?(await api('targets',{routine:s.routine,day:s.day})).targets:[];
    draw();
  }
  function draw(index=0,equipment=''){
    dirty=()=>false;flush=async()=>false;
    async function transition(fn){
      if(await flush()){draw(index);notice.textContent='입력 내용을 초안에 추가했습니다. 선택을 확인하세요.';return}
      await fn();
    }
    const live=s.mode==='live', recover=s.version!==version;
    body.replaceChildren(make('p',(s.day||'날짜 미정')+' · '+(live?local(s.started_at)+' 시작':'과거 운동'),'badge'));
    if(!live){
      const day=input('date','운동일');day.value=s.day||'';
      const choices=[];
      for(const x of s.items.filter(x=>x.at)){
        const box=input('checkbox',x.name+' 시각 미상으로 변경'),label=make('label');
        choices.push([x.id,box]);
        label.append(box,x.name+' '+x.at+' · 시각 미상으로 변경');body.append(label);
      }
      body.append(day,button('운동일 확인',async()=>{
        if(await flush()){draw(index);notice.textContent='추가된 초안의 시각을 확인한 후 운동일을 선택하세요.';return}
        const unknown=choices.filter(v=>v[1].checked).map(v=>v[0]);
        if(choices.length&&!confirm('선택한 시각은 지우고 나머지 시각은 새 운동일에 유지할까요?'))return;
        s=await api('date',{...ids(),day:day.value,reconfirm:true,unknown});draw(index);
      }));
    }
    const selected=[];
    if(recover)body.append(make('p','루틴이 변경되었습니다. 원래 운동에 남은 초안을 확인하세요.'));
    for(const x of s.items){
      const label=make('label'),check=input('checkbox',x.name);check.checked=true;
      label.append(check, x.name+' · '+formatSets(x.record)+' · '+local(x.performed_at));
      selected.push([x.id,check]);
      const card=make('section',undefined,'card');card.append(label);body.append(card);
      if(live && !recover && !x.receipts?.['0']){
        const key=uid();
        card.append(button('지금 완료',()=>transition(()=>complete(x.id,key,false))));
      }
    }
    if(s.items.length){
      body.append(button(recover?'원래 운동에 저장 미리보기':'저장 미리보기',()=>transition(async()=>{
        const p=await api('preview',{...ids(),recover,selected:selected.filter(v=>v[1].checked).map(v=>v[0])});
        body.replaceChildren(make('h2',p.day+' · 저장 확인'));
        for(const x of p.preview)body.append(make('p',x.name+' · '+formatSets(x.record)+' · '+local(x.performed_at)));
        body.append(button('확정 저장',async()=>{
          await api('commit',{token:p.token});
          await enter(await api('resume',{id:s.id}));notice.textContent='저장했습니다.';
        },'primary wide'),button('돌아가기',()=>draw(index)));
      }),'primary wide'));
      if(recover)for(const target of available.filter(x=>x.version===version&&x.mode===s.mode&&x.day===s.day)){
        const key=uid();
        body.append(button(local(target.started_at)+' 운동으로 이동',async()=>{
          if(!confirm('선택한 초안을 현재 루틴으로 옮길까요?'))return;
          s=await api('move',{...ids(),selected:selected.filter(v=>v[1].checked).map(v=>v[0]),target:target.id,
            target_revision:target.draft_revision,consent:true,key});draw(index);
        }));
      }
    }
    if(!recover)editor(index,live,equipment);
    if(!s.items.length){
      const close=s.revision>0;
      let attempted=false;
      body.append(button('운동 끝내기',()=>transition(async()=>{
        const delayed=attempted;attempted=true;await api('close',{...ids(),delayed});home('운동을 마쳤습니다.');
      }),'wide'));
      if(!close||!live)body.append(button('빈 운동 취소',()=>transition(async()=>{await api('cancel',ids());home()})));
    }
    body.append(button('운동 목록',async()=>{await flush();await menu()}));
  }
  async function complete(record,key,delayed){
    const data={...ids(),record,key};
    pending=async()=>{await api('complete',{...data,delayed:true});await enter(await api('resume',{id:s.id}))};
    try{await api('complete',{...data,delayed});await enter(await api('resume',{id:s.id}))}
    catch(e){body.replaceChildren(button('완료 요청 다시 확인',pending),button('다시 열기',menu));throw e}
  }
  function editor(index,live,equipment){
    const card=make('section',undefined,'card'), ex=plan.exercises[index];
    const names=picker('종목',plan.exercises.map((x,i)=>[i,x.name]));
    names.value=String(index);names.onchange=()=>run(async()=>{
      const next=Number(names.value);names.value=String(index);
      await flush();draw(next);
    });
    card.append(names,make('p',ex.count+'세트 × '+ex.low+'~'+ex.high+'회 · 휴식 '+ex.rest+'초','muted'));
    const opt=picker('기구',(ex.equipment_options||[]).map(o=>[o.id,o.label]));
    if(equipment)opt.value=equipment;
    const original=opt.value;
    if(opt.length)card.append(opt);
    const target=make('p','','muted');
    function renderTarget(){
      const goals=targets.find(t=>t.name===ex.name && (t.equipment_id||'')===opt.value)?.sets||[];
      target.textContent=goals.some(g=>g.reps)?'오늘 목표 · '+goals.map(g=>g.weight+(g.unit||'')+' × '+g.reps).join(' / '):'';
    }
    renderTarget();opt.onchange=()=>run(async()=>{
      const next=opt.value;opt.value=original;
      await flush();draw(index,next);
    });
    const units=picker('단위',[['','단위 미지정'],['kg','kg'],['lb','lb']]);
    card.append(target,units);
    const list=make('div'),sets=[];
    function addSet(){
      if(sets.length>=20)return;
      const n=sets.length+1,w=input('text','중량 '+n),r=input('text','반복 '+n);
      w.inputMode='decimal';r.inputMode='numeric';w.placeholder='중량';r.placeholder='반복';
      const line=make('div',undefined,'set');
      line.append(make('b',n),w,r,button('삭제',()=>{if(sets.length>1&&n===sets.length){sets.pop();line.remove()}}));
      list.append(line);sets.push([w,r]);
    }
    addSet();card.append(list,button('＋ 세트 추가',addSet));
    const at=input('time','실제 운동 시각 (선택)');
    if(!live && s.day)card.append(make('p','실제 시각 (선택)'),at);
    if(!live && !s.day)card.append(make('p','운동일을 선택하면 실제 시각도 입력할 수 있습니다.','muted'));
    const key=uid();
    dirty=()=>!!at.value||sets.some(([w,r])=>w.value||r.value);
    flush=async()=>{
      if(!dirty())return false;
      await persist();return true;
    };
    async function persist(){
      const row={name:ex.name,sets:sets.map(([w,r])=>({weight:w.value,reps:r.value,unit:units.value}))};
      if(at.value)row.at=at.value;
      if(opt.value)Object.assign(row,{slot_id:ex.slot_id,equipment_id:opt.value});
      s=await api('edit',{...ids(),items:[...s.items,row],key});
      dirty=()=>false;
    }
    async function save(done){
      await persist();
      if(done&&live)await complete(s.items.at(-1).id,uid(),false);
      else draw(index,opt.value);
    }
    const chart=make('div');
    card.append(button('종목 완료',()=>save(true),'primary wide'),button('초안에 추가',()=>save(false)),
      button('운동 이력',async()=>{
        const h=await api('history',{name:ex.name});
        notice.textContent='운동일 '+h.days+'일 · '+h.sessions+'회 · '+h.sets+'세트 · '+h.reps+'회 · '+(h.latest?'최근 '+h.latest.total+'회':'최근 순서 미상')+
          (h.daily.length?' · 일별 최고 '+h.daily.join(' / '):'');
        const lookup=opt.value?{slot_id:ex.slot_id,equipment_id:opt.value}:{exercise:ex.name};
        const report=await call('get_progress',lookup,current);
        renderProgressDetail(chart,report.exercise);
      }),chart);
    body.append(card);
  }
  await run(menu);
  if(!body.childElementCount)body.append(button('루틴 선택',()=>home()));
}

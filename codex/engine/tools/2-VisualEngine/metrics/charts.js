// Adapted from VLLabel web/evaluation.js and web/library.js for local reports.
 const esc=x=>String(x).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]))
 window.evaluationDial=(score,label)=>{
   const fraction=Math.min(1,Math.max(0,score))
   const count=60
   const segments=Array.from({length:count},(_,i)=>{
    const angle=-135+(i+.5)*270/count
    const fill=i<Math.round(fraction*count)?'var(--series)':'var(--chart-grid)'
    return '<rect x="58.8" y="8.5" width="2.4" height="7" rx=".45" transform="rotate('+angle+' 60 60)" fill="'+fill+'"/>'
   }).join('')
   return '<div class="evDial"><svg viewBox="0 0 120 101" aria-hidden="true" opacity=".86">'+segments+'</svg>'+
    '<div><b>'+(score>=0?score.toFixed(4):'—')+'</b>'+esc(label)+'</div></div>'
 }
function commonSnapshots(reports,ids,protocol){
 const grouped=new Map()
 for(const r of reports){
  if(r.sample||!r.snapshot||r.protocol!==protocol||!ids.includes(r.mid))continue
  const key=JSON.stringify([r.did,r.bid,r.total,r.snapshot])
  if(!grouped.has(key))grouped.set(key,new Map())
  const group=grouped.get(key)
  if(!group.has(r.mid)||group.get(r.mid).created<r.created)group.set(r.mid,r)
 }
 return [...grouped].filter(([,g])=>g.size===ids.length).map(([key,g])=>{
  const rows=ids.map(id=>g.get(id))
  return {key,rows,...rows[0]}
 })
}
function compareScores(sets,ids,layer,keys){
 return keys.map(key=>{
  const shared=sets.map(s=>s.rows.map(r=>r.metrics[layer][key])).filter(row=>row.every(v=>Number.isFinite(v)&&v>=0))
  const values=ids.map((_,i)=>shared.length?shared.reduce((sum,row)=>sum+row[i],0)/shared.length:null)
  return {key,values,count:shared.length}
 })
}
function compareVersions(page,models,reports){
 const colors=['var(--chart-sea)','var(--chart-mint)','#9475d8','#e59447','#d06690']
 const ids=[],names=new Map(),paint=new Map()
 for(const m of models){
  names.set(m.id,models.some(x=>x.id!==m.id&&x.version===m.version)?m.name+' '+m.version:m.version)
 }
 const eligible=models.filter(m=>reports.some(r=>r.mid===m.id))
 const protocols=[['open','开集'],['closed','闭集']]
 const optionsFor=key=>commonSnapshots(reports,ids,key)
 let protocol=reports[0]?.protocol||'closed',layer='B',baseline,selected=null
 function changeModels(){
  if(!ids.includes(baseline))baseline=ids[0]
  layer='B'
  if(!optionsFor(protocol).length)protocol=protocols.find(([key])=>optionsFor(key).length)?.[0]||'open'
  selected=null
  draw()
 }
 function add(id){
  if(ids.length>=5||ids.includes(id))return
  ids.push(id)
  paint.set(id,colors.find(c=>!ids.some(mid=>paint.get(mid)===c)))
 }
 function select(parent,label,entries,value,change){
  const picker=node(parent,'select')
  picker.setAttribute('aria-label',label)
  for(const [k,text,disabled] of entries){
   const opt=new Option(text,k);opt.disabled=!!disabled;picker.add(opt)
  }
  picker.value=value;picker.onchange=()=>change(picker.value)
  return picker
 }
 function chip(parent,id,suffix=''){
  const b=node(parent,'button',names.get(id)+suffix,'compareChip')
  b.style.setProperty('--series',paint.get(id))
  return b
 }
 function draw(){
  page.replaceChildren()
  const top=node(page,'div','','comparePanel')
  const head=node(top,'div','','row')
  node(head,'h1','模型对比')

  node(head,'small',ids.length+' / 5 个版本','push')
  const picks=node(top,'div','','row comparePicks')
  for(const id of ids){
   const b=chip(picks,id,'  ×')
   b.setAttribute('aria-label','移除对比版本 '+names.get(id))
   b.onclick=()=>{ids.splice(ids.indexOf(id),1);paint.delete(id);changeModels()}
  }
  if(ids.length<5&&ids.length<models.length){
   const entries=models.filter(m=>!ids.includes(m.id)).map(m=>{
    const unavailable=!eligible.includes(m)
    return [m.id,names.get(m.id)+(unavailable?' · 暂无可比成绩':''),unavailable]
   })
   const picker=select(picks,'添加对比版本',[['','＋ 选择模型',true],...entries],'',v=>{add(Number(v));changeModels()})
   picker.disabled=!entries.length
  }
  if(ids.length>1){
   const base=node(picks,'label','','row push')
   node(base,'small','基准版本')
   select(base,'基准版本',ids.map(id=>[id,names.get(id)]),baseline,v=>{baseline=Number(v);draw()})
  }
  if(ids.length<2){
   const empty=node(page,'div','','libEmpty comparePanel')

   node(empty,'h2',eligible.length<2?'可对比的版本不足 2 个':'再选择一个版本')
   node(empty,'p','选择 2～5 个模型版本，仅对比相同协议、相同测试快照的正式成绩。')
   if(eligible.length<2)node(empty,'small','请导入带测试快照和张数的正式报告。小样不参与对比。')
   for(const m of models){
    const line=node(empty,'div','','compareAvailability')
    node(line,'b',names.get(m.id))
    const available=protocols.filter(([k])=>reports.some(r=>r.mid===m.id&&r.protocol===k))
    node(line,'small',available.map(x=>x[1]).join(' · ')||'暂无可比成绩')
   }
   return
  }
  const panel=node(page,'div','','comparePanel')
  const controls=node(panel,'div','','row modelControls')
  for(const [key,label] of protocols){
   const n=optionsFor(key).length
   const button=node(controls,'button',label+' · '+n,key===protocol?'active':'')
   button.setAttribute('aria-pressed',String(key===protocol))
   button.onclick=()=>{if(protocol!==key){protocol=key;layer="B";selected=null;draw()}}
  }
  const toggle=node(controls,'div','','qSwitch push')
  for(const [key,label] of [['B','检测框'],['M','掩膜']]){
   if(key==='M'&&!reports.some(r=>r.hasMask&&r.protocol===protocol))continue
   const b=node(toggle,'button',label);b.setAttribute('aria-pressed',String(layer===key))
   b.onclick=()=>{layer=key;draw()}
  }
  const common=optionsFor(protocol)
  if(!common.length){
   const empty=node(panel,'div','','libEmpty')
   node(empty,'h2','当前协议没有共同测试集')
   node(empty,'p','请切换协议或调整模型版本。名称相同但图片、标注或划分不同的批次无法合并。')
   for(const id of ids){
    const line=node(empty,'div','','compareAvailability')
    node(line,'b',names.get(id))
    node(line,'small',reports.filter(x=>x.protocol===protocol&&x.mid===id).map(x=>x.batch+' · '+x.snapshot.slice(0,8)).join('、')||'无正式成绩')
   }
   return
  }
  const chosen=common.filter(s=>!selected||selected.has(s.key))
  const filter=node(panel,'details','','compareFilter')
  const summary=node(filter,'summary')
  node(summary,'b','共同测试集')
  node(summary,'span',chosen.length===common.length?'全部 '+common.length+' 个':chosen.length===1?chosen[0].batch:'已选 '+chosen.length+' / '+common.length+' 个')
  const options=node(filter,'div','','compareOptions')
  const checks=[]
  for(const s of common){
   const row=node(options,'label','','row')
   const c=node(row,'input');c.type='checkbox';c.checked=chosen.includes(s)
   checks.push([c,s.key])
   node(row,'span',s.dataset+' / '+s.batch)
   node(row,'small',fmt(s.total)+' 张 · '+s.snapshot.slice(0,8),'push')
  }
  const actions=node(options,'div','','row')
  node(actions,'button','全选').onclick=()=>{for(const [c] of checks)c.checked=true;apply.disabled=false}
  const apply=node(actions,'button','应用','primary push')
  for(const [c] of checks)c.onchange=()=>{apply.disabled=!checks.some(([c])=>c.checked)}
  apply.onclick=()=>{selected=new Set(checks.filter(([c])=>c.checked).map(([,k])=>k));draw()}
  filter.ontoggle=()=>{if(!filter.open){for(const [c,k] of checks)c.checked=!selected||selected.has(k);apply.disabled=false}}
  const keys=protocol==='open'?['AP','AP50','APr','APc','APf']:['P','R','mAP50','mAP50-95']
  const scores=compareScores(chosen,ids,layer,keys)
  const title=node(panel,'div','','stats-title')
  node(title,'h3','性能对比')
  node(title,'small',chosen.length+' 个共同测试集 · 等权平均')
  const legend=node(title,'div','','row push')
  for(const id of ids)node(legend,'span',names.get(id),'modelLegend').style.setProperty('--series',paint.get(id))
  const scroll=node(panel,'div','','compareScroll')
  const plot=node(scroll,'div','','evPlot modelPlot')
  plot.style.minWidth=keys.length*(ids.length*15+24)+'px'
  const fmtScore=v=>v===null?'—':v.toFixed(4)
  for(const n of [0,.25,.5,.75,1])node(plot,'span',String(n),'evTick').style.bottom=n*100+'%'
  for(const {key,values} of scores){
   const col=node(plot,'div','','evMetric')
   node(col,'span',key)
   values.forEach((v,i)=>{
    const bar=node(col,'div','','evColumn')
    const text=names.get(ids[i])+' '+fmtScore(v)
    bar.style.setProperty('--series',paint.get(ids[i]))
    bar.style.setProperty('--height',(v||0)*100+'%')
    bar.tabIndex=0;bar.setAttribute('role','img');bar.setAttribute('aria-label',key+' '+text)
    node(bar,'i').style.height='var(--height)';node(bar,'em',text)
   })
  }
  const detail=node(panel,'div','','stats-title')
  node(detail,'h3','指标明细')
  node(detail,'small','相对 '+names.get(baseline)+' 的差值（百分点）')
  function table(parent,data){
   const table=node(node(parent,'div','','modelHistory'),'table','','evMetricTable')
   const tr=node(node(table,'thead'),'tr')
   node(tr,'th','指标')
   for(const id of ids)node(tr,'th',names.get(id)+(id===baseline?' · 基准':''))
   const body=node(table,'tbody')
   for(const {key,values} of data){
    const row=node(body,'tr')
    node(row,'td',key)
    const ref=values[ids.indexOf(baseline)]
    values.forEach((v,i)=>{
     const cell=node(row,'td',fmtScore(v))
     if(ids[i]===baseline||v===null||ref===null)return
     const delta=Number(((v-ref)*100).toFixed(2))
     node(cell,'span',(delta>0?'+':'')+delta.toFixed(2),'compareDelta '+(delta>0?'gain':delta<0?'loss':''))
    })
   }
  }
  table(panel,scores)
  if(scores.some(s=>s.count<chosen.length))node(panel,'small','某版本缺失的指标在所有版本中同步剔除对应测试集。无共同有效值时显示 —。')
  const details=node(panel,'details','','modelRecords')
  node(details,'summary','各测试集详细成绩（'+chosen.length+'）')
  const sources=node(panel,'details','','modelRecords')
  node(sources,'summary','评测参数与来源')
  for(const set of chosen){
   const title=set.dataset+' / '+set.batch+' · '+fmt(set.total)+' 张 · '+set.snapshot.slice(0,8)
   node(details,'h4',title)
   table(details,compareScores([set],ids,layer,keys))
   node(sources,'h4',title)
   for(const r of set.rows){
    const line=node(sources,'div','','row compareSource')
    node(line,'b',names.get(r.mid))
    node(line,'small',[r.planName||r.source,r.encoder,r.server,r.created?new Date(r.created).toLocaleString('zh-CN'):''].filter(Boolean).join(' · '))
    node(line,'button','查看报告 ›','push active').onclick=()=>showReport(r)
   }
  }
 }
 const pairs=new Map()
 for(const r of reports){
  const key=JSON.stringify([r.protocol,r.did,r.bid,r.total,r.snapshot])
  if(!pairs.has(key))pairs.set(key,new Set())
  pairs.get(key).add(r.mid)
 }
 const pair=[...pairs.values()].find(group=>group.size>=2)
 for(const m of eligible.filter(m=>!pair||pair.has(m.id)).slice(0,2))add(m.id)
 changeModels()
}
function modelComparison(reports,protocol,layer){
 const all=reports.filter(x=>x.protocol===protocol).sort((a,b)=>b.created.localeCompare(a.created))
 const rows=all.some(x=>!x.sample)?all.filter(x=>!x.sample):all
 const latest=new Map()
 for(const row of rows){
  const key=JSON.stringify([row.did,row.bid])
  if(!latest.has(key))latest.set(key,row)
 }
 const sets=[...latest.values()]
 const keys=protocol==='open'?['AP','AP50','APr','APc','APf']:['P','R','mAP50','mAP50-95']
 const mean={}
 for(const key of keys){
  const scores=sets.map(x=>x.metrics[layer][key]).filter(v=>v>=0)
  mean[key]=scores.length?scores.reduce((a,b)=>a+b,0)/scores.length:-1
 }
 return {rows,sets,keys,mean}
}
function renderPerformance(area,reports,open){
 area.replaceChildren()
 let protocol=reports[0].protocol,layer='B',expanded=false
 const selected={}
 const heading=(parent,label)=>{
  const line=node(parent,'div','','stats-title')
  node(line,'h3',label)
  return line
 }
 const time=r=>r.created?new Date(r.created).toLocaleString('zh-CN'):''
 const value=v=>v<0?'—':v.toFixed(4)
 function draw(){
  if(!reports.some(r=>r.hasMask&&r.protocol===protocol))layer='B'
  const {rows,sets,keys,mean}=modelComparison(reports,protocol,layer)
  const r=selected[protocol]||sets[0]
  area.replaceChildren()
  const box=node(area,'div','','modelStats')
  const bar=node(box,'div','','row modelControls')
  for(const [key,label] of [['open','开集'],['closed','闭集']]){
   if(!reports.some(x=>x.protocol===key))continue
   const b=node(bar,'button',label,key===protocol?'active':'')
   b.setAttribute('aria-pressed',String(key===protocol))
   b.onclick=()=>{protocol=key;layer="B";draw()}
  }
  const toggle=node(bar,'div','','qSwitch push')
  for(const [key,label] of [['B','检测框'],['M','掩膜']]){
   if(key==='M'&&!reports.some(r=>r.hasMask&&r.protocol===protocol))continue
   const b=node(toggle,'button',label);b.setAttribute('aria-pressed',String(layer===key))
   b.onclick=()=>{layer=key;draw()}
  }
  const top=heading(box,'平均指标')
  node(top.querySelector('h3'),'small',sets.length+' 个测试集 · 等权平均').title='每个测试批次取最新一次成绩，缺失项不参与该指标的平均'
  if(r.sample)node(top,'span','小样预览 · 不计入正式成绩','modelSample')
  const dials=node(box,'div','','statNumbers '+(layer==='B'?'evBox':'evMask'))
  dials.style.setProperty('--columns',keys.length)
  dials.innerHTML=keys.map(k=>window.evaluationDial(mean[k],({P:'精确率 P',R:'召回率 R'})[k]||k)).join('')
  const controls=node(box,'div','','modelDataset')
  const label=node(controls,'label','关联测试集')
  label.htmlFor='modelSet'

  const picker=node(controls,'select')
  picker.id='modelSet'
  for(const item of sets){
   const title=item.dataset+' / '+item.batch
   const same=sets.some(x=>x!==item&&x.dataset===item.dataset&&x.batch===item.batch)
   picker.add(new Option(title+(same?' #'+item.bid:''),item.id))
  }
  picker.value=r.id
  picker.onchange=()=>{selected[protocol]=sets.find(x=>x.id===picker.value);draw();el('modelSet').focus()}

  node(controls,'button','查看完整报告 ›','modelFull').onclick=()=>open(r)
  const meta=node(box,'div',[r.total?'实际评测 '+fmt(r.total)+' 张':r.source,time(r)].filter(Boolean).join('　·　'),'modelMeta')
  meta.setAttribute('aria-live','polite')
  const title=heading(box,'指标对比')
  for(const [label,css] of [['平均值','evBox'],['所选测试集','evMask']])node(title,'span',label,'modelLegend '+css)
  const charts=node(box,'div','','modelCompare')
  const plot=node(charts,'div','','evPlot modelPlot')
  for(const n of [0,.25,.5,.75,1])node(plot,'span',String(n),'evTick').style.bottom=n*100+'%'
  const table=node(charts,'table','','evMetricTable')
  const head=node(node(table,'thead'),'tr')
  for(const name of ['指标','平均值','所选测试集'])node(head,'th',name)
  const body=node(table,'tbody')
  for(const k of keys){
   const col=node(plot,'div','','evMetric')
   node(col,'span',k)
   const line=node(body,'tr')
   node(line,'td',k)
   for(const [score,css,label] of [[mean[k],'evBox','平均值'],[r.metrics[layer][k],'evMask','所选测试集']]){
    const bar=node(col,'div','','evColumn '+css)
    const text=label+' '+value(score)
    bar.tabIndex=0;bar.setAttribute('role','img');bar.setAttribute('aria-label',k+' '+text)
    bar.style.setProperty('--height',Math.max(0,score)*100+'%')
    node(bar,'i').style.height='var(--height)';node(bar,'em',text)
    node(line,'td',value(score))
   }
  }
  const details=node(box,'details','','modelRecords')
  details.open=expanded
  details.ontoggle=()=>{if(details.isConnected)expanded=details.open}
  node(details,'summary','评测记录（'+rows.length+'）')
  const scroll=node(details,'div','','modelHistory')
  const history=node(scroll,'table','','evMetricTable')
  const tr=node(node(history,'thead'),'tr')
  for(const label of ['测试集 / 批次','张数',...keys,'任务时间'])node(tr,'th',label)
  const list=node(history,'tbody')
  for(const item of rows){
   const line=node(list,'tr','',item===r?'chosen':'')
   const btn=node(node(line,'td'),'button',item.dataset+' / '+item.batch+(item.sample?' · 小样':''))
   btn.title='查看本次完整报告'
   btn.onclick=()=>open(item)
   for(const v of [fmt(item.total),...keys.map(k=>value(item.metrics[layer][k])),time(item)])node(line,'td',v)
  }
 }
 draw()
}

const el=id=>document.getElementById(id)
const fmt=n=>n?.toLocaleString('zh-CN')??'—'
function node(parent,tag,text='',cls=''){
 const child=document.createElement(tag)
 child.className=cls
 child.textContent=text
 parent.append(child)
 return child
}
function showReport(report){
 document.querySelector('pre').textContent=JSON.stringify(report.original,null,2)
 document.querySelector('dialog').showModal()
}

const protocols={closed:['P','R','mAP50','mAP50-95'],open:['AP','AP50','APr','APc','APf']}
function normalize(files){
 const models=[],reports=[],identities=new Map()
 for(const [source,data] of files){
  const rows=Array.isArray(data)?data:data?.reports??[data]
  if(!Array.isArray(rows)||!rows.length)throw Error(source+' 没有评测记录')
  for(const [index,r] of rows.entries()){
   const fail=msg=>{throw Error(source+' 第 '+(index+1)+' 条记录：'+msg)}
   const raw=r?.metrics??r
   if(!raw?.B||typeof raw.B!=='object'||Array.isArray(raw.B))fail('缺少检测框指标 B')
   const protocol=r.protocol??('AP' in raw.B?'open':'closed')
   if(typeof protocol!=='string'||!Object.hasOwn(protocols,protocol))fail('协议应为 open 或 closed')
   const keys=protocols[protocol]
   const metrics={}
   for(const layer of ['B','M']){
    const obj=raw[layer]
    if(obj!==undefined&&(!obj||typeof obj!=='object'||Array.isArray(obj)||!keys.some(k=>Object.hasOwn(obj,k))))fail(layer+' 指标与协议不符')
    metrics[layer]={}
    for(const key of keys){
     const v=obj?.[key]
     if(v!=null&&(!Number.isFinite(v)||(v!==-1&&(v<0||v>1))))fail(layer+' / '+key+' 应为 0～1 或 -1')
     metrics[layer][key]=v??-1
    }
   }
   if(!Object.values(metrics.B).some(v=>v>=0))fail('无有效检测框指标')
   if(r.sample!==undefined&&typeof r.sample!=='boolean')fail('sample 应为布尔值')
   if(r.total!=null&&(!Number.isSafeInteger(r.total)||r.total<=0))fail('total 应为正整数')
   if(r.created&&!Number.isFinite(Date.parse(r.created)))fail('时间无效')
   const id=String(reports.length+1)
   const model=typeof r.model==='string'?r.model.trim():''
   const identity=r.mid!=null?['mid',r.mid]:model?['name',model]:['file',id]
   const key=JSON.stringify(identity)
   if(!identities.has(key)){
    const mid=models.length+1
    identities.set(key,mid)
    models.push({id:mid,name:'#'+mid,version:model||(r.mid!=null?'模型 '+r.mid:source+' #'+id)})
   }
   const dataset=String(r.dataset||'未指定测试集'),batch=String(r.batch||source)
   const did=r.did??r.dataset,bid=r.bid??r.batch
   const validId=v=>Number.isSafeInteger(v)||(typeof v==='string'&&v.trim().length>0)
   for(const field of ['mid','did','bid']){
    if(r[field]!=null&&!validId(r[field]))fail(field+' 无效')
   }
   const comparable=r.total&&validId(did)&&validId(bid)&&(model||r.mid!=null)&&typeof r.snapshot==='string'
   reports.push({id,source,original:r,mid:identities.get(key),dataset,batch,did:did??id,bid:bid??id,
    protocol,metrics,total:r.total,hasMask:!!raw.M,sample:!!r.sample,
    created:r.created?new Date(r.created).toISOString():'',snapshot:comparable?r.snapshot.trim():'',
    planName:r.planName,server:r.server,encoder:r.encoder})
  }
 }
 return {models,reports}
}

function display(files,demo=false){
 const {models,reports}=normalize(files)
 demo=demo||files.some(([,data])=>data?.demo===true)
 const main=document.querySelector('main'),picker=el('model')
 const formal=reports.filter(r=>!r.sample&&r.snapshot)
 const available=new Set(formal.map(r=>r.mid)).size>=2
 picker.replaceChildren()
 for(const m of models)picker.add(new Option(models.some(x=>x!==m&&x.version===m.version)?m.name+' '+m.version:m.version,m.id))
 el('status').textContent=(demo?'演示数据 · 虚构成绩　':'')+models.length+' 个模型版本 · '+reports.length+' 条记录　'+
  (available?'仅对比相同协议和测试快照的正式结果':'版本对比需要两个版本的正式报告，含测试集、批次、张数和快照。')
 document.querySelector('nav').hidden=false
 el('compare').disabled=!available
 function draw(compare){
  main.replaceChildren()
  picker.hidden=compare
  for(const id of ['single','compare'])el(id).setAttribute('aria-pressed',String(compare===(id==='compare')))
  if(compare)compareVersions(node(main,'div','','versionCompare'),models,formal)
  else renderPerformance(main,reports.filter(r=>r.mid===Number(picker.value)),showReport)
 }
 picker.onchange=el('single').onclick=()=>draw(false)
 el('compare').onclick=()=>draw(true)
 draw(false)
}
async function load(read){
 el('load').disabled=true
 try{
  const {files,demo}=await read()
  display(files,demo)
  el('error').textContent=''
 }catch(e){el('error').textContent='读取失败，'+e.message}
 finally{el('load').disabled=false}
}
el('load').onclick=()=>el('files').click()
el('files').onchange=event=>{
 const selected=Array.from(event.target.files)
 event.target.value=''
 if(selected.length)load(async()=>({files:await Promise.all(selected.map(async f=>[f.name,JSON.parse(await f.text())]))}))
}
if(location.protocol==='http:')load(async()=>await (await fetch('/reports.json')).json())

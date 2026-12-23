// Wolai MCP adapter: pass a read-only callback returning the parsed response envelope.
// Output is a proposed snapshot, never a remote write.
async function inventory(call, config) {
  function check(ok, reason) { if (!ok) throw Error(reason) }
  const get = async (op, args) => {
    const r = await call(op, args)
    check(r?.status === 'success' && Array.isArray(r.data?.data), op + ' 读取失败')
    return r.data
  }
  const page = async page_id => {
    const b = (await get('get_page_blocks',{page_id})).data
    check(b[0]?.id === page_id && b[0].type === 'page', '页面不匹配')
    const ids = new Set(b.map(x=>x.id))
    for(const x of b) {
      check(x.id, '块缺少标识')
      if (x.type === 'database' || x.type === 'table' || (x.type === 'page' && x.id !== page_id)) continue
      for(const id of x.children?.ids || []) check(ids.has(id), '页面子块不全')
    }
    return b
  }
  const home = await page(config.home)
  const embed = home.find(x=>x.id===config.embed && x.type==='embed')
  check(embed && embed.original_link===embed.embed_link, '嵌入地址不一致')
  const parts = embed.original_link.split('#')
  check(parts.length===2 && /^\d{4}\.\d{2}\.\d{2}(,\d{1,9}){10}$/.test(parts[1]), '快照格式不符')
  const old = parts[1].split(',').slice(1).map(Number)
  check(config.shelves.length===10 && new Set(config.shelves.map(s=>s.id)).size===10,'书架配置不全')
  const seen = new Set()
  let empty = 0
  const results = []
  async function scan(s) {
    check(home.some(x=>x.id===s.id && x.type==='page' && x.content[0].title===s.name), s.name+' 缺失或改名')
    const blocks = await page(s.id)
    const db = [...new Set(blocks.filter(x=>x.type==='database').map(x=>x.id))].sort()
    check(JSON.stringify(db)===JSON.stringify([...s.databases].sort()), s.name+' 数据表变化')
    const ids = new Set(blocks.filter(x=>x.type==='page'&&x.id!==s.id||x.type==='table').map(x=>x.id))
    for (const database_id of db) {
      const views = (await get('list_database_views',{database_id})).data
      check(views.length===1 && views[0].view_id, s.name+' 视图需复核')
      const view_id=views[0].view_id
      let total, offset=0
      const rows=new Set()
      do {
        const r=await call('query_database_rows',{database_id,view_id,offset,limit:100})
        const batch=r?.data?.data?.rows
        check(r?.status==='success' && Array.isArray(batch) && r.data.data.view?.view_id===view_id, s.name+' 读行失败')
        if(offset===0) total=r.data.total
        check(Number.isSafeInteger(total)&&total>=0&&r.data.total===total&&(batch.length||total===0),s.name+' 分页不全')
        for(const row of batch){
          check(row.row_id && row.properties && Object.values(row.properties).some(f=>f.type==='primary'), '行字段不全')
          rows.add(row.row_id)
          const filled=Object.values(row.properties).some(({value:v,type})=> type==='checkbox' ? v===true||v==='☑' :
            Array.isArray(v)?v.length>0:v!=null && String(v).trim()!=='')
          if(filled) ids.add(row.row_id)
          else empty++
        }
        offset+=batch.length
      } while(offset<total)
      check(offset===total&&rows.size===total,s.name+' 分页重复或缺行')
    }
    for(const id of ids){check(!seen.has(id),'跨库重复，需复核');seen.add(id)}
    return [...ids].sort()
  }
  for(let i=0;i<10;i+=3) results.push(...await Promise.all(config.shelves.slice(i,i+3).map(scan)))
  const counts=results.map(r=>r.length)
  return {counts,empty,total:seen.size,delta:counts.map((v,i)=>v-old[i]),ids:results,version:embed.version,previous:parts[1]}
}
function propose(a,b,date) {
  if(JSON.stringify(a)!==JSON.stringify(b)) throw Error('两轮结果不一致')
  if(a.delta.some(v=>v<0)) throw Error('数量减少，先核对缺项')
  if(!/^\d{4}\.\d{2}\.\d{2}$/.test(date)) throw Error('日期格式错误')
  const fragment=[date,...a.counts].join(',')
  return fragment===a.previous?null:fragment
}
if(typeof module!=='undefined') module.exports={inventory,propose}

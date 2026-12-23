const {test} = require('node:test')
const assert = require('node:assert/strict')
const {inventory, propose} = require('../.agents/capabilities/management/library/inventory.cjs')
const date = '2026.12.16'
const shelves = Array.from({length:10}, (_,i)=>({id:'s'+i,name:'库'+i,databases:i?[]:['db']}))
const config = {home:'home',embed:'widget',shelves}
function run(mode) {
  const link = 'test#'+date+',1,0,0,0,0,0,0,0,0,0'
  const scan = async (op, args) => {
    let data
    if(op==='get_page_blocks') {
      const id=args.page_id
      data=[{type:'page',id}]
      if(id==='home') data.push({type:'embed',id:'widget',embed_link:link,original_link:link},
        ...shelves.map(s=>({type:'page',id:s.id,content:[{title:s.name}]})))
      if(id==='s0' && mode!=='missing') data.push({type:'database',id:'db'})
    } else if(op==='list_database_views') data=[{view_id:'view'}]
    else {
      assert.equal(op,'query_database_rows')
      if(mode==='denied') return {status:'error'}
      const names=[mode==='edit'?'改名':'原名',' ']
      if(mode==='add') names.push('新增')
      const rows=names.map((value,i)=>({row_id:'r'+i,properties:{name:{type:'primary',value}}}))
      return {status:'success',data:{total:rows.length,data:{view:{view_id:'view'},
        rows:mode==='partial'?[]:rows.slice(args.offset,args.offset+1)}}}
    }
    return {status:'success',data:{data}}
  }
  return inventory(scan,config)
}
test('仅编辑内容、分页和重跑不重复计数',async()=>{
  const a=await run()
  assert.equal(a.total,1)
  assert.equal(a.empty,1)
  assert.equal(propose(a,await run('edit'),date),null)
  const b=await run('add')
  assert.equal(b.total,2)
  assert.throws(()=>propose(a,b,date))
  assert.equal(propose(b,await run('add'),date),date+',2,0,0,0,0,0,0,0,0,0')
})
for(const mode of ['missing','denied','partial'])
  test('拒绝不完整快照 '+mode,async()=>assert.rejects(run(mode)))

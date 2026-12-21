const assert = require('node:assert/strict')
const fs = require('node:fs')
const path = require('node:path')
const vm = require('node:vm')
const dir = path.join(__dirname, '../engine/tools/2-VisualEngine/metrics')
const read = file => fs.readFileSync(path.join(dir,file),'utf8')
const context = {window:{},document:{getElementById:()=>({})},location:{protocol:'file:'}}
vm.runInNewContext(read('charts.js')+'\n'+read('viewer.js'),context)
const {normalize,commonSnapshots,compareScores,modelComparison} = context
const demo = JSON.parse(read('demo.json'))
const {reports} = normalize([['demo.json',demo]])
const ids = [1,2]
const sets = commonSnapshots(reports,ids,'closed')
assert.equal(sets.length,2)
const [precision] = compareScores(sets,ids,'B',['P'])
assert.equal(precision.values[0].toFixed(4),'0.7880')
assert.equal(((precision.values[1]-precision.values[0])*100).toFixed(2),'2.55')
const open = commonSnapshots(reports,ids,'open')
const [rare] = compareScores(open,ids,'M',['APr'])
assert.equal(rare.count,0)
assert(rare.values.every(v=>v===null))
const first = reports[0]
const other = reports[3]
for(const change of [{sample:true},{snapshot:'changed'},{total:1},{protocol:'open'},{bid:'other'}]){
 assert.equal(commonSnapshots([first,{...other,...change}],ids,'closed').length,0)
}
const newer = {...first,created:'2026-12-21',metrics:{B:{P:0.9}}}
const sample = {...newer,created:'2026-12-22',sample:true,metrics:{B:{P:1}}}
assert.equal(modelComparison([first,newer,sample],'closed','B').mean.P,0.9)
const raw = normalize([['metrics.json',{B:{P:0}}]]).reports[0]
assert.equal(raw.metrics.B.P,0)
assert.equal(raw.metrics.B.R,-1)
assert.equal(raw.snapshot,'')
for(const invalid of [null,[],{B:{}},{B:{P:'0.7'}},{B:{P:2}},{protocol:'open',B:{P:0.5}}]){
 assert.throws(()=>normalize([['bad.json',invalid]]))
}

// Exercise the embedded browser code with a minimal DOM. Run from the repo root.
const fs=require("node:fs"),vm=require("node:vm"),assert=require("node:assert/strict")
const code=fs.readFileSync("Dashboard.html","utf8").split("<script>")[1].split("</script>")[0]
const el={}, document={getElementById:id=>el[id]??={}, querySelectorAll:()=>[]}
vm.runInNewContext(code+`
assert(E('cards').innerHTML.includes('29,343'))
assert(E('cards').innerHTML.includes('−₹21.52'))
assert(E('cards').innerHTML.includes('85.72%'))
for (const r of D) {
  if (r.store_id !== 'All') continue
  for (const key of ['city','week','band','arm']) E(key).value=r[key]
  render()
  assert(E('cards').innerHTML.includes(fmt(0,r.orders)))
  const rows=pick({city:r.city,store_id:'All',week:'*',band:r.band,arm:r.arm})
  assert.deepEqual(rows.map(q=>q.week).join(''),'12345678')
}
reset()
E('city').value='Bengaluru'
store='SBEN02'
render()
assert(E('store').innerHTML.includes('W8 · 16 Nov'))
assert(!E('trend').innerHTML.includes('NaN'))
console.log('Offline preview passed all 405 filter combinations and a store drill-down.')
`,{document,assert,console})

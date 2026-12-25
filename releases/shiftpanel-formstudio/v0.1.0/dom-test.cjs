const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict'),crypto=require('node:crypto');
const html=fs.readFileSync(process.argv[2],'utf8'), samples=JSON.parse(fs.readFileSync(process.argv[3],'utf8'));
const scripts=[...html.matchAll(/<script>([\s\S]*?)<\/script>/g)];assert.equal(scripts.length,1);
const js=scripts[0][1], digest=crypto.createHash('sha256').update(js).digest('base64');
assert(html.includes("script-src 'sha256-"+digest+"'"));assert(html.includes("default-src 'none'"));assert(html.includes("form-action 'none'"));
const nodes=new Map();
function get(id){if(!nodes.has(id))nodes.set(id,{value:'',dataset:{},textContent:'',handlers:{},addEventListener(k,f){this.handlers[k]=f}});return nodes.get(id)}
vm.runInNewContext(js,{document:{getElementById:get}});
function load(values){for(const [k,v] of Object.entries(values))get('field-'+k).value=String(v)}
function submit(){let prevented=false;get('form').handlers.submit({preventDefault(){prevented=true}});assert(prevented)}
for(const s of samples){load(s.inputs);submit();assert.equal(get('result').value,s.expected);assert.equal(get('status').dataset.state,s.status);assert(get('detail').textContent.includes('Total tokens: '+(s.inputs.red+s.inputs.blue)))}
get('field-red').value='';get('field-red').handlers.input();assert.equal(get('result').value,'');assert.equal(get('status').dataset.state,'empty');assert.equal(get('detail').textContent,'');submit();assert.equal(get('status').dataset.state,'error');assert.equal(get('result').value,'');
load(samples[0].inputs);submit();get('field-red').value='1e0';submit();assert.equal(get('status').dataset.state,'error');assert.equal(get('result').value,'');
load(samples[0].inputs);get('field-shape').value='unsupported';submit();assert.equal(get('status').dataset.state,'error');
load(samples[0].inputs);submit();get('form').handlers.reset();assert.equal(get('status').dataset.state,'empty');assert.equal(get('result').value,'');
console.log('DOM harness '+samples.length+' exact receipt cases, stale/invalid/reset controls; no real browser or network');

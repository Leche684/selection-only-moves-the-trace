// node tests/check_page.js .  Cross-check all saved cases against the HTML logic.
"use strict";
const fs=require("node:fs"),vm=require("node:vm"),assert=require("node:assert/strict");
const base=process.argv[2]||".";
const html=fs.readFileSync(base+"/audit.html","utf8");
const code=html.split('<script id="exact">')[1].split('</script>')[0];
const js={};vm.runInNewContext(code,js);
function read(name){
 const [header,...data]=fs.readFileSync(base+"/results/"+name+".csv","utf8").trim().split("\n");
 const keys=header.split(",");
 return data.map(line=>Object.fromEntries(line.split(",").map((s,i)=>[keys[i],s])));
}
const alerts=read("alerts"), audits=read("alert_audits");
let comparisons=0;
for(const [idx,test] of audits.entries()){
 const pop=alerts[idx%alerts.length];
 const base=Object.fromEntries(["n","a","b","t","h","m"].map(k=>[k,Number(pop[k])]));
 base.bp=Math.round(Number(test.margin)*10000);
 for(let i=0;i<=base.m;i++){
  const j=Math.min(i,+pop.k);
  const v=js.inspect({...base,reviewed:i,hits:j});
  const interval=test.L===""?[]:[+test.L,+test.U];
  assert.deepEqual([...v.interval],interval);
  const k=Number(pop.k),score=+test.truth;
  assert(v.possible[0]<=k&&k<=v.possible[1]);
  if(v.outcome!==null)assert.equal(v.outcome,score);
  if(i===base.m){
   assert.equal(v.outcome,score);
   assert(Math.abs(v.full[0]-Number(test.full))<=5.01e-9);
   assert(Math.abs(v.reported[0]-Number(test.reported))<=5.01e-9);
  }
  comparisons++;
 }
}
const example=fs.readFileSync(base+"/examples/flags.csv","utf8");
const parsed=js.parseBatch(example);
assert.equal(parsed.ids.length,6);
assert.deepEqual([...js.parseFollowup("id,truth\nm05,1\nm06,0\nm08,\n",parsed.ids)],[2,1]);
for(const data of ["id,truth\nm05,1\nm05,1","id,truth\nm09,1\nm03,1","id,truth\nm08,x"])
 assert.throws(()=>js.parseFollowup(data,parsed.ids));
for(const row of ["=formula,0,1,","m07,0,1,","m13,1,1,","m14,0,1,1"])
 assert.throws(()=>js.parseBatch(example.trim()+"\n"+row));
assert.throws(()=>js.inspect({...parsed.record,a:-1}));
assert.throws(()=>js.inspect({...parsed.record,h:5}));
console.log("HTML verified against",audits.length,"scenarios and",comparisons,"prefixes");

const groups=read("groups"),panels=read("panels"),traces=read("trace").filter(v=>v.design==="agreement");
for(const [i,s] of panels.entries()){
 const cells=groups.slice(2*i,2*i+2).map(v=>[v.agree,v.na,v.nb].join(",")).join("\n");
 const r=js.composition(cells,String(+s.na-s.rel_a),String(+s.nb-s.rel_b));
 assert.equal(r.bound,traces[i].min_gap.includes("/")?traces[i].min_gap:traces[i].min_gap+"/1");
 const broad=js.composition(cells,"0.."+s.na,"0.."+s.nb);
 assert.equal(broad.bound,"0/1");
}
assert.throws(()=>js.composition("yes,2,0\nyes,3,1","1","0"));
assert.equal(js.composition("x,1,0\ny,0,1","1","0").bound,"0/1");
assert.equal(js.composition("x,5,5","1..2","3..4").bound,"1/5");
console.log("Report-only bounds verified against",panels.length,"paired panels");


const family=js.readFamily(fs.readFileSync(base+"/examples/family.csv","utf8"));
let sessions=0;
for(let pattern=0;pattern<64;pattern++){
 const key=new Map(family.items.map((z,k)=>[z.id,(pattern>>k)&1]));
 const all=js.familyStep(family,[...key],50);
 let reviews=[];
 for(let i=0;i<=6;i++){
   const stage=js.familyStep(family,reviews,50);
   if(!i){assert.equal(stage.next,"m06");assert.equal(stage.helps,3);}
   for(let j=0;j<3;j++)if(stage.rows[j].outcome!==null)
     assert.equal(stage.rows[j].outcome,all.rows[j].outcome);
   if(stage.next===null){sessions++;break;}
   const id=stage.next;assert(key.has(id));reviews.push([id,key.get(id)]);
 }
}
assert.equal(sessions,64);
assert.throws(()=>js.readFamily("id,ga,truth,a,a\nm01,1,1,0,1"));
assert.throws(()=>js.readFamily("id,ga,truth,b\nm01,1,,0"));
assert.throws(()=>js.familyStep(family,[["m06",1],["m06",1]],50));
console.log("Shared queue verified on all",sessions,"truth assignments of the example");

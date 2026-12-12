#!/usr/bin/env bash
set -euo pipefail
# Reconstruct the uploaded APK's Conquest 4 gameplay assets from the pinned release.
base64 -d tests/ai-anti-stalemate-v1.diff.gz.b64 | gzip -dc > /tmp/wc2-ai.diff
patch --batch --fuzz=0 -p0 < /tmp/wc2-ai.diff
echo 'ca43f777b2e0c4758b056666b8703450cce141d5c631b73dad2c45ffa8dfe392  assets/Code/gamecore.js' | sha256sum -c -
echo 'fea8236467bc3bc8417b29ada5f0aa494897ec2971a2aca5284e8225f229a486  assets/Code/ai_strategy_planner.js' | sha256sum -c -
node --check assets/Code/gamecore.js
node --check assets/Code/ai_strategy_planner.js

base64 -d tests/ai-residual-v2.diff.gz.b64 | gzip -dc > /tmp/wc2-ai-v2.diff
patch --batch --fuzz=0 -p0 < /tmp/wc2-ai-v2.diff
echo '16af04363e3c36b251376975f7ab39b659d5a9c53777b20b2f9e4cdb5be7cc8f  assets/Code/gamecore.js' | sha256sum -c -
echo 'fea8236467bc3bc8417b29ada5f0aa494897ec2971a2aca5284e8225f229a486  assets/Code/ai_strategy_planner.js' | sha256sum -c -
node --check assets/Code/gamecore.js
node --check assets/Code/ai_strategy_planner.js

base64 -d tests/ai-ally-landing-v3.diff.gz.b64 | gzip -dc > /tmp/wc2-ai-v3.diff
patch --batch --fuzz=0 -p0 < /tmp/wc2-ai-v3.diff
echo '6eb3cf076fd50a1a64cc76c751bc9cf83d47063fad0a462ce806be10f8404532  assets/Code/gamecore.js' | sha256sum -c -
node --check assets/Code/gamecore.js

cp assets/Code/gamecore.js /tmp/gamecore-ai-v3.js
python3 - <<'PY'
from pathlib import Path
p=Path('assets/Code/gamecore.js')
s=p.read_text()
def replace(a,b):
    global s
    assert s.count(a)==1,(a,s.count(a))
    s=s.replace(a,b)
gate="""aiRearDraftAllowed(c,a){
  // Experimental: restrict ONLY distant ground recruitment during a
  // measured land-front stalemate, never change legal recruitment rules.
  const state=this._aiStallHistory?.get(c.id);
  if(!state?.stalled||state.round!==this.round||!a?.enabled||a.country!==c||a.sea)return true;
  this._aiRearDraftGate ||= new Map();
  let v=this._aiRearDraftGate.get(c.id);
  if(v?.round!==this.round){
   const owned=Array.from(this.aiCountryAreas(c)).filter(b=>!b.sea);
   const byId=new Map(owned.map(b=>[b.id,b]));
   const reverse=new Map(),dist=new Map(),q=[];
   const hostile=b=>b?.enabled&&!b.sea&&b.country&&b.country.alliance!==c.alliance&&!this.isAiNeutralTarget(c,b);
   let frontGround=0,frontSlots=0;
   for(const b of owned){
    for(const id of b.neighbors)if(byId.has(id)){
     if(!reverse.has(id))reverse.set(id,[]);reverse.get(id).push(b.id);
    }
    if(b.neighbors.some(id=>hostile(this.areas[id]))){
     dist.set(b.id,0);q.push(b.id);
     frontGround+=b.armies.filter(u=>this.aiGroundGarrison(u)).length;
     frontSlots+=Math.max(0,4-this.stackSlotsUsed(b));
    }
   }
   const frontTiles=q.length;
   for(let i=0;i<q.length;i++)for(const id of reverse.get(q[i])||[]){
    if(dist.has(id))continue;dist.set(id,dist.get(q[i])+1);q.push(id);
   }
   let rearGround=0;
   for(const b of owned)if(dist.has(b.id)&&dist.get(b.id)>2)
    rearGround+=b.armies.filter(u=>this.aiGroundGarrison(u)).length;
   const saturated=frontTiles>0&&rearGround>frontGround&&
    (rearGround>=Math.max(12,frontTiles*3)||
     (frontSlots<=frontTiles&&rearGround>=Math.max(8,frontTiles*2)));
   v={round:this.round,dist,frontTiles,frontGround,frontSlots,rearGround,saturated,denied:0};
   this._aiRearDraftGate.set(c.id,v);
  }
  if(!v.saturated||!v.dist.has(a.id)||v.dist.get(a.id)<=2)return true;
  // Newly exposed sites or actual local defense gaps remain exempt.
  if(a.neighbors.some(id=>{const b=this.areas[id];return b?.enabled&&!b.sea&&b.country&&b.country.alliance!==c.alliance&&!this.isAiNeutralTarget(c,b);}))return true;
  const site=this.aiLocalDefense(c,a);
  if(site?.minimum>site.strength)return true;
  v.denied++;return false;
 }
 """
replace('aiDraftAction(c,navy,areaIds=null){',gate+'aiDraftAction(c,navy,areaIds=null){')
replace('if(navy?!this.canRecruitShip(a):a.sea)continue;','if(navy?!this.canRecruitShip(a):a.sea)continue;\n   if(!navy&&!this.aiRearDraftAllowed(c,a))continue;')
replace('if(id<0||id>5||a.sea||this.stackSlotsUsed(a)>=4)return false;','if(id<0||id>5||a.sea||this.stackSlotsUsed(a)>=4)return false;\n  if(!this.aiRearDraftAllowed(c,a))return false;')
replace('if(deferDraft&&(action.card<=12||action.card===29))continue;','if(deferDraft&&(action.card<=12||action.card===29))continue;\n   if(action.card>=0&&action.card<=5&&!this.aiRearDraftAllowed(c,this.areas[action.target]))continue;')
p.write_text(s)
PY
node --check assets/Code/gamecore.js

echo '81bd7454499288e8f71f63c1026c0f4691d29fda15a03485b15562c2aa38f859  assets/Code/gamecore.js' | sha256sum -c -
cp assets/Code/gamecore.js /tmp/gamecore-stage1.js
python3 tests/ai_deferred_hold_v2.py assets/Code/gamecore.js
echo '6c3a0c3c365dd7c261bb2ab91dec6844d5e98e01f32513c8cf72534c1020f2bb  assets/Code/gamecore.js' | sha256sum -c -
node --check assets/Code/gamecore.js

echo '6c3a0c3c365dd7c261bb2ab91dec6844d5e98e01f32513c8cf72534c1020f2bb  assets/Code/gamecore.js' | sha256sum -c -
cp assets/Code/gamecore.js /tmp/gamecore-stage2.js
python3 tests/ai_economic_investment_v3.py assets/Code/gamecore.js
node --check assets/Code/gamecore.js

python3 - <<'PY'
import json, pathlib, base64, gzip, hashlib, xml.etree.ElementTree as E
d=json.loads(pathlib.Path('tests/uploaded-20261212-conquest4.gz.b64.json').read_text())
p=pathlib.Path('assets/wc2/expanded')
for ext,expected in [('xml','274f62bdf13b8280ed9ecf1fe6745bae6ea9c485af3a545919b8fd6fc4d63ada'),('bin','9897ad521d5c67a4e466bc0a679a4d7fdff6eb7738cb4cfb15ea2ac627452096')]:
    b=gzip.decompress(base64.b64decode(d[ext],validate=True))
    assert hashlib.sha256(b).hexdigest()==expected,ext
    (p/('conquest_4.'+ext)).write_bytes(b)
b=(p/'conquest_4.bin').read_bytes()
r=E.parse(p/'conquest_4.xml').getroot()
assert len(b)==7821 and int.from_bytes(b[:4],'little')==7817 and sum(b[4:])==327
assert len(r[1])==271
assert all(b[int(a.get('id'))+4] for a in r[1])
assert r[0].find("country[@id='tr']").get('aiEntryRound')=='4'
PY
sha256sum -c tests/uploaded-20261212-conquest4.sha256
node --check assets/Code/gamecore.js
node --check assets/Code/ai_strategy_planner.js

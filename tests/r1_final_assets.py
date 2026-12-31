"""Binary regression contract for R1 Final. No third-party Python deps."""
import hashlib,json,struct
from pathlib import Path
p=Path(__file__).resolve().parents[1];a=p/'assets/animations'
c=json.loads((p/'tools/authoring/R1Final/contract.json').read_text())
m=json.loads((a/'manifest.json').read_text())
h=lambda b:hashlib.sha256(b).hexdigest()
assert m['version']=='0.4.37' and len(m['entries'])==81
assert set(c['changed'])|set(c['unchanged'])=={x['file'] for x in m['entries'] if '_FAITH' not in x['file'] and '_MFAITH' not in x['file'] and '_HARD_' not in x['file']}
assert len(c['changed'])==15 and len(c['unchanged'])==54
def raw(n):
 b=(a/n).read_bytes();i=0
 while i<len(b):
  tag,l=struct.unpack_from('<HI',b,i);data=b[i+6:i+6+l];i+=l+6
  if tag==0xa090:
   assert struct.unpack_from('<I',data)[0]==0xc63488c2
   assert struct.unpack_from('<34I',data,4)==tuple(range(34))
   return data[140:]
 raise AssertionError(n)
r3=json.loads((p/'tools/authoring/R3Brake/contract.json').read_text())
c6=json.loads((p/'tools/authoring/C6/contract.json').read_text())
for n,sha in c['unchanged'].items():
    if n in r3:
        assert r3[n]['old_sha256']==sha,n
        sha=r3[n]['new_sha256']
    if n in c6:
        assert c6[n]['old_sha256']==sha,n
        sha=c6[n]['new_sha256']
        b=raw(n)
        protected=b''.join(b[i:i+12] if not (1<=i//408<27 and i%408//12 in (30,31,32)) else b[i+6:i+12] for i in range(0,len(b),12))
        assert h(protected)==c6[n]['protected_samples_sha256'],n
    assert h((a/n).read_bytes())==sha,n
for n,item in c['changed'].items():
 b=raw(n);data=(a/n).read_bytes()
 assert len(data)==item['size'] and h(data)==item['sha256'],n
 if 'root_positions_sha256' in item:assert h(b''.join(b[i+6:i+12] for i in range(0,len(b),408)))==item['root_positions_sha256'],n
 else:
  assert h(b''.join(b[i:i+12] for i in range(0,len(b),408)))==item['root_sha256'],n
  assert h(b[:item['prefix_frames']*408])==item['prefix_sha256'],n
for pref in ['RUN','MAGRUN']:
 b=raw(f'G2NR_SPRINT-S_{pref}L.MAN')
 assert len(b)==33*408
 assert b[12:408]==b[-396:]
 # Root Y must be constant; rotation and root other channels remain independent.
 ys={b[i+8:i+10] for i in range(0,len(b),408)}
 assert len(ys)==1
for n,item in c['seams'].items():
 b=raw(n);t=raw(item['target'])
 x=b[-408:] if item['exit'] else b[:408]
 y=t[item['phase']*408:(item['phase']+1)*408]
 for j in range(1,34):assert x[j*12:j*12+6]==y[j*12:j*12+6],(n,j)
 if item['previous_key']:
  for j in range(1,34):assert b[-816+j*12:-816+j*12+6]==t[-816+j*12:-816+j*12+6],(n,j)
assert h((p/'src/TurnT2Data.hpp').read_bytes())==c['turn_T2_sha256']
assert h((p/'src/TurnR3Data.hpp').read_bytes())==c['turn_R3_sha256']
print('R1 Final: verified all 69 assets, exact rotation seams, constant gait root-Y and separate R3')
# The magic moving fall must hand over either to the magic-run first key
# or to its matching left brake (release W), not the ordinary run.
run=raw('G2NR_SPRINT-S_MAGRUNL.MAN')[:408]
brake=raw('G2NR_SPRINT-T_MAGRUNL_2_MAGRUN.MAN')[:408]
for name in ['G2NR_SPRINT_MFALL-T_FALLDN_2_RUNL.MAN','G2NR_SPRINT_MFAITH-T_FALLDN_2_RUNL.MAN']:
    end=raw(name)[-408:]
    for j in range(1,34):
        assert end[j*12:j*12+6]==run[j*12:j*12+6]==brake[j*12:j*12+6],(name,j)
print('Magic fall: all 33 non-root rotations match both phase-zero run and brake')

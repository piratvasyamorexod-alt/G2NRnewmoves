"""Binary regression contract: R1H hybrid, untouched model graph/R3/water, external exits."""
import hashlib,json,struct
from pathlib import Path
root=Path(__file__).resolve().parents[1]
assets=root/'assets/animations'
config=root/'tools/authoring/R1H'
c=json.loads((config/'contract.json').read_text())
h=lambda b:hashlib.sha256(b).hexdigest()
m=json.loads((assets/'manifest.json').read_text())
assert m['version']=='0.4.27' and len(m['entries'])==69
assert set(c['untouched'])|set(c['hybrid'])|set(c['exits']) == {i['file'] for i in m['entries']}
assert len(c['untouched'])==54 and len(c['hybrid'])==8 and len(c['exits'])==7
def raw(name):
 b=(assets/name).read_bytes();i=0
 while i<len(b):
  tag,n=struct.unpack_from('<HI',b,i);data=b[i+6:i+6+n];i+=6+n
  if tag==0xa090:
   assert struct.unpack_from('<I',data)[0]==0xc63488c2
   assert struct.unpack_from('<34I',data,4)==tuple(range(34))
   return data[140:]
 raise AssertionError(name)
def node(data,j,indices=slice(None)):
 return b''.join(data[i+j*12:i+(j+1)*12][indices] for i in range(0,len(data),34*12))
for name,sha in c['untouched'].items():assert h((assets/name).read_bytes())==sha,name
for name,item in c['hybrid'].items():
 b=raw(name)
 assert h((assets/name).read_bytes())==item['sha256']
 assert h(b''.join(node(b,j) for j in range(26,34)))==item['legs_f_sha256'],name
 assert h(b''.join(node(b,j) for j in range(26)))==item['upper_g_sha256'],name
 assert h(node(b,0))==item['root_sha256'],name
for name,item in c['exits'].items():
 b=raw(name);t=raw(item['target'])
 assert h((assets/name).read_bytes())==item['sha256']
 assert len(b)==item['frames']*34*12
 assert h(b[:item['prefix_frames']*34*12])==item['prefix_sha256'],name
 assert h(node(b,0))==item['root_sha256'],name
 for j in item['exit_rotations']:
  x=node(b,j); y=node(t,j)
  assert x[-12:-6]==y[:6],(name,j,'final rotation')
  assert x[-24:-18]==y[-24:-18],(name,j,'penultimate rotation')
assert h((root/'src/TurnR3Data.hpp').read_bytes())==c['turn_R3_sha256']
assert h((root/'src/TurnT2Data.hpp').read_bytes())==c['turn_T2_sha256']
print('R1H: all 69 resources checked; F legs / G upper, seven exit seams and R3 unchanged')

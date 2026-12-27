"""Regression contract: intact R3 and previous graph; exact R1B; matched exit samples."""
import hashlib,json,struct
from pathlib import Path
root=Path(__file__).resolve().parents[1]
a=root/'assets/animations'
c=json.loads((root/'tools/authoring/R1B/contract.json').read_text())
h=lambda b:hashlib.sha256(b).hexdigest()
def raw(name):
 b=(a/name).read_bytes();i=0
 while i<len(b):
  tag,n=struct.unpack_from('<HI',b,i);data=b[i+6:i+6+n];i+=6+n
  if tag==0xa090:
   assert struct.unpack_from('<34I',data,4)==tuple(range(34))
   return data[140:]
 raise AssertionError(name)
def node(data,j):
 return b''.join(data[i+j*12:i+(j+1)*12] for i in range(0,len(data),34*12))
for name,expected in {**c['unchanged'],**c['author']}.items():
 assert h((a/name).read_bytes())==expected,name
assert h((root/'src/TurnR3Data.hpp').read_bytes())==c['turn_R3_sha256']
for name,contract in c['exits'].items():
 b=raw(name);t=raw(contract['target'])
 assert len(b)==contract['frames']*34*12
 assert h(b[:contract['unchanged_prefix_frames']*34*12])==contract['unchanged_prefix_sha256']
 for j,sha in contract['unchanged_nodes'].items():assert h(node(b,int(j)))==sha,(name,j)
 for j in [26,27,28,30,31,32]:
  q=node(b,j);d=node(t,j)
  assert q[-24:-18]==d[-24:-18] and q[-12:-6]==d[:6],(name,j)
print('R1B: all 69 resources checked; seven exit seams and R3 unchanged')

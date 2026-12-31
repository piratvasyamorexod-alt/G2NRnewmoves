"""Contract for the approved offline candidate; never a live overlay."""
import struct,json,hashlib
from pathlib import Path
p=Path(__file__).resolve().parents[1]
v=p/'tools/authoring/VaultV1'
audit=json.loads((v/'audit.json').read_text())
b=(v/'T_G2NR_VAULT_R1.MAN').read_bytes()
assert hashlib.sha256(b).hexdigest()==audit['sha256']
def chunks(blob):
 out={};i=0
 while i<len(blob):
  tag,n=struct.unpack_from('<HI',blob,i);out[tag]=blob[i+6:i+6+n];i+=6+n
 assert i==len(blob)
 return out
d=chunks(b);h=d[0xa020];i=h.index(b'\n')+1
assert h[2:i]==b'T_G2NR_VAULT_R1\n'
assert struct.unpack_from('<III2f',h,i)==(1,54,34,50.,50.)
assert h[i+52:]==b'S_RUNL\n'
s=d[0xa090];assert struct.unpack_from('<35I',s)==(0xc63488c2,*range(34))
assert len(s)==140+54*408
r=chunks((p/'assets/animations/G2NR_SPRINT-S_RUNL.MAN').read_bytes())[0xa090]
for k,phase in ((0,4),(53,0)):
 for j in range(34):
  assert s[140+408*k+12*j:146+408*k+12*j]==r[140+408*phase+12*j:146+408*phase+12*j]
assert 483.9<audit['travel_cm']<484.1 and audit['triangle_clearance_cm']>0
assert audit['sample_rate_hz']==800 and audit['palm_drift_cm']<.5
assert not any('VAULT' in i['file'] for i in json.loads((p/'assets/animations/manifest.json').read_text())['entries'])
print('Vault V1 offline MAN: exact R1 rotation seams, 54 keys, authoring audit; no runtime substitution')

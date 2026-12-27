import sys,json,hashlib,struct,datetime
from pathlib import Path
P=Path(__file__).resolve().parent
sys.path.insert(0,str(P.parents[1]/'tools'))
from package import read_vdf,write_vdf
manifest=json.loads((P/'manifest.json').read_text())
assert len(manifest)==10
assets={}
for name,sha in manifest.items():
 b=(P/'assets'/name).read_bytes()
 assert hashlib.sha256(b).hexdigest()==sha and name.startswith('G2NR_R1CTST')
 assert b'G2NR_SPRINT' not in b
 assets[('_WORK','DATA','ANIMS','_COMPILED',name)]=(b,32)
assert len(list((P/'assets').iterdir()))==10
if len(sys.argv)==1:print('10 R1C resources verified');raise SystemExit(0)
sig,stamp,f=read_vdf(Path(sys.argv[1]).read_bytes())
dll=('SYSTEM','AUTORUN','R1C.DLL')
assert set(f)=={dll,('SYSTEM','AUTORUN','UNIONAPI.DLL')}
b=f[dll][0];off=struct.unpack_from('<I',b,60)[0]
assert b[:2]==b'MZ' and b[off:off+4]==b'PE\0\0' and struct.unpack_from('<H',b,off+4)[0]==0x14c
assert b'[R1C test 1.0]' in b
now=datetime.datetime.now(datetime.timezone.utc)
dos=((now.year-1980)<<25)|(now.month<<21)|(now.day<<16)|(now.hour<<11)|(now.minute<<5)|(now.second//2)
raw=write_vdf(sig,max(stamp,dos),{dll:f[dll]}|assets)
raw=b'R1C separate G-key test | requires main Union plugin'.ljust(256,b'\x1a')+raw[256:]
assert set(read_vdf(raw)[2])==set(assets)|{dll}
out=Path(sys.argv[2]);out.parent.mkdir(parents=True,exist_ok=True);out.write_bytes(raw)
print('R1C.vdf',len(raw),hashlib.sha256(raw).hexdigest())

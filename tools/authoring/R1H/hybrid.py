"""Generate R1H native clips from the verified R1F and R1G directories.
Only replace the 8 lower-body local rotation sample streams in G with F.
No uploaded code or build script is executed.
"""
import argparse,struct,hashlib
from pathlib import Path
import numpy as np
p=argparse.ArgumentParser()
p.add_argument('--f',type=Path,required=True)
p.add_argument('--g',type=Path,required=True)
p.add_argument('--out',type=Path,required=True)
args=p.parse_args()
args.out.mkdir(parents=True,exist_ok=True)
def chunks(b):
 i=0;z={}
 while i<len(b):
  tag,n=struct.unpack_from('<HI',b,i);assert i+6+n<=len(b);z[tag]=(i+6,n);i+=n+6
 assert i==len(b);return z
def samples(b):
 off,n=chunks(b)[0xa090]
 assert struct.unpack_from('<I',b,off)[0]==0xc63488c2
 assert struct.unpack_from('<34I',b,off+4)==tuple(range(34))
 assert (n-140)%(34*12)==0
 return np.frombuffer(b,dtype='<u2',offset=off+140,count=(n-140)//2).reshape(-1,34,6)
for f in sorted(args.f.glob('G2NR_SPRINT*')):
 if f.suffix not in ('.MAN','.MDH','.MSB'):continue
 a=f.read_bytes();b=bytearray((args.g/f.name).read_bytes())
 if f.suffix=='.MAN':
  off,n=chunks(a)[0xa090];assert chunks(a)==chunks(b)
  assert a[:off+140]==b[:off+140] and a[off+n:]==b[off+n:]
  x,y=samples(a),samples(b)
  assert np.array_equal(x[:,:,3:],y[:,:,3:]) and np.array_equal(x[:,:9],y[:,:9]) and np.array_equal(x[:,18:26],y[:,18:26])
  y[:,26:34,:3]=x[:,26:34,:3]
  assert np.array_equal(x[:,26:34],y[:,26:34])
 else:assert a==b
 (args.out/f.name).write_bytes(b)
 print(f.name,hashlib.sha256(b).hexdigest())

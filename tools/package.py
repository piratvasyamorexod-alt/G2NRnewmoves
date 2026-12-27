"""Build the installable VDF from the current Windows code build and pinned animation assets."""
import argparse
import datetime
import hashlib
import json
from pathlib import Path
import struct
import zipfile

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets" / "animations"
MANIFEST = json.loads((ASSETS / "manifest.json").read_text(encoding="utf-8"))
VERSION = MANIFEST["version"]
DIR, LAST = 0x80000000, 0x40000000
CODE_PATHS = {("SYSTEM","AUTORUN","G2NRSPRINT.DLL"), ("SYSTEM","AUTORUN","UNIONAPI.DLL")}
INSTALL = "Data/G2NRSprint.vdf"

def sha(blob):
    return hashlib.sha256(blob).hexdigest()

def read_vdf(data):
    signature = data[256:272]
    assert signature.startswith(b"PSVDSC_V2.00"), "Unsupported VDF signature"
    n, nfiles, stamp, size, offset, version = struct.unpack_from("<6I",data,272)
    assert version == 80 and 0 < n < 10000 and offset >= 296 and offset+80*n <= len(data)
    entries = []
    for i in range(n):
        name,p,l,t,a = struct.unpack_from("<64s4I",data,offset+i*80)
        entries.append((name.split(b"\0")[0].strip().decode("ascii").upper(),p,l,t,a))
    seen=set(); files={}
    def visit(i,prefix):
        while True:
            assert 0<=i<n and i not in seen; seen.add(i)
            name,p,l,t,a=entries[i]; path=prefix+(name,)
            if t&DIR:
                visit(p,path)
            else:
                assert p>=offset+80*n and p+l<=len(data) and path not in files
                files[path]=(data[p:p+l],a)
            if t&LAST: break
            i+=1
    visit(0,())
    assert len(seen)==n and len(files)==nfiles
    return signature,stamp,files

def write_vdf(signature, stamp, files):
    tree={}
    for path, value in files.items():
        sub=tree
        for part in path[:-1]:
            sub=sub.setdefault(part,{})
        assert path[-1] not in sub
        sub[path[-1]]=value
    entries=[];payload=[]
    def emit(sub):
        items=sorted(sub.items());start=len(entries);entries.extend([None]*len(items))
        for j,(name,value) in enumerate(items):
            last=LAST if j==len(items)-1 else 0
            if isinstance(value,dict):
                a=emit(value);entries[start+j]=(name,a,0,DIR|last,0)
            else:
                b,attr=value;i=len(payload);payload.append(b)
                entries[start+j]=(name,i,len(b),last,attr)
        return start
    emit(tree);head=296+80*len(entries);positions=[];p=head
    for b in payload:
        positions.append(p);p+=len(b)
    catalog=b"".join(name.encode("ascii").ljust(64,b" ")+struct.pack("<4I",a if t&DIR else positions[a],l,t,attr) for name,a,l,t,attr in entries)
    comment=f"G2NRSprint {VERSION} | Gothic II Union | G2NRnewmoves".encode("ascii")
    header=comment.ljust(256,b"\x1a")+signature+struct.pack("<6I",len(entries),len(payload),stamp,p-head,296,80)
    result=header+catalog+b"".join(payload)
    assert read_vdf(result)[2]==files
    return result

def load_assets():
    files={}
    for item in MANIFEST["entries"]:
        path=tuple(item["path"].split("/")); name=item["file"]
        assert path==("_WORK","DATA","ANIMS","_COMPILED",name)
        assert Path(name).name==name and name.startswith("G2NR_SPRINT") and name.endswith((".MDH",".MAN",".MSB"))
        p=ASSETS/name
        blob=p.read_bytes()
        assert len(blob)==item["size"] and sha(blob)==item["sha256"], f"Changed asset: {name}"
        assert path not in files
        files[path]=(blob,item["attributes"])
    assert len(files)==69
    assert {p.name for p in ASSETS.iterdir() if p.is_file()}=={p[-1] for p in files}|{"manifest.json"}
    return files

def check_dlls(files):
    assert set(files)==CODE_PATHS, "Unexpected files in code VDF"
    for path,(b,_) in files.items():
        assert b[:2]==b"MZ"
        off=struct.unpack_from("<I",b,60)[0]
        assert b[off:off+4]==b"PE\0\0" and struct.unpack_from("<H",b,off+4)[0]==0x14c, f"Not a Win32 DLL: {path}"
    assert f"[G2NRSprint {VERSION}]".encode() in files[("SYSTEM","AUTORUN","G2NRSPRINT.DLL")][0]

def check_snapshot(assets):
    snapshot=ROOT/"releases"/f"G2NRSprint-{VERSION}.zip"
    if "release_zip_sha256" not in MANIFEST and "source_vdf_sha256" not in MANIFEST:
        print("No released snapshot recorded; verified current animation manifest")
        return
    assert sha(snapshot.read_bytes())==MANIFEST["release_zip_sha256"]
    with zipfile.ZipFile(snapshot) as z:
        assert z.namelist()==[INSTALL] and z.testzip() is None
        raw=z.read(INSTALL)
    assert sha(raw)==MANIFEST["source_vdf_sha256"]
    _,_,files=read_vdf(raw)
    assert {p:files[p] for p in assets}==assets and set(files)==set(assets)|CODE_PATHS
    check_dlls({p:files[p] for p in CODE_PATHS})
    print(f"Verified published {VERSION} snapshot and all {len(assets)} animation resources")

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--check",action="store_true",help="Verify the pinned asset manifest and release snapshot")
    parser.add_argument("--code",type=Path)
    parser.add_argument("--out",type=Path,default=ROOT/"release")
    args=parser.parse_args()
    assets=load_assets();check_snapshot(assets)
    if args.check and not args.code:return
    if not args.code:parser.error("--code is required for packaging")
    sig,stamp,files=read_vdf(args.code.read_bytes());check_dlls(files)
    now=datetime.datetime.now(datetime.timezone.utc)
    dos=((now.year-1980)<<25)|(now.month<<21)|(now.day<<16)|(now.hour<<11)|(now.minute<<5)|(now.second//2)
    raw=write_vdf(sig,max(stamp,dos),files|assets)
    args.out.mkdir(parents=True,exist_ok=True)
    (args.out/"G2NRSprint.vdf").write_bytes(raw)
    archive=args.out/f"G2NRSprint-{VERSION}.zip"
    with zipfile.ZipFile(archive,"w",compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
        z.writestr(INSTALL,raw)
    with zipfile.ZipFile(archive) as z:
        assert z.namelist()==[INSTALL] and z.testzip() is None and z.read(INSTALL)==raw
    print("VDF SHA-256:",sha(raw),"ZIP SHA-256:",sha(archive.read_bytes()))

if __name__=="__main__":
    main()

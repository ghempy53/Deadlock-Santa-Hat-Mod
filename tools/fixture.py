"""Synthetic Source 2 split index. Original test data only, no game files."""
from pathlib import Path
import sys, json, zlib, struct
here = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(here/'source'))
from s2 import resource, kv3, ResourceName

def pack_fixture(root,moved=False,method=0):
    roster = json.loads((here/'source/roster.json').read_text())
    if moved:
        roster={k:v.replace('heroes_wip/','heroes_live/') for k,v in roster.items()}
    fake={hero:dict(m_strModelName=ResourceName(path[:-2]),m_eHeroDevelopmentState='EHeroDevState_Release')
          for hero,path in roster.items()}
    data=kv3(fake)
    if method:
        import ambient
        one,_,two=struct.unpack_from('<3I',data,72)
        a=ambient._compress(method,data[120:120+one])
        b=ambient._compress(method,data[120+one:120+one+two])
        h=bytearray(data[:120])
        struct.pack_into('<IHH',h,20,method,0,16384 if method==1 else 0)
        for at,n in [(52,len(a)+len(b)),(76,len(a)),(84,len(b))]:
            struct.pack_into('<I',h,at,n)
        data=bytes(h)+a+b
    files={'scripts/heroes.vdata_c':resource(0,[('DATA',data)])}
    for i,path in enumerate(roster.values()):
        files[path]=resource(1,[('DATA',kv3({'marker':i,'name':path}))])
    files['models/unrelated/skip.vmdl_c']=files[path]
    files['unrelated/private.txt']=b'ineligible'
    tree=bytearray()
    chunks={0:bytearray(),2:bytearray(),0x7fff:bytearray()}
    groups={}
    for i,(name,entry) in enumerate(files.items()):
        directory,stem=name.rsplit('/',1)
        base,ext=stem.rsplit('.',1)
        slot=[0,2,0x7fff][i%3]
        n=i%4
        info=struct.pack('<IHHIIH',zlib.crc32(entry),n,slot,len(chunks[slot]),len(entry)-n,65535)
        groups.setdefault(ext,{}).setdefault(directory,[]).append(base.encode()+b'\0'+info+entry[:n])
        chunks[slot]+=entry[n:]
    for ext,dirs in groups.items():
        tree+=ext.encode()+b'\0'
        for d,entries in dirs.items():
            tree+=d.encode()+b'\0'+b''.join(entries)+b'\0'
        tree+=b'\0'
    tree+=b'\0'
    inline=chunks.pop(0x7fff)
    header=struct.pack('<7I',0x55aa1234,2,len(tree),len(inline),0,0,0)
    root.mkdir(parents=True, exist_ok=True)
    (root/'pak01_dir.vpk').write_bytes(header+tree+inline)
    for slot,chunk in chunks.items():
        (root/f'pak01_{slot:03d}.vpk').write_bytes(chunk)
if __name__ == '__main__':
    root = Path(sys.argv[1])
    for i,name in enumerate(['raw','lz4','zstd']):
        pack_fixture(root/name,False,i)
        pack_fixture(root/(name+'-moved'),True,i)

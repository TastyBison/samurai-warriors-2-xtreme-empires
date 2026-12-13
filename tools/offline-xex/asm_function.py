from pathlib import Path
import re,sys
address=sys.argv[1].upper().removeprefix('0X')
directory=sys.argv[2] if len(sys.argv)>2 else 'empires-rex10/generated/default'
for p in Path(directory).glob('*recomp.*.cpp'):
    m=re.search(r'DEFINE_REX_FUNC\(sub_'+address+r'\) \{(.*?)(?=\nDEFINE_REX_FUNC|\Z)',p.read_text(),re.S)
    if m:
        print(p)
        pc=int(address,16)
        for line in m[1].splitlines():
            if line.startswith('loc_'):
                pc=int(line[4:].rstrip(':'),16)
                print(line)
            elif line.strip().startswith('// '):
                print(f'{pc:08X} {line.strip()[3:]}')
                pc+=4
        break

from pathlib import Path
import re, struct, bisect

root = Path(__file__).parent
data = (root / 'empires/82000600_.rdata.bin').read_bytes()
code = (root / 'empires/820D0000_.text.bin').read_bytes()
sources = {}
for match in re.finditer(rb'\.\\application\\ui\\[^\0]+\.cpp', data):
    sources[0x82000600 + match.start()] = match.group().decode('ascii')
funcs = []
for path in Path('empires-rex10/generated/default').glob('*recomp.*.cpp'):
    funcs += [(int(m.group(1),16),path.name) for m in re.finditer(r'DEFINE_REX_FUNC\(sub_([0-9A-F]+)\)',path.read_text())]
funcs.sort()
starts = [a for a,p in funcs]
known = {}
for offset in range(0,len(code)-3,4):
    address = 0x820D0000 + offset
    word = struct.unpack_from('>I',code,offset)[0]
    op,rt,ra,imm = word>>26,(word>>21)&31,(word>>16)&31,word&65535
    signed = imm if imm<32768 else imm-65536
    if op == 15:
        known[rt] = ((known.get(ra,0) if ra else 0)+(signed<<16))&0xffffffff
    elif op == 14:
        value = ((known.get(ra,0) if ra else 0)+signed)&0xffffffff
        if value in sources:
            index=bisect.bisect_right(starts,address)-1
            print(f'{address:08X} sub_{starts[index]:08X} {funcs[index][1]} {sources[value]}')
        known[rt]=value
    elif op in (18,19):
        known.clear()


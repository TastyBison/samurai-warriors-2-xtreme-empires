"""Reapply bounded particle-texture classification after regenerating PPC code."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
def patch():
    found=set()
    for f in (ROOT/'empires-sw4-ujiyasu/generated/default').glob('*recomp.*.cpp'):
        s=f.read_text();old=s
        for name,index,expression in [('821BAB88','r9','ctx.r11.u32 + ctx.r9.u32'),
                                      ('821B8BC8','r9','ctx.r9.u32 + ctx.r11.u32'),
                                      ('821BF648','r30','ctx.r11.u32 + ctx.r30.u32')]:
            a=s.find('DEFINE_REX_FUNC(sub_'+name+')')
            if a<0:continue
            found.add(name);e=s.find('DEFINE_REX_FUNC',a+20);b=s[a:e]
            m=b.index('ctx.r11.s64 = ctx.r11.s64 + 2936;');tail=b[m:]
            original='ctx.r11.u64 = REX_LOAD_U8('+expression+');'
            replacement='ctx.r11.u64 = ctx.'+index+'.u32 < 111 ? REX_LOAD_U8('+expression+') : 0; // SW4 private texture classifier'
            assert tail.count(original)==1 or replacement in tail
            b=b[:m]+tail.replace(original,replacement);s=s[:a]+b+s[e:]
        if s!=old:f.write_text(s)
    assert len(found)==3
if __name__=='__main__':patch()

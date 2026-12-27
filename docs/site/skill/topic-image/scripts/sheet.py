#!/usr/bin/env python3
"""把多张图拼成一张小样：sheet.py 输出.png 图1 图2 ..."""
import sys
from PIL import Image
o,*f=sys.argv[1:];w,h,g=615,410,8;s=Image.new('RGB',(2*w+g,((len(f)+1)//2)*(h+g)-g),'#181818')
for i,n in enumerate(f):
    m=Image.open(n).convert('RGB');m.thumbnail((w,h),1);s.paste(m,(i%2*(w+g)+(w-m.width)//2,i//2*(h+g)+(h-m.height)//2))
s.save(o)

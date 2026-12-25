import re

def rgb(s):
    if not isinstance(s,str) or not re.fullmatch('#[0-9A-Fa-f]{6}',s):raise ValueError('expected opaque 6-digit sRGB hex')
    return tuple(int(s[i:i+2],16) for i in [1,3,5])

def luminance(s):
    vals=[x/255 for x in rgb(s)]
    def f(c):return c/12.92 if c<=.04045 else ((c+.055)/1.055)**2.4
    return sum(f(x)*y for x,y in zip(vals,(.2126,.7152,.0722)))

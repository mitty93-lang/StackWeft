# SPDX-License-Identifier: MIT
"""BatchBalance | Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC
Input [padded token budget, sequence lengths]. Group original zero-based indices by descending length. Returns batches and total padding tokens."""
import json,sys

def solve(x):

 b,l=x
 if type(b)!=int or b<1 or type(l)!=list or any(type(i)!=int or not 0<i<=b for i in l):raise ValueError
 g=[]
 for i in sorted(range(len(l)),key=lambda i:-l[i]):
  if not g or (len(g[-1])+1)*l[g[-1][0]]>b:g.append([])
  g[-1].append(i)
 return [g,sum(len(t)*l[t[0]] for t in g)-sum(l)]

if __name__=='__main__':
 print('Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/StackWeft',file=sys.stderr)
 try:print(json.dumps(solve(json.load(sys.stdin)),allow_nan=False))
 except (KeyError,IndexError,ValueError,TypeError,OverflowError):sys.exit("Invalid input")

# English draughts. Negamax, capture quiescence. NODE_BUDGET only. MIT.
import json,os,sys,urllib.request,urllib.error
U=os.environ.get("MAKEFUN_ENV_URL") or sys.exit("no env")
NODE_BUDGET=12000
S,J=[[-1]*4 for _ in range(32)],[[-1]*4 for _ in range(32)]
for q in range(32):
 r,f=q//4,q%4*2+q//4%2
 for d,(dr,df) in enumerate(((1,-1),(1,1),(-1,-1),(-1,1))):
  for k,T in((1,S),(2,J)):
   a,b=r+dr*k,f+df*k
   if 0<=a<8 and 0<=b<8:T[q][d]=a*4+b//2
def nm(q):return"abcdefgh"[q%4*2+q//4%2]+str(q//4+1)
def ix(s):return(ord(s[1])-49)*4+(ord(s[0])-97)//2
def ld(p):
 b,sd,q=p.split();m=[0,0,0,0]
 for i,c in enumerate(b):
  if c!=".":
   m[c in"wW"]|=1<<i
   if c in"BW":m[2+(c=="W")]|=1<<i
 return m[0],m[2],m[1],m[3],sd=="w",int(q)
P=(0,1,3,6,10,15,21,0)
def ev(B,K,W,G,sd,q):
 s=0
 for m,k,sg in((B,K,1),(W,G,-1)):
  x=m
  while x:
   bit=x&-x;i=bit.bit_length()-1;x^=bit;rk,fl=i//4,i%4*2+i//4%2
   s+=sg*(300+min(fl,7-fl)+min(rk,7-rk) if k&bit else 100+P[rk if sg>0 else 7-rk])
 mat=((B&~K).bit_count()-(W&~G).bit_count())*100+(K.bit_count()-G.bit_count())*300
 s+=mat*(24-(B|W).bit_count())//48
 if q>24:s=s*(40-q)//16
 return -s if sd else s
def gen(B,K,W,G,sd):
 us,th=(B,W) if sd==0 else (W,B);oc,kg=B|W,K|G;lo=sd*2;caps=[]
 def jmp(i,king,oc,th,path):
  hit=0
  for d in range(0 if king else lo,4 if king else lo+2):
   land,mid=J[i][d],S[i][d]
   if land<0 or oc>>land&1 or th>>mid&1==0:continue
   hit=1;p2=path+nm(land)
   if not king and (land>=28 if sd==0 else land<4):caps.append(p2)
   else:jmp(land,king,oc^1<<mid,th^1<<mid,p2)
  if not hit and len(path)>2:caps.append(path)
 for i in range(32):
  if us>>i&1:jmp(i,kg>>i&1,oc^1<<i,th,nm(i))
 if caps:
  out=[]
  for p in caps:
   if p not in out:out.append(p)
  return out
 out=[]
 for i in range(32):
  if us>>i&1:
   for d in range(0 if kg>>i&1 else lo,4 if kg>>i&1 else lo+2):
    to=S[i][d]
    if to>=0 and oc>>to&1==0:out.append(nm(i)+nm(to))
 return out
def go(B,K,W,G,sd,q,path):
 fr,to=ix(path[:2]),ix(path[-2:]);tk=0
 if abs(ord(path[3])-ord(path[1]))>1:
  for n in range(0,len(path)-2,2):
   a,c=ix(path[n:n+2]),ix(path[n+2:n+4])
   tk|=1<<((a//4+c//4)//2*4+(a%4*2+a//4%2+c%4*2+c//4%2)//4)
 bit,land=1<<fr,1<<to
 if sd==0:
  king=K&bit;B&=~bit;K&=~bit;W&=~tk;G&=~tk;B|=land
  if king or to>=28:K|=land
 else:
  king=G&bit;W&=~bit;G&=~bit;B&=~tk;K&=~tk;W|=land
  if king or to<4:G|=land
 return B,K,W,G,1-sd,0 if tk else q+1
def sr(B,K,W,G,sd,q,ply,dep,a,b,nd):
 nd[0]+=1
 if nd[0]>nd[1]:return 0,1
 if q>=40 or ply>=400:return 0,0
 mv=gen(B,K,W,G,sd)
 if not mv:return ply-100000,0
 if dep<=0 and abs(ord(mv[0][3])-ord(mv[0][1]))<2:return ev(B,K,W,G,sd,q),0
 if dep<0:dep=0
 best,stop=-10**9,0
 for p in sorted(mv,key=lambda p:(-(len(p)>4),-abs(ord(p[-1])-ord(p[1])),p)):
  if nd[0]>nd[1]:stop=1;break
  sc,ab=sr(*go(B,K,W,G,sd,q,p),ply+1,dep-1,-b,-a,nd)
  if ab:stop=1;break
  sc=-sc
  if sc>best:best=sc
  if sc>a:a=sc
  if a>=b:break
 return (0,1) if stop else (best,0)
def choose(pos,legal):
 if len(legal)<2:return legal[0]
 st=ld(pos);order=sorted(legal);done=None
 for dep in range(1,10):
  nd,al,trial,bad=[0,NODE_BUDGET],-10**9,[],0
  for p in order:
   sc,ab=sr(*go(*st,p),1,dep-1,-10**9,-al,nd)
   if ab:bad=1;break
   sc=-sc;trial.append((p,sc));al=max(al,sc)
  if bad or not trial:break
  trial.sort(key=lambda t:-t[1]);order=[p for p,_ in trial];done=trial
  if trial[0][1]>90000:break
 top=done[0][1];best=min(a for a,s in done if s==top)
 return best if best in legal else legal[0]
def post(path,body):
 req=urllib.request.Request(U+path,json.dumps(body).encode(),{"content-type":"application/json"})
 try:
  with urllib.request.urlopen(req) as r:return json.load(r)
 except urllib.error.HTTPError as e:sys.exit(e.read().decode())
while 1:
 g=post("/game",{})
 if g["status"]=="done":break
 while g["status"]=="your_move":
  print("clock",g.get("clock_left_ms"),file=sys.stderr)
  g=post("/move",{"game":g["game"],"move":choose(g["position"],g["legal_moves"])})
 print(g.get("game"),g.get("outcome"),g.get("reason"),file=sys.stderr)
print(g.get("wins"),g.get("draws"),g.get("losses"),file=sys.stderr)

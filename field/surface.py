from datafield import *
import astc_encoder as ac
from PIL import Image,ImageFilter
from functools import lru_cache
@lru_cache(4)
def context(dim):
 return ac.ASTCContext(ac.ASTCConfig(ac.ASTCProfile.LDR,dim,dim,1,quality=0),threads=3)
def config(row):
 n,k,name,w,h,fmt,stream,tags=row
 if max(w,h)>=2048 or name in ['Default Mettalic(A)','WaterProNighttimeGradient','WaterProDaytimeGradient','WaterFresnel']:return
 if re.match(r'(?i)^(hair[-_]|SKIN_|Male_05|Hat-Small|eyelash|eyebrow)',name):return
 fac=2048//max(w,h)
 ground=any(t.startswith('m_')or t=='grass' for t in tags)
 color=any(t in ('m_DiffuseTexture','grass','_MainTex','_DetailAlbedoMap','_RockAlbedo','_DiffuseA','_BaseColor') for t in tags)
 decor=bool(re.search('I4HD|fe_village|fe_vil_base|Rock3$|Rock3_nmp|pile',name,re.I))
 dim=8 if ground or decor else 10 if color else 12
 return (w*fac,h*fac,dim,color,ground or decor)
def render(o,row):
 w,h,dim,color,detail=config(row)
 im=o.read().image.convert('RGBA').transpose(Image.Transpose.FLIP_TOP_BOTTOM)
 if color:
  alpha=im.getchannel('A')
  im=im.filter(ImageFilter.UnsharpMask(radius=1.1,percent=55 if detail else 34,threshold=4))
  im.putalpha(alpha)
 im=im.resize((w,h),Image.Resampling.BICUBIC)
 if color and detail:
  # A periodic material detail field in UV space. Preserve cutout and packed alpha.
  rng=np.random.default_rng(303+row[1])
  field=np.zeros((h,w),'f')
  wood=re.search('village|wood|bark|plank',row[2],re.I)
  for divisor,weight in [(2,2.5),(5,3.5),(13,2)]:
   x=max(2,w//(divisor*(5 if wood else 1)));y=max(2,h//divisor)
   u=rng.standard_normal((y,x),dtype='f')
   field+=np.array(Image.fromarray(np.pad(u,2,mode='wrap')).resize((w,h),Image.Resampling.BICUBIC,box=(2,2,x+2,y+2)))*weight
  rgb=np.array(im)
  rgb[:,:,:3]=np.clip(rgb[:,:,:3].astype('f')*(1+field[:,:,None]*.010)+field[:,:,None]*.42,0,255)
  im=Image.fromarray(rgb)
 out=bytearray()
 while True:
  x,y=im.size
  out+=context(dim).compress(ac.ASTCImage(ac.ASTCType.U8,x,y,data=im.tobytes()),ac.ASTCSwizzle.from_str('rgba'))
  if x==1 and y==1:return bytes(out)
  im=im.resize((max(1,x//2),max(1,y//2)),Image.Resampling.BOX)
def plan():
 return [v for v in sorted(json.load(open('catalog.json'))) if config(v)]
def fname(n,k):return n+'-'+str(k)
if __name__=='__main__':
 idx=int(sys.argv[1]);output=Path('tiles'+str(idx));output.mkdir(exist_ok=True)
 tasks=collections.defaultdict(list)
 for v in plan()[idx::4]:tasks[v[0]].append(v)
 count=0
 for n,rows in tasks.items():
  g=asset(n)
  for row in rows:
   k=row[1];o=g.objects[k];a=o.read_typetree()
   assert a['m_Name']==row[2] and a['m_Width']==row[3]
   dest=output/fname(n,k)
   if not dest.exists():dest.write_bytes(render(o,row))
   count+=1
   if count%25==0:print(idx,count,flush=True)
  del g;gc.collect()
 print('finished',count)

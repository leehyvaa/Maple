import json, os
from PIL import Image, ImageDraw
scenes=json.load(open('output/background-ruid/decor-layout.json',encoding='utf8'))
scale=0.5; W,H=960,540
for key,nodes in scenes.items():
 canvas=Image.new('RGBA',(W,H),(0,0,0,255))
 def render(node,px=0,py=0):
  t=node['t'];p=t['anchoredPosition'];x=px+p['x'];y=py+p['y'];r=t['RectSize'];pivot=t['Pivot']
  w=max(1,round(r['x']*scale));h=max(1,round(r['y']*scale))
  left=round(W/2+x*scale-pivot['x']*w);top=round(H/2-y*scale-(1-pivot['y'])*h)
  layer=Image.new('RGBA',(W,H));s=node['s']
  if s and s.get('Enable',True) and s.get('Color',{}).get('a',1)>0:
   ruid=s['ImageRUID']['DataId'];path='Docs/Assets/BackgroundRUID_20261005/'+ruid+'.png'
   if os.path.exists(path):
    art=Image.open(path).convert('RGBA').resize((w,h),Image.Resampling.LANCZOS)
    channels=art.split(); c=s.get('Color',dict(r=1,g=1,b=1,a=1))
    art=Image.merge('RGBA',tuple(channel.point(lambda p,f=c.get(k,1):round(p*f)) for channel,k in zip(channels,['r','g','b','a'])))
   else:
    c=s['Color'];art=Image.new('RGBA',(w,h),tuple(round(c[k]*255) for k in ['r','g','b','a']))
   if s.get('FlipX',False): art=art.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
   if s.get('FlipY',False): art=art.transpose(Image.Transpose.FLIP_TOP_BOTTOM)
   layer.alpha_composite(art,(left,top))
  children=[n for n in nodes if n['path'] and n['path'].rsplit('/',1)[0]==node['path']]
  for c in sorted(children,key=lambda c:c['order']):
   a=c['t'].get('AnchorsMin',{'x':.5,'y':.5})
   layer.alpha_composite(render(c,x+(a['x']-pivot['x'])*r['x'],y+(a['y']-pivot['y'])*r['y']))
  if node['mask']:
   clip=Image.new('L',(W,H));ImageDraw.Draw(clip).rectangle((left,top,left+w-1,top+h-1),fill=255)
   from PIL import ImageChops
   layer.putalpha(ImageChops.multiply(layer.getchannel('A'),clip))
  return layer
 canvas.alpha_composite(render(nodes[0]))
 canvas.convert('RGB').save('output/background-ruid/decor-'+key+'.jpg',quality=93)
sheet=Image.new('RGB',(1440,1296),'#15232a');d=ImageDraw.Draw(sheet)
for i,key in enumerate(scenes):
 im=Image.open('output/background-ruid/decor-'+key+'.jpg').resize((720,405))
 x=(i%2)*720;y=(i//2)*432;sheet.paste(im,(x,y+27));d.text((x+14,y+7),key,fill='white')
sheet.save('output/background-ruid/decor-composition.jpg',quality=95)

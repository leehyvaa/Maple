import json
from PIL import Image, ImageDraw
rows=json.load(open('output/background-ruid/decor2-details.json',encoding='utf8'))
for start in (0,18):
 canvas=Image.new('RGB',(1200,1080),'#63717b');d=ImageDraw.Draw(canvas)
 for i,row in enumerate(rows[start:start+18]):
  v=row['value']; im=Image.open('output/background-ruid/decor/'+v['id']+'.png').convert('RGBA');im.thumbnail((380,138))
  x=(i%3)*400;y=(i//3)*180;canvas.paste(im,(x+(400-im.width)//2,y+10),im)
  tags=v['tags']['tags'];d.text((x+8,y+150),str(start+i)+' '+v['id'][:8]+' '+str(tags.get('subPath',[])),fill='white')
 canvas.save('output/background-ruid/decor2-sheet-'+str(start)+'.jpg')
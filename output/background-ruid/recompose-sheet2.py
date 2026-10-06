import json,os
from PIL import Image,ImageDraw
rows=json.load(open('output/background-ruid/recompose-search2.json',encoding='utf8'))
for group,r in enumerate(rows):
 if r['status']!='fulfilled':continue
 data=r['value']['data']['results'];out=Image.new('RGB',(1200,880),'#647079');d=ImageDraw.Draw(out)
 for i,a in enumerate(data):
  p='output/background-ruid/recompose-'+a['id']+'.png'
  if not os.path.exists(p):continue
  im=Image.open(p).convert('RGBA');im.thumbnail((285,245))
  x=(i%4)*300;y=(i//4)*290;out.paste(im,(x+(300-im.width)//2,y),im)
  d.text((x+5,y+248),str(i)+' '+a['id'][:10],fill='white')
  d.text((x+5,y+265),str(a['payload']['width'])+'x'+str(a['payload']['height']),fill='white')
 out.save('output/background-ruid/recompose2-sheet-'+str(group)+'.jpg',quality=93)

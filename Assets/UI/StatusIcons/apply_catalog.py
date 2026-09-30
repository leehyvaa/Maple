"""Apply uploaded shared status art without adding gameplay skills or effects."""
import csv, json
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]
DATA = ROOT / 'RootDesk/MyDesk/Data/Catalogs'
def read(name):
    with (DATA/name).open(encoding='utf-8-sig', newline='') as f:
        reader=csv.DictReader(f); return reader.fieldnames, list(reader)
def write(name, headers, rows):
    with (DATA/name).open('w', encoding='utf-8', newline='') as f:
        writer=csv.DictWriter(f,fieldnames=headers,lineterminator='\n');writer.writeheader();writer.writerows(rows)
def upsert(rows, field, entry):
    old=next((r for r in rows if r[field]==entry[field]),None)
    if old is None: rows.append(entry)
    else: old.update(entry)
manifest=json.loads((ROOT/'Assets/UI/StatusIcons/manifest.json').read_text(encoding='utf-8'))
policy=json.loads((ROOT/'Assets/UI/StatusIcons/icon_policy.json').read_text(encoding='utf-8'))
assert manifest['groupCode']=='D3vBO'
ah, assets=read('PresentationAssetData.csv')
vh, variants=read('PresentationAssetVariantData.csv')
sh, statuses=read('CombatStatusPresentationData.csv')
lh, locales=read('LocaleCharacterData.csv')
kh, keys=read('ContentLocaleKeys.csv')
active_keys={item['assetKey'] for item in manifest['items']}
active_statuses=set(policy['activeIconIds'])|{row['statusId'] for row in policy['aliases']}
retired_ids={row['id'] for row in manifest.get('retiredResources',[])}
retired_keys={'STATUS.'+status_id+'.ICON' for status_id in retired_ids}-active_keys
removed_statuses=[r for r in statuses if r['statusId'] in retired_ids and r['statusId'] not in active_statuses]
removed_locale_keys={r[key] for r in removed_statuses for key in ('titleLocaleKey','descriptionLocaleKey')}
assets=[r for r in assets if r['assetKey'] not in retired_keys]
variants=[r for r in variants if r['logicalAssetKey'] not in retired_keys]
statuses=[r for r in statuses if r not in removed_statuses]
locales=[r for r in locales if not (r['Key'] in removed_locale_keys and r['Note']=='Shared status icon')]
keys=[r for r in keys if r['localeKey'] not in removed_locale_keys]
locales=[r for r in locales if not (r['Note']=='Shared status icon' and r['Key'] in ('status.temp_damage_taken.title','status.temp_damage_taken.description'))]
external_keys=set()
for source in DATA.glob('Locale*Data.csv'):
    if source.name=='LocaleCharacterData.csv': continue
    with source.open(encoding='utf-8-sig',newline='') as f: external_keys.update(r['Key'] for r in csv.DictReader(f))
for item in manifest['items']:
    assert item['status']=='uploaded' and len(item['ruid'])==32
    upsert(assets,'assetKey',dict(zip(ah,[item['assetKey'],'STATUS',item['id'].lower(),'ICON',item['name'],'sprite',item['ruid'],'IMAGE_RUID','','PARTY_STATUS_HUD','공용 효과 아이콘 · D3vBO · 전용 아이콘이 없는 동일 효과에 공유 사용'])))
    upsert(variants,'logicalAssetKey',dict(zip(vh,[item['assetKey'],'sprite',item['ruid'],item['ruid'],'PARTY_STATUS_HUD','','true'])))
by_id={item['id']:item for item in manifest['items']}
display_rows=[{'statusId':item['id'],'iconId':item['id'],'name':item['name'],'polarity':item['polarity']} for item in manifest['items']]+policy['aliases']
for index, display in enumerate(display_rows):
    item=by_id[display['iconId']]
    status_id=display['statusId']
    row=next((r for r in statuses if r['statusId']==status_id),None)
    title=row['titleLocaleKey'] if row else 'status.'+status_id.lower()+'.title'
    desc=row['descriptionLocaleKey'] if row else 'status.'+status_id.lower()+'.desc'
    if status_id=='TEMP_DAMAGE_TAKEN':
        title='status.shared.temp_damage_taken.title';desc='status.shared.temp_damage_taken.description'
    note='공용 그림: '+display['iconId']+'. 효과 ID·계산·중첩·해제 판정은 독립.'
    if display.get('compatibilityOnly'): note+=' 호환용 기본 대체; 현재 이벤트에서 부여하지 않음.'
    upsert(statuses,'statusId',{'statusId':status_id,'polarity':display['polarity'],'iconAssetKey':item['assetKey'],'titleLocaleKey':title,'descriptionLocaleKey':desc,'sortOrder':row['sortOrder'] if row else str(200+index),'enabled':'true','maintainerNote':note})
    for key,text in [(title,display['name']),(desc,display['name']+' 효과. 같은 계열의 효과와 공용 그림을 사용합니다.')]:
        old=next((r for r in locales if r['Key']==key),None)
        if old is None and key not in external_keys: upsert(locales,'Key',{'Key':key,'Source':text,'Note':'Shared status icon','ko':text,'en':status_id.replace('_',' ').title()})
        elif old is not None and key==title and status_id in ('TEMP_DAMAGE_DONE','TEMP_HEALING_DONE','TEMP_DAMAGE_REDUCTION'):
            old['Source']=text;old['ko']=text
        upsert(keys,'localeKey',{'localeKey':key})
for name,headers,rows in [('PresentationAssetData.csv',ah,assets),('PresentationAssetVariantData.csv',vh,variants),('CombatStatusPresentationData.csv',sh,statuses),('LocaleCharacterData.csv',lh,locales),('ContentLocaleKeys.csv',kh,keys)]:write(name,headers,rows)
print('Applied',len(manifest['items']),'shared icons for',len(display_rows),'status presentations')

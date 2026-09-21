"""Synchronize liveops command help and exact dataset counts, preserving unrelated rows."""
import csv
import io
import json
import subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
CAT=ROOT/'RootDesk/MyDesk/Data/Catalogs'
HELP={
 'accounts':('전체 계정 조회·내보내기. accounts help로 사용법을 확인하세요.','Browse and export account data. Run accounts help for usage.'),
 'opscase':('문의·장애·출시·이의신청 기록. opscase help로 사용법을 확인하세요.','Manage support, incidents, releases and appeals. Run opscase help.'),
 'opsrestrict':('게임 작업 제한: 프로필코드 MARKET/SHOP/EQUIPMENT 시간 사유. 0시간은 해제입니다.','Restrict new gameplay work: ProfileCode MARKET/SHOP/EQUIPMENT hours reason. Zero hours revokes.'),
 'opsbulk':('고정 대상 우편 보상. opsbulk help로 사용법을 확인하세요.','Fixed-recipient compensation mail. Run opsbulk help.'),
 'opsrole':('제작자 전용: UserId 또는 self READ/SUPPORT/OPERATIONS/REVOKE 사유.','Creator only: UserId or self READ/SUPPORT/OPERATIONS/REVOKE reason.'),
}
UI_TEXT={
 'ui.p2.command.result_timeout':('응답 시간 초과. 감사 기록과 작업 ID로 결과를 확인하세요.','Response timed out. Check the audit and job ID.'),
 'ui.p2.command.confirm_again':('명령 내용을 검토한 뒤 실행을 한 번 더 누르세요.','Review this command and press Execute again.'),
}

def sort_rows(rows,key):
 # Match the project's locale_catalog.cjs collation rather than Python's code-point ordering.
 source="let s='';process.stdin.on('data',v=>s+=v);process.stdin.on('end',()=>console.log(JSON.stringify(JSON.parse(s).sort((a,b)=>a.localeCompare(b,'en')))));"
 keys=json.loads(subprocess.check_output(['node','-e',source],input=json.dumps([r[key] for r in rows]),text=True,encoding='utf-8'))
 order={value:index for index,value in enumerate(keys)}
 rows.sort(key=lambda r:order[r[key]])
def read(name):
 p=CAT/(name+'.csv'); raw=p.read_bytes();r=csv.DictReader(io.StringIO(raw.decode('utf-8-sig')));return p,raw.startswith(b'\xef\xbb\xbf'),r.fieldnames,list(r)
def write(p,bom,fields,rows):
 out=io.StringIO(newline='');w=csv.DictWriter(out,fieldnames=fields,lineterminator='\n');w.writeheader();w.writerows(rows);p.write_text(out.getvalue(),encoding='utf-8-sig' if bom else 'utf-8',newline='')
def main():
 p,b,f,rows=read('CommandDefinitionData')
 for r in rows:
  if r['keyword'] in HELP:r['helpLocaleKey']='command.help.'+r['keyword']
 write(p,b,f,rows);command_count=len(rows)
 p,b,f,rows=read('LocaleOperationsData');keys={r['Key'] for r in rows}
 for keyword,(ko,en) in HELP.items():
  key='command.help.'+keyword
  if key not in keys:rows.append(dict(Key=key,Source='LIVEOPS_EXTENSION',Note='Operator command help',ko=ko,en=en))
 for key,(ko,en) in UI_TEXT.items():
  if key not in keys:rows.append(dict(Key=key,Source='LIVEOPS_EXTENSION',Note='Operator command state',ko=ko,en=en))
 rows=[r for r in rows if r['Key'] not in ('ui.operator.result.timeout','ui.operator.command.confirm')]
 sort_rows(rows,'Key')
 write(p,b,f,rows)
 p,b,f,rows=read('ContentLocaleKeys');keys={r['localeKey'] for r in rows}
 for keyword in HELP:
  key='command.help.'+keyword
  if key not in keys:rows.append({'localeKey':key})
 for key in UI_TEXT:
  if key not in keys:rows.append({'localeKey':key})
 rows=[r for r in rows if r['localeKey'] not in ('ui.operator.result.timeout','ui.operator.command.confirm')]
 sort_rows(rows,'localeKey')
 write(p,b,f,rows)
 p,b,f,rows=read('DataSetManifestData')
 for r in rows:
  if r['dataSetName']=='CommandDefinitionData':
   # Column names are read from the current manifest rather than inferred from position.
   r['minRows']=str(command_count)
 write(p,b,f,rows)
 print(f'liveops help={len(HELP)} command rows={command_count}')
if __name__=='__main__':main()

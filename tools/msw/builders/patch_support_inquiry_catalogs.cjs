const fs=require('node:fs');
const root='RootDesk/MyDesk/Data/Catalogs/';
const copy={
 case_export:['조사 자료 내보내기','Export Case Evidence'],case_back:['문의로 돌아가기','Back to Inquiry'],case_prev:['이전 조각','Previous Part'],case_next:['다음 조각','Next Part'],
 case_reference:['선택: 요청·탐험·거래 ID','Optional: request / run / trade ID'],case_purchase:['선택: MSW 구매 ID','Optional: MSW purchase ID'],
 case_hint:['내용을 전체 선택해 복사하고 모든 조각을 순서대로 보관하세요. 재조회 자료는 5분간 유지됩니다.','Select and copy the text. Save every part. Cached pages expire after 5 minutes.'],
 title:['문의하기','Contact Support'],inbox:['문의함','Support Inbox'],close:['닫기','Close'],
 BUG:['버그 신고','Bug Report'],FEEDBACK:['불편 사항','Feedback'],PAYMENT:['결제·보상','Purchase / Reward'],OTHER:['기타','Other'],
 body_hint:['언제 어디서 어떤 문제가 생겼는지 적어 주세요. 최대 600자. 이름·전화번호·이메일·비밀번호·결제 영수증은 적지 마세요.','Describe when and where the issue happened (up to 600 characters). Do not enter names, contacts, passwords or receipts.'],
 notice:['문의 처리를 위해 계정 코드·분류·내용·접수 시각을 운영자에게 전달하고 30일간 보관합니다. 선택 시 이번 접속의 최근 2시간·최대 500개 묶음 중 용량에 맞는 행동·오류 코드·요청/업무 ID·처리 시간·화면·버전 기록을 첨부합니다. 첨부 시 서버 응답 이력과 관련 저장 근거도 용량 한도 내에서 함께 보관합니다. PC 파일에는 저장하지 않습니다. 동의를 거부해도 게임은 이용할 수 있습니다.','For support we send your account code, category, message and time to the operator for 30 days. Optional activity covers up to 500 groups within 2 hours of this session, including action, error code, request/task IDs, timing, screen and versions within a size limit. When attached, bounded server response history and matching persisted evidence are retained too. No PC files are written. Declining does not prevent gameplay.'],
 accept:['위 문의 처리 안내를 확인하고 동의합니다','I have read and agree to the support notice'],
 attach:['선택: 최근 접속 기록 첨부 (아래에서 확인)','Optional: attach recent session activity (preview below)'],
 preview:['첨부 미리보기 · 수집 시점 기준 이전 초 / 행동 / 결과 / 반복 횟수(기간)','Attachment preview · seconds before capture / action / result / count (span)'],
 counts:['첨부 묶음 / 용량 제외 행동 / 메모리 한도 제외 행동 / 시간 만료 행동:','Attached groups / size-omitted actions / buffer-evicted actions / expired actions:'],
 frozen:['재전송 시 최초 전송의 기록과 상대 시각을 그대로 사용합니다.','Retries keep the original captured activity and relative times.'],
 not_attached:['기록 첨부 안 함','Activity is not attached'],
 server_records:['서버 지급·거래 기록은 아래 계정 조회에서 별도로 확인합니다. 첨부 기록과 기록 출처가 다릅니다.','Inspect the account below for separate server grant and trade records. They have a different source from this attachment.'],
 send:['발송','Send'],retry:['같은 문의 재확인','Retry Same Inquiry'],refresh:['새로고침','Refresh'],next:['다음 목록','Next Page'],inspect:['서버 기록·계정 조회','Server Records / Account'],
 guide:['문제의 재현 방법을 적어 주세요. 접수 완료 안내를 확인해야 발송이 완료됩니다.','Include steps to reproduce. Wait for a delivery confirmation.'],
 invalid:['문의 내용과 동의를 확인해 주세요. 내용은 최대 600자·1,800바이트입니다.','Check your message and consent. Limit: 600 characters / 1,800 bytes.'],
 unconfirmed:['접수가 확인되지 않았습니다. 잠시 후 같은 문의 재확인을 눌러 주세요. 기존 내용을 유지해 중복 접수를 방지합니다.','Delivery is unconfirmed. Retry the same inquiry shortly. Your original message is kept to avoid duplicates.'],
 failed:['조회하지 못했습니다. 잠시 후 새로고침해 주세요.','Could not load. Refresh shortly.'],
 loading:['처리 중…','Processing…'],sent:['운영자 문의함에 접수했습니다. 문의 번호:','Delivered to the operator inbox. Inquiry ID:'],
 select:['목록에서 문의를 선택하세요. 다음 목록으로 이어서 확인할 수 있습니다.','Select an inquiry. Use Next Page to continue.'],
 empty:['이 페이지에 표시할 문의가 없습니다. 다음 목록이 있으면 이어서 확인하세요.','No inquiries on this page. Continue if Next Page is available.'],
 forbidden:['문의함 조회 권한이 없습니다.','You do not have permission to view the inbox.'],
 unverified:['첨부: 클라이언트 참고 기록 (결제 완료·위반의 증거가 아닙니다)','Attachment: client diagnostic hints (not proof of payment or misconduct)'],
 loaded:['문의 내용을 불러왔습니다. 계정 조회는 현재 저장본을 보여 줍니다.','Inquiry loaded. Account inspection shows the currently persisted data.']
};
function csv(v){return /[,"\n\r]/.test(v)?'"'+v.replaceAll('"','""')+'"':v;}
const file=root+'LocaleCoreExperienceData.csv';
let lines=fs.readFileSync(file,'utf8').trimEnd().split(/\r?\n/);const header=lines.shift();
lines=lines.filter(x=>!x.startsWith('ui.support.'));
for(const [key,[ko,en]] of Object.entries(copy)) lines.push(['ui.support.'+key,'UI_SUPPORT_'+key.toUpperCase(),'Support inquiry',ko,en].map(csv).join(','));
lines.sort((a,b)=>a.split(',')[0].localeCompare(b.split(',')[0],'en'));fs.writeFileSync(file,header+'\n'+lines.join('\n')+'\n');
const keysFile=root+'ContentLocaleKeys.csv';let keys=fs.readFileSync(keysFile,'utf8').trimEnd().split(/\r?\n/);const kh=keys.shift();keys=[...new Set([...keys,...Object.keys(copy).map(k=>'ui.support.'+k)])];keys.sort((a,b)=>a.localeCompare(b,'en'));fs.writeFileSync(keysFile,kh+'\n'+keys.join('\n')+'\n');
const opsCopy={
 'command.help.accountinspect':['ProfileCode로 서버 저장 기록을 조회합니다. 구매 ID로 지급 영수증, ref:요청ID 또는 ref:업무ID로 보관 중인 기록을 대조합니다.','Inspects persisted server records by ProfileCode, with an optional purchase ID, or ref:requestId / ref:taskId for retained evidence.'],
 'ui.p2.admin2.purchase_id_optional':['구매 ID 또는 ref:요청/업무ID','Purchase ID or ref:request/task ID'],
 'ui.p2.admin2.invalid_purchase_id':['구매 ID는 120자 이내의 영문·숫자·_ : - . 만 입력하세요.','Purchase ID: up to 120 letters, digits, underscore, colon, hyphen or dot.'],
 'ui.p2.admin2.guide_ACCOUNT':['ProfileCode로 서버 저장 기록을 조회합니다. 구매 ID 또는 ref:요청ID / ref:업무ID를 입력하면 관련 기록을 대조합니다.','Inspect server records by ProfileCode. Enter a purchase ID or ref:requestId / ref:taskId to locate retained evidence.'],
 'ui.p2.admin2.account_note':['서버 지급·거래 기록과 현재 저장 상태를 조회합니다.\\n컬렉션별 최대 20건이며 전체 이력은 아닙니다.\\n선택한 구매 ID의 영수증은 별도로 확인합니다.','Server grant/trade records and persisted state.\\nUp to 20 entries per collection; not full history.\\nAn optional purchase ID reads one receipt separately.']
};
const opsFile=root+'LocaleOperationsData.csv';let ops=fs.readFileSync(opsFile,'utf8').trimEnd().split(/\r?\n/);const oh=ops.shift();
ops=ops.filter(l=>!Object.hasOwn(opsCopy,l.split(',')[0]));
for(const [key,[ko,en]] of Object.entries(opsCopy))ops.push([key,'OPS_ACCOUNT','Read-only server evidence',ko,en].map(csv).join(','));
ops.sort((a,b)=>a.split(',')[0].localeCompare(b.split(',')[0],'en'));fs.writeFileSync(opsFile,oh+'\n'+ops.join('\n')+'\n');
keys=[...new Set([...keys,...Object.keys(opsCopy)])].sort((a,b)=>a.localeCompare(b,'en'));fs.writeFileSync(keysFile,kh+'\n'+keys.join('\n')+'\n');
const requests=[['RequestSubmitSupportInquiry',2,0.033333,136],['RequestListSupportInquiries',3,0.2,137],['RequestReadSupportInquiry',5,0.5,138]];
const rateFile=root+'RequestRateLimitData.csv';let rates=fs.readFileSync(rateFile,'utf8').trimEnd().split(/\r?\n/);
for(const row of requests)if(!rates.some(l=>l.startsWith(row[0]+',')))rates.push(row.join(',')+',Support inquiry bounded endpoint,GameRequestBridgeSupportInquiryLogic');
fs.writeFileSync(rateFile,rates.join('\n')+'\n');
const routeFile=root+'UITransitionRouteData.csv';let routes=fs.readFileSync(routeFile,'utf8').trimEnd().split(/\r?\n/);const rh=routes.shift();
for(const name of ['OPEN_SUPPORT','OPEN_SUPPORT_INBOX'])if(!routes.some(l=>l.startsWith(name+',')))routes.push(name+',CROSS_FADE,NONE,true');
routes.sort((a,b)=>a.localeCompare(b,'en'));fs.writeFileSync(routeFile,rh+'\n'+routes.join('\n')+'\n');
const manifest=root+'DataSetManifestData.csv';let m=fs.readFileSync(manifest,'utf8');
for(const [name,count] of [['RequestRateLimitData',rates.length-1],['UITransitionRouteData',routes.length]])m=m.replace(new RegExp('^('+name+',[^,]+,[^,]+,)\\d+','m'),'$1'+count);
fs.writeFileSync(manifest,m);

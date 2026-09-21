const fs=require('node:fs');
const root='RootDesk/MyDesk/Data/Catalogs/';
const copy={
 privacy_hint:['이름, 연락처, 비밀번호 등은 문의에 적지 마세요.','Do not enter names, contact details or passwords.'],
 category_label:['분류 :','Category:'],body_label:['문의 내용','Message'],
 incident_label:['발생 시점 (선택)','Incident time (optional)'],
 incident_hint:['예: 약 5분 전, 약 1시간 전, 정확하지 않아도 괜찮습니다. 모르겠으면 비워두셔도 됩니다.','e.g. about 5 minutes ago, about 1 hour ago. An estimate is fine. Leave blank if unknown.'],
 incident_guide:['추신: 정확하지 않아도 괜찮습니다. 사건 발생 후 대략 어느 정도 시간이 지났는지 적어 주세요.','P.S. It does not need to be exact. Please estimate how much time has passed since the incident.'],
 incident_empty:['미기재','Not provided'],
 case_export:['통합 기록 내보내기','Export Combined Records'],case_back:['문의로 돌아가기','Back to Inquiry'],case_prev:['이전 조각','Previous Part'],case_next:['다음 조각','Next Part'],
 case_complete:['통합 완료. 입력칸 전체를 복사해 support_case_download.html에 붙여넣고 JSON 저장.','Complete. Copy all text into support_case_download.html and save JSON.'],
 case_sending:['통합 기록을 Discord로 전송 중입니다. PC에 자동 저장되기까지 잠시 기다려 주세요.','Sending combined records to Discord. Please wait for automatic saving on your PC.'],
 case_sent:['Discord 전송 완료. SupportExports 폴더에서 저장된 HTML을 확인하세요.','Discord delivery complete. Check SupportExports for the saved HTML.'],
 case_failed:['내보내기를 완료하지 못했습니다. PC/Discord 설정과 전송 상태를 확인한 뒤 다시 내보내세요.','Export did not complete. Check the PC/Discord setup and try exporting again.'],
 case_setup:['Discord 연결 설정이 없습니다. 운영 설정 안내에 따라 해당 실행 환경의 웹훅을 등록하세요.','Discord is not configured. Register the webhook for this execution environment.'],
 case_preview:['미리보기 / 전체 묶음 (전체 기록은 내보내기에 포함):','Preview / total groups (all retained records are included in export):'],
 case_reference:['선택: 요청, 탐험, 거래 ID','Optional: request / run / trade ID'],case_purchase:['선택: MSW 구매 ID','Optional: MSW purchase ID'],
 case_hint:['내용을 전체 선택해 복사하고 모든 조각을 순서대로 보관하세요. 재조회 자료는 5분간 유지됩니다.','Select and copy the text. Save every part. Cached pages expire after 5 minutes.'],
 title:['문의하기','Contact Support'],inbox:['문의함','Support Inbox'],close:['닫기','Close'],
 BUG:['버그/오류 제보','Bug / Error Report'],FEEDBACK:['게임 개선 의견','Game Improvement Feedback'],PAYMENT:['결제 및 재화','Payments and Currency'],OTHER:['기타','Other'],
 receipt_title:['접수가 완료되었습니다.','Your inquiry has been received.'],
 receipt_BUG:['소중한 제보 감사합니다.\n버그 재현 및 수정에 큰 도움이 됩니다. 빠른 시일 내에 개선하겠습니다.\n\n※ 건의 및 제보는 개별 답변이 어렵지만, 모든 내용을 빠짐없이 확인하고 있습니다.','Thank you for your report.\nIt helps us reproduce and fix bugs. We will work to improve the game as soon as possible.\n\nPlease note: We review every report and suggestion, although individual replies may not be possible.'],
 receipt_FEEDBACK:['소중한 의견 감사합니다.\n보내주신 제안은 개발팀에서 면밀히 검토하겠습니다.\n\n※ 건의 및 제보는 개별 답변이 어렵지만, 모든 내용을 빠짐없이 확인하고 있습니다.','Thank you for your feedback.\nOur development team will carefully review your suggestion.\n\nPlease note: We review every report and suggestion, although individual replies may not be possible.'],
 receipt_PAYMENT:['이용에 불편을 드려 죄송합니다.\n결제 및 재화 오류는 최우선으로 확인 중입니다. 조치 완료 시 게임 내 우편으로 안내드리겠습니다.\n\n※ 개별 조치가 필요한 문의는 확인까지 영업일 기준 1~2일 정도 소요될 수 있습니다.\n※ 개별 조치에 대한 답변은 게임 내 우편함에서 확인하실 수 있습니다.','We apologize for the inconvenience.\nPayment and currency issues receive priority review. We will notify you through in-game mail once action is complete.\n\nPlease allow approximately 1–2 business days for inquiries requiring individual action.\nReplies about individual actions can be found in your in-game mailbox.'],
 receipt_OTHER:['문의해 주셔서 감사합니다.\n남겨주신 내용은 담당자가 꼼꼼히 확인 후 처리하겠습니다.\n\n※ 개별 조치가 필요한 문의는 확인까지 영업일 기준 1~2일 정도 소요될 수 있습니다.\n※ 개별 조치에 대한 답변은 게임 내 우편함에서 확인하실 수 있습니다.\n※ 건의 및 제보는 개별 답변이 어렵지만, 모든 내용을 빠짐없이 확인하고 있습니다.','Thank you for contacting us.\nOur team will carefully review and handle your inquiry.\n\nPlease allow approximately 1–2 business days for inquiries requiring individual action.\nReplies about individual actions can be found in your in-game mailbox.\nWe review every report and suggestion, although individual replies may not be possible.'],
 receipt_confirm:['확인','OK'],
 body_hint:['어디서 어떤 문제가 생겼는지 적어 주세요. (최대 600자)','Describe where the issue happened and what went wrong (up to 600 characters).'],
 notice:['문의 해결을 위해 계정 코드, 문의 내용, 발생 시점, 접수 시각을 30일간 보관합니다. 선택한 게임 기록은 오류 확인에 함께 이용합니다. 동의를 거부할 수 있으며, 문의 접수만 제한되고 게임 이용에는 영향이 없습니다. 개인정보나 비밀번호는 적지 마세요.','We retain your account code, inquiry, incident estimate and receipt time for 30 days to resolve your request. Optional game records help investigate errors. You may decline; only inquiry submission is unavailable, not gameplay. Do not enter personal information or passwords.'],
 details:['자세히 보기','Details'],
 notice_detail:['- 문의 처리를 위해 계정 코드, 문의 분야, 문의 내용, 발생 시점, 접수 시각을 수집하며, 접수 시각 기준 2시간의 게임기록을 첨부합니다.\n\n- 문의 저장본은 MSW에 30일간 보관되며, Discord를 경유해 개발자 관리 서버에 보관됩니다.\n\n- 동의를 거부할 수 있으며 문의 접수는 제한되지만 게임 이용에는 영향이 없습니다.','- To handle your inquiry, we collect your account code, category, message, incident time and receipt time, and attach game records from the two hours preceding submission.\n\n- The inquiry record is retained in MSW for 30 days and stored on a developer-managed server via Discord.\n\n- You may decline. This prevents inquiry submission but does not affect gameplay.'],
 accept:['문의 처리에 필요한 정보와 게임 기록의 수집, 이용에 동의합니다.','I consent to collecting and using the information and game records needed to handle my inquiry.'],
 attach:['오류 확인용 게임 기록 첨부 (선택)','Optional: attach recent session activity (preview below)'],
 preview:['첨부 미리보기 ,  수집 시점 기준 이전 초 / 행동 / 결과 / 반복 횟수(기간)','Attachment preview ,  seconds before capture / action / result / count (span)'],
 counts:['첨부 묶음 / 용량 제외 행동 / 메모리 한도 제외 행동 / 시간 만료 행동:','Attached groups / size-omitted actions / buffer-evicted actions / expired actions:'],
 frozen:['재전송 시 최초 전송의 기록과 상대 시각을 그대로 사용합니다.','Retries keep the original captured activity and relative times.'],
 not_attached:['기록 첨부 안 함','Activity is not attached'],
 server_records:['서버 지급, 거래 기록은 아래 계정 조회에서 별도로 확인합니다. 첨부 기록과 기록 출처가 다릅니다.','Inspect the account below for separate server grant and trade records. They have a different source from this attachment.'],
 send:['발송','Send'],retry:['같은 문의 재확인','Retry Same Inquiry'],refresh:['새로고침','Refresh'],next:['다음 목록','Next Page'],inspect:['서버 기록, 계정 조회','Server Records / Account'],
 guide:['문제의 재현 방법을 적어 주세요. 접수 완료 안내를 확인해야 발송이 완료됩니다.','Include steps to reproduce. Wait for a delivery confirmation.'],
 invalid:['문의 내용과 동의를 확인해 주세요. 내용은 600자, 1,800바이트, 발생 시점은 80자, 240바이트까지입니다.','Check your message and consent. Message: 600 characters / 1,800 bytes. Incident estimate: 80 characters / 240 bytes.'],
 unconfirmed:['접수가 확인되지 않았습니다. 잠시 후 같은 문의 재확인을 눌러 주세요. 기존 내용을 유지해 중복 접수를 방지합니다.','Delivery is unconfirmed. Retry the same inquiry shortly. Your original message is kept to avoid duplicates.'],
 rate_limited:['문의는 30초 간격으로 발송할 수 있습니다. 잠시 후 다시 발송해 주세요.','Inquiries can be sent once every 30 seconds. Please try again shortly.'],
 daily_limited:['계정당 하루 10건까지 문의할 수 있습니다. 한국 시간 자정 이후 다시 발송해 주세요.','Each account can submit up to 10 inquiries per day. Please try again after midnight Korea time.'],
 failed:['조회하지 못했습니다. 잠시 후 새로고침해 주세요.','Could not load. Refresh shortly.'],
 loading:['처리 중…','Processing…'],sent:['운영자 문의함에 접수했습니다. 문의 번호:','Delivered to the operator inbox. Inquiry ID:'],
 select:['목록에서 문의를 선택하세요. 다음 목록으로 이어서 확인할 수 있습니다.','Select an inquiry. Use Next Page to continue.'],
 empty:['이 페이지에 표시할 문의가 없습니다. 다음 목록이 있으면 이어서 확인하세요.','No inquiries on this page. Continue if Next Page is available.'],
 forbidden:['문의함 조회 권한이 없습니다.','You do not have permission to view the inbox.'],
 unverified:['첨부: 클라이언트 참고 기록 (결제 완료, 위반의 증거가 아닙니다)','Attachment: client diagnostic hints (not proof of payment or misconduct)'],
 loaded:['문의 내용을 불러왔습니다. 계정 조회는 현재 저장본을 보여 줍니다.','Inquiry loaded. Account inspection shows the currently persisted data.']
};
function csv(v){return /[,"\n\r]/.test(v)?'"'+v.replaceAll('"','""')+'"':v;}
const file=root+'LocaleCoreExperienceData.csv';
// Preserve quoted multiline disclosure cells when regenerating the catalog.
let lines=fs.readFileSync(file,'utf8').match(/(?:[^\r\n"]|"(?:[^"]|"")*")+/g) || [];const header=lines.shift();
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
const requests=[['RequestSubmitSupportInquiry',4,2,136],['RequestListSupportInquiries',3,0.2,137],['RequestReadSupportInquiry',5,0.5,138]];
const rateFile=root+'RequestRateLimitData.csv';let rates=fs.readFileSync(rateFile,'utf8').trimEnd().split(/\r?\n/);
for(const row of requests)if(!rates.some(l=>l.startsWith(row[0]+',')))rates.push(row.join(',')+',Support inquiry bounded endpoint,GameRequestBridgeSupportInquiryLogic');
fs.writeFileSync(rateFile,rates.join('\n')+'\n');
const routeFile=root+'UITransitionRouteData.csv';let routes=fs.readFileSync(routeFile,'utf8').trimEnd().split(/\r?\n/);const rh=routes.shift();
for(const name of ['OPEN_SUPPORT','OPEN_SUPPORT_INBOX'])if(!routes.some(l=>l.startsWith(name+',')))routes.push(name+',CROSS_FADE,NONE,true');
routes.sort((a,b)=>a.localeCompare(b,'en'));fs.writeFileSync(routeFile,rh+'\n'+routes.join('\n')+'\n');
const manifest=root+'DataSetManifestData.csv';let m=fs.readFileSync(manifest,'utf8');
for(const [name,count] of [['RequestRateLimitData',rates.length-1],['UITransitionRouteData',routes.length]])m=m.replace(new RegExp('^('+name+',[^,]+,[^,]+,)\\d+','m'),'$1'+count);
fs.writeFileSync(manifest,m);

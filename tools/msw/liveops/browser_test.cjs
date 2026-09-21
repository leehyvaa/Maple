// Run with NODE_PATH pointing to a local Playwright installation; uses an isolated headless browser.
const {chromium}=require('playwright');
const {pathToFileURL}=require('node:url');
const path=require('node:path');
const assert=require('node:assert/strict');
(async()=>{
 const browser=await chromium.launch({channel:'msedge',headless:true});
 try{
  const page=await browser.newPage({viewport:{width:1440,height:1000}}),errors=[],network=[];
  page.on('pageerror',e=>errors.push(e.message));page.on('request',r=>{if(/^https?:/.test(r.url()))network.push(r.url());});
  await page.goto(pathToFileURL(path.join(__dirname,'index.html')).href);
  await page.locator('summary').first().click();
  const fixture=(id,gold,at)=>({kind:'DE_ACCOUNT_EXPORT',schemaVersion:1,exportId:id,worldId:'synthetic-world',environment:'MAKER',profileCode:'synthetic-user',observedAtUtcMs:at,complete:false,coverage:'SYNTHETIC_TEST_ONLY',domains:{
   PlayerCore:{status:'READABLE',data:{ownerProfileCode:'synthetic-user',expeditionName:'<img src=x onerror=alert(1)>한글'}},Resources:{status:'READABLE',data:{gold,wallet:{crystal:2}}},Characters:{status:'READABLE',data:{characters:{one:{characterId:'one',level:3},two:{characterId:'two',level:12}}}},Inventory:{status:'MISSING'}}});
  await page.locator('#paste').fill(JSON.stringify([fixture('old',100,1000),fixture('new',130,2000)]));
  await page.getByRole('button',{name:'붙여넣은 데이터 추가'}).click();
  assert.match(await page.locator('#status').innerText(),/계정 관측 2건/);
  await page.getByRole('button',{name:'synthetic-user',exact:true}).click();
  await page.locator('#baseline').selectOption('old');
  assert.match(await page.locator('#diff').innerText(),/"delta": 30/);
  assert.equal(await page.locator('img').count(),0);
  await page.locator('#field').fill('domains.Resources.data.gold');
  await page.locator('#threshold').fill('120');
  await page.locator('#onlyFlags').check();
  assert.match(await page.locator('#findings').innerText(),/CUSTOM_THRESHOLD/);
  await page.locator('#collectionApply').click();
  assert.match(await page.locator('#collectionTable tbody tr').first().innerText(),/two/);
  const [download]=await Promise.all([page.waitForEvent('download'),page.locator('#csv').click()]);assert.equal(download.suggestedFilename(),'accounts.csv');
  await page.locator('summary').nth(1).click();
  await page.locator('#rules').fill('{"domains.Resources.data.wallet.crystal":1}');await page.locator('#rulesApply').click();
  assert.match(await page.locator('#findings').innerText(),/wallet.crystal/);
  await page.locator('#mailTemplate').fill('mail-template');await page.locator('#targetCase').fill('case-test-1234');
  const [targets]=await Promise.all([page.waitForEvent('download'),page.locator('#targetsSave').click()]);assert.equal(targets.suggestedFilename(),'compensation-targets.json');
  assert.match(await page.locator('#targetStatus').innerText(),/1계정/);
  const content=fixture('content',140,3000);content.domains.RunHistory={status:'READABLE',data:{entries:{settlement:{settlementId:'settlement',dungeonId:'synthetic-dungeon',contentVersion:'v1',balanceVersion:'b1',settlementOutcome:'SUCCESS',summary:{gold:7}}}}};
  await page.locator('#paste').fill(JSON.stringify(content));await page.locator('#import').click();assert.match(await page.locator('#contentStats').innerText(),/synthetic-dungeon/);
  const [contentFile]=await Promise.all([page.waitForEvent('download'),page.locator('#contentCsv').click()]);assert.equal(contentFile.suggestedFilename(),'content-results.csv');
  await page.locator('#paste').fill(JSON.stringify({kind:'DE_LIVEOPS_HEALTH',schemaVersion:1,sampleId:'health-fixture',worldId:'synthetic-world',environment:'MAKER',observedAtUtcMs:2000,groups:[{operation:'Buy',code:'FAIL',successes:0,failures:5,latencyCount:1,latencyTotalMs:6000,latencyMaxMs:6000,latencyBuckets:[0,0,0,0,1,0],affectedProfiles:{'synthetic-user':2000}}]}));
  await page.locator('#import').click();assert.match(await page.locator('#alerts').innerText(),/FAILURE_RATE/);assert.match(await page.locator('#quality').innerText(),/6000/);
  const journal={kind:'DE_ACCOUNT_JOURNAL',schemaVersion:1,eventId:'journal-fixture',worldId:'synthetic-world',environment:'MAKER',profileCode:'synthetic-user',changes:[{path:'Resources.gold',before:100,after:130,delta:30}]};
  const activity={kind:'DE_ACCOUNT_ACTIVITY',schemaVersion:1,eventId:'activity-fixture',worldId:'synthetic-world',environment:'MAKER',profileCode:'synthetic-user',dayUtc:20000,createdAtUtcMs:0};
  await page.locator('#paste').fill(JSON.stringify([journal,activity]));await page.locator('#import').click();
  assert.match(await page.locator('#durableEconomy').innerText(),/Resources.gold/);assert.match(await page.locator('#durableDaily').innerText(),/activeAccounts/);
  const [journalFile]=await Promise.all([page.waitForEvent('download'),page.locator('#journalCsv').click()]);assert.equal(journalFile.suggestedFilename(),'durable-transactions.csv');
  await page.locator('#min').fill('200');assert.equal(await page.locator('#accounts tbody tr').count(),0);
  await page.locator('#clear').click();assert.match(await page.locator('#status').innerText(),/계정 관측 0건/);
  assert.deepEqual(errors,[]);assert.deepEqual(network,[]);
  await page.setViewportSize({width:390,height:844});
  assert.equal(await page.locator('h1').innerText(),'저장 데이터 분석');
  console.log(JSON.stringify({ok:true,checks:['local file load','JSON import','Unicode and inert HTML','selection','comparison','threshold','collection sort','CSV download','saved multi-field rules','compensation target download','content results','content CSV','failure alerts','latency table','durable journal','durable daily activity','durable CSV','numeric filter','clear','mobile viewport','no external requests','no page errors']}));
 }finally{await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});

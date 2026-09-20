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
  await page.locator('summary').click();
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
  await page.locator('#min').fill('200');assert.equal(await page.locator('#accounts tbody tr').count(),0);
  await page.locator('#clear').click();assert.match(await page.locator('#status').innerText(),/계정 관측 0건/);
  assert.deepEqual(errors,[]);assert.deepEqual(network,[]);
  await page.setViewportSize({width:390,height:844});
  assert.equal(await page.locator('h1').innerText(),'저장 데이터 분석');
  console.log(JSON.stringify({ok:true,checks:['local file load','JSON import','Unicode and inert HTML','selection','comparison','threshold','collection sort','CSV download','numeric filter','clear','mobile viewport','no external requests','no page errors']}));
 }finally{await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});

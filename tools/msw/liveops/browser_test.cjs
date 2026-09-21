const {spawn}=require('node:child_process');
const path=require('node:path');
const http=require('node:http');
(async()=>{
 let playwright;
 try{playwright=require('playwright');}catch(error){
  console.log(JSON.stringify({status:'BROWSER_UNVERIFIED',reason:'playwright_missing'}));
  process.exitCode=2;return;
 }
 const child=spawn(process.env.PYTHON||'python',[path.join(__dirname,'analytics.py'),'serve','--port','0','--idle-seconds','0','--no-browser'],{cwd:__dirname});
 let url='';
 child.stdout.on('data',chunk=>{const text=chunk.toString();const match=text.match(/http:\/\/127\.0\.0\.1:\d+\/#[^\s]+/);if(match)url=match[0];});
 const started=Date.now();
 while(!url&&Date.now()-started<10000)await new Promise(resolve=>setTimeout(resolve,100));
 if(!url){child.kill();console.log(JSON.stringify({status:'BROWSER_UNVERIFIED',reason:'server_start'}));process.exitCode=2;return;}
 const browser=await playwright.chromium.launch({channel:'msedge',headless:true}).catch(async()=>playwright.chromium.launch({headless:true}));
 try{
  const page=await browser.newPage();
  const errors=[],network=[];
  page.on('pageerror',error=>errors.push(error.message));
  page.on('request',request=>{if(!request.url().startsWith('http://127.0.0.1:'))network.push(request.url());});
  await page.goto(url);
  await page.getByRole('button',{name:'데모 보기'}).click();
  await page.getByRole('button',{name:'개요'}).click();
  await page.waitForFunction(()=>document.querySelector('#summary').textContent.includes('new_users'));
  const [download]=await Promise.all([page.waitForEvent('download'),page.locator('#csv').click()]);
  if(!download.suggestedFilename().endsWith('.csv'))throw Error('csv');
  await page.getByRole('button',{name:'분석기 종료'}).click();
  if(errors.length||network.length)throw Error(JSON.stringify({errors,network}));
  console.log(JSON.stringify({status:'PASS',checks:['open','demo','overview','csv','shutdown','no_external_request']}));
 }finally{await browser.close();child.kill();}
})().catch(error=>{console.error(error);process.exitCode=1;});

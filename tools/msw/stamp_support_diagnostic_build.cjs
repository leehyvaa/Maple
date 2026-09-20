// Stamp the exact authored script/catalog content before Maker refresh or publishing.
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto'),cp=require('node:child_process');
const root=path.resolve(__dirname,'../..');
const target=path.join(root,'RootDesk/MyDesk/Support/Domain/SupportInquiryPolicyLogic.mlua');
const files=[];
function walk(dir){for(const entry of fs.readdirSync(dir,{withFileTypes:true})){const p=path.join(dir,entry.name);if(entry.isDirectory())walk(p);else if(/\.(mlua|csv)$/.test(p))files.push(p);}}
walk(path.join(root,'RootDesk/MyDesk'));
const hash=crypto.createHash('sha256');
for(const p of files.sort()){let text=fs.readFileSync(p,'utf8').replace(/\r\n/g,'\n');if(p===target)text=text.replace(/property string (BuildId|ContentVersion|BalanceVersion) = "[^"]*"/g,'property string $1 = "STAMP"');hash.update(path.relative(root,p).replaceAll('\\','/'));hash.update('\0'+text+'\0');}
const revision=cp.execFileSync('git',['rev-parse','--short=10','HEAD'],{cwd:root,encoding:'utf8'}).trim();
const id=revision+'-'+hash.digest('hex').slice(0,12);
let original=fs.readFileSync(target,'utf8');
const exploration=fs.readFileSync(path.join(root,'RootDesk/MyDesk/Exploration/ManualExplorationLogic.mlua'),'utf8');
for(const name of ['ContentVersion','BalanceVersion']){
 const match=exploration.match(new RegExp('property string '+name+' = "([^"]+)"'));
 if(!match)throw new Error('Missing authored version: '+name);
 original=original.replace(new RegExp('property string '+name+' = "[^"]*"'),'property string '+name+' = "'+match[1]+'"');
}
fs.writeFileSync(target,original.replace(/property string BuildId = "[^"]*"/,'property string BuildId = "'+id+'"'),'utf8');
console.log(JSON.stringify({buildId:id,files:files.length}));

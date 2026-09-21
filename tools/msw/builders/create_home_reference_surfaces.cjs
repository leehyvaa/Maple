// Deterministic SVG originals for the approved 03-blue-soft-volume palette.
// Rasterize these vector UI primitives before importing; never recolor global assets.
const fs=require('node:fs');
const path=require('node:path');
const dir=path.resolve(__dirname,'../../../SourceAssets/redesign/ui-parts-v1/assets/home-reference');
fs.mkdirSync(dir,{recursive:true});
const parts=[];
const grad=(id,a,b)=>`<linearGradient id="${id}" x2="0" y2="1"><stop stop-color="${a}"/><stop offset="1" stop-color="${b}"/></linearGradient>`;
function save(id,w,h,defs,body){fs.writeFileSync(path.join(dir,id+'.svg'),`<svg xmlns="http://www.w3.org/2000/svg" width="${w}" height="${h}" viewBox="0 0 ${w} ${h}"><defs>${defs}</defs>${body}</svg>`);parts.push({id,width:w,height:h,file:'assets/home-reference/'+id+'.png'});}
function rect(x,y,w,h,rx,fill,stroke='none',sw=0){return `<rect x="${x}" y="${y}" width="${w}" height="${h}" rx="${rx}" fill="${fill}" stroke="${stroke}" stroke-width="${sw}"/>`;}
function facets(w,h){let s='';for(let y=0;y<h;y+=115)for(let x=0;x<w;x+=140){s+=`<path d="M${x} ${y}l70 115h-140Z" fill="${(x/140+y/115)%2?'#bac7df':'#142036'}" opacity=".025"/>`;}return s;}
save('home-ref-header',1920,102,grad('g','#43649e','#324870'),rect(0,0,1920,102,0,'url(#g)')+facets(1920,102)+'<path d="M0 1H1920" stroke="#86a9dc" stroke-opacity=".45"/><path d="M0 101H1920" stroke="#d7e3ef"/>');
save('home-ref-resource',720,72,grad('g','#2a3d61','#263550'),rect(1,1,718,70,35,'url(#g)'));
save('home-ref-window',1488,834,grad('g','#f7f9fc','#eaf0fa'),rect(2,3,1484,829,24,'url(#g)','#98aecb',2)+rect(5,6,1478,823,21,'none','#ffffff',3));
save('home-ref-league',976,800,grad('g','#2c3a53','#273347')+'<linearGradient id="fade" x2="0" y2="1"><stop stop-color="white"/><stop offset=".85" stop-color="black"/></linearGradient><mask id="fadeMask"><rect width="976" height="800" fill="url(#fade)"/></mask>',rect(1,1,974,798,12,'url(#g)','#7189aa',1.5)+`<clipPath id="c">${rect(3,3,970,794,10,'white')}</clipPath><g clip-path="url(#c)" mask="url(#fadeMask)" opacity="1.5">${facets(976,800)}</g>`);
save('home-ref-dock',1488,144,grad('g','#496594','#2e456c')+grad('rim','#a8bfdf','#4e6b98'),rect(2,5,1484,138,26,'#243857')+rect(2,2,1484,136,26,'url(#rim)')+rect(6,6,1476,128,22,'url(#g)'));
save('home-ref-facility',448,640,grad('g','#f4f3f0','#efefed'),rect(2,3,444,634,16,'url(#g)','#9eafc6',2)+rect(5,6,438,628,13,'none','#ffffff',2));
save('home-ref-facility-header',448,112,grad('g','#5978a9','#425d8c'),'<path d="M16 1H432Q447 1 447 16V111H1V16Q1 1 16 1Z" fill="url(#g)" stroke="#8ca8ce" stroke-width="1.5"/>'+facets(448,112));
const btnDefs=grad('g','#7489b3','#607298')+grad('rim','#c1d5ef','#6e86ae')+'<linearGradient id="shine" x2=".2" y2="1"><stop stop-color="#ffffff" stop-opacity=".8"/><stop offset=".32" stop-color="#e1efff" stop-opacity=".28"/><stop offset="1" stop-color="#aac4e8" stop-opacity="0"/></linearGradient>';
save('home-ref-button',320,128,btnDefs,rect(2,6,316,120,16,'#354968')+rect(2,2,316,119,16,'url(#rim)','#627da6',2)+rect(8,8,304,106,11,'url(#g)','#9fb6d8',1.5)+'<path d="M9 30V20Q9 9 22 9H298Q309 9 311 20L298 16H29Q19 16 17 36Z" fill="url(#shine)"/><path d="M18 17L95 10 132 112H87Z M230 12L309 18 278 111H203Z" fill="#d0e2ff" opacity=".035"/><path d="M20 112H298" stroke="#adc5e7" stroke-opacity=".35" stroke-width="2"/>');
save('home-ref-primary',448,146,grad('g','#548dec','#315bad')+grad('rim','#b2d3ff','#5e86ca')+'<linearGradient id="gloss" x2=".1" y2="1"><stop stop-color="#e0f4ff" stop-opacity=".85"/><stop offset="1" stop-color="#8cc8ff" stop-opacity="0"/></linearGradient>',rect(1,5,446,140,16,'#294574')+rect(3,3,442,137,15,'url(#rim)','#31558f',2)+rect(9,9,430,124,11,'url(#g)','#759ee1',2)+'<path d="M10 36V24Q10 10 26 10H423Q436 10 438 23L424 19H31Q22 19 19 39Z" fill="url(#gloss)"/>'+facets(448,146));
save('home-ref-row',924,52,grad('g','#6e88b5','#48618d')+grad('rim','#fbe17b','#e8c84c'),rect(1,1,922,50,11,'url(#rim)')+rect(4,4,916,44,8,'url(#g)')+'<clipPath id="rowClip">'+rect(4,4,916,44,8,'white')+'</clipPath><g clip-path="url(#rowClip)"><path d="M0 0L70 0 120 52H80Z M820 0H865L910 52H875Z" fill="white" opacity=".06"/></g>');
// Flat decorative silhouettes, unlike the beveled interactive icon family.
save('home-ref-leaf',64,64,'','<path d="M32 3L40 18 37 25 48 18 59 19 54 32 45 37 58 40 47 48 36 46 37 54 33 51 33 62 30 62 31 51 27 54 28 46 17 48 6 40 19 37 10 32 5 19 16 18 27 25 24 18Z" fill="#bfd3ee"/>');
save('home-ref-divider',408,3,'',rect(0,0,408,3,0,'#b2cbe7'));
save('home-ref-tree',64,64,'','<path d="M27 61 L28 42 C23 45 17 44 17 39 C9 42 4 35 8 29 C2 22 8 15 16 16 C14 8 23 4 28 9 C32 0 42 3 43 12 C52 8 60 16 55 23 C64 29 60 39 50 39 C48 45 39 43 36 41 L40 61 Z" fill="#bfd3ee"/>');
// The production button is an imagegen reference reconstruction. Keep this SVG
// as the earlier vector study; never overwrite the volume-v2 raster on rebuild.
const buttonPart=parts.find(p=>p.id==='home-ref-button');
Object.assign(buttonPart,{file:'assets/home-reference/home-ref-button-volume-v2.png',width:640,height:256,source:'imagegen-reference-reconstruction'});
// Render these SVGs at density 144 (2x their 72-DPI logical size), preserving
// alpha. The UI retains logical dimensions; fractional thin strokes are avoided.
for(const p of parts.filter(p=>['home-ref-resource','home-ref-dock','home-ref-row','home-ref-leaf','home-ref-divider'].includes(p.id))){
 Object.assign(p,{logicalWidth:p.width,logicalHeight:p.height,width:p.width*2,height:p.height*2,file:'assets/home-reference/'+p.id+'-smooth2x.png',rasterDensity:144});
}
// Production leaf now uses the reference-guided imagegen reconstruction.
Object.assign(parts.find(p=>p.id==='home-ref-leaf'),{width:256,height:256,file:'assets/home-reference/home-ref-leaf-stem.png',source:'imagegen-preserved-leaf-stronger-stem'});
fs.writeFileSync(path.join(dir,'parts.json'),JSON.stringify(parts,null,2)+'\n');
console.log(`Authored ${parts.length} reference surface SVGs in ${dir}`);

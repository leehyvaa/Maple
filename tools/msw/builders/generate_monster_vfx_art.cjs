'use strict';
// Original pixel artwork for the previously unmatched VFX. No downloaded art.
// This produces source sprites, not engine AnimationClip resources.
const fs = require('node:fs');
const path = require('node:path');
const crypto = require('node:crypto');
const {execFile} = require('node:child_process');
const {atomicReplace} = require('./dataset_generation_support.cjs');
const root = path.resolve(__dirname, '../../..');
const out = path.join(root, 'Assets/MonsterSkillVFX');
const evidence = JSON.parse(fs.readFileSync(path.join(root,'Docs/plan/Monster_Skill_RUID_Evidence.json'),'utf8'));
const plan = fs.readFileSync(path.join(root,'Docs/plan/Monster_Skill_Unique_VFX_Plan.md'),'utf8').split('\n');
const targets = evidence.rows.filter(r=>r.status==='UNMATCHED'||r.status==='PROVENANCE_HOLD');
const ramps = {
 water:['#244962','#36768b','#64b8c6','#a7e1df','#e0f6e9'],
 moss:['#2e4b3e','#54784e','#91b66b','#c3d991','#edf3c9'],
 dark:['#332c4c','#53426c','#856496','#b99bcc','#e5d2ec'],
 copper:['#633d38','#9b6145','#ce9560','#ecc18b','#f9e3b6'],
 fire:['#6a3547','#b55347','#ea8754','#f6be71','#fff0bd'],
 ice:['#304b70','#527ba1','#8ab8d1','#bfe5eb','#ecf7ed'],
 bone:['#514354','#897779','#bbaca0','#e3d5b6','#fbefcd'],
 stone:['#393d51','#606377','#919399','#bebbb0','#e9dfc5']
};
function draw(n, phase) {
 let grid=Array.from({length:64},()=>Array(64).fill(null));
 let pal=ramps[n>=76&&n<=87?'ice':n>=22&&n<=44?'fire':n>=93?'water':n<20?'moss':'dark'];
 const px=(x,y,c)=>{x=Math.round(x);y=Math.round(y);if(x>=2&&x<62&&y>=2&&y<62)grid[y][x]=c;};
 const poly=(pts,p=pal)=>{
  const inside=(x,y)=>{let c=false;for(let i=0,j=pts.length-1;i<pts.length;j=i++) {let a=pts[i],b=pts[j];if(((a[1]>y)!=(b[1]>y))&&(x<(b[0]-a[0])*(y-a[1])/(b[1]-a[1])+a[0]))c=!c;}return c;};
  for(let y=2;y<62;y++)for(let x=2;x<62;x++)if(inside(x,y)){
   let edge=!inside(x-1,y)||!inside(x+1,y)||!inside(x,y-1)||!inside(x,y+1);
   px(x,y,p[edge?0:Math.max(1,Math.min(4,4-Math.floor((y-Math.min(...pts.map(v=>v[1])))/7)))]);
  }
 };
 const oval=(cx,cy,rx,ry,p=pal,hollow=false)=>{for(let y=2;y<62;y++)for(let x=2;x<62;x++){
   let d=((x-cx)/rx)**2+((y-cy)/ry)**2;if(d<=1&&(!hollow||d>.72))px(x,y,p[d>.8?0:y<cy-ry/3?4:x<cx?3:2]);
 }};
 const line=(pts,width=2,c=pal[3])=>{for(let i=1;i<pts.length;i++){let[a,b]=[pts[i-1],pts[i]],steps=Math.max(Math.abs(a[0]-b[0]),Math.abs(a[1]-b[1]));for(let s=0;s<=steps;s++)for(let k=0;k<width;k++)for(let j=0;j<width;j++)px(a[0]+(b[0]-a[0])*s/(steps||1)+k,a[1]+(b[1]-a[1])*s/(steps||1)+j,c);}};
 const shard=(x,y,w,h,p=pal)=>poly([[x,y-h],[x+w,y],[x,y+h],[x-w,y]],p);
 const ring=(x,y,r,p=pal)=>oval(x,y,r,r,p,true);
 const flame=(x,y,s=1,p=ramps.fire)=>poly([[x,y-15*s],[x-3*s,y-6*s],[x-7*s,y-10*s],[x-6*s,y],[x-10*s,y+3*s],[x-5*s,y+10*s],[x+4*s,y+10*s],[x+8*s,y+4*s],[x+5*s,y-5*s],[x+1*s,y-1*s]],p);
 const foot=(x,y,s=1,p=pal)=>{oval(x,y+3*s,5*s,7*s,p);for(let k=0;k<3;k++)oval(x+(k-1)*4*s,y-5*s,2*s,3*s,p);};
 const fang=(x,y,flip=1,p=pal)=>poly([[x-6,y],[x+6,y],[x+4,y+flip*9],[x-2,y+flip*18]],p);
 const eye=(x,y,rx,ry)=>{oval(x,y,rx,ry,ramps.bone);oval(x,y,3,ry-2,ramps.dark);px(x-1,y-2,ramps.bone[4]);};
 const dust=(count,seed,p=pal)=>{for(let i=0;i<count;i++){let a=i*2.4+seed,r=13+((i*7+phase*3)%12);shard(32+Math.cos(a)*r,34+Math.sin(a)*r,1+(i%2),2,p);}};
 const t=phase, spread=[7,0,3][t];
 switch(n){
 case 1: oval(32,35,20+t,18-t,ramps.water,true);line([[14,26],[19+spread,32],[14,39]],2,ramps.water[4]);if(t===2)for(let i=0;i<5;i++)oval(12+i*10,53-(i%2)*3,2,3,ramps.water);break;
 case 2: poly([[13,29],[18,20],[27,16],[39,18],[46,27],[46,31],[13,31]],ramps.fire);oval(23,23,3,2,ramps.bone);oval(37,24,4,2,ramps.bone);foot(26+t*3,37+t*2,1,ramps.bone);foot(40+t*2,36+t*2,1,ramps.bone);line([[7,40],[11,29],[18,16]],1,ramps.fire[2]);if(t===2)dust(6,2,ramps.fire);break;
 case 3: for(let i=0;i<3;i++){let x=16+i*16,y=31+(i%2)*9;oval(x,y,7,10,ramps.moss,true);line([[x,y+8],[x-2,y+16]],2,ramps.moss[1]);if(t>0){line([[x-4,y],[x,y+4],[x+5,y-2]],2,ramps.moss[4]);}}if(t>0)dust(12,3,ramps.moss);break;
 case 6: for(let i=0;i<4;i++){line([[8,49-i*5],[54,39-i*5]],3,ramps.dark[1]);line([[12+i*12,49],[9+i*12,25-spread],[14+i*12,19-spread]],3,ramps.dark[2]);}for(let i=0;i<4;i++)poly([[10+i*12,28],[12+i*12,17],[16+i*12,26]],ramps.dark);break;
 case 9: eye(32,32,11,8);for(let i=0;i<4;i++){fang(17+i*10,11+spread,1,ramps.bone);fang(17+i*10,53-spread,-1,ramps.bone);}line([[12,14],[9,29],[11,48]],3,ramps.dark[1]);line([[51,14],[55,29],[53,48]],3,ramps.dark[1]);break;
 case 10: oval(34+t*3,33,17,10,ramps.moss);eye(39+t*3,31,7,6);for(let y of [27,34,41])line([[5,y],[17+t*3,y],[26+t*3,y-2]],2,ramps.moss[2]);if(t===2)for(let i=0;i<4;i++)oval(37+i*4,46-(i%2)*2,2,2,ramps.bone);break;
 case 12: poly([[32,12],[45-spread,23],[42,39],[32,51],[20+spread,39],[18+spread,23]],ramps.dark);line([[25,23],[36,29],[27,36],[36,42]],2,ramps.moss[3]);if(t===2)dust(6,12,ramps.dark);break;
 case 14: poly([[12-spread,24],[24,16],[24,34],[15,43],[10,36]],ramps.stone);poly([[30,12-spread],[45,15],[50,27],[34,25]],ramps.copper);poly([[36,38],[50+spread,31],[48+spread,49],[30,53]],ramps.water);break;
 case 15: fang(24,13+spread,1,ramps.copper);fang(40,18+spread,1,ramps.copper);line([[14,44],[28,44],[33,38],[40,42],[52,42]],2,ramps.copper[3]);if(t===2)dust(7,15,ramps.copper);break;
 case 16: for(let row=0;row<3;row++)for(let i=0;i<3;i++){let x=13+i*13+(row%2)*4,y=16+row*10+spread;poly([[x,y],[x+11,y],[x+10,y+8],[x+5,y+12],[x,y+7]],ramps.copper);}break;
 case 19: for(let r of [15,24,33])for(let a=-.65;a<.65;a+=.2){let b=a+.12;line([[12+Math.cos(a)*r,33+Math.sin(a)*r],[12+Math.cos(b)*r,33+Math.sin(b)*r]],2,ramps.water[3]);}line([[12,33],[45,14+t*11]],1,ramps.water[4]);if(t===2){line([[46,26],[52,26],[52,40],[46,40]],1,ramps.dark[3]);}break;
 case 22: poly([[32,25-spread],[24,19],[17,21],[14,29],[17,35],[32,49],[47,35],[50,29],[47,21],[40,19]],ramps.fire);line([[32,27],[28,33],[35,37],[30,44]],2,ramps.fire[4]);for(let i=0;i<4;i++)shard(10+i*14,15+(i%2)*40,1,2,ramps.fire);break;
 case 27: poly([[25,43],[39,43],[40,53],[24,53]],ramps.bone);line([[32,43],[31,34]],2,ramps.bone[0]);flame(32,28,t===0?.5:1);break;
 case 28: poly([[20,21],[38,17],[48,27],[50,38],[41,46],[23,44],[16,36]],ramps.copper);fang(20,42,-1,ramps.bone);oval(45,32,5,7,ramps.copper);line([[6,26],[17,27]],2,ramps.stone[2]);line([[6,43],[20,40]],2,ramps.stone[2]);if(t===2){line([[42,47],[33,52],[20,47]],2,ramps.stone[3]);}break;
 case 29: fang(21-spread,18,1,ramps.bone);fang(44+spread,48,-1,ramps.bone);flame(21,35,.65);flame(43,28,.55);break;
 case 32: if(t<2){poly([[23,24],[28,20],[38,21],[43,28],[45,42],[38,48],[24,46],[18,39]],ramps.stone);line([[24,24],[38,24]],2,ramps.fire[3]);}else{for(let i=0;i<7;i++)oval(16+i*5,33+(i%3)*5,7,6,ramps.stone);dust(11,32,ramps.fire);}break;
 case 34: poly([[11,37],[45,27],[54,31],[19,44]],ramps.dark);for(let i=0;i<5;i++){let x=17+i*8,y=29-(i%3)*5-t*3;shard(x,y,3,5,ramps.fire);}line([[15,39],[46,30]],2,ramps.fire[4]);break;
 case 36: for(let i=0;i<3;i++){let x=20+i*12;poly([[x-4,14+(i%2)*4],[x+5,14],[x+3,32],[x-2,43],[x-5,30]],ramps.fire);}line([[18,43],[31,48],[45,43]],2,ramps.fire[2]);break;
 case 37: poly([[10,31],[19,29],[26,26],[35,27],[50-spread,32],[38,34],[27,37],[17,34]],ramps.fire);if(t===2)line([[46,26],[43,29],[43,36],[47,39]],2,ramps.fire[3]);break;
 case 38: oval(32,33,15-spread/2,16-spread/2,ramps.fire);line([[20,22],[42,43]],4,ramps.stone[0]);line([[21,44],[42,23]],4,ramps.stone[0]);if(t===2)dust(8,38,ramps.fire);break;
 case 39: poly([[25,20],[36,18],[44,28],[43,43],[34,49],[22,45],[18,34]],ramps.stone);line([[25,21],[23,14],[31,10],[37,13]],2,ramps.copper[3]);line([[27,27],[27,43]],2,ramps.fire[2]);line([[21,32],[39,32]],2,ramps.fire[3]);if(t===2)dust(9,39,ramps.fire);break;
 case 41: line([[17,18],[13,24],[13,33],[17,40]],2,ramps.copper[3]);poly([[22,24],[34,24],[37,27],[37,32],[22,32]],ramps.copper);ring(39,28,6,ramps.water);line([[18,45],[18,42],[23,39],[28,42],[28,45]],2,ramps.stone[3]);line([[20,48],[40,48],[43,43]],2,ramps.stone[2]);break;
 case 44: foot(27+t*2,32,1,ramps.fire);foot(42+t*2,36,.85,ramps.fire);line([[5,21],[18,26]],3,ramps.fire[1]);line([[6,35],[17,37]],2,ramps.fire[2]);if(t===2)line([[23,47],[30,45],[40,48],[51,46]],2,ramps.fire[4]);break;
 case 46: for(let i=0;i<3;i++){let x=21+i*11,y=30+(i%2)*5;line([[x,y-11-spread],[x+8,y],[x,y+11+spread],[x-8,y],[x,y-11-spread]],2,ramps.dark[i+1]);}break;
 case 49: for(let i=0;i<5;i++){let a=i*1.26-1.5,x=32+Math.cos(a)*(13+spread),y=34+Math.sin(a)*(13+spread);poly([[32,34],[x-5,y],[x,y-8],[x+5,y],[32,43]],ramps.dark);}if(t===2)oval(32,34,14,18,ramps.dark,true);break;
 case 51: poly([[15,30],[18,23],[23,24],[24,19],[29,20],[31,17],[37,20],[40,21],[47,29],[43,43],[27,48],[19,41]],ramps.stone);shard(32,31,6,10,ramps.water);line([[29,22],[34,30],[28,35],[34,40]],2,ramps.dark[0]);if(t===2)dust(7,51,ramps.water);break;
 case 52: for(let i=0;i<3;i++){let x=16+i*12;poly([[x,12+spread],[x+10,12+spread],[x+10,27],[x+8,31],[x+2,31],[x,27]],ramps.bone);poly([[x,51-spread],[x+10,51-spread],[x+10,36],[x+8,33],[x+2,33],[x,36]],ramps.bone);}break;
 case 53: line([[12,22],[20,17],[40,19],[51,28],[46,40],[22,44],[12,36],[15,25]],5,ramps.bone[2]);poly([[34,39],[44,37],[40,53],[35,48],[31,54]],ramps.bone);ring(33,34,4,ramps.dark);poly([[28,34],[38,34],[38,42],[28,42]],ramps.dark);break;
 case 54: for(let i=0;i<4;i++){let x=10+i*13,y=27+(i%2)*8;oval(x,y,4,5,ramps.bone);px(x-1,y,ramps.dark[0]);px(x+2,y,ramps.dark[0]);line([[x-2,y+6],[x+2,y+6]],1,ramps.bone[2]);if(t===2)line([[x,y-8],[x+5,y-8]],1,ramps.dark[3]);}line([[6,46],[17,43],[30,45],[44,40],[57,41]],2,ramps.dark[3]);break;
 case 56: oval(32,34,24,12,ramps.copper,true);for(let i=0;i<12;i++){let a=i*Math.PI/6;line([[32+Math.cos(a)*22,34+Math.sin(a)*10],[32+Math.cos(a)*(t===1?12:18),34+Math.sin(a)*7]],2,ramps.copper[3]);}oval(32,36,9+t,4,ramps.dark,true);break;
 case 59: poly([[17,18],[23,21],[28,34],[39,39],[49,36],[44,45],[34,47],[23,41],[18,31]],ramps.copper);poly([[17,18],[22,24],[16,36],[12,41],[14,28]],ramps.moss);for(let i=0;i<5;i++)oval(22+i*5,31+i*2,2,2,ramps.dark);if(t===2)oval(35,51,18,3,ramps.dark);break;
 case 63: poly([[21+t*3,20],[37+t*3,21],[47,33],[39,44],[24,43],[16,31]],ramps.stone);line([[22,22],[31,31],[24,41]],2,ramps.stone[1]);line([[5,29],[15,29]],1,ramps.stone[2]);if(t===2)dust(5,63,ramps.stone);break;
 case 65: {let positions=[[19,21],[43,26],[31,44]];for(let i=0;i<3;i++){let[x,y]=positions[i];flame(x,y,.5,i===t?ramps.fire:ramps.dark);line([[x-9,y-8],[x-11,y-3],[x-8,y+3]],1,ramps.fire[i===t?4:1]);}}break;
 case 67: poly([[17,46],[22,51],[45,25],[48,15],[42,10],[34,13]],ramps.copper);for(let [x,y] of [[33,28],[41,20],[27,35]])poly([[x-4,y-4],[x+2,y-6],[x+5,y],[x,y+4],[x-5,y+1]],ramps.copper);if(t===2)dust(5,67,ramps.copper);break;
 case 68: poly([[16-spread,19],[32,23],[48+spread,19],[43,35],[48,49],[32,44],[16,49],[21,35]],ramps.dark);line([[18,21],[32,32],[46,21]],2,ramps.bone[3]);line([[18,47],[32,34],[46,47]],2,ramps.bone[3]);shard(32,33,5,5,ramps.water);break;
 case 70: poly([[20,46],[17,34],[12,27],[13,22],[18,25],[22,31],[20,14],[23,11],[27,30],[29,9],[33,9],[33,30],[38,12],[41,15],[37,32],[47,20],[50,23],[42,37],[39,48],[29,52]],ramps.moss);line([[25,36],[34,40],[38,35]],2,ramps.dark[2]);break;
 case 72: for(let pts of [[[32,32],[18-spread,24],[23,12],[34,20]],[[32,32],[42,14],[52,23],[44,34]],[[32,32],[50,43],[40,52],[30,44]],[[32,32],[22,50],[11,40],[20,30]]])poly(pts,ramps.bone);shard(32,32,5,5,ramps.dark);line([[22,23],[28,29],[42,43]],1,ramps.dark[2]);break;
 case 76: foot(29,25+t*6,1.55,ramps.ice);foot(38,33+t*6,.65,ramps.bone);line([[15,9],[20,23]],2,ramps.ice[2]);line([[49,9],[43,24]],2,ramps.ice[2]);if(t===2)line([[14,53],[31,49],[50,53]],2,ramps.ice[4]);break;
 case 77: for(let i=0;i<5;i++){let x=10+i*10,y=40-(i%2)*8;foot(x,y,.4,ramps.ice);if(i<=t+2)ring(x,y,5,ramps.ice);}line([[8,47],[20,45],[32,47],[48,42],[57,42]],1,ramps.ice[3]);break;
 case 78: poly([[16,12],[39,19],[51,45],[28,39]],ramps.ice);poly([[16,12],[12,17],[24,45],[28,39]],ramps.water);line([[23,19],[27,27],[33,28],[36,35]],1,ramps.ice[4]);if(t===2)dust(7,78,ramps.ice);break;
 case 79: poly([[9,44],[9,26+spread],[14,26+spread],[14,20+spread],[20,20+spread],[20,30],[26,30],[26,15+spread],[33,15+spread],[33,23],[39,23],[39,18+spread],[46,18+spread],[46,30],[52,30],[52,25+spread],[56,25+spread],[56,44],[43,49],[23,50]],ramps.ice);poly([[19,37],[24,35],[24,45],[19,43]],ramps.water);poly([[43,34],[48,35],[48,43],[43,45]],ramps.water);break;
 case 80: for(let y of [23,33,43])poly([[7,y],[40,y],[52,y-3],[58,y],[45,y+3],[7,y+3]],ramps.ice);break;
 case 81: for(let i=0;i<3;i++)for(let j=0;j<2;j++)foot(19+i*12,19+i*9+j*14,.45,ramps.ice);line([[11,24],[38,48]],1,ramps.ice[1]);line([[29,16],[55,40]],1,ramps.ice[2]);break;
 case 82: for(let i=0;i<4;i++){let x=13+i*12,y=34+(i%2)*4;oval(x,y,8,5,ramps.ice,true);}line([[28,30],[31,34],[28,37]],2,ramps.dark[0]);if(t>0){shard(29,24-t*2,2,3,ramps.ice);shard(32,45+t*2,2,2,ramps.ice);}break;
 case 84: fang(25,15+spread,1,ramps.ice);fang(37,48-spread,-1,ramps.ice);line([[24,20],[25,28]],1,ramps.ice[4]);line([[37,41],[36,33]],1,ramps.ice[4]);break;
 case 85: for(let i=0;i<3;i++)poly([[8,17+i*12],[22,14+i*12],[40,20+i*10],[55,29+i*9],[40,24+i*10],[22,19+i*12]],ramps.ice);if(t===2)for(let i=0;i<6;i++)shard(47+i%3*4,23+i*5,1,2,ramps.ice);break;
 case 87: line([[20,18],[41,18],[51,33],[41,48],[20,48],[10,33],[20,18]],3,ramps.dark[2]);for(let i=0;i<4;i++){shard(7+i*5,24-i*4-t,2,3,ramps.ice);shard(44+i*4,43+i*3+t,2,3,ramps.ice);}break;
 case 90: line([[15,16+t*3],[48,16+t*3]],3,ramps.dark[2]);for(let i=0;i<7;i++)line([[17+i*5,19+t*3],[17+i*5,24+t*3+(i%2)*3]],2,ramps.dark[3]);line([[18,40],[23,44],[28,40]],2,ramps.dark[3]);line([[37,40],[42,44],[47,40]],2,ramps.dark[3]);break;
 case 93: for(let i=0;i<6;i++)oval(32,14+i*6,3,3,ramps.bone);for(let i=0;i<4;i++){let y=19+i*8;line([[29,y],[21-spread,y-3],[14-spread,y],[18,y+5],[28,y+8]],3,ramps.bone[2]);line([[35,y],[43+spread,y-3],[50+spread,y],[46,y+5],[36,y+8]],3,ramps.bone[3]);}break;
 case 96: oval(36+t*2,33,17,20,ramps.copper);line([[31,16],[29,30],[35,49]],2,ramps.copper[1]);line([[43,18],[39,30],[44,45]],2,ramps.copper[3]);line([[6,25],[20,26]],2,ramps.water[1]);line([[6,43],[20,40]],2,ramps.water[2]);if(t===2)oval(19,50,4,2,ramps.copper);break;
 case 98: poly([[11,45],[19,34],[28,32],[24,42]],ramps.dark);poly([[19,39],[25,37],[51-spread,14+spread],[47-spread,25+spread]],ramps.bone);if(t===2)shard(50,18,2,4,ramps.water);break;
 case 99: {let arms=[[[8,42],[13,23],[23,20],[31,30]],[[56,42],[49,24],[40,22],[32,32]],[[27,9],[40,13],[40,23],[32,34]]];for(let i=0;i<3;i++){line(arms[i],5,ramps.dark[i===t?3:1]);if(i===t)for(let j=1;j<4;j++){let a=arms[i][j];oval(a[0]+2,a[1]+3,2,2,ramps.bone);}}}break;
 case 101: poly([[13,18],[22,20],[42,42],[39,46],[29,40],[22,33],[14,30],[10,23]],ramps.copper);poly([[50,18],[43,21],[23,42],[26,46],[36,39],[43,33],[51,29],[55,22]],ramps.water);if(t===2)line([[27,29],[31,33],[36,36]],1,ramps.bone[4]);break;
 case 103: poly([[55,24],[40,24],[28,28],[23,33],[28,36],[40,34],[50,37],[34,42],[17,40],[8,33],[14,25],[24,20],[36,20]],ramps.water);poly([[25,43],[19,48],[15,44],[13,54],[24,56],[32,49]],ramps.water);line([[47,29],[31,29],[25,33]],2,ramps.water[4]);break;
 default: throw new Error('Missing original drawing '+n);
 }
 let svg='<svg xmlns="http://www.w3.org/2000/svg" width="100%" height="100%" viewBox="0 0 64 64" shape-rendering="crispEdges">';
 for(let y=0;y<64;y++)for(let x=0;x<64;x++)if(grid[y][x])svg+=`<rect x="${x}" y="${y}" width="1" height="1" fill="${grid[y][x]}"/>`;
 return svg+'</svg>';
}
async function main(){
 const existing=path.join(out,'manifest.json');
 if(fs.existsSync(existing)&&JSON.parse(fs.readFileSync(existing,'utf8')).rows.some(r=>r.frames.some(f=>f.ruid)))throw new Error('Registered artwork exists. Preserve the manifest and author revisions in a separate output directory.');
 fs.mkdirSync(out,{recursive:true});
 let manifest={date:'2026-09-21',scope:'48 unmatched + 6 provenance holds',resourceType:'sprite',width:128,height:128,logicalGrid:64,style:'maple',animationClipRegistered:false,runtimeApplied:false,rows:[]};
 for(const r of targets){
  const n=Number(r.key.slice(-3)),dir=path.join(out,r.key);fs.mkdirSync(dir,{recursive:true});
  let row={key:r.key,skillId:r.skillId,name:r.name,priorStatus:r.status,shape:r.shape,planRow:plan.find(l=>l.startsWith('| '+r.key+' '))?.trim(),frames:[]};
  for(let phase=0;phase<3;phase++){
   const stem=path.join(dir,`frame-${phase}`);atomicReplace(stem+'.svg',Buffer.from(draw(n,phase),'utf8'));
   row.frames.push({phase,source:path.relative(root,stem+'.svg').replaceAll('\\','/'),png:path.relative(root,stem+'.png').replaceAll('\\','/'),ruid:null,role:'source frame; not a complete animation clip'});
  }manifest.rows.push(row);
 }
 const jobs=manifest.rows.flatMap(r=>r.frames);let cursor=0;
 await Promise.all(Array.from({length:3},async()=>{while(cursor<jobs.length){let f=jobs[cursor++];await new Promise((resolve,reject)=>execFile(process.execPath,[path.join(root,'.agents/skills/msw-painter/scripts/render.cjs'),'--type','svg','--in',path.join(root,f.source),'--out',path.join(root,f.png),'--width','128','--height','128'],{windowsHide:true},(err)=>err?reject(err):resolve()));f.sha256=crypto.createHash('sha256').update(fs.readFileSync(path.join(root,f.png))).digest('hex');f.bytes=fs.statSync(path.join(root,f.png)).size;}}));
 atomicReplace(path.join(out,'manifest.json'),Buffer.from(JSON.stringify(manifest,null,2)+'\n','utf8'));
 for(let page=0;page<3;page++){
  let rows=manifest.rows.slice(page*18,page*18+18);
  let html='<html><head><style>body{margin:0;background:#222634;color:#eee;font:12px sans-serif}.grid{display:grid;grid-template-columns:repeat(3,440px)}.card{height:157px;border:1px solid #4b5362;padding:5px}.frames{display:flex;gap:6px}.frames img{width:128px;height:128px;image-rendering:pixelated;background:repeating-conic-gradient(#33394b 0% 25%,#293042 0% 50%) 50%/16px 16px}</style></head><body><div class="grid">';
  for(let r of rows)html+=`<div class="card">${r.key} ${r.name}<div class="frames">`+r.frames.map(f=>`<img src="data:image/png;base64,${fs.readFileSync(path.join(root,f.png)).toString('base64')}"/>`).join('')+'</div></div>';
  atomicReplace(path.join(out,`review-${page+1}.html`),Buffer.from(html+'</div></body></html>','utf8'));
 }
 console.log(JSON.stringify({skills:manifest.rows.length,frames:jobs.length,output:out}));
}
main().catch(e=>{console.error(e);process.exitCode=1;});

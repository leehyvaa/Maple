'use strict';
const {scanMluaTokens}=require('./audit_mlua_extract.cjs');

function advanceBlock(stack,token) {
  if(token.kind!=='identifier')return;
  const value=token.value;
  if(['if','function','repeat','for','while'].includes(value))stack.push({kind:value,awaitingDo:['for','while'].includes(value)});
  else if(value==='do') {
    if(stack.at(-1)?.awaitingDo)stack.at(-1).awaitingDo=false;
    else stack.push({kind:'do'});
  } else if(value==='end'||value==='until')stack.pop();
}

function methodTokens(source,name) {
  const tokens=scanMluaTokens(source).filter(t=>t.kind!=='comment');
  for(let i=0;i<tokens.length;i++) {
    if(tokens[i].value!=='method'||tokens[i].kind!=='identifier')continue;
    if(tokens[i+2]?.value!==name||tokens[i+3]?.value!=='(')continue;
    let start=i+4,depth=1;
    while(start<tokens.length&&depth>0) {
      if(tokens[start].value==='(')depth++;
      if(tokens[start].value===')')depth--;
      start++;
    }
    const stack=[{kind:'method'}];
    for(let end=start;end<tokens.length;end++) {
      advanceBlock(stack,tokens[end]);
      if(stack.length===0)return tokens.slice(start,end);
    }
    throw Error(`Unclosed registry method ${name}`);
  }
  throw Error(`Missing registry method ${name}`);
}

function member(tokens,start) {
  if(tokens[start]?.kind!=='identifier')return null;
  let name=tokens[start].value,cursor=start+1;
  while(tokens[cursor]?.value==='.'&&tokens[cursor+1]?.kind==='identifier') {
    name+='.'+tokens[cursor+1].value;cursor+=2;
  }
  return {name,end:cursor};
}

function skipValue(tokens,start) {
  const delimiters=[],blocks=[];
  for(let i=start;i<tokens.length;i++) {
    const t=tokens[i],v=t.value;
    if(t.kind==='string')continue;
    if(delimiters.length===0&&blocks.length===0&&[',',';','}'].includes(v))return i;
    if(['(','[','{'].includes(v))delimiters.push(v);
    else if([')',']','}'].includes(v))delimiters.pop();
    advanceBlock(blocks,t);
  }
  throw Error('Unclosed registry field value');
}

function literalFields(tokens,start,add) {
  let cursor=start+1;
  while(tokens[cursor]?.value!=='}') {
    const key=tokens[cursor];
    if(!key)throw Error('Unclosed registry table');
    if([',',';'].includes(key.value)){cursor++;continue;}
    if(key.kind==='identifier')cursor++;
    else if(key.value==='['&&tokens[cursor+1]?.kind==='string'&&tokens[cursor+2]?.value===']')cursor+=3;
    else throw Error('Registry keys must be literal names; dynamic registration needs an explicit contract');
    if(tokens[cursor]?.value!=='=')throw Error('Registry fields must be named');
    add(key.kind==='identifier'?key.value:tokens[cursor-2].value);
    cursor=skipValue(tokens,cursor+1);
  }
  return cursor;
}

function readRegistry(source,methodName,bindings) {
  // Parse method blocks, member paths and table fields, never callback argument spellings.
  const tokens=methodTokens(source,methodName),keys=new Set();
  const add=key=>{if(keys.has(key))throw Error(`Duplicate registry key ${key}`);keys.add(key);};
  let found=false;
  for(let i=0;i<tokens.length;i++) {
    const path=member(tokens,i);
    if(!path)continue;
    const binding=bindings.find(name=>path.name===name||path.name.startsWith(name+'.'));
    if(!binding)continue;
    let cursor=path.end;
    if(path.name===binding&&tokens[cursor]?.value==='='&&tokens[cursor+1]?.value==='{') {
      i=literalFields(tokens,cursor+1,add);found=true;
    } else if(path.name.startsWith(binding+'.')&&tokens[cursor]?.value==='=') {
      add(path.name.slice(binding.length+1));found=true;
    } else if(path.name===binding&&tokens[cursor]?.value==='[') {
      let close=cursor+1,depth=1;
      for(;close<tokens.length&&depth>0;close++) {
        if(tokens[close].kind==='string')continue;
        if(tokens[close].value==='[')depth++;
        if(tokens[close].value===']')depth--;
      }
      if(tokens[close]?.value==='=') {
        if(tokens[cursor+1]?.kind!=='string'||tokens[cursor+2]?.value!==']')throw Error('Dynamic registry key cannot be verified');
        add(tokens[cursor+1].value);found=true;
      }
    }
  }
  if(!found)throw Error(`Missing static registry in ${methodName}`);
  return keys;
}

module.exports={readRegistry};

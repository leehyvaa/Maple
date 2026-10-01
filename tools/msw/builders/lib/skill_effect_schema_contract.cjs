'use strict';

function validateContractSchema(schema) {
  // Validate the validator's own definitions before rendering or accepting authored content.
  const fail=(at,reason)=>{throw Error(`skill schema ${at}: ${reason}`);};
  const object=(value,at)=>{if(!value||typeof value!=='object'||Array.isArray(value))fail(at,'object required');};
  const keys=(value,allowed,at)=>{object(value,at);for(const key of Object.keys(value))if(!allowed.includes(key))fail(`${at}.${key}`,'unknown schema keyword');};
  const list=(value,at)=>{
    if(!Array.isArray(value)||value.length===0)fail(at,'nonempty array required');
    if(new Set(value).size!==value.length)fail(at,'duplicate entries');
  };
  keys(schema,['version','root','operations','passives','statFields','unique'],'$');
  if(schema.version!==1)fail('version','unsupported contract version');
  list(schema.statFields,'statFields');
  for(const name of schema.statFields)if(typeof name!=='string'||name==='')fail('statFields','string names required');
  const predicate=(test,fields,at)=>{
    keys(test,['field','gt','lteField'],at);
    if(typeof test.field!=='string'||fields[test.field]?.type!=='number')fail(`${at}.field`,'numeric field reference required');
    if(test.gt==null&&test.lteField==null)fail(at,'comparison required');
    if(test.gt!=null&&(!Number.isFinite(test.gt)||test.gt>=fields[test.field].max))fail(`${at}.gt`,'finite reachable threshold required');
    if(test.lteField!=null&&fields[test.lteField]?.type!=='number')fail(`${at}.lteField`,'numeric field reference required');
    if(test.lteField!=null&&fields[test.field].min>fields[test.lteField].max)fail(at,'comparison cannot be satisfied');
  };
  const spec=(value,at)=>{
    keys(value,['fields','oneOf','variants','constraints'],at);
    object(value.fields,`${at}.fields`);
    if(Object.keys(value.fields).length===0)fail(`${at}.fields`,'fields required');
    for(const [name,field] of Object.entries(value.fields)) {
      const p=`${at}.fields.${name}`;
      keys(field,['type','required','min','max','integer','enum'],p);
      if(!['number','string','boolean','operations','stats'].includes(field.type))fail(`${p}.type`,'unknown field type');
      if(field.required!=null&&typeof field.required!=='boolean')fail(`${p}.required`,'boolean required');
      if(field.type==='number') {
        if(!Number.isFinite(field.min)||!Number.isFinite(field.max)||field.min>field.max)fail(p,'finite ordered bounds required');
        if(field.integer!=null&&typeof field.integer!=='boolean')fail(`${p}.integer`,'boolean required');
        if(field.integer&&Math.ceil(field.min)>Math.floor(field.max))fail(p,'integer range is empty');
      } else if(['min','max','integer'].some(k=>k in field))fail(p,'numeric keywords on nonnumeric field');
      if(field.enum!=null) {
        if(!['number','string','boolean'].includes(field.type))fail(`${p}.enum`,'scalar field required');
        list(field.enum,`${p}.enum`);
        for(const option of field.enum)if(typeof option!==field.type||field.type==='number'&&(!Number.isFinite(option)||option<field.min||option>field.max||field.integer&&!Number.isInteger(option)))fail(`${p}.enum`,'value does not match field contract');
      }
    }
    const fieldList=(names,p)=>{
      list(names,p);
      for(const name of names)if(typeof name!=='string'||!Object.hasOwn(value.fields,name))fail(p,`unknown field ${name}`);
    };
    if(value.oneOf!=null)fieldList(value.oneOf,`${at}.oneOf`);
    if(value.variants!=null) {
      object(value.variants,`${at}.variants`);
      const kinds=value.fields.kind?.enum;
      if(value.fields.kind?.type!=='string'||!kinds||kinds.length!==Object.keys(value.variants).length||kinds.some(k=>!Object.hasOwn(value.variants,k)))fail(`${at}.variants`,'kind enum and variant keys differ');
      for(const [kind,variant] of Object.entries(value.variants)) {
        const p=`${at}.variants.${kind}`;
        keys(variant,['required','allowed'],p);
        fieldList(variant.required,`${p}.required`);fieldList(variant.allowed,`${p}.allowed`);
        const required=[...variant.required,...Object.keys(value.fields).filter(k=>value.fields[k].required)];
        for(const name of required)if(!variant.allowed.includes(name))fail(`${p}.allowed`,`required field excluded: ${name}`);
        if(value.oneOf&&!value.oneOf.some(name=>variant.allowed.includes(name)))fail(p,'oneOf cannot be satisfied');
      }
    }
    if(value.constraints!=null) {
      if(!Array.isArray(value.constraints)||value.constraints.length===0)fail(`${at}.constraints`,'nonempty array required');
      value.constraints.forEach((constraint,index)=>{
        const p=`${at}.constraints[${index+1}]`;
        keys(constraint,['field','gt','lteField','when','activationModes'],p);
        const {when,activationModes,...comparison}=constraint;
        predicate(comparison,value.fields,p);
        if(when!=null) {
          if(!Array.isArray(when)||when.length===0)fail(`${p}.when`,'nonempty predicate array required');
          when.forEach((condition,i)=>predicate(condition,value.fields,`${p}.when[${i+1}]`));
        }
        if(activationModes!=null) {
          if(!at.startsWith('unique.'))fail(`${p}.activationModes`,'activation context is available only for unique definitions');
          list(activationModes,`${p}.activationModes`);
          for(const mode of activationModes)if(!['ACTIVE','PASSIVE','MIXED'].includes(mode))fail(`${p}.activationModes`,`unknown activation mode ${mode}`);
        }
      });
    }
  };
  spec(schema.root,'root');
  for(const group of ['operations','passives','unique']) {
    object(schema[group],group);
    if(Object.keys(schema[group]).length===0)fail(group,'definitions required');
    for(const [name,value] of Object.entries(schema[group]))spec(value,`${group}.${name}`);
  }
  const passives=schema.root.fields.passive?.enum;
  if(schema.root.fields.passive?.type!=='string'||!passives||passives.length!==Object.keys(schema.passives).length||passives.some(k=>!Object.hasOwn(schema.passives,k)))fail('root.fields.passive.enum','passive registry keys differ');
  for(const [name,value] of Object.entries(schema.operations)) {
    if(value.fields.op?.type!=='string'||value.fields.op.enum?.length!==1||value.fields.op.enum[0]!==name)fail(`operations.${name}.fields.op`,'operation discriminator mismatch');
  }
  for(const [name,value] of Object.entries(schema.passives)) {
    for(const [field,definition] of Object.entries(value.fields)) {
      const root=schema.root.fields[field];
      if(!root||root.type!==definition.type)fail(`passives.${name}.fields.${field}`,'root field/type mismatch');
      if(root.type==='number'&&(definition.min<root.min||definition.max>root.max))fail(`passives.${name}.fields.${field}`,'passive bounds exceed root contract');
    }
  }
  return schema;
}

module.exports={validateContractSchema};

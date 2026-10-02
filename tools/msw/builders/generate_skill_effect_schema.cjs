'use strict';
const fs = require('node:fs');
const path = require('node:path');
const {validateContractSchema}=require('./lib/skill_effect_schema_contract.cjs');
const {parseGenerationArgs,finalizeOutputs}=require('./dataset_generation_support.cjs');
const root = path.resolve(__dirname, '../../..');
const schemaPath = path.join(root, 'schemas/skill_effect_contract.json');
const outputPath = path.join(root, 'RootDesk/MyDesk/Skill/Policy/SkillEffectSchemaLogic.mlua');
function lua(value) {
  if (Array.isArray(value)) return `{${value.map(lua).join(',')}}`;
  if (value !== null && typeof value === 'object') return `{${Object.entries(value).map(([key,v])=>`[${JSON.stringify(key)}]=${lua(v)}`).join(',')}}`;
  return JSON.stringify(value);
}
function render(schema = JSON.parse(fs.readFileSync(schemaPath, 'utf8'))) {
  validateContractSchema(schema);
  const lines = ['@Logic', 'script SkillEffectSchemaLogic extends Logic', '', '\t-- Generated from schemas/skill_effect_contract.json; edit the schema and run the generator.'];
  for (const key of ['root','operations','passives','statFields','unique']) {
    if (key === 'unique') {
      lines.push(`\tproperty table ${key} = {`);
      for (const [name, definition] of Object.entries(schema[key]))
        lines.push(`\t\t[${JSON.stringify(name)}]=${lua(definition)},`);
      lines.push('\t}');
    } else lines.push(`\tproperty table ${key} = ${lua(schema[key])}`);
  }
  return lines.join('\n') + '\nend\n';
}
function check() {
  if (!fs.existsSync(outputPath) || fs.readFileSync(outputPath,'utf8').replace(/\r\n/g,'\n') !== render()) throw Error('Skill effect schema projection is stale; run node tools/msw/builders/generate_skill_effect_schema.cjs --publish');
}
module.exports = {render, check, schemaPath};
if (require.main === module) {
  const mode=process.argv.length===2 ? {mode:'check',stagingDir:null}
    : parseGenerationArgs(process.argv.slice(2),{rootDir:root,liveDir:path.dirname(outputPath)});
  const {readExecutionContract,validateUniqueParameters}=require('./lib/skill_effect_contract.cjs');
  const {readCsv}=require('./dataset_generation_support.cjs');
  // Authoring validates the source contract before replacing an intentionally stale projection.
  const contract=readExecutionContract(root, {checkProjection: false});
  const rows=readCsv(path.join(root,'RootDesk/MyDesk/Data/Catalogs/UniqueSkillEvolutionData.csv')).rows;
  for(const row of rows) {
    const parameters=JSON.parse(row.parametersJson);
    validateUniqueParameters(parameters,row.behaviorKey||row.familyId,row.stageSkillId,contract,row.activationMode);
    if((parameters.openingMp||0)>0 && (Number(row.stage)!==5 || row.activationMode==='PASSIVE'))throw Error(`${row.stageSkillId}: parameters.openingMp CAPSTONE_ACTIVE_REQUIRED`);
  }
  finalizeOutputs({mode,liveDir:path.dirname(outputPath),
    outputs:new Map([[path.basename(outputPath),render()]]),label:'skill-effect-schema'});
  console.log(`Skill effect schema projection OK; unique skills ${rows.length} validated`);
}

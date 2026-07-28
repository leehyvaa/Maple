const fs = require("node:fs");

const componentPath = "RootDesk/MyDesk/Player/PlayerResourceComponent.mlua";
const supportPath = "RootDesk/MyDesk/Player/PlayerResourceSupportLogic.mlua";

const keepOnComponent = new Set(["Hydrate", "GetData"]);
const keepBodyOnComponent = new Set(["MigrateToCurrent", "OfferFirstNormalEscapeRewardOnce", "ResolveBossMaterialPityOnce"]);

let component = fs.readFileSync(componentPath, "utf8").replace(/\r\n/g, "\n");
let support = fs.readFileSync(supportPath, "utf8").replace(/\r\n/g, "\n");

const methodRegex = /\t@ExecSpace\("ServerOnly"\)\n\tmethod ([^\n]+)\n([\s\S]*?)\n\tend\n/g;
const methods = [];
let match;
while ((match = methodRegex.exec(component)) !== null) {
  const signature = match[1];
  const body = match[2];
  const nameMatch = signature.match(/([A-Za-z0-9_]+)\s*\(/);
  if (!nameMatch) continue;
  methods.push({ signature, body, name: nameMatch[1] });
}

function toSupportBody(body) {
  return body
    .replace(/\bself:GetData\(\)/g, "owner:GetData()")
    .replace(/\bself:ValidatePayload\(\)/g, "_PlayerResourceSupportLogic:SupportValidatePayload(owner)")
    .replace(/\bself:ValidateWallet\(/g, "_PlayerResourceSupportLogic:SupportValidateWallet(owner, ")
    .replace(/\bself:ValidateVersionedTable\(/g, "_PlayerResourceSupportLogic:SupportValidateVersionedTable(owner, ")
    .replace(/\bself:IsNonNegativeInteger\(/g, "_PlayerResourceSupportLogic:SupportIsNonNegativeInteger(owner, ")
    .replace(/\bself:BuildInitialWallet\(\)/g, "_PlayerResourceSupportLogic:SupportBuildInitialWallet(owner)")
    .replace(/\bself:RefreshEnergy\(/g, "_PlayerResourceSupportLogic:SupportRefreshEnergy(owner, ")
    .replace(/\bself:ConsumeEnergy\(/g, "_PlayerResourceSupportLogic:SupportConsumeEnergy(owner, ")
    .replace(/\bself:RefundConsumedEnergy\(/g, "_PlayerResourceSupportLogic:SupportRefundConsumedEnergy(owner, ")
    .replace(/\bself\.PayloadJson/g, "owner.PayloadJson");
}

const newSupportMethods = [];
const newComponentMethods = [];

for (const method of methods) {
  if (keepOnComponent.has(method.name)) {
    newComponentMethods.push(`\t@ExecSpace("ServerOnly")\n\tmethod ${method.signature}\n${method.body}\n\tend\n`);
    continue;
  }
  if (keepBodyOnComponent.has(method.name)) {
    newComponentMethods.push(`\t@ExecSpace("ServerOnly")\n\tmethod ${method.signature}\n${method.body}\n\tend\n`);
    continue;
  }
  const returnType = method.signature.split(" ")[0];
  const paramList = method.signature.slice(method.signature.indexOf("(") + 1, -1);
  const supportName = `Support${method.name}`;
  if (!support.includes(`method ${returnType} ${supportName}`)) {
    const ownerParams = paramList === "" ? "any owner" : `any owner, ${paramList}`;
    newSupportMethods.push(
      `\t@ExecSpace("ServerOnly")\n\tmethod ${returnType} ${supportName}(${ownerParams})\n${toSupportBody(method.body)}\n\tend\n`
    );
  }
  const delegateParams = paramList === "" ? "self" : `self, ${paramList}`;
  newComponentMethods.push(
    `\t@ExecSpace("ServerOnly")\n\tmethod ${returnType} ${method.name}(${paramList})\n\t\treturn _PlayerResourceSupportLogic:${supportName}(${delegateParams})\n\tend\n`
  );
}

if (newSupportMethods.length > 0) {
  support = support.replace(/\nend\s*$/, "\n" + newSupportMethods.join("\n") + "end\n");
  fs.writeFileSync(supportPath, support);
}

const header = component.match(/^[\s\S]*?script PlayerResourceComponent extends Component\n\n/)[0];
const properties = component.match(/\tproperty[\s\S]*?(?=\n\t@ExecSpace)/)[0];
component = header + properties + "\n" + newComponentMethods.join("\n") + "\nend\n";
fs.writeFileSync(componentPath, component);
console.log("PlayerResource migration ok, support methods added:", newSupportMethods.length);

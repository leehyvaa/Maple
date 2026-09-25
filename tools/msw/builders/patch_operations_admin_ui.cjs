// Single source for the operator workspace. Legacy account/table patches delegate here.
const { UIBuilder } = require('./lib/project_ui_builder.cjs');
const { author } = require('./lib/operator_workspace_shell.cjs');
const { apply: applyEntityBudget } = require('./patch_operations_admin_entity_budget.cjs');
const b = UIBuilder.read('ui/OperationsAdminUI.ui');
author(b);
applyEntityBudget(b);
b.write('ui/OperationsAdminUI.ui');
console.log('operator workspace authored');

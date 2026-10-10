// Single source for the operator workspace. Legacy account/table patches delegate here.
const { UIBuilder } = require('./lib/project_ui_builder.cjs');
const { author, applyDataFreshness } = require('./lib/operator_workspace_shell.cjs');
const { apply: applyEntityBudget } = require('./patch_operations_admin_entity_budget.cjs');
const target = process.argv[2] || 'ui/OperationsAdminUI.ui';
const b = UIBuilder.read(target);
author(b);
applyEntityBudget(b);
// Re-authoring the shell must preserve the released viewport and category/search/row/pager geometry.
require('./patch_remaining_ui_qa.cjs').repairOperator(b);
require('./patch_labeled_action_buttons.cjs').applyLabeledActions(b, 'OperationsAdminUI');
require('./patch_operator_navigation_touch.cjs').applyNavigationTouch(b);
require('./patch_operator_long_text.cjs').applyOperatorLongText(b);
require('./patch_operator_footer_touch.cjs').applyOperatorFooterTouch(b);
require('./patch_operator_filter_touch.cjs').applyOperatorFilterTouch(b);
require('./patch_operator_account_reset_page.cjs').applyAccountResetPage(b);
require('./patch_operator_connection_page.cjs').applyConnectionPage(b);
require('./patch_operator_code_copy.cjs').applyOperatorCodeCopy(b);
require('./patch_operator_mail_asset_grid.cjs').applyMailAssetGrid(b);
applyDataFreshness(b);
b.write(target);
console.log('operator workspace authored');

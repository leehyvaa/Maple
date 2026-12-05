# -*- coding: utf-8 -*-
import json

trans6 = {
  'ui.maintenance.001': { 'ja': '"リクエスト失敗: "', 'zh-cn': '"请求失败: "', 'zh-tw': '"請求失敗: "', 'es': '"Fallo en la solicitud: "' },
  'ui.maintenance.002': { 'ja': 'サーバーデータ同期完了', 'zh-cn': '服务器数据同步完成', 'zh-tw': '伺服器數據同步完成', 'es': 'Sincronización de datos con el servidor completada' },
  'ui.maintenance.004': { 'ja': '変更完了 · 再同期中', 'zh-cn': '修改完成 · 重新同步中', 'zh-tw': '修改完成 · 重新同步中', 'es': 'Cambios completados · Resincronizando' },
  'ui.maintenance.005': { 'ja': 'サーバーデータ確認中', 'zh-cn': '正在确认服务器数据', 'zh-tw': '正在確認伺服器數據', 'es': 'Comprobando datos del servidor' },
  'ui.maintenance.006': { 'ja': '編成可能な隊員がいません。', 'zh-cn': '没有可编队的队员。', 'zh-tw': '沒有可編隊的隊員。', 'es': 'No hay miembros disponibles para la formación.' },
  'ui.maintenance.007': {
    'ja': '編成プリセットには互いに異なる隊員3名が必要です。',
    'zh-cn': '编队预设需要3名不同的队员。',
    'zh-tw': '編隊預設需要3名不同的隊員。',
    'es': 'Los preajustes de formación requieren 3 miembros diferentes.'
  },
  'ui.maintenance.008': { 'ja': '隊員選択', 'zh-cn': '选择队员', 'zh-tw': '選擇隊員', 'es': 'Seleccionar miembro' },
  'ui.maintenance.011': { 'ja': '"編成プリセット1 · 保存バージョン "', 'zh-cn': '"编队预设1 · 保存版本 "', 'zh-tw': '"編隊預設1 · 儲存版本 "', 'es': '"Preajuste de formación 1 · Versión guardada "' },
  'ui.maintenance.012': { 'ja': '"編成プリセット2 · 保存バージョン "', 'zh-cn': '"编队预设2 · 保存版本 "', 'zh-tw': '"編隊預設2 · 儲存版本 "', 'es': '"Preajuste de formación 2 · Versión guardada "' },
  'ui.maintenance.013': { 'ja': '"編成プリセット3 · 保存バージョン "', 'zh-cn': '"编队预设3 · 保存版本 "', 'zh-tw': '"編隊預設3 · 儲存版本 "', 'es': '"Preajuste de formación 3 · Versión guardada "' },
  'ui.maintenance.014': {
    'ja': '編成プリセットには互いに異なる隊員3名が必要です。',
    'zh-cn': '编队预设需要3名不同的队员。',
    'zh-tw': '編隊預設需要3名不同的隊員。',
    'es': 'Los preajustes de formación requieren 3 miembros diferentes.'
  },
  'ui.maintenance.015': {
    'ja': '同じ隊員を1つのプリセットに2度含めることはできません。',
    'zh-cn': '同一预设中不能重复包含同一队员。',
    'zh-tw': '同一預設中不能重複包含同一隊員。',
    'es': 'No se puede incluir al mismo miembro dos veces en un preajuste.'
  },
  'ui.maintenance.016': { 'ja': '編成プリセット1', 'zh-cn': '编队预设1', 'zh-tw': '編隊預設1', 'es': 'Preajuste de formación 1' },
  'ui.maintenance.017': { 'ja': '編成プリセット', 'zh-cn': '编队预设', 'zh-tw': '編隊預設', 'es': 'Preajuste de formación' },
  'ui.maintenance.018': { 'ja': '" 3人編成保存中"', 'zh-cn': '" 正在保存3人编队"', 'zh-tw': '" 正在儲存3人編隊"', 'es': '" Guardando formación de 3"' },
  'ui.maintenance.021': { 'ja': '" 装備がありません。"', 'zh-cn': '" 没有装备。"', 'zh-tw': '" 沒有裝備。"', 'es': '" No hay equipo."' },
  'ui.maintenance.022': { 'ja': '遠征隊員', 'zh-cn': '远征队员', 'zh-tw': '遠征隊員', 'es': 'Miembro de la expedición' },
  'ui.maintenance.023': { 'ja': 'なし', 'zh-cn': '无', 'zh-tw': '無', 'es': 'Ninguno' },
  'ui.maintenance.024': { 'ja': '軽傷', 'zh-cn': '轻伤', 'zh-tw': '輕傷', 'es': 'Herida leve' },
  'ui.maintenance.025': { 'ja': '重傷', 'zh-cn': '重伤', 'zh-tw': '重傷', 'es': 'Herida grave' },
  'ui.maintenance.026': { 'ja': '確認必要', 'zh-cn': '需要确认', 'zh-tw': '需要確認', 'es': 'Confirmación requerida' },
  'ui.maintenance.027': { 'ja': '武器', 'zh-cn': '武器', 'zh-tw': '武器', 'es': 'Arma' },
  'ui.maintenance.028': { 'ja': '防具', 'zh-cn': '防具', 'zh-tw': '防具', 'es': 'Armadura' },
  'ui.maintenance.029': { 'ja': '装飾品', 'zh-cn': '饰品', 'zh-tw': '飾品', 'es': 'Accesorios' },
  'ui.maintenance.030': { 'ja': '装備', 'zh-cn': '装备', 'zh-tw': '裝備', 'es': 'Equipo' },
  'ui.maintenance.031': { 'ja': '"装備 · "', 'zh-cn': '"装备 · "', 'zh-tw': '"裝備 · "', 'es': '"Equipo · "' },
  'ui.maintenance.032': { 'ja': '攻撃中心', 'zh-cn': '偏向攻击', 'zh-tw': '偏向攻擊', 'es': 'Enfoque en ataque' },
  'ui.maintenance.033': { 'ja': '生存中心', 'zh-cn': '偏向生存', 'zh-tw': '偏向生存', 'es': 'Enfoque en supervivencia' },
  'ui.maintenance.034': { 'ja': '探査中心', 'zh-cn': '偏向探查', 'zh-tw': '偏向探查', 'es': 'Enfoque en exploración' },
  'ui.maintenance.035': { 'ja': '採集中心', 'zh-cn': '偏向采集', 'zh-tw': '偏向採集', 'es': 'Enfoque en recolección' },
  'ui.maintenance.036': { 'ja': 'バランス成長', 'zh-cn': '均衡成长', 'zh-tw': '均衡成長', 'es': 'Crecimiento equilibrado' },
  'ui.maintenance.037': { 'ja': '直接設定', 'zh-cn': '自主配置', 'zh-tw': '自主配置', 'es': 'Configuración manual' },
  'ui.maintenance.038': { 'ja': '基本成長', 'zh-cn': '基础成长', 'zh-tw': '基礎成長', 'es': 'Crecimiento base' },
  'ui.maintenance.039': { 'ja': '力', 'zh-cn': '力量', 'zh-tw': '力量', 'es': 'Fuerza' },
  'ui.maintenance.040': { 'ja': '素早さ', 'zh-cn': '敏捷', 'zh-tw': '敏捷', 'es': 'Agilidad' },
  'ui.maintenance.041': { 'ja': '知力', 'zh-cn': '智力', 'zh-tw': '智力', 'es': 'Inteligencia' },
  'ui.maintenance.042': { 'ja': '体力', 'zh-cn': '体力', 'zh-tw': '體力', 'es': 'Vitalidad' },
  'ui.maintenance.043': { 'ja': '感覚', 'zh-cn': '感知', 'zh-tw': '感知', 'es': 'Sentido' },
  'ui.maintenance.044': { 'ja': '運', 'zh-cn': '幸运', 'zh-tw': '幸運', 'es': 'Suerte' },
  'ui.maintenance.045': {
    'ja': 'ダメージ減少計算情報なし',
    'zh-cn': '暂无伤害减免计算信息',
    'zh-tw': '暫無傷害減免計算資訊',
    'es': 'Sin información de cálculo de reducción de daño'
  },
  'ui.maintenance.046': { 'ja': '"装備DR · 物理 "', 'zh-cn': '"装备减免 · 物理 "', 'zh-tw': '"裝備減免 · 物理 "', 'es': '"RD de equipo · Físico "' },
  'ui.maintenance.047': { 'ja': '" / 魔法 "', 'zh-cn': '" / 魔法 "', 'zh-tw': '" / 魔法 "', 'es': '" / Mágico "' },
  'ui.maintenance.048': { 'ja': '"\n常時バフ含む · 物理 "', 'zh-cn': '"\n包含常驻增益 · 物理 "', 'zh-tw': '"\n包含常駐增益 · 物理 "', 'es': '"\nIncluye beneficio constante · Físico "' },
  'ui.maintenance.049': { 'ja': '"\n最終DR（上限80%） · 物理 "', 'zh-cn': '"\n最终减免（80%上限） · 物理 "', 'zh-tw': '"\n最終減免（80%上限） · 物理 "', 'es': '"\nRD final (límite 80%) · Físico "' },
  'ui.maintenance.051': {'ja': 'スキルの破片の交換は廃止されました。', 'zh-cn': '技能碎片兑换已停用。', 'zh-tw': '技能碎片兌換已停用。', 'es': 'El intercambio de fragmentos de habilidad se ha retirado.'},
  'ui.maintenance.054': {
    'ja': 'サーバーが所持数・装備状態・要求条件を再検証します。使用後に最新データへ自動同期されます。',
    'zh-cn': '服务器将重新验证持有量、佩戴状态与需求条件。使用后会自动同步至最新数据。',
    'zh-tw': '伺服器將重新驗證持有量、佩戴狀態與需求條件。使用後會自動同步至最新數據。',
    'es': 'El servidor vuelve a verificar la posesión, el estado de equipamiento y los requisitos. Se sincroniza automáticamente tras el uso.'
  },
  'ui.maintenance.055': { 'ja': 'スキルストーン使用\n', 'zh-cn': '使用技能石\n', 'zh-tw': '使用技能石\n', 'es': 'Usar piedras de habilidad\n' },
  'ui.maintenance.056': { 'ja': 'スキルストーンなし', 'zh-cn': '无技能石', 'zh-tw': '無技能石', 'es': 'Sin piedras de habilidad' },
  'ui.maintenance.057': {'ja': 'スキルの破片の交換は廃止されました。', 'zh-cn': '技能碎片兑换已停用。', 'zh-tw': '技能碎片兌換已停用。', 'es': 'El intercambio de fragmentos de habilidad se ha retirado.'},
  'ui.maintenance.058': {'ja': 'スキルの破片の交換は廃止されました。', 'zh-cn': '技能碎片兑换已停用。', 'zh-tw': '技能碎片兌換已停用。', 'es': 'El intercambio de fragmentos de habilidad se ha retirado.'},
  'ui.maintenance.059': { 'ja': '魔法刻印\n', 'zh-cn': '魔法铭刻\n', 'zh-tw': '魔法銘刻\n', 'es': 'Grabado mágico\n' },
  'ui.maintenance.060': { 'ja': '刻印呪文書なし', 'zh-cn': '无铭刻卷轴', 'zh-tw': '無銘刻卷軸', 'es': 'Sin pergaminos de grabado' },
  'ui.maintenance.061': { 'ja': '覚醒石使用\n', 'zh-cn': '使用觉醒石\n', 'zh-tw': '使用覺醒石\n', 'es': 'Usar piedra de despertar\n' },
  'ui.maintenance.062': { 'ja': '使用可能な覚醒石なし', 'zh-cn': '无可使用的觉醒石', 'zh-tw': '無可使用的覺醒石', 'es': 'Sin piedras de despertar disponibles' },
  'ui.maintenance.065': {
    'ja': 'スキルストーン使用リクエスト中',
    'zh-cn': '正在请求使用技能石',
    'zh-tw': '正在請求使用技能石',
    'es': 'Solicitando uso de piedra de habilidad'
  },
  'ui.maintenance.066': {'ja': 'スキルの破片の交換は廃止されました。', 'zh-cn': '技能碎片兑换已停用。', 'zh-tw': '技能碎片兌換已停用。', 'es': 'El intercambio de fragmentos de habilidad se ha retirado.'},
  'ui.maintenance.067': {
    'ja': '魔法刻印リクエスト中',
    'zh-cn': '正在请求魔法铭刻',
    'zh-tw': '正在請求魔法銘刻',
    'es': 'Solicitando grabado mágico'
  },
  'ui.maintenance.068': {
    'ja': '覚醒石使用リクエスト中',
    'zh-cn': '正在请求使用觉醒石',
    'zh-tw': '正在請求使用覺醒石',
    'es': 'Solicitando uso de piedra de despertar'
  },
  'ui.maintenance.077': { 'ja': '"負傷 "', 'zh-cn': '"负伤 "', 'zh-tw': '"負傷 "', 'es': '"Herida "' },
  'ui.maintenance.079': { 'ja': '"  ·  装備設定 "', 'zh-cn': '"  ·  装备设置 "', 'zh-tw': '"  ·  裝備設定 "', 'es': '"  ·  Configuración de equipo "' },
  'ui.maintenance.080': { 'ja': '"武器  "', 'zh-cn': '"武器  "', 'zh-tw': '"武器  "', 'es': '"Arma  "' },
  'ui.maintenance.081': { 'ja': '"\n防具  "', 'zh-cn': '"\n防具  "', 'zh-tw': '"\n防具  "', 'es': '"\nArmadura  "' },
  'ui.maintenance.082': { 'ja': '"\n装飾品  "', 'zh-cn': '"\n饰品  "', 'zh-tw': '"\n飾品  "', 'es': '"\nAccesorio  "' },
  'ui.maintenance.083': { 'ja': '"\n分類 "', 'zh-cn': '"\n分类 "', 'zh-tw': '"\n分類 "', 'es': '"\nCategoría "' },
  'ui.maintenance.084': { 'ja': '"  ·  装備 Lv."', 'zh-cn': '"  ·  装备 Lv."', 'zh-tw': '"  ·  裝備 Lv."', 'es': '"  ·  Equipo Nv."' },
  'ui.maintenance.087': {
    'ja': 'アバターリソースを読み込めませんでした。もう一度開いてください。',
    'zh-cn': '未能加载装扮资源，请重新打开。',
    'zh-tw': '未能載入裝扮資源，請重新開啟。',
    'es': 'Error al cargar los recursos del avatar. Por favor, abre de nuevo.'
  },
  'ui.maintenance.088': { 'ja': '主力', 'zh-cn': '主力', 'zh-tw': '主力', 'es': 'Principal' },
  'ui.maintenance.089': { 'ja': '補助', 'zh-cn': '辅助', 'zh-tw': '輔助', 'es': 'Secundario' },
  'ui.maintenance.090': { 'ja': 'その他', 'zh-cn': '其他', 'zh-tw': '其他', 'es': 'Otros' },
  'ui.maintenance.091': { 'ja': '成長 (', 'zh-cn': '成长 (', 'zh-tw': '成長 (', 'es': 'Crecimiento (' },
  'ui.maintenance.092': { 'ja': '成長方針', 'zh-cn': '成长方针', 'zh-tw': '成長方針', 'es': 'Política de crecimiento' },
  'ui.maintenance.093': { 'ja': '" · 成長 "', 'zh-cn': '" · 成长 "', 'zh-tw': '" · 成長 "', 'es': '" · Crecimiento "' },
  'ui.maintenance.096': { 'ja': '未確定成長なし', 'zh-cn': '无未确认的成长', 'zh-tw': '無未確認的成長', 'es': 'Sin crecimiento pendiente' },
  'ui.maintenance.097': { 'ja': '物理・力', 'zh-cn': '物理·力量', 'zh-tw': '物理·力量', 'es': 'Físico/Fuerza' },
  'ui.maintenance.098': { 'ja': '魔法・知力', 'zh-cn': '魔法·智力', 'zh-tw': '魔法·智力', 'es': 'Mágico/Inteligencia' },
  'ui.maintenance.099': { 'ja': '回復・知力', 'zh-cn': '恢复·智力', 'zh-tw': '恢復·智力', 'es': 'Sanación/Inteligencia' },
  'ui.maintenance.100': { 'ja': '自動', 'zh-cn': '自动', 'zh-tw': '自動', 'es': 'Automático' },
  'ui.maintenance.101': { 'ja': '"現在の方針: "', 'zh-cn': '"当前方针: "', 'zh-tw': '"當前方針: "', 'es': '"Política actual: "' },
  'ui.maintenance.102': { 'ja': '"  ·  未確定レベルアップ "', 'zh-cn': '"  ·  未确认升级 "', 'zh-tw': '"  ·  未確認升級 "', 'es': '"  ·  Subida de nivel sin confirmar "' },
  'ui.maintenance.103': {
    'ja': '\nプリセットを直接選択するか、以下のカスタム設定をご利用ください。',
    'zh-cn': '\n可直接选择预设，或使用下方的自定义设置。',
    'zh-tw': '\n可直接選擇預設，或使用下方的自訂設定。',
    'es': '\nElige un preajuste directamente o usa la configuración personalizada abajo.'
  },
  'ui.maintenance.104': { 'ja': '✓ カスタム設定', 'zh-cn': '✓ 自定义设置', 'zh-tw': '✓ 自訂設定', 'es': '✓ Configuración personalizada' },
  'ui.maintenance.105': { 'ja': 'カスタム設定', 'zh-cn': '自定义设置', 'zh-tw': '自訂設定', 'es': 'Configuración personalizada' },
  'ui.maintenance.106': {
    'ja': 'カスタム第1段階 · 主力ステータスを1つ選択してください。',
    'zh-cn': '自定义第1阶段 · 请先选择1项主力属性。',
    'zh-tw': '自訂第1階段 · 請先選擇1項主力屬性。',
    'es': 'Paso 1 personalizado · Elige 1 atributo principal primero.'
  },
  'ui.maintenance.107': {
    'ja': '完了 · 主力選択必要',
    'zh-cn': '完成 · 需要选择主力属性',
    'zh-tw': '完成 · 需要選擇主力屬性',
    'es': 'Completado · Selección de atributo principal requerida'
  },
  'ui.maintenance.108': { 'ja': '"カスタム第2段階 · 主力 "', 'zh-cn': '"自定义第2阶段 · 主力 "', 'zh-tw': '"自訂第2階段 · 主力 "', 'es': '"Personalización paso 2 · Principal "' },
  'ui.maintenance.109': {
    'ja': ' を除き、補助ステータスを2つ選択してください。( ',
    'zh-cn': ' 除外，请选择2项辅助属性。( ',
    'zh-tw': ' 除外，請選擇2項輔助屬性。( ',
    'es': ' excluido, selecciona 2 atributos secundarios. ( '
  },
  'ui.maintenance.110': { 'ja': '完了', 'zh-cn': '完成', 'zh-tw': '完成', 'es': 'Completado' },
  'ui.maintenance.111': { 'ja': '"完了 · 補助 "', 'zh-cn': '"完成 · 辅助 "', 'zh-tw': '"完成 · 輔助 "', 'es': '"Completado · Secundario "' },
  'ui.maintenance.112': {
    'ja': '"伝承補助剤使用予定\n所持 "',
    'zh-cn': '"计划使用传承辅助剂\n持有 "',
    'zh-tw': '"計劃使用傳承補助劑\n持有 "',
    'es': '"Uso previsto de potenciador de herencia\nEn posesión "'
  },
  'ui.maintenance.113': { 'ja': '" · 成功率 +2.5%p"', 'zh-cn': '" · 成功率 +2.5%p"', 'zh-tw': '" · 成功率 +2.5%p"', 'es': '" · Tasa de éxito +2.5%p"' },
  'ui.maintenance.114': {
    'ja': '"伝承補助剤使用\n所持 "',
    'zh-cn': '"使用传承辅助剂\n持有 "',
    'zh-tw': '"使用傳承補助劑\n持有 "',
    'es': '"Usar potenciador de herencia\nEn posesión "'
  },
  'ui.maintenance.115': {
    'ja': '所持している伝承補助剤がありません。',
    'zh-cn': '未持有传承辅助剂。',
    'zh-tw': '未持有傳承補助劑。',
    'es': 'No tienes potenciadores de herencia en posesión.'
  },
  'ui.maintenance.116': { 'ja': '"単一ステータス最大 "', 'zh-cn': '"单一属性最大 "', 'zh-tw': '"單一屬性最大 "', 'es': '"Atributo individual máx. "' },
  'ui.maintenance.117': { 'ja': '" · 上昇中断 "', 'zh-cn': '" · 停止增长 "', 'zh-tw': '" · 停止增長 "', 'es': '" · Detención de aumento "' },
  'ui.maintenance.118': { 'ja': '"2回目の上昇確率 · "', 'zh-cn': '"第二次增长概率 · "', 'zh-tw': '"第二次增長機率 · "', 'es': '"Probabilidad del segundo aumento · "' },
  'ui.maintenance.119': {
    'ja': '主力ステータスを1つ選択してください。',
    'zh-cn': '请选择1项主力属性。',
    'zh-tw': '請選擇1項主力屬性。',
    'es': 'Elige 1 atributo principal.'
  },
  'ui.maintenance.120': {
    'ja': '主力以外の補助ステータスを2つ選択してください。',
    'zh-cn': '现在请选择主力之外的2项辅助属性。',
    'zh-tw': '現在請選擇主力之外的2項輔助屬性。',
    'es': 'Ahora elige 2 atributos secundarios distintos al principal.'
  },
  'ui.maintenance.121': {
    'ja': '主力ステータスを補助として重複選択することはできません。',
    'zh-cn': '主力属性不能重复作为辅助属性选择。',
    'zh-tw': '主力屬性不能重複作為輔助屬性選擇。',
    'es': 'El atributo principal no se puede duplicar como secundario.'
  },
  'ui.maintenance.122': {
    'ja': '補助ステータスは正確に2つだけ選択できます。',
    'zh-cn': '辅助属性只能精确选择2项。',
    'zh-tw': '輔助屬性只能精確選擇2項。',
    'es': 'Solo puedes seleccionar exactamente 2 atributos secundarios.'
  },
  'ui.maintenance.123': {
    'ja': '主力1つと互いに異なる補助2つをすべて選択してください。',
    'zh-cn': '请完整选择1项主力与2项不同的辅助属性。',
    'zh-tw': '請完整選擇1項主力與2項不同的輔助屬性。',
    'es': 'Elige 1 atributo principal y 2 secundarios diferentes.'
  },
  'ui.maintenance.124': {
    'ja': 'カスタム成長方針を保存中',
    'zh-cn': '正在保存自定义成长方针',
    'zh-tw': '正在儲存自訂成長方針',
    'es': 'Guardando política de crecimiento personalizada'
  },
  'ui.maintenance.125': { 'ja': '" 成長方針保存中"', 'zh-cn': '" 正在保存成长方针"', 'zh-tw': '" 正在儲存成長方針"', 'es': '" Guardando política de crecimiento"' },
  'ui.maintenance.126': {
    'ja': '装備装着をリクエスト中',
    'zh-cn': '正在请求佩戴装备',
    'zh-tw': '正在請求佩戴裝備',
    'es': 'Solicitando equipar objeto'
  },
  'ui.maintenance.127': {
    'ja': '装備解除をリクエスト中',
    'zh-cn': '正在请求卸下装备',
    'zh-tw': '正在請求卸下裝備',
    'es': 'Solicitando desequipar objeto'
  },
  'ui.maintenance.130': {
    'ja': 'スキルスロット規則を同期してからもう一度お試しください。',
    'zh-cn': '请同步技能栏位规则后再试。',
    'zh-tw': '請同步技能欄位規則後再試。',
    'es': 'Sincroniza las reglas de ranuras de habilidad e inténtalo de nuevo.'
  },
  'ui.maintenance.131': {
    'ja': 'レベルアップ成長結果を確定中',
    'zh-cn': '正在确认升级成长结果',
    'zh-tw': '正在確認升級成長結果',
    'es': 'Confirmando resultados de crecimiento de subida de nivel'
  },
  'ui.maintenance.132': {
    'ja': '確認する成長結果がありません。',
    'zh-cn': '没有需要确认的成长结果。',
    'zh-tw': '沒有需要確認的成長結果。',
    'es': 'No hay resultados de crecimiento para confirmar.'
  },
  'ui.maintenance.133': {
    'ja': '左側のリストから装備を選択して装着してください。',
    'zh-cn': '请在左侧列表中选择装备后佩戴。',
    'zh-tw': '請在左側清單中選擇裝備後佩戴。',
    'es': 'Selecciona equipo de la lista de la izquierda y equípalo.'
  },
  'ui.maintenance.134': { 'ja': '装備中', 'zh-cn': '已佩戴', 'zh-tw': '已佩戴', 'es': 'Equipado' },
  'ui.maintenance.135': { 'ja': '所持なし', 'zh-cn': '未持有', 'zh-tw': '未持有', 'es': 'No poseído' },
  'ui.maintenance.136': { 'ja': '攻撃', 'zh-cn': '攻击', 'zh-tw': '攻擊', 'es': 'Ataque' },
  'ui.maintenance.137': { 'ja': '射程', 'zh-cn': '射程', 'zh-tw': '射程', 'es': 'Alcance' },
  'ui.maintenance.138': { 'ja': 'タイプ', 'zh-cn': '类型', 'zh-tw': '類型', 'es': 'Tipo' },
  'ui.maintenance.139': {
    'ja': '現在探検中のキャラクターは治療できません',
    'zh-cn': '当前正在探险中的角色无法治疗',
    'zh-tw': '當前正在探險中的角色無法治療',
    'es': 'Los personajes que están explorando no se pueden tratar'
  },
  'ui.maintenance.140': {
    'ja': '" キャラクターが装備中の装備です。\n交換しますか？"',
    'zh-cn': '" 角色正在佩戴的装备。\n是否更换？"',
    'zh-tw': '" 角色正在佩戴的裝備。\n是否更換？"',
    'es': '" está usando este equipo.\n¿Deseas cambiarlo?"'
  },
  'ui.maintenance.141': {
    'ja': '本当に売却しますか？',
    'zh-cn': '确定要出售吗？',
    'zh-tw': '確定要出售嗎？',
    'es': '¿Seguro que deseas venderlo?'
  },
  'ui.maintenance.142': {
    'ja': '装備中の装備は売却できません。',
    'zh-cn': '正在佩戴的装备无法出售。',
    'zh-tw': '正在佩戴的裝備無法出售。',
    'es': 'El equipo en uso no se puede vender.'
  },
  'ui.maintenance.143': {
    'ja': '装備を交換しています...',
    'zh-cn': '正在更换装备...',
    'zh-tw': '正在更換裝備...',
    'es': 'Cambiando equipo...'
  },
  'ui.maintenance.144': {
    'ja': '装備を売却しています...',
    'zh-cn': '正在出售装备...',
    'zh-tw': '正在出售裝備...',
    'es': 'Vendiendo equipo...'
  },
  'ui.maintenance.145': { 'ja': '装備詳細', 'zh-cn': '装备详情', 'zh-tw': '裝備詳情', 'es': 'Detalles del equipo' },
  'ui.maintenance.146': { 'ja': '武器', 'zh-cn': '武器', 'zh-tw': '武器', 'es': 'Arma' },
  'ui.maintenance.147': { 'ja': '防具', 'zh-cn': '防具', 'zh-tw': '防具', 'es': 'Armadura' },
  'ui.maintenance.148': { 'ja': '装飾品', 'zh-cn': '饰品', 'zh-tw': '飾品', 'es': 'Accesorio' },
  'ui.maintenance.149': { 'ja': '"\n\n説明: "', 'zh-cn': '"\n\n说明: "', 'zh-tw': '"\n\n說明: "', 'es': '"\n\nDescripción: "' },
  'ui.maintenance.150': {
    'ja': '" 装備です。装備した隊員の戦闘能力値を高めます。"',
    'zh-cn': '" 装备。提升所装备队员的战斗属性。"',
    'zh-tw': '" 裝備。提升所裝備隊員的戰鬥屬性。"',
    'es': '" equipo. Aumenta las estadísticas de combate del miembro equipado."'
  },
  'ui.maintenance.151': { 'ja': '"昇格 "', 'zh-cn': '"晋级 "', 'zh-tw': '"晉級 "', 'es': '"Ascenso "' },
  'ui.maintenance.152': { 'ja': '倉庫', 'zh-cn': '仓库', 'zh-tw': '倉庫', 'es': 'Almacén' }
}

with open('tools/msw/translations/batches/trans_b6.json', 'w', encoding='utf-8') as f:
    json.dump(trans6, f, ensure_ascii=False, indent=2)

print(f"Wrote trans_b6.json: {len(trans6)} items")

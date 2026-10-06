# -*- coding: utf-8 -*-
import json

trans7 = {
  'ui.maintenance.153': { 'ja': '消耗品', 'zh-cn': '消耗品', 'zh-tw': '消耗品', 'es': 'Consumibles' },
  'ui.maintenance.154': { 'ja': '材料', 'zh-cn': '材料', 'zh-tw': '材料', 'es': 'Materiales' },
  'ui.maintenance.155': { 'ja': 'スキルストーン', 'zh-cn': '技能石', 'zh-tw': '技能石', 'es': 'Piedras de habilidad' },
  'ui.maintenance.156': { 'ja': '所持しているアイテムがありません。', 'zh-cn': '未持有物品。', 'zh-tw': '未持有物品。', 'es': 'No tienes objetos en posesión.' },
  'ui.maintenance.157': { 'ja': '昇格確認', 'zh-cn': '确认晋级', 'zh-tw': '確認晉級', 'es': 'Confirmar ascenso' },
  'ui.maintenance.159': { 'ja': 'メル', 'zh-cn': '金币', 'zh-tw': '楓幣', 'es': 'Meso' },
  'ui.maintenance.162': { 'ja': '昇格する', 'zh-cn': '晋级', 'zh-tw': '晉級', 'es': 'Ascender' },
  'ui.maintenance.163': { 'ja': 'キャンセル', 'zh-cn': '取消', 'zh-tw': '取消', 'es': 'Cancelar' },
  'ui.maintenance.164': { 'ja': '材料またはメルが不足しています。', 'zh-cn': '材料或金币不足。', 'zh-tw': '材料或楓幣不足。', 'es': 'No hay suficientes materiales o Meso.' },
  'ui.maintenance.165': {
    'ja': '昇格可能レベル（Lv.10・20・30・40）に到達すると昇格できます。',
    'zh-cn': '需达到可晋级等级（Lv.10/20/30/40）方可晋级。',
    'zh-tw': '需達到可晉級等級（Lv.10/20/30/40）方可晉級。',
    'es': 'Alcanza el nivel de ascenso (Nv.10/20/30/40) para ascender.'
  },
  'ui.maintenance.166': { 'ja': '最終昇格段階です。', 'zh-cn': '已达到最终晋级阶段。', 'zh-tw': '已達到最終晉級階段。', 'es': 'Esta es la fase final de ascenso.' },
  'ui.maintenance.167': { 'ja': '昇格条件', 'zh-cn': '晋级条件', 'zh-tw': '晉級條件', 'es': 'Requisitos de ascenso' },
  'ui.maintenance.168': { 'ja': '必要レベル', 'zh-cn': '需求等级', 'zh-tw': '需求等級', 'es': 'Nivel requerido' },
  'ui.maintenance.169': {
    'ja': '昇格条件（レベルまたは材料）が不足しています。',
    'zh-cn': '晋级条件（等级或材料）未达成。',
    'zh-tw': '晉級條件（等級或材料）未達成。',
    'es': 'No se cumplen los requisitos de ascenso (nivel o materiales).'
  },
  'ui.maintenance.170': { 'ja': '無効な昇格リクエストです。', 'zh-cn': '无效的晋级请求。', 'zh-tw': '無效的晉級請求。', 'es': 'Solicitud de ascenso no válida.' },
  'ui.maintenance.171': { 'ja': '" ("', 'zh-cn': '" ("', 'zh-tw': '" ("', 'es': '" ("' },
  'ui.maintenance.172': { 'ja': '"次昇格 → "', 'zh-cn': '"转晋级 → "', 'zh-tw': '"轉晉級 → "', 'es': '" Nivel → "' },
  'ui.maintenance.173': { 'ja': '"次昇格)"', 'zh-cn': '"转晋级)"', 'zh-tw': '"轉晉級)"', 'es': '" Nivel)"' },
  'ui.maintenance.174': { 'ja': '隊員選択', 'zh-cn': '选择队员', 'zh-tw': '選擇隊員', 'es': 'Seleccionar miembro' },
  'ui.maintenance.175': { 'ja': '教官選択', 'zh-cn': '选择教官', 'zh-tw': '選擇教官', 'es': 'Seleccionar instructor' },
  'ui.maintenance.176': { 'ja': '"教官 "', 'zh-cn': '"教官 "', 'zh-tw': '"教官 "', 'es': '"Instructor "' },
  'ui.maintenance.177': { 'ja': '" · 配置中"', 'zh-cn': '" · 已指派"', 'zh-tw': '" · 已指派"', 'es': '" · Asignado"' },
  'ui.maintenance.178': { 'ja': '"配置: "', 'zh-cn': '"指派: "', 'zh-tw': '"指派: "', 'es': '"Asignado: "' },
  'ui.maintenance.179': { 'ja': '"等級: "', 'zh-cn': '"品质: "', 'zh-tw': '"品質: "', 'es': '"Grado: "' },
  'ui.maintenance.180': { 'ja': '"傾向: "', 'zh-cn': '"倾向: "', 'zh-tw': '"傾向: "', 'es': '"Inclinación: "' },
  'ui.maintenance.181': { 'ja': '"伝承スキル: "', 'zh-cn': '"传承技能: "', 'zh-tw': '"傳承技能: "', 'es': '"Habilidad heredada: "' },
  'ui.maintenance.182': { 'ja': '"伝承スキルレベル: "', 'zh-cn': '"传承技能等级: "', 'zh-tw': '"傳承技能等級: "', 'es': '"Nivel de habilidad heredada: "' },
  'ui.maintenance.183': { 'ja': '"元隊員: "', 'zh-cn': '"原料队员: "', 'zh-tw': '"原始隊員: "', 'es': '"Miembro de origen: "' },
  'ui.maintenance.184': { 'ja': '未配置', 'zh-cn': '未指派', 'zh-tw': '未指派', 'es': 'Sin asignar' },
  'ui.maintenance.186': { 'ja': '一般', 'zh-cn': '普通', 'zh-tw': '普通', 'es': 'Común' },
  'ui.maintenance.187': { 'ja': '熟練', 'zh-cn': '熟练', 'zh-tw': '熟練', 'es': 'Diestro' },
  'ui.maintenance.188': { 'ja': '名匠', 'zh-cn': '大师', 'zh-tw': '大師', 'es': 'Maestro' },
  'ui.maintenance.189': { 'ja': '伝説', 'zh-cn': '传说', 'zh-tw': '傳說', 'es': 'Legendario' },
  'ui.maintenance.190': { 'ja': '力', 'zh-cn': '力量', 'zh-tw': '力量', 'es': 'Fuerza' },
  'ui.maintenance.191': { 'ja': '素早さ', 'zh-cn': '敏捷', 'zh-tw': '敏捷', 'es': 'Agilidad' },
  'ui.maintenance.192': { 'ja': '知力', 'zh-cn': '智力', 'zh-tw': '智力', 'es': 'Inteligencia' },
  'ui.maintenance.193': { 'ja': '体力', 'zh-cn': '体力', 'zh-tw': '體力', 'es': 'Vitalidad' },
  'ui.maintenance.194': { 'ja': '感覚', 'zh-cn': '感知', 'zh-tw': '感知', 'es': 'Sentido' },
  'ui.maintenance.195': { 'ja': '運', 'zh-cn': '幸运', 'zh-tw': '幸運', 'es': 'Suerte' },
  'ui.maintenance.196': { 'ja': '教官を選択してください。', 'zh-cn': '请选择教官。', 'zh-tw': '請選擇教官。', 'es': 'Selecciona un instructor.' },
  'ui.maintenance.197': { 'ja': '教官詳細', 'zh-cn': '教官详情', 'zh-tw': '教官詳情', 'es': 'Detalles del instructor' },
  'ui.maintenance.198': { 'ja': '伝承情報', 'zh-cn': '传承信息', 'zh-tw': '傳承資訊', 'es': 'Información de herencia' },
  'ui.maintenance.199': { 'ja': '選択した隊員に配置', 'zh-cn': '指派给所选队员', 'zh-tw': '指派給所選隊員', 'es': 'Asignar al miembro seleccionado' },
  'ui.maintenance.200': { 'ja': '配置解除', 'zh-cn': '解除指派', 'zh-tw': '解除指派', 'es': 'Desasignar' },
  'ui.maintenance.201': { 'ja': '教官の配置をリクエストしました。', 'zh-cn': '已请求指派教官。', 'zh-tw': '已請求指派教官。', 'es': 'Se solicitó la asignación de instructor.' },
  'ui.maintenance.202': { 'ja': '教官の配置解除をリクエストしました。', 'zh-cn': '已请求解除教官指派。', 'zh-tw': '已請求解除教官指派。', 'es': 'Se solicitó desasignar al instructor.' },
  'ui.maintenance.203': { 'ja': '所持している教官がいません。', 'zh-cn': '未持有教官。', 'zh-tw': '未持有教官。', 'es': 'No tienes instructores en posesión.' },
  'ui.maintenance.204': { 'ja': '教官', 'zh-cn': '教官', 'zh-tw': '教官', 'es': 'Instructor' },
  'ui.maintenance.attack_interval': { 'ja': '攻撃間隔（秒）', 'zh-cn': '攻击间隔（秒）', 'zh-tw': '攻擊間隔（秒）', 'es': 'Intervalo de ataque (s)' },
  'ui.maintenance.detail.appearance_change': { 'ja': '外見変更', 'zh-cn': '更换外观', 'zh-tw': '更換外觀', 'es': 'Cambiar apariencia' },
  'ui.maintenance.detail.assign': { 'ja': '配置', 'zh-cn': '指派', 'zh-tw': '指派', 'es': 'Asignar' },
  'ui.maintenance.detail.custom_policy': { 'ja': 'カスタム方針', 'zh-cn': '自定义方针', 'zh-tw': '自訂方針', 'es': 'Política personalizada' },
  'ui.maintenance.detail.detail_fallback': { 'ja': '隊員詳細', 'zh-cn': '队员详情', 'zh-tw': '隊員詳情', 'es': 'Detalles del miembro' },
  'ui.maintenance.detail.detail_title': { 'ja': '%s Lv.%s', 'zh-cn': '%s Lv.%s', 'zh-tw': '%s Lv.%s', 'es': '%s Lv.%s' },
  'ui.maintenance.detail.instructor_line': { 'ja': '教官: %s', 'zh-cn': '教官: %s', 'zh-tw': '教官: %s', 'es': 'Instructor: %s' },
  'ui.maintenance.detail.instructor_none': { 'ja': '教官: なし', 'zh-cn': '教官: 无', 'zh-tw': '教官: 無', 'es': 'Instructor: Ninguno' },
  'ui.maintenance.detail.loyalty_line': { 'ja': '忠誠度 %s / 100', 'zh-cn': '忠诚度 %s / 100', 'zh-tw': '忠誠度 %s / 100', 'es': 'Lealtad %s / 100' },
  'ui.maintenance.detail.member_count': { 'ja': '隊員 %s / %s', 'zh-cn': '队员 %s / %s', 'zh-tw': '隊員 %s / %s', 'es': 'Miembros %s / %s' },
  'ui.maintenance.detail.personality_line': { 'ja': '性格 · %s', 'zh-cn': '性格 · %s', 'zh-tw': '性格 · %s', 'es': 'Personalidad · %s' },
  'ui.maintenance.detail.promotion_card': { 'ja': '昇格 %s', 'zh-cn': '晋级 %s', 'zh-tw': '晉級 %s', 'es': 'Ascenso %s' },
  'ui.maintenance.detail.quick_info': { 'ja': 'Lv.%s', 'zh-cn': 'Lv.%s', 'zh-tw': 'Lv.%s', 'es': 'Lv.%s' },
  'ui.maintenance.detail.reset_filter': { 'ja': 'フィルター解除', 'zh-cn': '清除筛选', 'zh-tw': '清除篩選', 'es': 'Borrar filtros' },
  'ui.maintenance.detail.retired_member': { 'ja': '引退隊員', 'zh-cn': '退役队员', 'zh-tw': '退役隊員', 'es': 'Miembro retirado' },
  'ui.maintenance.detail.scroll_instructors': {
    'ja': 'リストを上下にドラッグして教官を確認してください。',
    'zh-cn': '上下拖动列表以查看教官。',
    'zh-tw': '上下拖動清單以查看教官。',
    'es': 'Arrastra la lista hacia arriba o abajo para explorar instructores.'
  },
  'ui.maintenance.detail.scroll_members': {
    'ja': 'リストを上下にドラッグして隊員を確認してください。',
    'zh-cn': '上下拖动列表以查看队员。',
    'zh-tw': '上下拖動清單以查看隊員。',
    'es': 'Arrastra la lista hacia arriba o abajo para explorar miembros.'
  },
  'ui.maintenance.detail.sort_grade': { 'ja': '等級', 'zh-cn': '品质', 'zh-tw': '品質', 'es': 'Grado' },
  'ui.maintenance.detail.sort_level': { 'ja': 'レベル', 'zh-cn': '等级', 'zh-tw': '等級', 'es': 'Nivel' },
  'ui.maintenance.detail.sort_loyalty': { 'ja': '忠誠度', 'zh-cn': '忠诚度', 'zh-tw': '忠誠度', 'es': 'Lealtad' },
  'ui.maintenance.detail.sort_name': { 'ja': '名前', 'zh-cn': '名字', 'zh-tw': '名字', 'es': 'Nombre' },
  'ui.maintenance.detail.sort_promotion': { 'ja': '昇格', 'zh-cn': '晋级', 'zh-tw': '晉級', 'es': 'Ascenso' },
  'ui.maintenance.detail.stats_grid': {
    'ja': '力 %s     素早さ %s\n知力 %s     体力 %s\n感覚 %s     運 %s',
    'zh-cn': '力量 %s     敏捷 %s\n智力 %s     体力 %s\n感知 %s     幸运 %s',
    'zh-tw': '力量 %s     敏捷 %s\n智力 %s     體力 %s\n感知 %s     幸運 %s',
    'es': 'Fuerza %s     Agilidad %s\nInteligencia %s     Vitalidad %s\nSentido %s     Suerte %s'
  },
  'ui.maintenance.detail.status_assigned': { 'ja': '配置中', 'zh-cn': '指派中', 'zh-tw': '指派中', 'es': 'Asignado' },
  'ui.maintenance.detail.status_deployed': { 'ja': '出撃中', 'zh-cn': '出征中', 'zh-tw': '出征中', 'es': 'Desplegado' },
  'ui.maintenance.detail.status_promoting': { 'ja': '昇格中', 'zh-cn': '晋级中', 'zh-tw': '晉級中', 'es': 'Ascendiendo' },
  'ui.maintenance.detail.status_retired': { 'ja': '引退', 'zh-cn': '退役', 'zh-tw': '退役', 'es': 'Retirado' },
  'ui.maintenance.detail.title': { 'ja': '整備する', 'zh-cn': '整顿配置', 'zh-tw': '整頓配置', 'es': 'Mantenimiento' },
  'ui.maintenance.dimension_exchange': { 'ja': '100個交換', 'zh-cn': '兑换100个', 'zh-tw': '兌換100個', 'es': 'Intercambiar 100' },
  'ui.maintenance.dimension_exchange_pending': {
    'ja': '次元の結晶交換中',
    'zh-cn': '正在兑换次元结晶',
    'zh-tw': '正在兌換次元結晶',
    'es': 'Intercambiando por un cristal dimensional'
  },
  'ui.maintenance.instructor.record': { 'ja': '功績記録', 'zh-cn': '功绩记录', 'zh-tw': '功績記錄', 'es': 'Historial de hazañas' },
  'ui.maintenance.lifecycle.farewell_suffix': {
    'ja': 'は新しい旅立ち路へ向かいました。',
    'zh-cn': '踏上了全新的旅程。',
    'zh-tw': '踏上了全新的旅程。',
    'es': ' ha partido hacia una nueva aventura.'
  },
  'ui.maintenance.lifecycle.farewell_title': { 'ja': '新しい旅立ち', 'zh-cn': '新的旅程', 'zh-tw': '新的旅程', 'es': 'Una nueva aventura' },
  'ui.maintenance.lifecycle.member_fallback': { 'ja': '隊員', 'zh-cn': '队员', 'zh-tw': '隊員', 'es': 'Miembro' },
  'ui.maintenance.lifecycle.payout_prefix': {
    'ja': '移籍金として <color=#B17A18>',
    'zh-cn': '作为转会资金获得 <color=#B17A18>',
    'zh-tw': '作為轉會資金獲得 <color=#B17A18>',
    'es': 'Fondos de traspaso recibidos: <color=#B17A18>'
  },
  'ui.maintenance.lifecycle.payout_suffix': {
    'ja': '" メル</color>を受け取りました。"',
    'zh-cn': '" 金币</color>。"',
    'zh-tw': '" 楓幣</color>。"',
    'es': '" Meso</color>."'
  },
  'ui.maintenance.lifecycle.payout_title': { 'ja': '移籍金受取', 'zh-cn': '领取转会资金', 'zh-tw': '領取轉會資金', 'es': 'Recibir fondos de traspaso' },
  'ui.maintenance.lifecycle.release': { 'ja': '放出', 'zh-cn': '解雇', 'zh-tw': '解雇', 'es': 'Baja' },
  'ui.maintenance.lifecycle.release_minimum': {
    'ja': '放出（最低3名維持）',
    'zh-cn': '解雇（至少保留3人）',
    'zh-tw': '解雇（至少保留3人）',
    'es': 'Baja (mantener al menos 3)'
  },
  'ui.maintenance.lifecycle.retire': { 'ja': '引退', 'zh-cn': '退役', 'zh-tw': '退役', 'es': 'Retirar' },
  'ui.maintenance.lifecycle.retire_minimum': {
    'ja': '引退（最低3名維持）',
    'zh-cn': '退役（至少保留3人）',
    'zh-tw': '退役（至少保留3人）',
    'es': 'Retirar (mantener al menos 3)'
  },
  'ui.maintenance.profile.personality_none': { 'ja': 'なし', 'zh-cn': '无', 'zh-tw': '無', 'es': 'Ninguno' },
  'ui.maintenance.profile.personality_prefix': { 'ja': '"性格特性  ·  "', 'zh-cn': '"性格特性  ·  "', 'zh-tw': '"性格特性  ·  "', 'es': '"Rasgo de personalidad  ·  "' },
  'ui.maintenance.profile.radar_scale_prefix': { 'ja': '目盛り 0–', 'zh-cn': '刻度 0–', 'zh-tw': '刻度 0–', 'es': 'Escala 0–' },
  'ui.maintenance.profile.radar_scale_suffix': { 'ja': '"  ·  装備・特性反映"', 'zh-cn': '"  ·  包含装备与特性"', 'zh-tw': '"  ·  包含裝備與特性"', 'es': '"  ·  Incluye equipo y rasgos"' },
  'ui.maintenance.range_cells': { 'ja': 'マス', 'zh-cn': '格', 'zh-tw': '格', 'es': 'casillas' },
  'ui.maintenance.skill.base_effect': {
    'ja': '基本効果（熟練度 Lv.1）\n{0}',
    'zh-cn': '基础效果（熟练度 Lv.1）\n{0}',
    'zh-tw': '基礎效果（熟練度 Lv.1）\n{0}',
    'es': 'Efecto base (Maestría Nv.1)\n{0}'
  },
  'ui.maintenance.skill.grade': { 'ja': '等級: {0}', 'zh-cn': '品质: {0}', 'zh-tw': '品質: {0}', 'es': 'Grado: {0}' },
  'ui.maintenance.skill.level': { 'ja': 'スキルレベル: {0}', 'zh-cn': '技能等级: {0}', 'zh-tw': '技能等級: {0}', 'es': 'Nivel de habilidad: {0}' },
  'ui.maintenance.skill.locked': { 'ja': 'ロックされたスロット', 'zh-cn': '未解锁栏位', 'zh-tw': '未解鎖欄位', 'es': 'Ranura bloqueada' },
  'ui.maintenance.skill.mastery': { 'ja': '熟練度: Lv.{0}', 'zh-cn': '熟练度: Lv.{0}', 'zh-tw': '熟練度: Lv.{0}', 'es': 'Maestría: Nv.{0}' },
  'ui.maintenance.use_item': { 'ja': '使用', 'zh-cn': '使用', 'zh-tw': '使用', 'es': 'Usar' },
  'ui.p2.home.admin': { 'ja': '運営', 'zh-cn': '运营', 'zh-tw': '營運', 'es': 'Administración' },
  'ui.p2.home.objectives': { 'ja': '任務', 'zh-cn': '任务', 'zh-tw': '任務', 'es': 'Misiones' },
  'ui.profile.001': { 'ja': '遠征隊の名前とマーク', 'zh-cn': '远征队名称与徽记', 'zh-tw': '遠征隊名稱與徽記', 'es': 'Nombre y marca de la expedición' },
  'ui.profile.002': {
    'ja': '名前とマークは後でいつでも変更できます。',
    'zh-cn': '名称与徽记之后可以随时再次修改。',
    'zh-tw': '名稱與徽記之後可以隨時再次修改。',
    'es': 'Puedes volver a cambiar el nombre y la marca en cualquier momento.'
  },
  'ui.profile.003': {
    'ja': '遠征隊の情報を読み込んでいます。',
    'zh-cn': '正在加载远征队信息。',
    'zh-tw': '正在載入遠征隊資訊。',
    'es': 'Cargando información de la expedición...'
  },
  'ui.profile.004': {
    'ja': 'マークのみを変更する場合、変更券は消費されません。',
    'zh-cn': '仅修改徽记时不会消耗变更券。',
    'zh-tw': '僅修改徽記時不會消耗變更券。',
    'es': 'Cambiar solo la marca no consume ningún boleto.'
  },
  'ui.profile.005': {
    'ja': '遠征隊の名前を入力し、マークを1つ選択してください。',
    'zh-cn': '请输入远征队名称并选择一个徽记。',
    'zh-tw': '請輸入遠征隊名稱並選擇一個徽記。',
    'es': 'Introduce un nombre de expedición y selecciona una marca.'
  },
  'ui.profile.006': {
    'ja': 'まだ獲得していないマークです。',
    'zh-cn': '尚未获得该徽记。',
    'zh-tw': '尚未獲得該徽記。',
    'es': 'Aún no has obtenido esta marca.'
  },
  'ui.profile.007': { 'ja': 'マークを先に選択してください。', 'zh-cn': '请先选择徽记。', 'zh-tw': '請先選擇徽記。', 'es': 'Selecciona una marca primero.' },
  'ui.profile.008': {
    'ja': '遠征隊の情報を保存しています。',
    'zh-cn': '正在保存远征队信息。',
    'zh-tw': '正在儲存遠征隊資訊。',
    'es': 'Guardando información de la expedición...'
  },
  'ui.profile.009': {
    'ja': '遠征隊の情報を保存できませんでした。',
    'zh-cn': '未能保存远征队信息。',
    'zh-tw': '未能儲存遠征隊資訊。',
    'es': 'No se pudo guardar la información de la expedición.'
  },
  'ui.profile.010': {
    'ja': '遠征隊の情報を保存しました。',
    'zh-cn': '已保存远征队信息。',
    'zh-tw': '已儲存遠征隊資訊。',
    'es': 'Información de la expedición guardada.'
  },
  'ui.profile.011': { 'ja': '遠征隊名', 'zh-cn': '远征队名称', 'zh-tw': '遠征隊名稱', 'es': 'Nombre de la expedición' },
  'ui.profile.012': { 'ja': '2〜12文字', 'zh-cn': '2~12个字符', 'zh-tw': '2~12個字元', 'es': '2-12 caracteres' },
  'ui.profile.013': { 'ja': '遠征隊マーク', 'zh-cn': '远征队徽记', 'zh-tw': '遠征隊徽記', 'es': 'Marca de la expedición' },
  'ui.profile.014': { 'ja': '確定', 'zh-cn': '确定', 'zh-tw': '確定', 'es': 'Confirmar' },
  'ui.profile.015': { 'ja': '閉じる', 'zh-cn': '关闭', 'zh-tw': '關閉', 'es': 'Cerrar' },
  'ui.profile.016': { 'ja': '遠征隊名を入力してください', 'zh-cn': '请输入远征队名称', 'zh-tw': '請輸入遠征隊名稱', 'es': 'Introduce un nombre de expedición' },
  'ui.profile.018': {
    'ja': '遠征隊名は2〜12文字で入力してください。',
    'zh-cn': '远征队名称请输入2~12个字符。',
    'zh-tw': '遠征隊名稱請輸入2~12個字元。',
    'es': 'Introduce un nombre de expedición de 2 a 12 caracteres.'
  },
  'ui.profile.019': {
    'ja': '遠征隊名に使用できない文字が含まれています。',
    'zh-cn': '远征队名称包含不支持的字符。',
    'zh-tw': '遠征隊名稱包含不支援的字元。',
    'es': 'El nombre de la expedición contiene caracteres no válidos.'
  },
  'ui.profile.020': {
    'ja': '使用できない遠征隊名です。',
    'zh-cn': '该远征队名称不可用。',
    'zh-tw': '該遠征隊名稱不可用。',
    'es': 'Ese nombre de expedición no está disponible.'
  },
  'ui.profile.021': {
    'ja': '使用できない遠征隊マークです。',
    'zh-cn': '该远征队徽记不可用。',
    'zh-tw': '該遠征隊徽記不可用。',
    'es': 'Esa marca de expedición no está disponible.'
  },
  'ui.profile.022': {
    'ja': '名前変更券',
    'zh-cn': '改名券',
    'zh-tw': '改名券',
    'es': 'Boleto de cambio de nombre'
  },
  'ui.profile.023': {
    'ja': '遠征隊の名前を変更する利用券です。',
    'zh-cn': '用于修改远征队名称的道具。',
    'zh-tw': '用於修改遠征隊名稱的道具。',
    'es': 'Un boleto para cambiar el nombre de tu expedición.'
  },
  'ui.profile.024': {
    'ja': '名前変更券が不足しています。',
    'zh-cn': '改名券不足。',
    'zh-tw': '改名券不足。',
    'es': 'No hay suficientes boletos de cambio de nombre.'
  },
  'ui.profile.025': { 'ja': '所持 / 必要', 'zh-cn': '持有 / 需要', 'zh-tw': '持有 / 需要', 'es': 'En posesión / Requerido' },
  'ui.profile.026': {
    'ja': '上部の遠征隊名横にある編集ボタンから使用します。',
    'zh-cn': '可在顶部远征队名称旁的编辑按钮处使用。',
    'zh-tw': '可在頂部遠征隊名稱旁的編輯按鈕處使用。',
    'es': 'Úsalo desde el botón de editar situado junto al nombre de la expedición.'
  }
}

with open('tools/msw/translations/batches/trans_b7.json', 'w', encoding='utf-8') as f:
    json.dump(trans7, f, ensure_ascii=False, indent=2)

print(f"Wrote trans_b7.json: {len(trans7)} items")

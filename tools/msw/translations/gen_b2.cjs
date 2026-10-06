"use strict";

const fs = require("node:fs");
const { validateRow } = require("../_locale_merge_validate.cjs");

const b2 = JSON.parse(fs.readFileSync("tools/msw/translations/batches/b2_alliance_engraving_expheader.json", "utf8"));

const trans2 = {
  "ui.alliance.claim_target": {
    ja: "受取対象: %s",
    "zh-cn": "领取对象: %s",
    "zh-tw": "領取對象: %s",
    es: "Objetivo de reclamo: %s"
  },
  "ui.alliance.id_placeholder": {
    ja: "連合ID（作成・照会後に加入）",
    "zh-cn": "联盟ID（创建·查询后加入）",
    "zh-tw": "聯盟ID（創建·查詢後加入）",
    es: "ID de alianza (crear o consultar, luego unirse)"
  },
  "ui.alliance.id_required_hint": {
    ja: "作成するIDを入力するか、加入する連合を照会してください。",
    "zh-cn": "请输入要创建的ID，或查询要加入的联盟。",
    "zh-tw": "請輸入要創建的ID，或查詢要加入的聯盟。",
    es: "Introduce el ID que deseas crear o consulta una alianza a la que unirte."
  },
  "ui.engraving.action_change_title": {
    ja: "魔法刻印効果の変更",
    "zh-cn": "变更魔法铭刻效果",
    "zh-tw": "變更魔法銘刻效果",
    es: "Cambiar efecto del grabado mágico"
  },
  "ui.engraving.action_refine_title": {
    ja: "魔法刻印数値の再設定",
    "zh-cn": "重置魔法铭刻数值",
    "zh-tw": "重設魔法銘刻數值",
    es: "Restablecer valor del grabado mágico"
  },
  "ui.engraving.apply_candidate": {
    ja: "新規オプション適用",
    "zh-cn": "应用新词条",
    "zh-tw": "套用新詞條",
    es: "Aplicar nueva opción"
  },
  "ui.engraving.btn_close": {
    ja: "閉じる",
    "zh-cn": "关闭",
    "zh-tw": "關閉",
    es: "Cerrar"
  },
  "ui.engraving.button_change_option": {
    ja: "オプション変更",
    "zh-cn": "变更词条",
    "zh-tw": "變更詞條",
    es: "Cambiar opción"
  },
  "ui.engraving.button_refine_value": {
    ja: "数値再設定",
    "zh-cn": "重置数值",
    "zh-tw": "重設數值",
    es: "Restablecer valor"
  },
  "ui.engraving.change_option": {
    ja: "オプション変更",
    "zh-cn": "变更词条",
    "zh-tw": "變更詞條",
    es: "Cambiar opción"
  },
  "ui.engraving.chaos_result_desc": {
    ja: "適用するオプションを選択してください。",
    "zh-cn": "请选择要应用的词条。",
    "zh-tw": "請選擇要套用的詞條。",
    es: "Selecciona qué opción deseas aplicar."
  },
  "ui.engraving.chaos_result_title": {
    ja: "混沌の刻印結果",
    "zh-cn": "混沌铭刻结果",
    "zh-tw": "混沌銘刻結果",
    es: "Resultado del grabado del caos"
  },
  "ui.engraving.empty_socket": {
    ja: "空きソケット",
    "zh-cn": "空插槽",
    "zh-tw": "空插槽",
    es: "Ranura vacía"
  },
  "ui.engraving.empty_socket_desc": {
    ja: "刻印呪文書を使用して新しい効果を付与してください。",
    "zh-cn": "使用铭刻卷轴赋予新的效果。",
    "zh-tw": "使用銘刻卷軸賦予新的效果。",
    es: "Usa un pergamino de grabado para otorgar un nuevo efecto."
  },
  "ui.engraving.equipment_list": {
    ja: "装備選択",
    "zh-cn": "选择装备",
    "zh-tw": "選擇裝備",
    es: "Seleccionar equipo"
  },
  "ui.engraving.execute_change": {
    ja: "効果変更",
    "zh-cn": "变更效果",
    "zh-tw": "變更效果",
    es: "Cambiar efecto"
  },
  "ui.engraving.execute_refine": {
    ja: "数値を再設定する",
    "zh-cn": "重置数值",
    "zh-tw": "重設數值",
    es: "Restablecer valor"
  },
  "ui.engraving.gold_low": {
    ja: "メルが不足しています。",
    "zh-cn": "金币不足。",
    "zh-tw": "楓幣不足。",
    es: "No hay suficiente Meso."
  },
  "ui.engraving.inherit.confirm_execute": {
    ja: "元装備の消費に同意して継承",
    "zh-cn": "同意消耗原料并继承",
    "zh-tw": "同意消耗原料並繼承",
    es: "Aceptar consumir origen y heredar"
  },
  "ui.engraving.inherit.confirm_review": {
    ja: "継承内容の確認",
    "zh-cn": "确认继承内容",
    "zh-tw": "確認繼承內容",
    es: "Revisar herencia"
  },
  "ui.engraving.inherit.equipment_level_prefix": {
    ja: "装備 Lv.",
    "zh-cn": "装备 Lv.",
    "zh-tw": "裝備 Lv.",
    es: "Equipo Nv."
  },
  "ui.engraving.inherit.error_empty": {
    ja: "元装備に移転する刻印がありません。",
    "zh-cn": "原料装备没有可转移的铭刻。",
    "zh-tw": "原始裝備沒有可轉移的銘刻。",
    es: "El equipo de origen no tiene grabados para transferir."
  },
  "ui.engraving.inherit.error_item_busy": {
    ja: "両装備の装備・ロックと進行中の刻印を解除してください。",
    "zh-cn": "请解除两件装备的佩戴、锁定并完成进行中的铭刻。",
    "zh-tw": "請解除兩件裝備的佩戴、鎖定並完成進行中的銘刻。",
    es: "Desequipa y desbloquea ambos objetos y finaliza cualquier grabado en curso."
  },
  "ui.engraving.inherit.error_item_invalid": {
    ja: "互いに異なる元装備と対象装備を選択してください。",
    "zh-cn": "请选择不同的原料与目标装备。",
    "zh-tw": "請選擇不同的原料與目標裝備。",
    es: "Elige equipos de origen y destino diferentes."
  },
  "ui.engraving.inherit.error_level_or_slot": {
    ja: "同じ部位の同等級以上の装備にのみ継承できます。",
    "zh-cn": "仅可继承至相同部位且同等级以上的装备。",
    "zh-tw": "僅可繼承至相同部位且同等級以上的裝備。",
    es: "Solo se puede heredar a un equipo de la misma pieza de igual o superior nivel."
  },
  "ui.engraving.inherit.no_candidate": {
    ja: "選択可能な装備がありません",
    "zh-cn": "没有可选装备",
    "zh-tw": "沒有可選裝備",
    es: "No hay equipo elegible disponible"
  },
  "ui.engraving.inherit.notice": {
    ja: "刻印3枠をそのまま移転します · 費用 10,000 メル\n元装備は消費され、対象の既存の刻印はすべて置き換えられます。",
    "zh-cn": "直接转移3个铭刻栏位 · 费用 10,000 金币\n原料装备将被消耗，目标装备的现有铭刻将被全部替换。",
    "zh-tw": "直接轉移3個銘刻欄位 · 費用 10,000 楓幣\n原始裝備將被消耗，目標裝備的現有銘刻將被全部替換。",
    es: "Transfiere los 3 grabados tal como están · Coste: 10.000 Meso\nEl equipo de origen se consume y todos los grabados existentes del objetivo se reemplazan."
  },
  "ui.engraving.inherit.source_busy": {
    ja: "元装備の装備とロックを先に解除してください。",
    "zh-cn": "请先解除原料装备的佩戴和锁定。",
    "zh-tw": "請先解除原始裝備的佩戴和鎖定。",
    es: "Desequipa y desbloquea el equipo de origen primero."
  },
  "ui.engraving.keep_previous": {
    ja: "既存オプション維持",
    "zh-cn": "保留原词条",
    "zh-tw": "保留原詞條",
    es: "Mantener opción anterior"
  },
  "ui.engraving.msg_applying": {
    ja: "魔法刻印を適用中...",
    "zh-cn": "正在应用魔法铭刻...",
    "zh-tw": "正在套用魔法銘刻...",
    es: "Aplicando grabado mágico..."
  },
  "ui.engraving.msg_chaos_trying": {
    ja: "混沌の刻印を試行中...",
    "zh-cn": "正在尝试混沌铭刻...",
    "zh-tw": "正在嘗試混沌銘刻...",
    es: "Intentando grabado del caos..."
  },
  "ui.engraving.msg_equipped_suffix": {
    ja: " (装備中)",
    "zh-cn": " (已装备)",
    "zh-tw": " (已裝備)",
    es: " (Equipado)"
  },
  "ui.engraving.msg_no_scrolls_tip": {
    ja: "ショップやボスドロップから魔法刻印呪文書を獲得してください。",
    "zh-cn": "请通过商店或首领掉落获取魔法铭刻卷轴。",
    "zh-tw": "請透過商店或首領掉落獲取魔法銘刻卷軸。",
    es: "Obtén pergaminos de grabado mágico en la tienda o de botines de jefe."
  },
  "ui.engraving.msg_no_scrolls_title": {
    ja: "所持呪文書なし",
    "zh-cn": "未持有卷轴",
    "zh-tw": "未持有卷軸",
    es: "No tienes pergaminos"
  },
  "ui.engraving.msg_none_selected": {
    ja: "選択された装備なし",
    "zh-cn": "未选择装备",
    "zh-tw": "未選擇裝備",
    es: "Ningún equipo seleccionado"
  },
  "ui.engraving.msg_pick_scroll_first": {
    ja: "呪文書を先に選択してください。",
    "zh-cn": "请先选择卷轴。",
    "zh-tw": "請先選擇卷軸。",
    es: "Por favor, selecciona un pergamino primero."
  },
  "ui.engraving.msg_rate_prefix": {
    ja: "出現可能: ",
    "zh-cn": "可能出现: ",
    "zh-tw": "可能出現: ",
    es: "Disponible: "
  },
  "ui.engraving.msg_refining": {
    ja: "刻印数値を再設定中...",
    "zh-cn": "正在重置铭刻数值...",
    "zh-tw": "正在重設銘刻數值...",
    es: "Restableciendo valor del grabado..."
  },
  "ui.engraving.msg_resolving": {
    ja: "選択したオプションを適用中...",
    "zh-cn": "正在应用所选词条...",
    "zh-tw": "正在套用所選詞條...",
    es: "Aplicando opción seleccionada..."
  },
  "ui.engraving.msg_socket_prefix": {
    ja: "選択ソケット: ",
    "zh-cn": "已选插槽: ",
    "zh-tw": "已選插槽: ",
    es: "Ranura seleccionada: "
  },
  "ui.engraving.msg_stat_slot_prefix": {
    ja: "部位: ",
    "zh-cn": "部位: ",
    "zh-tw": "部位: ",
    es: "Pieza: "
  },
  "ui.engraving.msg_tooltip_prompt_desc": {
    ja: "呪文書にマウスを合わせるかクリックすると詳細効果が表示されます。",
    "zh-cn": "悬停或点击卷轴可查看详细效果。",
    "zh-tw": "懸停或點擊卷軸可查看詳細效果。",
    es: "Pasa el ratón o haz clic en un pergamino para ver los detalles."
  },
  "ui.engraving.msg_version_conflict": {
    ja: "データバージョンが一致しません。もう一度お試しください。",
    "zh-cn": "数据版本不一致，请重试。",
    "zh-tw": "數據版本不一致，請重試。",
    es: "Conflicto de versión de datos. Inténtalo de nuevo."
  },
  "ui.engraving.new_option": {
    ja: "新規オプション",
    "zh-cn": "新词条",
    "zh-tw": "新詞條",
    es: "Nueva opción"
  },
  "ui.engraving.no_scrolls": {
    ja: "所持している呪文書がありません。",
    "zh-cn": "未持有卷轴。",
    "zh-tw": "未持有卷軸。",
    es: "No tienes ningún pergamino en posesión."
  },
  "ui.engraving.opt_accuracy": {
    ja: "命中率",
    "zh-cn": "命中率",
    "zh-tw": "命中率",
    es: "Tasa de precisión"
  },
  "ui.engraving.opt_all_stat": {
    ja: "すべての能力値",
    "zh-cn": "全属性",
    "zh-tw": "全屬性",
    es: "Todos los atributos"
  },
  "ui.engraving.opt_armor": {
    ja: "防御力",
    "zh-cn": "防御力",
    "zh-tw": "防禦力",
    es: "Defensa"
  },
  "ui.engraving.opt_attack_speed": {
    ja: "攻撃速度",
    "zh-cn": "攻击速度",
    "zh-tw": "攻擊速度",
    es: "Velocidad de ataque"
  },
  "ui.engraving.opt_critical_chance": {
    ja: "クリティカル率",
    "zh-cn": "暴击率",
    "zh-tw": "暴擊率",
    es: "Probabilidad crítica"
  },
  "ui.engraving.opt_damage_reduction": {
    ja: "ダメージ減少",
    "zh-cn": "伤害减免",
    "zh-tw": "傷害減免",
    es: "Reducción de daño"
  },
  "ui.engraving.opt_dark_attack": {
    ja: "闇属性攻撃力",
    "zh-cn": "暗属性攻击力",
    "zh-tw": "暗屬性攻擊力",
    es: "Ataque de oscuridad"
  },
  "ui.engraving.opt_dark_resist": {
    ja: "闇属性耐性",
    "zh-cn": "暗属性抗性",
    "zh-tw": "暗屬性抗性",
    es: "Resistencia a la oscuridad"
  },
  "ui.engraving.opt_evasion": {
    ja: "回避率",
    "zh-cn": "闪避率",
    "zh-tw": "閃避率",
    es: "Probabilidad de esquiva"
  },
  "ui.engraving.opt_fire_attack": {
    ja: "火属性攻撃力",
    "zh-cn": "火属性攻击力",
    "zh-tw": "火屬性攻擊力",
    es: "Ataque de fuego"
  },
  "ui.engraving.opt_fire_resist": {
    ja: "火属性耐性",
    "zh-cn": "火属性抗性",
    "zh-tw": "火屬性抗性",
    es: "Resistencia al fuego"
  },
  "ui.engraving.opt_holy_attack": {
    ja: "聖属性攻撃力",
    "zh-cn": "圣属性攻击力",
    "zh-tw": "聖屬性攻擊力",
    es: "Ataque sagrado"
  },
  "ui.engraving.opt_holy_resist": {
    ja: "聖属性耐性",
    "zh-cn": "圣属性抗性",
    "zh-tw": "聖屬性抗性",
    es: "Resistencia sagrada"
  },
  "ui.engraving.opt_ice_attack": {
    ja: "氷属性攻撃力",
    "zh-cn": "冰属性攻击力",
    "zh-tw": "冰屬性攻擊力",
    es: "Ataque de hielo"
  },
  "ui.engraving.opt_ice_resist": {
    ja: "氷属性耐性",
    "zh-cn": "冰属性抗性",
    "zh-tw": "冰屬性抗性",
    es: "Resistencia al hielo"
  },
  "ui.engraving.opt_lightning_attack": {
    ja: "風属性攻撃力",
    "zh-cn": "风属性攻击力",
    "zh-tw": "風屬性攻擊力",
    es: "Ataque de viento"
  },
  "ui.engraving.opt_lightning_resist": {
    ja: "風属性耐性",
    "zh-cn": "风属性抗性",
    "zh-tw": "風屬性抗性",
    es: "Resistencia al viento"
  },
  "ui.engraving.opt_magic_attack": {
    ja: "魔法攻撃力",
    "zh-cn": "魔法攻击力",
    "zh-tw": "魔法攻擊力",
    es: "Ataque mágico"
  },
  "ui.engraving.opt_magic_reduction": {
    ja: "魔法ダメージ減少",
    "zh-cn": "魔法伤害减免",
    "zh-tw": "魔法傷害減免",
    es: "Reducción de daño mágico"
  },
  "ui.engraving.opt_magic_resist": {
    ja: "魔法抵抗力",
    "zh-cn": "魔法抗性",
    "zh-tw": "魔法抗性",
    es: "Resistencia mágica"
  },
  "ui.engraving.opt_max_hp": {
    ja: "最大HP",
    "zh-cn": "最大生命值",
    "zh-tw": "最大生命值",
    es: "PS máximos"
  },
  "ui.engraving.opt_physical_attack": {
    ja: "物理攻撃力",
    "zh-cn": "物理攻击力",
    "zh-tw": "物理攻擊力",
    es: "Ataque físico"
  },
  "ui.engraving.opt_physical_reduction": {
    ja: "物理ダメージ減少",
    "zh-cn": "物理伤害减免",
    "zh-tw": "物理傷害減免",
    es: "Reducción de daño físico"
  },
  "ui.engraving.opt_poison_attack": {
    ja: "地属性攻撃力",
    "zh-cn": "地属性攻击力",
    "zh-tw": "地屬性攻擊力",
    es: "Ataque de tierra"
  },
  "ui.engraving.opt_poison_resist": {
    ja: "地属性耐性",
    "zh-cn": "地属性抗性",
    "zh-tw": "地屬性抗性",
    es: "Resistencia a la tierra"
  },
  "ui.engraving.option_pool_title": {
    ja: "出現可能オプション",
    "zh-cn": "可能出现的词条",
    "zh-tw": "可能出現的詞條",
    es: "Opciones disponibles"
  },
  "ui.engraving.owned_meso": {
    ja: "所持メル: ",
    "zh-cn": "持有金币: ",
    "zh-tw": "持有楓幣: ",
    es: "Meso en posesión: "
  },
  "ui.engraving.previous_option": {
    ja: "既存オプション",
    "zh-cn": "原词条",
    "zh-tw": "原詞條",
    es: "Opción anterior"
  },
  "ui.engraving.probability_title": {
    ja: "刻印数値確率",
    "zh-cn": "铭刻数值概率",
    "zh-tw": "銘刻數值機率",
    es: "Probabilidad del valor de grabado"
  },
  "ui.engraving.protect_help": {
    ja: "保護を使用すると既存の数値より低くなりません。",
    "zh-cn": "使用保护时数值不会低于原有数值。",
    "zh-tw": "使用保護時數值不會低於原有數值。",
    es: "La protección evita que el valor descienda por debajo de su valor anterior."
  },
  "ui.engraving.protect_label": {
    ja: "数値低下防止",
    "zh-cn": "防止数值下降",
    "zh-tw": "防止數值下降",
    es: "Evitar reducción de valor"
  },
  "ui.engraving.refine_desc": {
    ja: "オプションの種類は維持されます。保護を外すと数値が低下する場合があります。",
    "zh-cn": "词条种类保持不变。关闭保护时数值可能会下降。",
    "zh-tw": "詞條種類保持不變。關閉保護時數值可能會下降。",
    es: "El tipo de opción se mantiene. Sin protección, su valor puede disminuir."
  },
  "ui.engraving.refine_value": {
    ja: "数値再設定",
    "zh-cn": "重置数值",
    "zh-tw": "重設數值",
    es: "Restablecer valor"
  },
  "ui.engraving.scroll_chaos_desc": {
    ja: "装備ソケットに部位ごとのランダムなオプションと数値を抽選します。抽選後、既存オプションと新オプションのいずれかを選択して適用できます。",
    "zh-cn": "在装备插槽上按部位抽取随机词条和数值。抽取后可在原词条与新词条中选择应用。",
    "zh-tw": "在裝備插槽上按部位抽取隨機詞條和數值。抽取後可在原詞條與新詞條中選擇套用。",
    es: "Obtén una opción y valor aleatorios según la pieza para la ranura del equipo. Tras el sorteo, puedes elegir entre la opción anterior y la nueva para aplicarla."
  },
  "ui.engraving.scroll_chaos_name": {
    ja: "混沌の魔法刻印の書",
    "zh-cn": "混沌魔法铭刻卷轴",
    "zh-tw": "混沌魔法銘刻卷軸",
    es: "Pergamino de grabado del caos"
  },
  "ui.engraving.scroll_low": {
    ja: "呪文書が不足しています。",
    "zh-cn": "卷轴不足。",
    "zh-tw": "卷軸不足。",
    es: "No hay suficientes pergaminos."
  },
  "ui.engraving.scroll_picker_title": {
    ja: "呪文書選択",
    "zh-cn": "选择卷轴",
    "zh-tw": "選擇卷軸",
    es: "Seleccionar pergamino"
  },
  "ui.engraving.scroll_refine_desc": {
    ja: "選択した刻印ソケットのオプションは維持し、数値を再度抽選します。基本再設定には10,000メルが必要で、数値が低下する場合があります。保護再設定には合計50,000メルが必要で、数値の低下を防ぎます。",
    "zh-cn": "保留所选铭刻插槽的词条并重新抽取数值。基础重置需消耗10,000金币，数值可能会下降。保护重置共需消耗50,000金币，可防止数值下降。",
    "zh-tw": "保留所選銘刻插槽的詞條並重新抽取數值。基礎重設需消耗10,000楓幣，數值可能會下降。保護重設共需消耗50,000楓幣，可防止數值下降。",
    es: "Vuelve a sortear el valor de la ranura de grabado seleccionada manteniendo su opción. El restablecimiento básico cuesta 10.000 Meso y puede reducir el valor. El restablecimiento protegido cuesta 50.000 Meso en total y evita reducciones."
  },
  "ui.engraving.scroll_refine_name": {
    ja: "魔法刻印精製石",
    "zh-cn": "魔法铭刻精炼石",
    "zh-tw": "魔法銘刻精煉石",
    es: "Piedra de refinamiento de grabado"
  },
  "ui.engraving.scroll_select": {
    ja: "選択する",
    "zh-cn": "选择",
    "zh-tw": "選擇",
    es: "Seleccionar"
  },
  "ui.engraving.scroll_select_desc": {
    ja: "所持している魔法刻印呪文書のリストから刻印する呪文書を選択します。",
    "zh-cn": "从持有的魔法铭刻卷轴列表中选择要铭刻的卷轴。",
    "zh-tw": "從持有的魔法銘刻卷軸清單中選擇要銘刻的卷軸。",
    es: "Selecciona el pergamino que deseas usar de la lista de pergaminos de grabado en posesión."
  },
  "ui.engraving.scroll_select_prompt": {
    ja: "呪文書を選択してください (+ クリック)",
    "zh-cn": "请选择卷轴 (+ 点击)",
    "zh-tw": "請選擇卷軸 (+ 點擊)",
    es: "Por favor, selecciona un pergamino (haz clic en +)"
  },
  "ui.engraving.select_equipment": {
    ja: "装備を選択してください。",
    "zh-cn": "请选择装备。",
    "zh-tw": "請選擇裝備。",
    es: "Por favor, selecciona un equipo."
  },
  "ui.engraving.slot_accessory": {
    ja: "装飾品",
    "zh-cn": "饰品",
    "zh-tw": "飾品",
    es: "Accesorio"
  },
  "ui.engraving.slot_armor": {
    ja: "防具",
    "zh-cn": "防具",
    "zh-tw": "防具",
    es: "Armadura"
  },
  "ui.engraving.slot_weapon": {
    ja: "武器",
    "zh-cn": "武器",
    "zh-tw": "武器",
    es: "Arma"
  },
  "ui.engraving.socket_1": {
    ja: "1番ソケット",
    "zh-cn": "1号插槽",
    "zh-tw": "1號插槽",
    es: "Ranura 1"
  },
  "ui.engraving.socket_2": {
    ja: "2番ソケット",
    "zh-cn": "2号插槽",
    "zh-tw": "2號插槽",
    es: "Ranura 2"
  },
  "ui.engraving.socket_3": {
    ja: "3番ソケット",
    "zh-cn": "3号插槽",
    "zh-tw": "3號插槽",
    es: "Ranura 3"
  },
  "ui.engraving.stone_low": {
    ja: "精製石が不足しています。",
    "zh-cn": "精炼石不足。",
    "zh-tw": "精煉石不足。",
    es: "No hay suficientes piedras de refinamiento."
  },
  "ui.engraving.title": {
    ja: "魔法刻印",
    "zh-cn": "魔法铭刻",
    "zh-tw": "魔法銘刻",
    es: "Grabado mágico"
  },
  "ui.expeditionheader.001": {
    ja: "遠征隊",
    "zh-cn": "远征队",
    "zh-tw": "遠征隊",
    es: "Expedición"
  },
  "ui.expeditionheader.002": {
    ja: "遠征隊レベルが上がりました！",
    "zh-cn": "远征队等级提升！",
    "zh-tw": "遠征隊等級提升！",
    es: "¡El nivel de la expedición ha aumentado!"
  },
  "ui.expeditionheader.003": {
    ja: "レベルアップ報酬",
    "zh-cn": "升级奖励",
    "zh-tw": "升級獎勵",
    es: "Recompensas de subida de nivel"
  },
  "ui.expeditionheader.004": {
    ja: "受け取る",
    "zh-cn": "领取",
    "zh-tw": "領取",
    es: "Reclamar"
  },
  "ui.expeditionheader.005": {
    ja: "エネルギー",
    "zh-cn": "能量",
    "zh-tw": "能量",
    es: "Energía"
  },
  "ui.expeditionheader.006": {
    ja: "Lv.",
    "zh-cn": "Lv.",
    "zh-tw": "Lv.",
    es: "Nv."
  }
};

fs.writeFileSync("tools/msw/translations/batches/trans_b2.json", JSON.stringify(trans2, null, 2), "utf8");

let allErrors = [];
for (const r of b2) {
  const t = trans2[r.Key];
  if (!t) {
    allErrors.push(`MISSING_KEY:${r.Key}`);
    continue;
  }
  const row = { ...r, ...t };
  const errs = validateRow(row);
  if (errs.length > 0) allErrors.push(...errs);
}
console.log("Batch 2 count:", Object.keys(trans2).length, "Expected:", b2.length, "Errors:", allErrors);

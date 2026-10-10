"use strict";

module.exports = {
  // === SKILL DESC BASIS / EFF / HEAD / INTRO / KIND / NOUN / SLOT / STAT / STATUS / TARGET / UNIT (99) ===
  "skill.desc.basis.magic": {
    "ja": "魔法攻撃力",
    "zh-cn": "魔法攻击力",
    "zh-tw": "魔法攻擊力",
    "es": "ataque mágico"
  },
  "skill.desc.basis.physical": {
    "ja": "物理攻撃力",
    "zh-cn": "物理攻击力",
    "zh-tw": "物理攻擊力",
    "es": "ataque físico"
  },
  "skill.desc.basis.weapon": {
    "ja": "装備武器に応じた物理または魔法攻撃力",
    "zh-cn": "与装备武器对应的物理或魔法攻击力",
    "zh-tw": "與裝備武器對應的物理或魔法攻擊力",
    "es": "ataque físico o mágico según el arma equipada"
  },
  "skill.desc.eff.chain_damage": {
    "ja": "{0}の{1}の順序で複数の対象に連続でダメージを与えます。",
    "zh-cn": "按照{0}的{1}顺序连续打击多个目标。",
    "zh-tw": "按照{0}的{1}順序連續打擊多個目標。",
    "es": "Golpea a varios objetivos consecutivos causando {1} de {0}."
  },
  "skill.desc.eff.cooldown": {
    "ja": "{0}秒ごとに再使用できます。",
    "zh-cn": "每{0}秒可再次使用。",
    "zh-tw": "每{0}秒可再次使用。",
    "es": "Se puede usar de nuevo cada {0} s."
  },
  "skill.desc.eff.damage": {
    "ja": "{0}の{1}%に相当するダメージを与えます。",
    "zh-cn": "造成相当于{0}的{1}%的伤害。",
    "zh-tw": "造成相當於{0}的{1}%的傷害。",
    "es": "Inflige un daño equivalente al {1}% de {0}."
  },
  "skill.desc.eff.damage_conditional": {
    "ja": "条件を満たすとダメージがさらに{0}%増加します。",
    "zh-cn": "满足条件时伤害额外增加{0}%。",
    "zh-tw": "滿足條件時傷害額外增加{0}%。",
    "es": "Si se cumple la condición, el daño aumenta un {0}% adicional."
  },
  "skill.desc.eff.damage_conditional_ambush": {
    "ja": "奇襲戦闘中はダメージがさらに{0}%増加します。",
    "zh-cn": "突袭战斗中，伤害额外增加{0}%。",
    "zh-tw": "突襲戰鬥中，傷害額外增加{0}%。",
    "es": "Durante una emboscada, el daño aumenta un {0}% adicional."
  },
  "skill.desc.eff.damage_conditional_low_hp": {
    "ja": "対象のHPが最大HPの35%未満なら、ダメージがさらに{0}%増加します。",
    "zh-cn": "目标HP低于最大HP的35%时，伤害额外增加{0}%。",
    "zh-tw": "目標HP低於最大HP的35%時，傷害額外增加{0}%。",
    "es": "Si los PS del objetivo están por debajo del 35% de sus PS máximos, el daño aumenta un {0}% adicional."
  },
  "skill.desc.eff.frontmost_only": {
    "ja": "対象が同じパーティーの最前方の味方である場合のみ：{0}",
    "zh-cn": "仅当目标是同一队伍最前方的友军时：{0}",
    "zh-tw": "僅當目標是同一隊伍最前方的友軍時：{0}",
    "es": "Solo si el objetivo es el aliado situado más adelante del mismo grupo: {0}"
  },
  "skill.desc.eff.stat_addition": {
    "ja": "使用者の{0}の{1}%を加算します。",
    "zh-cn": "额外增加施法者{0}数值的{1}%。",
    "zh-tw": "額外增加施法者{0}數值的{1}%。",
    "es": "Añade el {1}% de {0} del usuario."
  },
  "skill.desc.eff.party_luck_addition": {
    "ja": "同じパーティーの生存している味方の幸運計算値の合計の{0}%を加算します。",
    "zh-cn": "额外增加同一队伍中存活友军的幸运计算值总和的{0}%。",
    "zh-tw": "額外增加同一隊伍中存活友軍的幸運計算值總和的{0}%。",
    "es": "Añade el {0}% de la Suerte calculada total de los aliados vivos del mismo grupo."
  },
  "skill.desc.eff.damage_element": {
    "ja": "ダメージの一部が{0}属性として適用されます。",
    "zh-cn": "部分伤害转化为{0}属性伤害。",
    "zh-tw": "部分傷害轉化為{0}屬性傷害。",
    "es": "Parte del daño se aplica como atributo {0}."
  },
  "skill.desc.eff.damage_hit": {
    "ja": "命中率が{0}%p上昇します。",
    "zh-cn": "命中率提升{0}%p。",
    "zh-tw": "命中率提升{0}%p。",
    "es": "La tasa de precisión aumenta un {0}%p."
  },
  "skill.desc.eff.damage_pierce_evasion": {
    "ja": "対象の回避を{0}%無視します。",
    "zh-cn": "无视目标{0}%的闪避。",
    "zh-tw": "無視目標{0}%的閃避。",
    "es": "Ignora el {0}% de la esquiva del objetivo."
  },
  "skill.desc.eff.damage_pierce_reduction": {
    "ja": "対象の物理被ダメージ減少を{0}%p無視します。",
    "zh-cn": "无视目标{0}%p的物理伤害减免。",
    "zh-tw": "無視目標{0}%p的物理傷害減免。",
    "es": "Ignora un {0}%p de la reducción de daño físico del objetivo."
  },
  "skill.desc.eff.damage_reduction": {
    "ja": "受ける物理ダメージを{0}%p、魔法ダメージを{1}%p減少させます。",
    "zh-cn": "受到的物理伤害减少{0}%p，魔法伤害减少{1}%p。",
    "zh-tw": "受到的物理傷害減少{0}%p，魔法傷害減少{1}%p。",
    "es": "Reduce el daño físico recibido un {0}%p y el daño mágico un {1}%p."
  },
  "skill.desc.eff.dispel": {
    "ja": "状態異常を1つ、{0}%の確率で解除します。",
    "zh-cn": "有{0}%的概率解除1个状态异常。",
    "zh-tw": "有{0}%的機率解除1個狀態異常。",
    "es": "Elimina un estado alterado con una probabilidad del {0}%."
  },
  "skill.desc.eff.duration": {
    "ja": "{0}（{1}秒間）",
    "zh-cn": "{0}（持续{1}秒）",
    "zh-tw": "{0}（持續{1}秒）",
    "es": "{0} (durante {1} s)"
  },
  "skill.desc.eff.element_resist": {
    "ja": "{0}属性耐性が{1}上昇します。",
    "zh-cn": "{0}属性抗性提升{1}。",
    "zh-tw": "{0}屬性抗性提升{1}。",
    "es": "La resistencia a {0} aumenta en {1}."
  },
  "skill.desc.eff.exploration_check": {
    "ja": "探検判定の成功率が{0}上昇します。",
    "zh-cn": "探险判定成功率提升{0}。",
    "zh-tw": "探險判定成功率提升{0}。",
    "es": "La tasa de éxito en pruebas de exploración aumenta en {0}."
  },
  "skill.desc.eff.heal": {
    "ja": "基本{0}に知力の{1}倍を加算した量だけHPを回復させます。",
    "zh-cn": "恢复相当于基础值{0}加上智力{1}倍的生命值。",
    "zh-tw": "恢復相當於基礎值{0}加上智力{1}倍的生命值。",
    "es": "Restaura PS equivalentes a {0} base más {1} veces la INT."
  },
  "skill.desc.eff.heal_multiplier": {
    "ja": "最終回復量に{0}%を乗算します。",
    "zh-cn": "最终治疗量乘以{0}%。",
    "zh-tw": "最終治療量乘以{0}%。",
    "es": "Multiplica la curación final por el {0}%."
  },
  "skill.desc.eff.modifier": {
    "ja": "{0} {1}",
    "zh-cn": "{0} {1}",
    "zh-tw": "{0} {1}",
    "es": "{0} {1}"
  },
  "skill.desc.eff.multi_hit": {
    "ja": "{0}の{1}%を{2}回に分割して連続でダメージを与えます。",
    "zh-cn": "将{0}的{1}%分摊为{2}次连续打击。",
    "zh-tw": "將{0}的{1}%分攤為{2}次連續打擊。",
    "es": "Golpea consecutivamente {2} veces dividiendo el {1}% de {0}."
  },
  "skill.desc.eff.shield": {
    "ja": "最大HPの{0}%相当のシールドを生成します。",
    "zh-cn": "生成相当于最大生命值{0}%的护盾。",
    "zh-tw": "生成相當於最大生命值{0}%的護盾。",
    "es": "Crea un escudo equivalente al {0}% de los PS máx."
  },
  "skill.desc.eff.stat_flat": {
    "ja": "{0}ステータスが{1}上昇します。",
    "zh-cn": "{0}属性提升{1}。",
    "zh-tw": "{0}屬性提升{1}。",
    "es": "La estadística {0} aumenta en {1}."
  },
  "skill.desc.eff.status": {
    "ja": "対象を{0}状態にします。",
    "zh-cn": "使目标陷入{0}状态。",
    "zh-tw": "使目標陷入{0}狀態。",
    "es": "Aplica el estado {0} al objetivo."
  },
  "skill.desc.eff.status_magnitude": {
    "ja": "対象を{0}状態にします。強度は{1}%です。",
    "zh-cn": "使目标陷入{0}状态。强度为{1}%。",
    "zh-tw": "使目標陷入{0}狀態。強度為{1}%。",
    "es": "Aplica el estado {0} al objetivo. La potencia es del {1}%."
  },
  "skill.desc.eff.taunt": {
    "ja": "周囲の敵最大{0}体が自身を狙うよう注意を引きます。",
    "zh-cn": "嘲讽周围最多{0}名敌人以吸引其攻击自身。",
    "zh-tw": "嘲諷周圍最多{0}名敵人以吸引其攻擊自身。",
    "es": "Atrae la atención de hasta {0} enemigos cercanos para que te ataquen."
  },
  "skill.desc.element.electric": {
    "ja": "風",
    "zh-cn": "风",
    "zh-tw": "風",
    "es": "viento"
  },
  "skill.desc.element.fire": {
    "ja": "火炎",
    "zh-cn": "火焰",
    "zh-tw": "火焰",
    "es": "fuego"
  },
  "skill.desc.element.generic": {
    "ja": "属性",
    "zh-cn": "属性",
    "zh-tw": "屬性",
    "es": "elemental"
  },
  "skill.desc.element.ice": {
    "ja": "氷",
    "zh-cn": "冰",
    "zh-tw": "冰",
    "es": "hielo"
  },
  "skill.desc.element.poison": {
    "ja": "大地",
    "zh-cn": "大地",
    "zh-tw": "大地",
    "es": "tierra"
  },
  "skill.desc.fallback": {
    "ja": "このスキルの詳細情報をまだ読み込めていません。",
    "zh-cn": "尚未加载该技能的详细信息。",
    "zh-tw": "尚未載入該技能的詳細資訊。",
    "es": "Aún no se ha cargado la información detallada de esta habilidad."
  },
  "skill.desc.head.level": {
    "ja": "{0} · Lv.{1}",
    "zh-cn": "{0} · Lv.{1}",
    "zh-tw": "{0} · Lv.{1}",
    "es": "{0} · Lv.{1}"
  },
  "skill.desc.head.line": {
    "ja": "{0}等級 · {1}",
    "zh-cn": "{0}品级 · {1}",
    "zh-tw": "{0}品級 · {1}",
    "es": "{0} grado · {1}"
  },
  "skill.desc.intro.active_enemy_closed": {
    "ja": "{0}を狙って使用します。",
    "zh-cn": "瞄准{0}使用。",
    "zh-tw": "瞄準{0}使用。",
    "es": "Se usa contra {0}."
  },
  "skill.desc.intro.active_enemy_open": {
    "ja": "{0}を狙って使用します。",
    "zh-cn": "瞄准{0}使用。",
    "zh-tw": "瞄準{0}使用。",
    "es": "Se usa contra {0}."
  },
  "skill.desc.intro.active_friendly": {
    "ja": "{0}に使用します。",
    "zh-cn": "对{0}使用。",
    "zh-tw": "對{0}使用。",
    "es": "Se usa en {0}."
  },
  "skill.desc.intro.passive": {
    "ja": "{0}に常に適用される効果です。",
    "zh-cn": "始终对{0}生效的效果。",
    "zh-tw": "始終對{0}生效的效果。",
    "es": "Efecto siempre activo para {0}."
  },
  "skill.desc.intro.unique": {
    "ja": "この人物のみが持つ才能で、戦闘中ずっと自然に発揮されます。",
    "zh-cn": "该人物独有的天赋，在战斗中全程自动生效。",
    "zh-tw": "該人物獨有的天賦，在戰鬥中全程自動生效。",
    "es": "Talento exclusivo de este personaje que se manifiesta por sí solo durante el combate."
  },
  "skill.desc.kind.active": {
    "ja": "アクティブスキル",
    "zh-cn": "主动技能",
    "zh-tw": "主動技能",
    "es": "Habilidad activa"
  },
  "skill.desc.kind.passive": {
    "ja": "パッシブスキル",
    "zh-cn": "被动技能",
    "zh-tw": "被動技能",
    "es": "Habilidad pasiva"
  },
  "skill.desc.kind.unique": {
    "ja": "一般固有スキル",
    "zh-cn": "普通固有技能",
    "zh-tw": "普通固有技能",
    "es": "Habilidad única general"
  },
  "skill.desc.noun.active_cooldown": {
    "ja": "アクティブスキルのクールダウン",
    "zh-cn": "主动技能冷却时间",
    "zh-tw": "主動技能冷卻時間",
    "es": "Tiempo de recarga de habilidad activa"
  },
  "skill.desc.noun.all_damage_reduction": {
    "ja": "受けるすべてのダメージ減少",
    "zh-cn": "受到的所有伤害减少",
    "zh-tw": "受到的所有傷害減少",
    "es": "Reducción de todo el daño recibido"
  },
  "skill.desc.noun.ally_damage_reduction": {
    "ja": "自分より敵に近い味方が受けるダメージ減少",
    "zh-cn": "比自身更靠近敌人的友军受到的伤害减少",
    "zh-tw": "比自身更靠近敵人的友軍受到的傷害減少",
    "es": "Reducción de daño recibido por aliados más cerca de los enemigos que tú"
  },
  "skill.desc.noun.ambush_damage": {
    "ja": "奇襲ダメージ",
    "zh-cn": "突袭伤害",
    "zh-tw": "突襲傷害",
    "es": "Daño de emboscada"
  },
  "skill.desc.noun.ambush_risk": {
    "ja": "野営中に奇襲を受ける確率",
    "zh-cn": "露营时遭遇突袭的概率",
    "zh-tw": "露營時遭遇突襲的機率",
    "es": "Probabilidad de sufrir emboscada al acampar"
  },
  "skill.desc.noun.damage_done": {
    "ja": "与ダメージ",
    "zh-cn": "造成伤害",
    "zh-tw": "造成傷害",
    "es": "Daño infligido"
  },
  "skill.desc.noun.damage_reduction": {
    "ja": "被ダメージ減少",
    "zh-cn": "受到的伤害减少",
    "zh-tw": "受到的傷害減少",
    "es": "Reducción de daño recibido"
  },
  "skill.desc.noun.evasion": {
    "ja": "回避",
    "zh-cn": "闪避",
    "zh-tw": "閃避",
    "es": "Esquiva"
  },
  "skill.desc.noun.extra_resource": {
    "ja": "追加資源獲得確率",
    "zh-cn": "额外资源获取概率",
    "zh-tw": "額外資源獲取機率",
    "es": "Probabilidad de obtener recursos adicionales"
  },
  "skill.desc.noun.farm_rate_rare": {
    "ja": "希少採取確率",
    "zh-cn": "稀有采集概率",
    "zh-tw": "稀有採集機率",
    "es": "Probabilidad de recolección rara"
  },
  "skill.desc.noun.farm_yield_common": {
    "ja": "一般採取獲得量",
    "zh-cn": "普通采集获取量",
    "zh-tw": "普通採集獲取量",
    "es": "Rendimiento de recolección común"
  },
  "skill.desc.noun.healing_done": {
    "ja": "回復量",
    "zh-cn": "治疗量",
    "zh-tw": "治療量",
    "es": "Cantidad de curación"
  },
  "skill.desc.noun.hidden_reward_weight": {
    "ja": "隠し報酬出現比重",
    "zh-cn": "隐藏奖励出现权重",
    "zh-tw": "隱藏獎勵出現權重",
    "es": "Ponderación de aparición de recompensas ocultas"
  },
  "skill.desc.noun.injury_resist": {
    "ja": "負傷耐性",
    "zh-cn": "负伤抗性",
    "zh-tw": "負傷抗性",
    "es": "Resistencia a lesiones"
  },
  "skill.desc.noun.magic_damage": {
    "ja": "魔法ダメージ",
    "zh-cn": "魔法伤害",
    "zh-tw": "魔法傷害",
    "es": "Daño mágico"
  },
  "skill.desc.noun.max_hp": {
    "ja": "最大HP",
    "zh-cn": "最大生命值",
    "zh-tw": "最大生命值",
    "es": "PS máx."
  },
  "skill.desc.noun.mining_yield": {
    "ja": "採掘獲得量",
    "zh-cn": "采矿获取量",
    "zh-tw": "採礦獲取量",
    "es": "Rendimiento de minería"
  },
  "skill.desc.noun.move_supply": {
    "ja": "移動にかかる補給",
    "zh-cn": "移动消耗补给",
    "zh-tw": "移動消耗補給",
    "es": "Suministros consumidos por movimiento"
  },
  "skill.desc.noun.overheal_to_shield": {
    "ja": "超過回復量がシールドに変換される割合",
    "zh-cn": "溢出治疗量转化为护盾的比例",
    "zh-tw": "溢出治療量轉化為護盾的比例",
    "es": "Tasa de conversión de sobrecuración en escudo"
  },
  "skill.desc.noun.party_luck": {
    "ja": "部隊幸運計算値",
    "zh-cn": "部队幸运计算值",
    "zh-tw": "部隊幸運計算值",
    "es": "Valor de suerte de la tropa"
  },
  "skill.desc.noun.party_mobility": {
    "ja": "部隊機動力",
    "zh-cn": "部队机动力",
    "zh-tw": "部隊機動力",
    "es": "Movilidad de la tropa"
  },
  "skill.desc.noun.physical_damage": {
    "ja": "物理ダメージ",
    "zh-cn": "物理伤害",
    "zh-tw": "物理傷害",
    "es": "Daño físico"
  },
  "skill.desc.noun.port_detect_range": {
    "ja": "拠点探知範囲",
    "zh-cn": "据点探测范围",
    "zh-tw": "據點探測範圍",
    "es": "Alcance de detección de bases"
  },
  "skill.desc.noun.port_detect_sense": {
    "ja": "拠点探知感覚",
    "zh-cn": "据点探测感知",
    "zh-tw": "據點探測感知",
    "es": "Sentido de detección de bases"
  },
  "skill.desc.noun.precision_hit": {
    "ja": "正確度",
    "zh-cn": "精确度",
    "zh-tw": "精確度",
    "es": "Exactitud"
  },
  "skill.desc.noun.rare_reward_weight": {
    "ja": "希少報酬出現比重",
    "zh-cn": "稀有奖励出现权重",
    "zh-tw": "稀有獎勵出現權重",
    "es": "Ponderación de aparición de recompensas raras"
  },
  "skill.desc.noun.redirect_ally_damage": {
    "ja": "近くの味方のダメージを肩代わりする割合",
    "zh-cn": "替附近友军承受伤害的比例",
    "zh-tw": "替附近友軍承受傷害的比例",
    "es": "Proporción de daño asumido en lugar de aliados cercanos"
  },
  "skill.desc.noun.self_damage_reduction": {
    "ja": "自身が受けるダメージの減少",
    "zh-cn": "自身受到的伤害减少",
    "zh-tw": "自身受到的傷害減少",
    "es": "Reducción de daño recibido por uno mismo"
  },
  "skill.desc.noun.status_duration_taken": {
    "ja": "受ける状態異常の持続時間",
    "zh-cn": "受到的状态异常持续时间",
    "zh-tw": "受到的狀態異常持續時間",
    "es": "Duración de los estados alterados recibidos"
  },
  "skill.desc.noun.trace_duration": {
    "ja": "残す痕跡の持続時間",
    "zh-cn": "遗留痕迹的持续时间",
    "zh-tw": "遺留痕跡的持續時間",
    "es": "Duración de los rastros dejados"
  },
  "skill.desc.slot.empty": {
    "ja": "まだこのスロットにスキルをセットしていません。",
    "zh-cn": "尚未在此槽位装备技能。",
    "zh-tw": "尚未在此欄位裝備技能。",
    "es": "Aún no se ha equipado ninguna habilidad en esta casilla."
  },
  "skill.desc.slot.locked": {
    "ja": "昇格するとこのスロットが解放されます。",
    "zh-cn": "晋级后将解锁此槽位。",
    "zh-tw": "晉級後將解鎖此欄位。",
    "es": "Esta casilla se desbloquea tras el ascenso."
  },
  "skill.desc.stat.agi": {
    "ja": "敏捷",
    "zh-cn": "敏捷",
    "zh-tw": "敏捷",
    "es": "AGI"
  },
  "skill.desc.stat.generic": {
    "ja": "能力値",
    "zh-cn": "属性值",
    "zh-tw": "屬性值",
    "es": "estadística"
  },
  "skill.desc.stat.int": {
    "ja": "知力",
    "zh-cn": "智力",
    "zh-tw": "智力",
    "es": "INT"
  },
  "skill.desc.stat.luck": {
    "ja": "幸運",
    "zh-cn": "运气",
    "zh-tw": "運氣",
    "es": "SUE"
  },
  "skill.desc.stat.sense": {
    "ja": "感覚",
    "zh-cn": "感知",
    "zh-tw": "感知",
    "es": "SEN"
  },
  "skill.desc.stat.str": {
    "ja": "力",
    "zh-cn": "力量",
    "zh-tw": "力量",
    "es": "FUE"
  },
  "skill.desc.stat.vit": {
    "ja": "体力",
    "zh-cn": "体力",
    "zh-tw": "體力",
    "es": "VIT"
  },
  "skill.desc.status.generic": {
    "ja": "状態異常",
    "zh-cn": "状态异常",
    "zh-tw": "狀態異常",
    "es": "estado alterado"
  },
  "skill.desc.status.mana_seal": {
    "ja": "マナ封印",
    "zh-cn": "法力封印",
    "zh-tw": "法力封印",
    "es": "Sello de maná"
  },
  "skill.desc.status.slow": {
    "ja": "鈍化",
    "zh-cn": "迟缓",
    "zh-tw": "遲緩",
    "es": "Ralentización"
  },
  "skill.desc.status.stun": {
    "ja": "気絶",
    "zh-cn": "眩晕",
    "zh-tw": "眩暈",
    "es": "Aturdimiento"
  },
  "skill.desc.status.vulnerable": {
    "ja": "脆弱",
    "zh-cn": "脆弱",
    "zh-tw": "脆弱",
    "es": "Vulnerabilidad"
  },
  "skill.desc.status.weaken": {
    "ja": "弱体化",
    "zh-cn": "虚弱",
    "zh-tw": "虛弱",
    "es": "Debilitamiento"
  },
  "skill.desc.target.allies_all": {
    "ja": "味方全員",
    "zh-cn": "全体友军",
    "zh-tw": "全體友軍",
    "es": "todos los aliados"
  },
  "skill.desc.target.ally_lowest_hp": {
    "ja": "HPが最も減っている味方",
    "zh-cn": "生命值损失最多的友军",
    "zh-tw": "生命值損失最多的友軍",
    "es": "el aliado más herido"
  },
  "skill.desc.target.auto": {
    "ja": "戦闘で自動選択された対象",
    "zh-cn": "战斗中自动选择的目标",
    "zh-tw": "戰鬥中自動選擇的目標",
    "es": "objetivo elegido automáticamente en combate"
  },
  "skill.desc.target.enemies_box": {
    "ja": "範囲内の敵全員",
    "zh-cn": "范围内的全体敌人",
    "zh-tw": "範圍內的全體敵人",
    "es": "todos los enemigos en el alcance"
  },
  "skill.desc.target.enemies_chain": {
    "ja": "密集している複数の敵",
    "zh-cn": "密集的多名敌人",
    "zh-tw": "密集的多名敵人",
    "es": "varios enemigos agrupados"
  },
  "skill.desc.target.enemy_lowest_hp": {
    "ja": "HPが最も減っている敵",
    "zh-cn": "生命值损失最多的敌人",
    "zh-tw": "生命值損失最多的敵人",
    "es": "el enemigo más herido"
  },
  "skill.desc.target.enemy_most_actives": {
    "ja": "アクティブスキルを最も多く持つ敵",
    "zh-cn": "持有最多主动技能的敌人",
    "zh-tw": "持有最多主動技能的敵人",
    "es": "el enemigo con más habilidades activas"
  },
  "skill.desc.target.enemy_nearest": {
    "ja": "最も近い敵",
    "zh-cn": "最近的敌人",
    "zh-tw": "最近的敵人",
    "es": "el enemigo más cercano"
  },
  "skill.desc.target.enemy_top_attack": {
    "ja": "攻撃力が最も高い敵",
    "zh-cn": "攻击力最高的敌人",
    "zh-tw": "攻擊力最高的敵人",
    "es": "el enemigo con el mayor ataque"
  },
  "skill.desc.target.enemy_top_evasion": {
    "ja": "回避が最も高い敵",
    "zh-cn": "闪避最高的敌人",
    "zh-tw": "閃避最高的敵人",
    "es": "el enemigo con la mayor esquiva"
  },
  "skill.desc.target.enemy_top_maxhp": {
    "ja": "最大HPが最も高い敵",
    "zh-cn": "最大生命值最高的敌人",
    "zh-tw": "最大生命值最高的敵人",
    "es": "el enemigo con los mayores PS máx."
  },
  "skill.desc.target.self": {
    "ja": "自身",
    "zh-cn": "自身",
    "zh-tw": "自身",
    "es": "uno mismo"
  },
  "skill.desc.unit.ticks": {
    "ja": "ティック",
    "zh-cn": "刻",
    "zh-tw": "刻",
    "es": " tics"
  },

  // === SKILL GRADE (5) ===
  "skill.grade.common": {
    "ja": "一般",
    "zh-cn": "普通",
    "zh-tw": "普通",
    "es": "Común"
  },
  "skill.grade.epic": {
    "ja": "英雄",
    "zh-cn": "英雄",
    "zh-tw": "英雄",
    "es": "Épico"
  },
  "skill.grade.legendary": {
    "ja": "伝説",
    "zh-cn": "传说",
    "zh-tw": "傳說",
    "es": "Legendario"
  },
  "skill.grade.rare": {
    "ja": "希少",
    "zh-cn": "稀有",
    "zh-tw": "稀有",
    "es": "Raro"
  },
  "skill.grade.ultimate": {
    "ja": "究極",
    "zh-cn": "终极",
    "zh-tw": "終極",
    "es": "Definitivo"
  },

  // === SKILL INHERITANCE (4) ===
  "skill.inheritance.reason.grade5": {
    "ja": "5等級のスキルは装備中であっても伝承できません。",
    "zh-cn": "5阶技能即使处于装备状态也无法传承。",
    "zh-tw": "5階技能即使處於裝備狀態也無法傳承。",
    "es": "Las habilidades de grado 5 no se pueden heredar aunque estén equipadas."
  },
  "skill.inheritance.reason.ultimate": {
    "ja": "究極等級のスキルは伝承できません。",
    "zh-cn": "终极品级技能无法传承。",
    "zh-tw": "終極品級技能無法傳承。",
    "es": "Las habilidades de grado definitivo no se pueden heredar."
  },
  "skill.inheritance.reason.unavailable": {
    "ja": "伝承できないスキルです。",
    "zh-cn": "无法传承的技能。",
    "zh-tw": "無法傳承的技能。",
    "es": "Esta habilidad no se puede heredar."
  },
  "skill.inheritance.reason.unique_grade5": {
    "ja": "一般固有スキル5次は伝承できません。",
    "zh-cn": "普通固有技能第5阶无法传承。",
    "zh-tw": "普通固有技能第5階無法傳承。",
    "es": "Las habilidades únicas generales de Fase 5 no se pueden heredar."
  },

  // === SKILL KIND (2) ===
  "skill.kind.active_short": {
    "ja": "アクティブ",
    "zh-cn": "主动",
    "zh-tw": "主動",
    "es": "Activa"
  },
  "skill.kind.passive_short": {
    "ja": "パッシブ",
    "zh-cn": "被动",
    "zh-tw": "被動",
    "es": "Pasiva"
  },

  // === SKILL MONSTER (1) ===
  "skill.monster.describe": {
    "ja": "%s · %s\nLv1基準: %s\n専用演出: %s\n推奨編成: %s (追加シナジー未適用)",
    "zh-cn": "%s · %s\nLv1基准: %s\n专属演出: %s\n推荐组合: %s (未应用追加共鸣)",
    "zh-tw": "%s · %s\nLv1基準: %s\n專屬演出: %s\n推薦組合: %s (未套用追加共鳴)",
    "es": "%s · %s\nBase de Nv. 1: %s\nEfecto visual exclusivo: %s\nCombinación recomendada: %s (sinergia adicional no aplicada)"
  },

  // === SKILL SLOT (39) ===
  "skill.slot.01": {
    "ja": "パワーストライク",
    "zh-cn": "强力一击",
    "zh-tw": "強力一擊",
    "es": "Golpe de poder"
  },
  "skill.slot.02": {
    "ja": "魔力弾",
    "zh-cn": "魔力弹",
    "zh-tw": "魔力彈",
    "es": "Proyectil arcano"
  },
  "skill.slot.03": {
    "ja": "小治癒",
    "zh-cn": "微型治疗",
    "zh-tw": "微型治療",
    "es": "Curación menor"
  },
  "skill.slot.04": {
    "ja": "防御の構え",
    "zh-cn": "防御姿态",
    "zh-tw": "防禦姿態",
    "es": "Postura defensiva"
  },
  "skill.slot.05": {
    "ja": "素早い足さばき",
    "zh-cn": "迅捷步伐",
    "zh-tw": "迅捷步伐",
    "es": "Paso rápido"
  },
  "skill.slot.06": {
    "ja": "警戒魔法",
    "zh-cn": "警戒魔法",
    "zh-tw": "警戒魔法",
    "es": "Magia de vigilancia"
  },
  "skill.slot.07": {
    "ja": "精密射撃",
    "zh-cn": "精密射击",
    "zh-tw": "精密射擊",
    "es": "Disparo preciso"
  },
  "skill.slot.08": {
    "ja": "支えの防壁",
    "zh-cn": "支撑护盾",
    "zh-tw": "支撐護盾",
    "es": "Barrera de contención"
  },
  "skill.slot.09": {
    "ja": "弱体化の標章",
    "zh-cn": "虚弱印记",
    "zh-tw": "虛弱印記",
    "es": "Marca de debilitamiento"
  },
  "skill.slot.10": {
    "ja": "鉱脈鑑別",
    "zh-cn": "矿脉鉴别",
    "zh-tw": "礦脈鑑別",
    "es": "Tasación de vetas"
  },
  "skill.slot.11": {
    "ja": "軽い荷物",
    "zh-cn": "轻便行囊",
    "zh-tw": "輕便行囊",
    "es": "Carga ligera"
  },
  "skill.slot.12": {
    "ja": "幸運の巾着",
    "zh-cn": "幸运锦囊",
    "zh-tw": "幸運錦囊",
    "es": "Bolsa de la suerte"
  },
  "skill.slot.13": {
    "ja": "影の襲撃",
    "zh-cn": "暗影突袭",
    "zh-tw": "暗影突襲",
    "es": "Asalto sombrío"
  },
  "skill.slot.14": {
    "ja": "幸運の治癒",
    "zh-cn": "幸运治疗",
    "zh-tw": "幸運治療",
    "es": "Curación afortunada"
  },
  "skill.slot.15": {
    "ja": "シールドバッシュ",
    "zh-cn": "盾牌猛击",
    "zh-tw": "盾牌猛擊",
    "es": "Golpe de escudo"
  },
  "skill.slot.16": {
    "ja": "連鎖突風",
    "zh-cn": "连锁突风",
    "zh-tw": "連鎖突風",
    "es": "Ráfaga en cadena"
  },
  "skill.slot.17": {
    "ja": "氷結槍",
    "zh-cn": "冰结之枪",
    "zh-tw": "冰結之槍",
    "es": "Lanza de hielo"
  },
  "skill.slot.18": {
    "ja": "応急手当",
    "zh-cn": "应急处置",
    "zh-tw": "應急處置",
    "es": "Primeros auxilios"
  },
  "skill.slot.19": {
    "ja": "狩人の標章",
    "zh-cn": "猎人印记",
    "zh-tw": "獵人印記",
    "es": "Marca del cazador"
  },
  "skill.slot.20": {
    "ja": "大地の加護",
    "zh-cn": "大地庇护",
    "zh-tw": "大地庇護",
    "es": "Bendición de la tierra"
  },
  "skill.slot.21": {
    "ja": "熟練の採取家",
    "zh-cn": "老练采集者",
    "zh-tw": "老練採集者",
    "es": "Recolector veterano"
  },
  "skill.slot.22": {
    "ja": "集結",
    "zh-cn": "集结",
    "zh-tw": "集結",
    "es": "Reagrupación"
  },
  "skill.slot.23": {
    "ja": "処刑の一撃",
    "zh-cn": "处刑一击",
    "zh-tw": "處刑一擊",
    "es": "Golpe de verdugo"
  },
  "skill.slot.24": {
    "ja": "隕石の破片",
    "zh-cn": "陨石碎片",
    "zh-tw": "隕石碎片",
    "es": "Fragmento de meteorito"
  },
  "skill.slot.25": {
    "ja": "聖域",
    "zh-cn": "圣域",
    "zh-tw": "聖域",
    "es": "Santuario"
  },
  "skill.slot.26": {
    "ja": "幻影連射",
    "zh-cn": "幻影连射",
    "zh-tw": "幻影連射",
    "es": "Ráfaga fantasmal"
  },
  "skill.slot.27": {
    "ja": "鉄壁",
    "zh-cn": "铁壁",
    "zh-tw": "鐵壁",
    "es": "Fortaleza férrea"
  },
  "skill.slot.28": {
    "ja": "マナ封印",
    "zh-cn": "法力封印",
    "zh-tw": "法力封印",
    "es": "Sello de maná"
  },
  "skill.slot.29": {
    "ja": "宝物感応",
    "zh-cn": "宝物感应",
    "zh-tw": "寶物感應",
    "es": "Resonancia del tesoro"
  },
  "skill.slot.30": {
    "ja": "案内人の洞察",
    "zh-cn": "引路人洞察",
    "zh-tw": "引路人洞察",
    "es": "Perspicacia del explorador"
  },
  "skill.slot.31": {
    "ja": "巨神破砕",
    "zh-cn": "巨神粉碎",
    "zh-tw": "巨神粉碎",
    "es": "Triturador de titanes"
  },
  "skill.slot.32": {
    "ja": "完全追跡",
    "zh-cn": "完全追踪",
    "zh-tw": "完全追蹤",
    "es": "Persecución perfecta"
  },
  "skill.slot.33": {
    "ja": "秘術収束",
    "zh-cn": "秘术收束",
    "zh-tw": "秘術收束",
    "es": "Convergencia arcana"
  },
  "skill.slot.34": {
    "ja": "不屈の誓い",
    "zh-cn": "不屈誓言",
    "zh-tw": "不屈誓言",
    "es": "Juramento inquebrantable"
  },
  "skill.slot.35": {
    "ja": "大探検家",
    "zh-cn": "大探险家",
    "zh-tw": "大探險家",
    "es": "Gran explorador"
  },
  "skill.slot.36": {
    "ja": "幸運の奇跡",
    "zh-cn": "幸运奇迹",
    "zh-tw": "幸運奇蹟",
    "es": "Milagro de fortuna"
  },
  "skill.slot.37": {
    "ja": "黄金の鉱脈",
    "zh-cn": "黄金矿脉",
    "zh-tw": "黃金礦脈",
    "es": "Veta dorada"
  },
  "skill.slot.38": {
    "ja": "守護者の恩寵",
    "zh-cn": "守护者恩宠",
    "zh-tw": "守護者恩寵",
    "es": "Gracia del guardián"
  },
  "skill.slot.39": {
    "ja": "守護者の挑戦",
    "zh-cn": "守护者挑衅",
    "zh-tw": "守護者挑釁",
    "es": "Desafío del guardián"
  },

  // === SKILL UNIQUE (43) ===
  "skill.unique.01": {
    "ja": "耐え忍び",
    "zh-cn": "坚守",
    "zh-tw": "堅守",
    "es": "Resistencia firme"
  },
  "skill.unique.02": {
    "ja": "鋭い感覚",
    "zh-cn": "敏锐直觉",
    "zh-tw": "敏銳直覺",
    "es": "Sentidos agudos"
  },
  "skill.unique.03": {
    "ja": "わずかな魔力",
    "zh-cn": "微弱魔力",
    "zh-tw": "微弱魔力",
    "es": "Maná menor"
  },
  "skill.unique.04": {
    "ja": "頑強な腕",
    "zh-cn": "强健臂膀",
    "zh-tw": "強健臂膀",
    "es": "Brazo firme"
  },
  "skill.unique.05": {
    "ja": "整った呼吸",
    "zh-cn": "平稳呼吸",
    "zh-tw": "平穩呼吸",
    "es": "Respiración pausada"
  },
  "skill.unique.06": {
    "ja": "幸運の兆候",
    "zh-cn": "吉兆",
    "zh-tw": "吉兆",
    "es": "Augurio de suerte"
  },
  "skill.unique.07": {
    "ja": "鉄血",
    "zh-cn": "铁血",
    "zh-tw": "鐵血",
    "es": "Sangre de hierro"
  },
  "skill.unique.08": {
    "ja": "道眼",
    "zh-cn": "辨路明眸",
    "zh-tw": "辨路明眸",
    "es": "Sentido del camino"
  },
  "skill.unique.09": {
    "ja": "魔力循環",
    "zh-cn": "魔力循环",
    "zh-tw": "魔力循環",
    "es": "Circulación de maná"
  },
  "skill.unique.10": {
    "ja": "野戦医術",
    "zh-cn": "战地医术",
    "zh-tw": "戰地醫術",
    "es": "Medicina de campo"
  },
  "skill.unique.11": {
    "ja": "伏兵の本能",
    "zh-cn": "埋伏本能",
    "zh-tw": "埋伏本能",
    "es": "Instinto de emboscada"
  },
  "skill.unique.12": {
    "ja": "探鉱家",
    "zh-cn": "勘探者",
    "zh-tw": "勘探者",
    "es": "Prospector"
  },
  "skill.unique.13": {
    "ja": "先鋒の魂",
    "zh-cn": "先锋之魂",
    "zh-tw": "先鋒之魂",
    "es": "Espíritu de vanguardia"
  },
  "skill.unique.14": {
    "ja": "地平の瞳",
    "zh-cn": "地平之眼",
    "zh-tw": "地平之眼",
    "es": "Ojo del horizonte"
  },
  "skill.unique.15": {
    "ja": "秘術核",
    "zh-cn": "秘法之核",
    "zh-tw": "秘法之核",
    "es": "Núcleo arcano"
  },
  "skill.unique.16": {
    "ja": "聖者の手",
    "zh-cn": "圣者之手",
    "zh-tw": "聖者之手",
    "es": "Mano de santo"
  },
  "skill.unique.17": {
    "ja": "影の君主",
    "zh-cn": "暗影君王",
    "zh-tw": "暗影君王",
    "es": "Soberano de las sombras"
  },
  "skill.unique.18": {
    "ja": "幸運星",
    "zh-cn": "福星",
    "zh-tw": "福星",
    "es": "Estrella de la fortuna"
  },
  "skill.unique.combat.accuracy": {
    "ja": "命中 +%s%%p。相手の回避率を相殺します。",
    "zh-cn": "命中 +%s%%p。抵消敌方闪避率。",
    "zh-tw": "命中 +%s%%p。抵消敵方閃避率。",
    "es": "Precisión +%s%%p. Contrarresta la probabilidad de esquiva enemiga."
  },
  "skill.unique.combat.accuracy_evasion": {
    "ja": "命中・回避それぞれ +%s%%p。",
    "zh-cn": "命中、闪避各 +%s%%p。",
    "zh-tw": "命中、閃避各 +%s%%p。",
    "es": "Precisión y esquiva cada una +%s%%p."
  },
  "skill.unique.combat.active_footer": {
    "ja": "MPが満タンになると全量を消費して自動使用します。",
    "zh-cn": "法力值蓄满时消耗全部法力并自动使用。",
    "zh-tw": "法力值蓄滿時消耗全部法力並自動使用。",
    "es": "Se activa automáticamente consumiendo todo el MP cuando esté lleno."
  },
  "skill.unique.combat.armor": {
    "ja": "自身の物理被ダメージ減少率 +%s%%p。",
    "zh-cn": "自身物理伤害减免率 +%s%%p。",
    "zh-tw": "自身物理傷害減免率 +%s%%p。",
    "es": "Tasa de reducción de daño físico propia +%s%%p."
  },
  "skill.unique.combat.cooldown": {
    "ja": "装備中のアクティブスキルのクールダウンが %s%% 減少。",
    "zh-cn": "装备的主动技能冷却时间减少 %s%%。",
    "zh-tw": "裝備的主動技能冷卻時間減少 %s%%。",
    "es": "Tiempo de recarga de habilidades activas equipadas reducido un %s%%."
  },
  "skill.unique.combat.critical": {
    "ja": "クリティカル率 +%s%%p、クリティカルダメージ倍率 +%s%%p。",
    "zh-cn": "暴击率 +%s%%p，暴击伤害倍率 +%s%%p。",
    "zh-tw": "暴擊率 +%s%%p，暴擊傷害倍率 +%s%%p。",
    "es": "Probabilidad crítica +%s%%p, multiplicador de daño crítico +%s%%p."
  },
  "skill.unique.combat.damage": {
    "ja": "射程内の敵 %s 体に %s の %s%% で %s 回攻撃。",
    "zh-cn": "对射程内 %s 名敌人造成相当于 %s 的 %s%% 的伤害，攻击 %s 次。",
    "zh-tw": "對射程內 %s 名敵人造成相當於 %s 的 %s%% 的傷害，攻擊 %s 次。",
    "es": "Ataca a %s enemigo(s) al alcance con %s a un %s%% durante %s golpe(s)."
  },
  "skill.unique.combat.disorder": {
    "ja": "射程内の敵1体の物理攻撃力を %s%% 減少させ、物理被ダメージ減少率を -%s%%p。",
    "zh-cn": "使射程内1名敌人的物理攻击力降低 %s%%，物理伤害减免率 -%s%%p。",
    "zh-tw": "使射程內1名敵人的物理攻擊力降低 %s%%，物理傷害減免率 -%s%%p。",
    "es": "Reduce el ataque físico de 1 enemigo al alcance un %s%% y la tasa de reducción de daño físico un -%s%%p."
  },
  "skill.unique.combat.duration": {
    "ja": "%s秒持続。同じ効果は重複しません。",
    "zh-cn": "持续 %s 秒。相同效果不叠加。",
    "zh-tw": "持續 %s 秒。相同效果不疊加。",
    "es": "Dura %s s. El mismo efecto no se acumula."
  },
  "skill.unique.combat.evasion": {
    "ja": "自身の回避率 +%s%%p。",
    "zh-cn": "自身闪避率 +%s%%p。",
    "zh-tw": "自身閃避率 +%s%%p。",
    "es": "Probabilidad de esquiva propia +%s%%p."
  },
  "skill.unique.combat.guard": {
    "ja": "シールド適用後に受けるダメージの %s%% を残りのMPで吸収。MP 1につき魔法攻撃力分吸収します。",
    "zh-cn": "护盾生效后，以剩余法力值吸收受到伤害的 %s%%。每1点法力值吸收等同于魔法攻击力的伤害。",
    "zh-tw": "護盾生效後，以剩餘法力值吸收受到傷害的 %s%%。每1點法力值吸收等同於魔法攻擊力的傷害。",
    "es": "Tras aplicar el escudo, absorbe el %s%% del daño recibido con el MP restante. Cada 1 de MP absorbe daño equivalente al ataque mágico."
  },
  "skill.unique.combat.haste": {
    "ja": "自身の通常攻撃間隔が %s%% 減少。",
    "zh-cn": "自身普通攻击间隔减少 %s%%。",
    "zh-tw": "自身普通攻擊間隔減少 %s%%。",
    "es": "Intervalo de ataque básico propio reducido un %s%%."
  },
  "skill.unique.combat.headline": {
    "ja": "固有スキル Lv.%s · %s",
    "zh-cn": "固有技能 Lv.%s · %s",
    "zh-tw": "固有技能 Lv.%s · %s",
    "es": "Habilidad única Nv.%s · %s"
  },
  "skill.unique.combat.magic_attack": {
    "ja": "魔法攻撃力",
    "zh-cn": "魔法攻击力",
    "zh-tw": "魔法攻擊力",
    "es": "Ataque mágico"
  },
  "skill.unique.combat.magic_attack_up": {
    "ja": "戦闘中の魔法攻撃力 +%s%%。",
    "zh-cn": "战斗中魔法攻击力 +%s%%。",
    "zh-tw": "戰鬥中魔法攻擊力 +%s%%。",
    "es": "Ataque mágico +%s%% durante el combate."
  },
  "skill.unique.combat.max_hp": {
    "ja": "戦闘中の最大HP +%s%%。現在のHP割合を維持します。",
    "zh-cn": "战斗中最大生命值 +%s%%。保持当前生命值比例。",
    "zh-tw": "戰鬥中最大生命值 +%s%%。保持當前生命值比例。",
    "es": "PS máx. +%s%% durante el combate. Mantiene la proporción de PS actual."
  },
  "skill.unique.combat.max_hp_percent": {
    "ja": "最大HPの %s%%",
    "zh-cn": "最大生命值的 %s%%",
    "zh-tw": "最大生命值的 %s%%",
    "es": "%s%% de los PS máx."
  },
  "skill.unique.combat.passive_footer": {
    "ja": "MPと行動機会を消費しません。",
    "zh-cn": "不消耗法力值与行动机会。",
    "zh-tw": "不消耗法力值與行動機會。",
    "es": "No consume MP ni oportunidades de acción."
  },
  "skill.unique.combat.physical_attack": {
    "ja": "物理攻撃力",
    "zh-cn": "物理攻击力",
    "zh-tw": "物理攻擊力",
    "es": "Ataque físico"
  },
  "skill.unique.combat.range": {
    "ja": "戦闘中の攻撃射程 +%sマス。",
    "zh-cn": "战斗中攻击射程 +%s格。",
    "zh-tw": "戰鬥中攻擊射程 +%s格。",
    "es": "Alcance de ataque +%s casillas durante el combate."
  },
  "skill.unique.combat.regen": {
    "ja": "%s秒ごとにHPを %s 回復。最大HPを超えません。",
    "zh-cn": "每 %s 秒恢复 %s 点生命值。不超过最大生命值。",
    "zh-tw": "每 %s 秒恢復 %s 點生命值。不超過最大生命值。",
    "es": "Cada %s s recupera %s de PS. No excede los PS máx."
  },
  "skill.unique.combat.unconnected": {
    "ja": "固有スキル Lv.%s\n戦闘効果はまだ接続されていません。",
    "zh-cn": "固有技能 Lv.%s\n战斗效果尚未连接。",
    "zh-tw": "固有技能 Lv.%s\n戰鬥效果尚未連接。",
    "es": "Habilidad única Nv.%s\nEl efecto de combate aún no está conectado."
  },
  "skill.unique.describe_active": {
    "ja": "\n発動条件を満たすとMP 3を消費して自動発動。",
    "zh-cn": "\n满足触发条件时消耗3点法力值自动施放。",
    "zh-tw": "\n滿足觸發條件時消耗3點法力值自動施放。",
    "es": "\nAl cumplirse las condiciones, se lanza automáticamente gastando 3 MP."
  },
  "skill.unique.describe_header": {
    "ja": "%s · 一般固有スキル %s次",
    "zh-cn": "%s · 普通固有技能 第%s阶",
    "zh-tw": "%s · 普通固有技能 第%s階",
    "es": "%s · Habilidad única general Fase %s"
  },
  "skill.unique.describe_passive": {
    "ja": "\nパッシブ: MP・行動コストなし。",
    "zh-cn": "\n被动: 无需法力值与行动消耗。",
    "zh-tw": "\n被動: 無需法力值與行動消耗。",
    "es": "\nPasiva: sin coste de MP ni de acción."
  }
};

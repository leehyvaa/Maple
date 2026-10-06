"use strict";

const fs = require("fs");
const path = require("path");
const inputData = require("../Adventure_input_part1.json");

const uiAutobattlerDict = {
  "ui.autobattler.advice.damage.body": {
    ja: "受けたダメージが高いです。保護と回復を提供する隊員を検討してみてください。",
    "zh-cn": "受到的伤害过高。建议考虑能提供保护与恢复的队员。",
    "zh-tw": "受到的傷害過高。建議考慮能提供保護與恢復的隊員。",
    es: "El daño recibido fue elevado. Considera incluir miembros que proporcionen protección y curación."
  },
  "ui.autobattler.advice.damage.title": {
    ja: "防御の構成を確認してください",
    "zh-cn": "请检查防御阵容配置",
    "zh-tw": "請檢查防禦陣容配置",
    es: "Revisa la formación defensiva"
  },
  "ui.autobattler.advice.supply.body": {
    ja: "補給が不足している場合は、安全なルートと休息を優先してみてください。",
    "zh-cn": "当补给不足时，建议优先选择安全路线与休息。",
    "zh-tw": "當補給不足時，建議優先選擇安全路線與休息。",
    es: "Cuando escaseen los suministros, prioriza rutas seguras y descansos."
  },
  "ui.autobattler.advice.supply.title": {
    ja: "補給を確認してください",
    "zh-cn": "请检查补给情况",
    "zh-tw": "請檢查補給情況",
    es: "Comprueba los suministros"
  },
  "ui.autobattler.category.boss": {
    ja: "ボス",
    "zh-cn": "首领",
    "zh-tw": "首領",
    es: "Jefe"
  },
  "ui.autobattler.category.combat": {
    ja: "戦闘",
    "zh-cn": "战斗",
    "zh-tw": "戰鬥",
    es: "Combate"
  },
  "ui.autobattler.category.exploration": {
    ja: "探検",
    "zh-cn": "探险",
    "zh-tw": "探險",
    es: "Exploración"
  },
  "ui.autobattler.codex.category.dungeon": {
    ja: "ダンジョン",
    "zh-cn": "副本",
    "zh-tw": "地下城",
    es: "Mazmorra"
  },
  "ui.autobattler.codex.category.equipment": {
    ja: "装備",
    "zh-cn": "装备",
    "zh-tw": "裝備",
    es: "Equipo"
  },
  "ui.autobattler.codex.category.event": {
    ja: "事件",
    "zh-cn": "事件",
    "zh-tw": "事件",
    es: "Eventos"
  },
  "ui.autobattler.codex.category.item": {
    ja: "アイテム",
    "zh-cn": "道具",
    "zh-tw": "道具",
    es: "Objetos"
  },
  "ui.autobattler.codex.category.monster": {
    ja: "モンスター",
    "zh-cn": "怪物",
    "zh-tw": "怪物",
    es: "Monstruos"
  },
  "ui.autobattler.codex.category.rule": {
    ja: "ルール",
    "zh-cn": "规则",
    "zh-tw": "規則",
    es: "Reglas"
  },
  "ui.autobattler.codex.category.skill": {
    ja: "スキル",
    "zh-cn": "技能",
    "zh-tw": "技能",
    es: "Habilidades"
  },
  "ui.autobattler.codex.category.status": {
    ja: "ステータス効果",
    "zh-cn": "状态效果",
    "zh-tw": "狀態效果",
    es: "Efectos de estado"
  },
  "ui.autobattler.codex.category.theme": {
    ja: "テーマ",
    "zh-cn": "主题",
    "zh-tw": "主題",
    es: "Temas"
  },
  "ui.autobattler.codex.empty": {
    ja: "この分類にはまだ項目がありません。",
    "zh-cn": "该分类下暂无内容。",
    "zh-tw": "該分類下暫無內容。",
    es: "Aún no hay elementos en esta categoría."
  },
  "ui.autobattler.codex.fact.appears": {
    ja: "登場",
    "zh-cn": "出没",
    "zh-tw": "出沒",
    es: "Aparición"
  },
  "ui.autobattler.codex.fact.attack": {
    ja: "攻撃力",
    "zh-cn": "攻击力",
    "zh-tw": "攻擊力",
    es: "Ataque"
  },
  "ui.autobattler.codex.fact.attack_interval": {
    ja: "攻撃間隔(秒)",
    "zh-cn": "攻击间隔(秒)",
    "zh-tw": "攻擊間隔(秒)",
    es: "Intervalo de ataque (s)"
  },
  "ui.autobattler.codex.fact.choices": {
    ja: "選択肢",
    "zh-cn": "选项",
    "zh-tw": "選項",
    es: "Opciones"
  },
  "ui.autobattler.codex.fact.damage_type": {
    ja: "ダメージタイプ",
    "zh-cn": "伤害类型",
    "zh-tw": "傷害類型",
    es: "Tipo de daño"
  },
  "ui.autobattler.codex.fact.dodge_bonus": {
    ja: "モンスター回避ボーナス",
    "zh-cn": "怪物闪避加成",
    "zh-tw": "怪物閃避加成",
    es: "Bonificación de esquiva del monstruo"
  },
  "ui.autobattler.codex.fact.dungeons": {
    ja: "ダンジョン",
    "zh-cn": "副本",
    "zh-tw": "地下城",
    es: "Mazmorras"
  },
  "ui.autobattler.codex.fact.grade": {
    ja: "等級",
    "zh-cn": "品阶",
    "zh-tw": "品階",
    es: "Grado"
  },
  "ui.autobattler.codex.fact.hp": {
    ja: "HP",
    "zh-cn": "生命值",
    "zh-tw": "生命值",
    es: "PS"
  },
  "ui.autobattler.codex.fact.kind": {
    ja: "種類",
    "zh-cn": "种类",
    "zh-tw": "種類",
    es: "Tipo"
  },
  "ui.autobattler.codex.fact.level": {
    ja: "レベル",
    "zh-cn": "等级",
    "zh-tw": "等級",
    es: "Nivel"
  },
  "ui.autobattler.codex.fact.monster_element": {
    ja: "モンスター属性",
    "zh-cn": "怪物属性",
    "zh-tw": "怪物屬性",
    es: "Elemento del monstruo"
  },
  "ui.autobattler.codex.fact.mutation_days": {
    ja: "変異ダンジョン開放曜日",
    "zh-cn": "变异副本开放日",
    "zh-tw": "變異地下城開放日",
    es: "Días de mazmorra de mutación"
  },
  "ui.autobattler.codex.fact.node_count": {
    ja: "地域数",
    "zh-cn": "区域数",
    "zh-tw": "區域數",
    es: "Cantidad de áreas"
  },
  "ui.autobattler.codex.fact.options": {
    ja: "追加効果",
    "zh-cn": "附加效果",
    "zh-tw": "附加效果",
    es: "Efectos adicionales"
  },
  "ui.autobattler.codex.fact.polarity": {
    ja: "効果区分",
    "zh-cn": "效果分类",
    "zh-tw": "效果分類",
    es: "Tipo de efecto"
  },
  "ui.autobattler.codex.fact.recommended_power": {
    ja: "推奨戦闘力",
    "zh-cn": "推荐战斗力",
    "zh-tw": "推薦戰鬥力",
    es: "Poder de combate recomendado"
  },
  "ui.autobattler.codex.fact.slot": {
    ja: "部位",
    "zh-cn": "部位",
    "zh-tw": "部位",
    es: "Pieza"
  },
  "ui.autobattler.codex.fact.theme": {
    ja: "テーマ",
    "zh-cn": "主题",
    "zh-tw": "主題",
    es: "Tema"
  },
  "ui.autobattler.codex.fact.weak_element": {
    ja: "弱点属性",
    "zh-cn": "弱点属性",
    "zh-tw": "弱點屬性",
    es: "Elemento débil"
  },
  "ui.autobattler.codex.related": {
    ja: "関連トピック",
    "zh-cn": "相关主题",
    "zh-tw": "相關主題",
    es: "Temas relacionados"
  },
  "ui.autobattler.codex.title": {
    ja: "ルール図鑑",
    "zh-cn": "规则图鉴",
    "zh-tw": "規則圖鑑",
    es: "Códice de reglas"
  },
  "ui.autobattler.codex.topic": {
    ja: "トピック",
    "zh-cn": "主题",
    "zh-tw": "主題",
    es: "Tema"
  },
  "ui.autobattler.codex.value.all_themes": {
    ja: "すべてのテーマ",
    "zh-cn": "所有主题",
    "zh-tw": "所有主題",
    es: "Todos los temas"
  },
  "ui.autobattler.codex.value.buff": {
    ja: "有益な効果",
    "zh-cn": "增益效果",
    "zh-tw": "增益效果",
    es: "Beneficio"
  },
  "ui.autobattler.codex.value.debuff": {
    ja: "有害な効果",
    "zh-cn": "减益效果",
    "zh-tw": "減益效果",
    es: "Perjuicio"
  },
  "ui.autobattler.codex.value.kind_boss": {
    ja: "ボス",
    "zh-cn": "首领",
    "zh-tw": "首領",
    es: "Jefe"
  },
  "ui.autobattler.codex.value.kind_elite": {
    ja: "エリート",
    "zh-cn": "精英",
    "zh-tw": "精英",
    es: "Élite"
  },
  "ui.autobattler.codex.value.kind_normal": {
    ja: "一般",
    "zh-cn": "普通",
    "zh-tw": "普通",
    es: "Normal"
  },
  "ui.autobattler.codex.value.none": {
    ja: "なし",
    "zh-cn": "无",
    "zh-tw": "無",
    es: "Ninguno"
  },
  "ui.autobattler.codex.value.slot_accessory": {
    ja: "装飾品",
    "zh-cn": "饰品",
    "zh-tw": "飾品",
    es: "Accesorio"
  },
  "ui.autobattler.codex.value.slot_armor": {
    ja: "防具",
    "zh-cn": "防具",
    "zh-tw": "防具",
    es: "Armadura"
  },
  "ui.autobattler.codex.value.slot_weapon": {
    ja: "武器",
    "zh-cn": "武器",
    "zh-tw": "武器",
    es: "Arma"
  },
  "ui.autobattler.codex.value.weekday_1": {
    ja: "月",
    "zh-cn": "周一",
    "zh-tw": "週一",
    es: "Lun"
  },
  "ui.autobattler.codex.value.weekday_2": {
    ja: "火",
    "zh-cn": "周二",
    "zh-tw": "週二",
    es: "Mar"
  },
  "ui.autobattler.codex.value.weekday_3": {
    ja: "水",
    "zh-cn": "周三",
    "zh-tw": "週三",
    es: "Mié"
  },
  "ui.autobattler.codex.value.weekday_4": {
    ja: "木",
    "zh-cn": "周四",
    "zh-tw": "週四",
    es: "Jue"
  },
  "ui.autobattler.codex.value.weekday_5": {
    ja: "金",
    "zh-cn": "周五",
    "zh-tw": "週五",
    es: "Vie"
  },
  "ui.autobattler.codex.value.weekday_6": {
    ja: "土",
    "zh-cn": "周六",
    "zh-tw": "週六",
    es: "Sáb"
  },
  "ui.autobattler.codex.value.weekday_7": {
    ja: "日",
    "zh-cn": "周日",
    "zh-tw": "週日",
    es: "Dom"
  },
  "ui.autobattler.help.advice.body": {
    ja: "緊急脱出では獲得報酬の一部のみ持ち帰ります。ボスが討伐される前に脱出するとボスの貢献度も放棄します。",
    "zh-cn": "通过紧急撤离只能带回部分所获奖励。若在首领被击杀前撤离，还将放弃首领贡献度。",
    "zh-tw": "透過緊急撤離只能帶回部分所獲獎勵。若在首領被擊殺前撤離，還將放棄首領貢獻度。",
    es: "El escape de emergencia solo conserva parte de las recompensas obtenidas. Escapar antes de derrotar al jefe también anula la contribución."
  },
  "ui.autobattler.help.advice.title": {
    ja: "脱出時の注意事項",
    "zh-cn": "撤离注意事项",
    "zh-tw": "撤離注意事項",
    es: "Precauciones de escape"
  },
  "ui.autobattler.help.boss.body": {
    ja: "ボス貢献度には与えたダメージだけでなく、受けたダメージや回復量も反映されます。",
    "zh-cn": "首领贡献度不仅计入造成的伤害，还计入承受的伤害与恢复量。",
    "zh-tw": "首領貢獻度不僅計入造成的傷害，還計入承受的傷害與恢復量。",
    es: "La contribución del jefe incluye el daño infligido, el daño recibido y la curación realizada."
  },
  "ui.autobattler.help.boss.title": {
    ja: "ボス貢献度",
    "zh-cn": "首领贡献度",
    "zh-tw": "首領貢獻度",
    es: "Contribución del jefe"
  },
  "ui.autobattler.help.combat.body": {
    ja: "支援量にはHPを実際に回復した量とシールドが防いだダメージのみ合算されます。受けたダメージはシールドで防いだ量を除いた実際のHP損失です。",
    "zh-cn": "援助量仅合并计算实际恢复的生命值与护盾吸收的伤害。承受伤害则是扣除护盾抵挡量后的实际生命值损失。",
    "zh-tw": "援助量僅合併計算實際恢復的生命值與護盾吸收的傷害。承受傷害則是扣除護盾抵擋量後的實際生命值損失。",
    es: "El apoyo solo suma la curación efectiva de PS y el daño absorbido por escudos. El daño recibido es la pérdida real de PS tras escudos."
  },
  "ui.autobattler.help.combat.title": {
    ja: "戦闘数値の集計",
    "zh-cn": "战斗数值统计",
    "zh-tw": "戰鬥數值統計",
    es: "Cálculo de estadísticas de combate"
  },
  "ui.autobattler.help.screen.auto_guide.body": {
    ja: "宝物探索は鉱石・資源収集を、トレジャーハンターは宝箱を優先します。同じ宝物戦略ボタンを再度押すと2つの戦略が切り替わります。",
    "zh-cn": "寻宝探索优先收集矿石与资源，宝藏猎人优先开启宝箱。再次点击相同的寻宝策略按钮可在两种策略间切换。",
    "zh-tw": "尋寶探索優先收集礦石與資源，寶藏獵人優先開啟寶箱。再次點擊相同的尋寶策略按鈕可在兩種策略間切換。",
    es: "Búsqueda de tesoros prioriza minerales y recursos; Cazador de tesoros prioriza cofres. Pulsa de nuevo el botón para alternar entre ambas."
  },
  "ui.autobattler.help.screen.auto_guide.title": {
    ja: "宝物戦略の違い",
    "zh-cn": "两种寻宝策略的区别",
    "zh-tw": "兩種尋寶策略的區別",
    es: "Diferencia entre estrategias de tesoro"
  },
  "ui.autobattler.help.screen.context.close": {
    ja: "閉じる",
    "zh-cn": "关闭",
    "zh-tw": "關閉",
    es: "Cerrar"
  },
  "ui.autobattler.help.screen.context.open": {
    ja: "?",
    "zh-cn": "?",
    "zh-tw": "?",
    es: "?"
  },
  "ui.autobattler.help.screen.scout_guide.body": {
    ja: "新しい隊員の力が知力以上なら近接武器、知力のほうが高ければ遠距離武器を支給し、すぐに装備します。",
    "zh-cn": "新队员的力量若大于等于智力，则发放近战武器；智力更高则发放远距离武器，并立即装备。",
    "zh-tw": "新隊員的力量若大於等於智力，則發放近戰武器；智力更高則發放遠距離武器，並立即裝備。",
    es: "Si la FUE del nuevo miembro es igual o superior a la INT, recibe un arma cuerpo a cuerpo; si no, recibe un arma a distancia y la equipa."
  },
  "ui.autobattler.help.screen.scout_guide.title": {
    ja: "初期武器支給基準",
    "zh-cn": "初始武器发放标准",
    "zh-tw": "初始武器發放標準",
    es: "Criterio de entrega de arma inicial"
  },
  "ui.autobattler.loading.codex": {
    ja: "ルール図鑑を開いています。",
    "zh-cn": "正在展开规则图鉴。",
    "zh-tw": "正在展開規則圖鑑。",
    es: "Abriendo el códice de reglas."
  },
  "ui.autobattler.loading.combat": {
    ja: "戦闘記録を整理しています。",
    "zh-cn": "正在整理战斗记录。",
    "zh-tw": "正在整理戰鬥記錄。",
    es: "Organizando el registro de combate."
  },
  "ui.autobattler.loading.default": {
    ja: "画面を準備しています。",
    "zh-cn": "正在准备界面。",
    "zh-tw": "正在準備介面。",
    es: "Preparando la pantalla."
  },
  "ui.autobattler.loading.exploration": {
    ja: "探検情報を準備しています。",
    "zh-cn": "正在准备探险信息。",
    "zh-tw": "正在準備探險資訊。",
    es: "Preparando la información de exploración."
  },
  "ui.autobattler.report.advice": {
    ja: "おすすめ確認",
    "zh-cn": "查看建议",
    "zh-tw": "查看建議",
    es: "Ver consejos"
  },
  "ui.autobattler.report.boss": {
    ja: "ボス貢献度",
    "zh-cn": "首领贡献度",
    "zh-tw": "首領貢獻度",
    es: "Contribución del jefe"
  },
  "ui.autobattler.report.boss_hidden": {
    ja: "ボス貢献度は公開された結果にのみ表示されます。",
    "zh-cn": "首领贡献度仅在公开的结果中显示。",
    "zh-tw": "首領貢獻度僅在公開的結果中顯示。",
    es: "La contribución del jefe solo se muestra en los resultados desvelados."
  },
  "ui.autobattler.report.damage": {
    ja: "与えたダメージ",
    "zh-cn": "造成伤害",
    "zh-tw": "造成傷害",
    es: "Daño infligido"
  },
  "ui.autobattler.report.defeat": {
    ja: "敗北",
    "zh-cn": "战败",
    "zh-tw": "戰敗",
    es: "Derrota"
  },
  "ui.autobattler.report.healing": {
    ja: "回復",
    "zh-cn": "恢复",
    "zh-tw": "恢復",
    es: "Curación"
  },
  "ui.autobattler.report.help": {
    ja: "ルール図鑑",
    "zh-cn": "规则图鉴",
    "zh-tw": "規則圖鑑",
    es: "Códice de reglas"
  },
  "ui.autobattler.report.hp": {
    ja: "HP",
    "zh-cn": "生命值",
    "zh-tw": "生命值",
    es: "PS"
  },
  "ui.autobattler.report.open": {
    ja: "戦闘分析",
    "zh-cn": "战斗分析",
    "zh-tw": "戰鬥分析",
    es: "Análisis de combate"
  },
  "ui.autobattler.report.prevented": {
    ja: "保護",
    "zh-cn": "保护",
    "zh-tw": "保護",
    es: "Protección"
  },
  "ui.autobattler.report.shield": {
    ja: "シールド",
    "zh-cn": "护盾",
    "zh-tw": "護盾",
    es: "Escudo"
  },
  "ui.autobattler.report.support": {
    ja: "支援量",
    "zh-cn": "援助量",
    "zh-tw": "援助量",
    es: "Apoyo"
  },
  "ui.autobattler.report.taken": {
    ja: "受けたダメージ",
    "zh-cn": "承受伤害",
    "zh-tw": "承受傷害",
    es: "Daño recibido"
  },
  "ui.autobattler.report.title": {
    ja: "戦闘分析",
    "zh-cn": "战斗分析",
    "zh-tw": "戰鬥分析",
    es: "Análisis de combate"
  },
  "ui.autobattler.report.unknown": {
    ja: "結果確認不可",
    "zh-cn": "无法确认结果",
    "zh-tw": "無法確認結果",
    es: "Resultado no disponible"
  },
  "ui.autobattler.report.victory": {
    ja: "勝利",
    "zh-cn": "胜利",
    "zh-tw": "勝利",
    es: "Victoria"
  }
};

const result = {};
const unmapped = [];

for (const item of inputData) {
  if (!item.Key.startsWith("ui.autobattler.")) continue;
  const trans = uiAutobattlerDict[item.Key];
  if (!trans) {
    unmapped.push(item);
  } else {
    result[item.Key] = {
      ja: trans.ja,
      "zh-cn": trans["zh-cn"],
      "zh-tw": trans["zh-tw"],
      es: trans.es
    };
  }
}

if (unmapped.length > 0) {
  console.error("Unmapped ui.autobattler:", unmapped);
  process.exit(1);
}

const outPath = path.join(__dirname, "ui_autobattler.js");
const content = `"use strict";\n\nmodule.exports = ${JSON.stringify(result, null, 2)};\n`;
fs.writeFileSync(outPath, content, "utf8");
console.log(`Successfully generated ui_autobattler.js with ${Object.keys(result).length} items.`);

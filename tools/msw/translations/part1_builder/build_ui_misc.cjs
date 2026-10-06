"use strict";

const fs = require("fs");
const path = require("path");
const inputData = require("../Adventure_input_part1.json");

const uiMiscDict = {
  // ui.boss_victory.*
  "ui.boss_victory.breakdown": {
    ja: "自らの貢献  ダメージ %s · 防御 %s · 治癒 %s",
    "zh-cn": "我的贡献  伤害 %s · 承受 %s · 治疗 %s",
    "zh-tw": "我的貢獻  傷害 %s · 承受 %s · 治療 %s",
    es: "Mi contribución  Daño %s · Defensa %s · Curación %s"
  },
  "ui.boss_victory.contribution": {
    ja: "貢献度",
    "zh-cn": "贡献度",
    "zh-tw": "貢獻度",
    es: "Contribución"
  },
  "ui.boss_victory.eligible": {
    ja: "報酬対象",
    "zh-cn": "奖励对象",
    "zh-tw": "獎勵對象",
    es: "Apto para recompensa"
  },
  "ui.boss_victory.ineligible": {
    ja: "貢献不足",
    "zh-cn": "贡献不足",
    "zh-tw": "貢獻不足",
    es: "Contribución insuficiente"
  },
  "ui.boss_victory.no_reward": {
    ja: "今回の討伐で獲得した報酬はありません",
    "zh-cn": "本次讨伐未获得任何奖励",
    "zh-tw": "本次討伐未獲得任何獎勵",
    es: "No has recibido recompensas en esta incursión"
  },
  "ui.boss_victory.no_reward_low": {
    ja: "貢献度が不足しているため報酬を獲得できませんでした",
    "zh-cn": "因贡献度不足而未能获得奖励",
    "zh-tw": "因貢獻度不足而未能獲得獎勵",
    es: "Tu contribución fue demasiado baja para recibir recompensa"
  },
  "ui.boss_victory.rewards": {
    ja: "貢献度に応じたドロップアイテム精算",
    "zh-cn": "按贡献度结算掉落物",
    "zh-tw": "按貢獻度結算掉落物",
    es: "Liquidación de botín según contribución"
  },
  "ui.boss_victory.title": {
    ja: "ボストーバル！",
    "zh-cn": "首领讨伐！",
    "zh-tw": "首領討伐！",
    es: "¡Jefe derrotado!"
  },
  "ui.boss_victory.title_dimensional": {
    ja: "次元ボストーバル！",
    "zh-cn": "次元首领讨伐！",
    "zh-tw": "次元首領討伐！",
    es: "¡Jefe dimensional derrotado!"
  },
  "ui.boss_victory.title_hidden": {
    ja: "隠しボストーバル！",
    "zh-cn": "隐藏首领讨伐！",
    "zh-tw": "隱藏首領討伐！",
    es: "¡Jefe oculto derrotado!"
  },

  // ui.combat.*
  "ui.combat.intro.boss": {
    ja: "ボス出現",
    "zh-cn": "首领现身",
    "zh-tw": "首領現身",
    es: "Aparición del jefe"
  },
  "ui.combat.intro.normal": {
    ja: "戦闘開始",
    "zh-cn": "战斗开始",
    "zh-tw": "戰鬥開始",
    es: "Inicio del combate"
  },
  "ui.combat.intro.running": {
    ja: "戦闘中 · 味方と敵が移動しながら交戦します",
    "zh-cn": "战斗中 · 我方与敌方移动交战",
    "zh-tw": "戰鬥中 · 我方與敵方移動交戰",
    es: "Combate en curso · Aliados y enemigos se mueven y luchan"
  },
  "ui.combat.intro.surprise": {
    ja: "奇襲成功",
    "zh-cn": "奇袭成功",
    "zh-tw": "奇襲成功",
    es: "Ataque sorpresa con éxito"
  },
  "ui.combat.intro.surprised": {
    ja: "奇襲される",
    "zh-cn": "遭遇奇袭",
    "zh-tw": "遭遇奇襲",
    es: "Emboscado"
  },
  "ui.combat.placement.boss_victory": {
    ja: "ボス撃破 · VICTORY",
    "zh-cn": "击败首领 · VICTORY",
    "zh-tw": "擊敗首領 · VICTORY",
    es: "Jefe derrotado · VICTORIA"
  },
  "ui.combat.placement.boss_victory_detail": {
    ja: "ボスを倒しました。戦利品を確認してください。",
    "zh-cn": "已击败首领。请查看战利品。",
    "zh-tw": "已擊敗首領。請查看戰利品。",
    es: "El jefe ha sido derrotado. Revisa el botín."
  },
  "ui.combat.placement.defeat": {
    ja: "戦闘敗北",
    "zh-cn": "战斗失败",
    "zh-tw": "戰鬥失敗",
    es: "Derrota en combate"
  },
  "ui.combat.placement.ended": {
    ja: "戦闘終了",
    "zh-cn": "战斗结束",
    "zh-tw": "戰鬥結束",
    es: "Combate finalizado"
  },
  "ui.combat.placement.fallen_detail": {
    ja: "戦闘不能: %s\r\n戦闘分析で隊員別の戦闘記録を確認できます。",
    "zh-cn": "无法战斗: %s\r\n可在战斗分析中查看每位队员的战斗记录。",
    "zh-tw": "無法戰鬥: %s\r\n可在戰鬥分析中查看每位隊員的戰鬥記錄。",
    es: "Incapacitado: %s\r\nRevisa el registro de combate de cada miembro en Análisis de combate."
  },
  "ui.combat.placement.move": {
    ja: "移動",
    "zh-cn": "移动",
    "zh-tw": "移動",
    es: "Mover"
  },
  "ui.combat.placement.prepare": {
    ja: "隊員をドラッグして配置 · 他の隊員の上に置くと配置交換 · 隊員をタップでスキル · 右クリックで詳細",
    "zh-cn": "拖拽队员进行配置 · 放置在其他队员上方可交换位置 · 点击队员查看技能 · 右键查看详情",
    "zh-tw": "拖曳隊員進行配置 · 放置在其他隊員上方可交換位置 · 點擊隊員查看技能 · 右鍵查看詳情",
    es: "Arrastra miembros para colocarlos · Suelta sobre otro para intercambiar · Pulsa para ver habilidades · Clic derecho para detalles"
  },
  "ui.combat.placement.rearrange": {
    ja: "隊員をドラッグして移動 · 他の隊員の位置に置くと配置交換",
    "zh-cn": "拖拽队员移动 · 放置在其他队员位置可交换配置",
    "zh-tw": "拖曳隊員移動 · 放置在其他隊員位置可交換配置",
    es: "Arrastra miembros para moverlos · Suelta en la posición de otro para intercambiar"
  },
  "ui.combat.placement.record_detail": {
    ja: "戦闘記録で最終結果を確認できます。",
    "zh-cn": "可在战斗记录中查看最终结果。",
    "zh-tw": "可在戰鬥記錄中查看最終結果。",
    es: "Puedes revisar el resultado final en el registro de combate."
  },
  "ui.combat.placement.running": {
    ja: "戦闘中 · 味方とモンスターが移動しながら交戦します",
    "zh-cn": "战斗中 · 我方与怪物移动交战",
    "zh-tw": "戰鬥中 · 我方與怪物移動交戰",
    es: "Combate en curso · Aliados y monstruos se mueven y luchan"
  },
  "ui.combat.placement.start_button_pending": {
    ja: "開始中...",
    "zh-cn": "正在开始...",
    "zh-tw": "正在開始...",
    es: "Iniciando..."
  },
  "ui.combat.placement.start_pending": {
    ja: "戦闘開始中...",
    "zh-cn": "正在进入战斗...",
    "zh-tw": "正在進入戰鬥...",
    es: "Iniciando combate..."
  },
  "ui.combat.placement.swap": {
    ja: "配置交換",
    "zh-cn": "交换位置",
    "zh-tw": "交換位置",
    es: "Intercambiar"
  },
  "ui.combat.placement.victory": {
    ja: "戦闘勝利",
    "zh-cn": "战斗胜利",
    "zh-tw": "戰鬥勝利",
    es: "Victoria en combate"
  },
  "ui.combat.placement.victory_detail": {
    ja: "戦利品を確認して探検を続けましょう。",
    "zh-cn": "请确认战利品并继续探险。",
    "zh-tw": "請確認戰利品並繼續探險。",
    es: "Revisa el botín y continúa la exploración."
  },
  "ui.combat.power.feedback": {
    ja: "戦闘力 {0}  ({1})\r\n原因: {2}",
    "zh-cn": "战斗力 {0}  ({1})\r\n原因: {2}",
    "zh-tw": "戰鬥力 {0}  ({1})\r\n原因: {2}",
    es: "Poder de combate {0}  ({1})\r\nMotivo: {2}"
  },
  "ui.combat.power.reason.CHARACTER_GROWTH": {
    ja: "レベル・昇格",
    "zh-cn": "等级·晋级",
    "zh-tw": "等級·晉級",
    es: "Nivel y ascenso"
  },
  "ui.combat.power.reason.EQUIPMENT_CHANGED": {
    ja: "装備変更",
    "zh-cn": "更换装备",
    "zh-tw": "更換裝備",
    es: "Cambio de equipo"
  },
  "ui.combat.power.reason.FORMATION_CHANGED": {
    ja: "編成変更",
    "zh-cn": "更改阵容",
    "zh-tw": "更改陣容",
    es: "Cambio de formación"
  },
  "ui.combat.power.reason.MULTIPLE_CHANGES": {
    ja: "複数の項目変更",
    "zh-cn": "多项变更",
    "zh-tw": "多項變更",
    es: "Múltiples cambios"
  },
  "ui.combat.power.reason.SKILL_UPGRADED": {
    ja: "スキル強化",
    "zh-cn": "技能强化",
    "zh-tw": "技能強化",
    es: "Mejora de habilidad"
  },
  "ui.combat.power.reason.TEMPORARY_EFFECT": {
    ja: "期間限定効果",
    "zh-cn": "限时效果",
    "zh-tw": "限時效果",
    es: "Efecto temporal"
  },
  "ui.combat.power.unchanged": {
    ja: "戦闘力変動なし",
    "zh-cn": "战斗力无变化",
    "zh-tw": "戰鬥力無變化",
    es: "Poder de combate sin cambios"
  },

  // ui.coordinator.*
  "ui.coordinator.001": {
    ja: "成功",
    "zh-cn": "成功",
    "zh-tw": "成功",
    es: "Éxito"
  },
  "ui.coordinator.002": {
    ja: "失敗",
    "zh-cn": "失败",
    "zh-tw": "失敗",
    es: "Fracaso"
  },
  "ui.coordinator.003": {
    ja: "正規脱出ポート",
    "zh-cn": "常规脱离出口",
    "zh-tw": "正規脫離出口",
    es: "Puerto de escape estándar"
  },
  "ui.coordinator.004": {
    ja: "緊急脱出",
    "zh-cn": "紧急撤离",
    "zh-tw": "緊急撤離",
    es: "Escape de emergencia"
  },
  "ui.coordinator.005": {
    ja: "中央ゲート",
    "zh-cn": "中央大门",
    "zh-tw": "中央大門",
    es: "Puerta central"
  },
  "ui.coordinator.006": {
    ja: "ボス撃破",
    "zh-cn": "击败首领",
    "zh-tw": "擊敗首領",
    es: "Jefe derrotado"
  },
  "ui.coordinator.007": {
    ja: "敗退",
    "zh-cn": "溃败",
    "zh-tw": "潰敗",
    es: "Derrota"
  },
  "ui.coordinator.008": {
    ja: "ダンジョン閉鎖",
    "zh-cn": "副本关闭",
    "zh-tw": "地下城關閉",
    es: "Mazmorra cerrada"
  },
  "ui.coordinator.009": {
    ja: "探検開始",
    "zh-cn": "开始探险",
    "zh-tw": "開始探險",
    es: "Inicio de la exploración"
  },
  "ui.coordinator.010": {
    ja: "モンスター戦闘",
    "zh-cn": "怪物战斗",
    "zh-tw": "怪物戰鬥",
    es: "Combate contra monstruos"
  },
  "ui.coordinator.011": {
    ja: "競争小隊遭遇",
    "zh-cn": "遭遇竞争小队",
    "zh-tw": "遭遇競爭小隊",
    es: "Encuentro con escuadrón rival"
  },
  "ui.coordinator.012": {
    ja: "ミニゲーム",
    "zh-cn": "小游戏",
    "zh-tw": "小遊戲",
    es: "Minijuego"
  },
  "ui.coordinator.013": {
    ja: "イベント",
    "zh-cn": "事件",
    "zh-tw": "事件",
    es: "Evento"
  },
  "ui.coordinator.014": {
    ja: "探検終了",
    "zh-cn": "结束探险",
    "zh-tw": "結束探險",
    es: "Fin de la exploración"
  },
  "ui.coordinator.015": {
    ja: "補給品ルートを補完してください。",
    "zh-cn": "请补充补给路线。",
    "zh-tw": "請補充補給路線。",
    es: "Complementa tus rutas de suministros."
  },
  "ui.coordinator.016": {
    ja: "回復・防御の編成を補完してください。",
    "zh-cn": "请完善恢复与防御阵容配置。",
    "zh-tw": "請完善恢復與防禦陣容配置。",
    es: "Complementa tu formación con curación y defensa."
  },
  "ui.coordinator.017": {
    ja: "イベントノードをもっと探索してみてください。",
    "zh-cn": "请多探索一些事件节点。",
    "zh-tw": "請多探索一些事件節點。",
    es: "Prueba a explorar más nodos de eventos."
  },
  "ui.coordinator.018": {
    ja: "ボスまでの移動ルートを短縮してみてください。",
    "zh-cn": "请尝试缩短前往首领处的移动路线。",
    "zh-tw": "請嘗試縮短前往首領處的移動路線。",
    es: "Intenta acortar el camino hacia el jefe."
  },
  "ui.coordinator.019": {
    ja: "競争小隊との協力も考慮してみてください。",
    "zh-cn": "也可考虑与竞争小队携手合作。",
    "zh-tw": "也可考慮與競爭小隊攜手合作。",
    es: "Considera también colaborar con escuadrones rivales."
  },
  "ui.coordinator.020": {
    ja: "現在の探検戦略は安定しています。",
    "zh-cn": "当前的探险战略十分稳定。",
    "zh-tw": "當前的探險戰略十分穩定。",
    es: "La estrategia de exploración actual es estable."
  },
  "ui.coordinator.021": {
    ja: "探検終了\r\n精算する結果を確認してください。",
    "zh-cn": "探险结束\r\n请确认待结算的结果。",
    "zh-tw": "探險結束\r\n請確認待結算的結果。",
    es: "Fin de la exploración\r\nComprueba los resultados para liquidar."
  },
  "ui.coordinator.022": {
    ja: "探検結果レポート",
    "zh-cn": "探险结果报告",
    "zh-tw": "探險結果報告",
    es: "Informe de resultados de exploración"
  },
  "ui.coordinator.023": {
    ja: "[要約] ",
    "zh-cn": "[摘要] ",
    "zh-tw": "[摘要] ",
    es: "[Resumen] "
  },
  "ui.coordinator.024": {
    ja: "行動",
    "zh-cn": "行动",
    "zh-tw": "行動",
    es: "Acción"
  },
  "ui.coordinator.025": {
    ja: "補給 ",
    "zh-cn": "补给 ",
    "zh-tw": "補給 ",
    es: "Suministros "
  },
  "ui.coordinator.026": {
    ja: "% · 資源 ",
    "zh-cn": "% · 资源 ",
    "zh-tw": "% · 資源 ",
    es: "% · Recursos "
  },
  "ui.coordinator.027": {
    ja: "戦闘 ",
    "zh-cn": "战斗 ",
    "zh-tw": "戰鬥 ",
    es: "Combate "
  },
  "ui.coordinator.028": {
    ja: " · 遭遇 ",
    "zh-cn": " · 遭遇 ",
    "zh-tw": " · 遭遇 ",
    es: " · Encuentro "
  },
  "ui.coordinator.029": {
    ja: " · 協力 ",
    "zh-cn": " · 合作 ",
    "zh-tw": " · 合作 ",
    es: " · Cooperación "
  },
  "ui.coordinator.030": {
    ja: "[主な経過]",
    "zh-cn": "[关键进展]",
    "zh-tw": "[關鍵進展]",
    es: "[Acontecimientos destacados]"
  },
  "ui.coordinator.031": {
    ja: "行動 · ",
    "zh-cn": "行动 · ",
    "zh-tw": "行動 · ",
    es: "Acción · "
  },
  "ui.coordinator.032": {
    ja: "記録された主な経過はありません。",
    "zh-cn": "未记录到任何关键进展。",
    "zh-tw": "未記錄到任何關鍵進展。",
    es: "No hay acontecimientos destacados registrados."
  },
  "ui.coordinator.033": {
    ja: "[次回探検の提案]",
    "zh-cn": "[下次探险建议]",
    "zh-tw": "[下次探險建議]",
    es: "[Sugerencia para la próxima exploración]"
  },
  "ui.coordinator.034": {
    ja: "· 精算後に次回の探検を準備してください。",
    "zh-cn": "· 结算后请准备下一次探险。",
    "zh-tw": "· 結算後請準備下一次探險。",
    es: "· Tras liquidar, prepárate para la próxima exploración."
  },
  "ui.coordinator.035": {
    ja: "食糧不足で敗退",
    "zh-cn": "因粮草匮乏而溃败",
    "zh-tw": "因糧草匱乏而潰敗",
    es: "Derrotado por falta de suministros"
  }
};

const result = {};
const unmapped = [];

for (const item of inputData) {
  if (
    !item.Key.startsWith("ui.boss_victory.") &&
    !item.Key.startsWith("ui.combat.") &&
    !item.Key.startsWith("ui.coordinator.")
  ) {
    continue;
  }
  const trans = uiMiscDict[item.Key];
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
  console.error("Unmapped ui_misc:", unmapped);
  process.exit(1);
}

const outPath = path.join(__dirname, "ui_misc.js");
const content = `"use strict";\n\nmodule.exports = ${JSON.stringify(result, null, 2)};\n`;
fs.writeFileSync(outPath, content, "utf8");
console.log(`Successfully generated ui_misc.js with ${Object.keys(result).length} items.`);

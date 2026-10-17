"use strict";

const fs = require("fs");
const path = require("path");
const inputData = require("../Adventure_input_part1.json");

const uiAutoDict = {
  "ui.auto.003": {
    ja: "宝物探索",
    "zh-cn": "寻宝探索",
    "zh-tw": "尋寶探索",
    es: "Búsqueda de tesoros"
  },
  "ui.auto.004": {
    ja: "ボス攻略",
    "zh-cn": "攻打首领",
    "zh-tw": "攻略首領",
    es: "Asalto al jefe"
  },
  "ui.auto.005": {
    ja: "基本方針",
    "zh-cn": "默认方针",
    "zh-tw": "基本方針",
    es: "Directriz básica"
  },
  "ui.auto.006": {
    ja: "精算完了",
    "zh-cn": "结算完成",
    "zh-tw": "結算完成",
    es: "Liquidación completada"
  },
  "ui.auto.007": {
    ja: "精算保留",
    "zh-cn": "待结算",
    "zh-tw": "結算保留",
    es: "Liquidación pendiente"
  },
  "ui.auto.008": {
    ja: "結果確認中",
    "zh-cn": "正在确认结果",
    "zh-tw": "正在確認結果",
    es: "Comprobando resultados"
  },
  "ui.auto.009": {
    ja: "自動探検開始",
    "zh-cn": "开始自动探险",
    "zh-tw": "開始自動探險",
    es: "Iniciar exploración automática"
  },
  "ui.auto.010": {
    ja: "ルート選択",
    "zh-cn": "选择路线",
    "zh-tw": "選擇路線",
    es: "Selección de ruta"
  },
  "ui.auto.011": {
    ja: "ミニゲーム判定",
    "zh-cn": "小游戏判定",
    "zh-tw": "小遊戲判定",
    es: "Comprobación de minijuego"
  },
  "ui.auto.012": {
    ja: "事件調査",
    "zh-cn": "调查事件",
    "zh-tw": "調查事件",
    es: "Investigar evento"
  },
  "ui.auto.013": {
    ja: "モンスター戦闘",
    "zh-cn": "怪物战斗",
    "zh-tw": "怪物戰鬥",
    es: "Combate contra monstruos"
  },
  "ui.auto.014": {
    ja: "他の小隊と遭遇",
    "zh-cn": "遭遇其他小队",
    "zh-tw": "遭遇其他小隊",
    es: "Encuentro con otro escuadrón"
  },
  "ui.auto.015": {
    ja: "ライバル小隊戦闘",
    "zh-cn": "竞争小队战斗",
    "zh-tw": "競爭小隊戰鬥",
    es: "Combate contra escuadrón rival"
  },
  "ui.auto.016": {
    ja: "ノード移動",
    "zh-cn": "移动至节点",
    "zh-tw": "移動至節點",
    es: "Mover a nodo"
  },
  "ui.auto.017": {
    ja: "事件選択",
    "zh-cn": "选择事件",
    "zh-tw": "選擇事件",
    es: "Elección de evento"
  },
  "ui.auto.018": {
    ja: "正規ポート脱出",
    "zh-cn": "常规出口撤离",
    "zh-tw": "正規出口撤離",
    es: "Escape por puerto estándar"
  },
  "ui.auto.019": {
    ja: "緊急脱出",
    "zh-cn": "紧急撤离",
    "zh-tw": "緊急撤離",
    es: "Escape de emergencia"
  },
  "ui.auto.020": {
    ja: "中央ゲート脱出",
    "zh-cn": "中央大门撤离",
    "zh-tw": "中央大門撤離",
    es: "Escape por puerta central"
  },
  "ui.auto.021": {
    ja: "探検行動",
    "zh-cn": "探险行动",
    "zh-tw": "探險行動",
    es: "Acción de exploración"
  },
  "ui.auto.022": {
    ja: "成功",
    "zh-cn": "成功",
    "zh-tw": "成功",
    es: "Éxito"
  },
  "ui.auto.023": {
    ja: "失敗",
    "zh-cn": "失败",
    "zh-tw": "失敗",
    es: "Fracaso"
  },
  "ui.auto.024": {
    ja: "正規ポート",
    "zh-cn": "常规出口",
    "zh-tw": "正規出口",
    es: "Puerto estándar"
  },
  "ui.auto.025": {
    ja: "中央ゲート",
    "zh-cn": "中央大门",
    "zh-tw": "中央大門",
    es: "Puerta central"
  },
  "ui.auto.026": {
    ja: "ボス直接脱出",
    "zh-cn": "击败首领撤离",
    "zh-tw": "擊敗首領撤離",
    es: "Escape directo tras jefe"
  },
  "ui.auto.027": {
    ja: "敗退",
    "zh-cn": "溃败",
    "zh-tw": "潰敗",
    es: "Derrota"
  },
  "ui.auto.028": {
    ja: "時間切れ",
    "zh-cn": "超时",
    "zh-tw": "超時",
    es: "Tiempo agotado"
  },
  "ui.auto.029": {
    ja: "探検開始",
    "zh-cn": "开始探险",
    "zh-tw": "開始探險",
    es: "Iniciar exploración"
  },
  "ui.auto.030": {
    ja: "ミニゲーム",
    "zh-cn": "小游戏",
    "zh-tw": "小遊戲",
    es: "Minijuego"
  },
  "ui.auto.031": {
    ja: "事件",
    "zh-cn": "事件",
    "zh-tw": "事件",
    es: "Evento"
  },
  "ui.auto.032": {
    ja: "探検終了",
    "zh-cn": "结束探险",
    "zh-tw": "結束探險",
    es: "Fin de la exploración"
  },
  "ui.auto.033": {
    ja: "補給品の余裕をもっと確保してください。",
    "zh-cn": "请确保携带更充足的补给品。",
    "zh-tw": "請確保攜帶更充足的補給品。",
    es: "Asegúrate de contar con más suministros de reserva."
  },
  "ui.auto.034": {
    ja: "回復・防御の編成を強化してください。",
    "zh-cn": "请加强恢复与防御队员的阵容配置。",
    "zh-tw": "請加強恢復與防禦隊員的陣容配置。",
    es: "Refuerza la formación con más curación y defensa."
  },
  "ui.auto.035": {
    ja: "事件ノードをもっと探索してみてください。",
    "zh-cn": "不妨多探索一些事件节点。",
    "zh-tw": "不妨多探索一些事件節點。",
    es: "Prueba a explorar más nodos de eventos."
  },
  "ui.auto.036": {
    ja: "ボスへの進入ルートをあらかじめ決めておきましょう。",
    "zh-cn": "请提前规划好接近首领的路线。",
    "zh-tw": "請提前規劃好接近首領的路線。",
    es: "Planifica con antelación la ruta de aproximación al jefe."
  },
  "ui.auto.037": {
    ja: "ライバル小隊との協力も考慮してみてください。",
    "zh-cn": "也可考虑与其他竞争小队进行合作。",
    "zh-tw": "也可考慮與其他競爭小隊進行合作。",
    es: "Considera también cooperar con escuadrones rivales."
  },
  "ui.auto.038": {
    ja: "現在の戦略は安定しています。",
    "zh-cn": "当前战略运行稳定。",
    "zh-tw": "當前戰略運行穩定。",
    es: "La estrategia actual es estable."
  },
  "ui.auto.039": {
    ja: "[要約] ",
    "zh-cn": "[摘要] ",
    "zh-tw": "[摘要] ",
    es: "[Resumen] "
  },
  "ui.auto.040": {
    ja: " · 資源 ",
    "zh-cn": " · 资源 ",
    "zh-tw": " · 資源 ",
    es: " · Recursos "
  },
  "ui.auto.041": {
    ja: " · 事件 ",
    "zh-cn": " · 事件 ",
    "zh-tw": " · 事件 ",
    es: " · Evento "
  },
  "ui.auto.042": {
    ja: "\"[主要] \"",
    "zh-cn": "[要点] ",
    "zh-tw": "[要點] ",
    es: "[Clave] "
  },
  "ui.auto.043": {
    ja: "[主要] 記録なし",
    "zh-cn": "[要点] 无记录",
    "zh-tw": "[要點] 無記錄",
    es: "[Clave] Sin registros"
  },
  "ui.auto.045": {
    ja: "[ヒント] ",
    "zh-cn": "[提示] ",
    "zh-tw": "[提示] ",
    es: "[Pista] "
  },
  "ui.auto.046": {
    ja: "なし",
    "zh-cn": "无",
    "zh-tw": "無",
    es: "Ninguno"
  },
  "ui.auto.047": {
    ja: " · 選択方針: ",
    "zh-cn": " · 选择方针: ",
    "zh-tw": " · 選擇方針: ",
    es: " · Directriz seleccionada: "
  },
  "ui.auto.048": {
    ja: "派遣要請中...",
    "zh-cn": "正在请求派遣...",
    "zh-tw": "正在請求派遣...",
    es: "Solicitando despacho..."
  },
  "ui.auto.049": {
    ja: "サーバーで探検をシミュレーションして精算中...",
    "zh-cn": "服务器正在模拟探险并进行结算...",
    "zh-tw": "伺服器正在模擬探險並進行結算...",
    es: "Simulando y liquidando la exploración en el servidor..."
  },
  "ui.auto.050": {
    ja: "自動探検をキャンセル中...",
    "zh-cn": "正在取消自动探险...",
    "zh-tw": "正在取消自動探險...",
    es: "Cancelando exploración automática..."
  },
  "ui.auto.051": {
    ja: "他の小隊の手動探検に参加中の隊員がいます。編成を確認してください。",
    "zh-cn": "有队员正在参加其他小队的手动探险。请确认阵容配置。",
    "zh-tw": "有隊員正在參加其他小隊的手動探險。請確認陣容配置。",
    es: "Hay miembros participando en la exploración manual de otro escuadrón. Comprueba la formación."
  },
  "ui.auto.052": {
    ja: "他の自動探検や業務に参加中の隊員がいます。編成を確認してください。",
    "zh-cn": "有队员正在参加其他自动探险或工作中。请确认阵容配置。",
    "zh-tw": "有隊員正在參加其他自動探險或工作中。請確認陣容配置。",
    es: "Hay miembros participando en otra exploración automática o tarea. Comprueba la formación."
  },
  "ui.auto.053": {
    ja: "重傷を負って出撃できない隊員がいます。",
    "zh-cn": "有队员身受重伤无法出战。",
    "zh-tw": "有隊員身受重傷無法出戰。",
    es: "Hay miembros con heridas graves que no pueden desplegarse."
  },
  "ui.auto.054": {
    ja: "隊員の育成を先に完了する必要があります。\r\n探検の精算直後に表示されるレベルアップ・スキル選択ポップアップを先に処理してください。",
    "zh-cn": "必须先完成队员培养。\r\n请先处理探险结算后弹出的升级与技能选择窗口。",
    "zh-tw": "必須先完成隊員培養。\r\n請先處理探險結算後彈出的升級與技能選擇視窗。",
    es: "Debes completar el desarrollo de los miembros primero.\r\nProcesa la ventana emergente de subida de nivel y habilidades tras la liquidación."
  },
  "ui.auto.055": {
    ja: "小隊にキャラクター3人を編成してから再度お試しください。",
    "zh-cn": "请在小队中配置3名角色后再试。",
    "zh-tw": "請在小隊中配置3名角色後再試。",
    es: "Asigna 3 personajes al escuadrón e inténtalo de nuevo."
  },
  "ui.auto.056": {
    ja: "自動探検スロットがすべて使用中です。進行中の探検を先に完了してください。",
    "zh-cn": "自动探险栏位已全部占用。请先完成正在进行的探险。",
    "zh-tw": "自動探險欄位已全部佔用。請先完成正在進行的探險。",
    es: "Todas las ranuras de exploración automática están ocupadas. Completa las expediciones en curso primero."
  },
  "ui.auto.057": {
    ja: "探検情報が更新されました。画面を閉じて再度お試しください。",
    "zh-cn": "探险信息已更新。请关闭界面后重试。",
    "zh-tw": "探險資訊已更新。請關閉介面後重試。",
    es: "La información de exploración se ha actualizado. Cierra la pantalla e inténtalo de nuevo."
  },
  "ui.auto.058": {
    ja: "リクエストの処理に失敗しました。(",
    "zh-cn": "请求处理失败。(",
    "zh-tw": "請求處理失敗。(",
    es: "\"Error al procesar la solicitud. (\""
  },
  "ui.auto.059": {
    ja: "ダンジョン",
    "zh-cn": "副本",
    "zh-tw": "地下城",
    es: "Mazmorra"
  },
  "ui.auto.060": {
    ja: "\" 自動探検完了\n方針 \"",
    "zh-cn": "\" 自动探险完成\n方针 \"",
    "zh-tw": "\" 自動探險完成\n方針 \"",
    es: "\" Exploración automática completada\nDirectriz \""
  },
  "ui.auto.061": {
    ja: " · 決定 ",
    "zh-cn": " · 决定 ",
    "zh-tw": " · 決定 ",
    es: " · Decisión "
  },
  "ui.auto.062": {
    ja: "\"回\n結果 \"",
    "zh-cn": "\"次\n结果 \"",
    "zh-tw": "\"次\n結果 \"",
    es: "\" incursiones\nResultado \""
  },
  "ui.auto.063": {
    ja: " 自動探検再生  ",
    "zh-cn": " 自动探险回放  ",
    "zh-tw": " 自動探險重播  ",
    es: " Reproducir exploración automática  "
  },
  "ui.auto.064": {
    ja: "倍速",
    "zh-cn": "倍速",
    "zh-tw": "倍速",
    es: "Velocidad"
  },
  "ui.auto.065": {
    ja: "出撃隊員  ",
    "zh-cn": "出战队员  ",
    "zh-tw": "出戰隊員  ",
    es: "Miembros en combate  "
  },
  "ui.auto.066": {
    ja: "名",
    "zh-cn": "人",
    "zh-tw": "人",
    es: " miembros"
  },
  "ui.auto.067": {
    ja: "行動 ",
    "zh-cn": "行动 ",
    "zh-tw": "行動 ",
    es: "Acción "
  },
  "ui.auto.068": {
    ja: "  小隊  ",
    "zh-cn": "  小队  ",
    "zh-tw": "  小隊  ",
    es: "  Escuadrón  "
  },
  "ui.auto.069": {
    ja: "探検完了 · 結果受け取りを押して報酬を精算してください",
    "zh-cn": "探险完成 · 点击领取结果结算奖励",
    "zh-tw": "探險完成 · 點擊領取結果結算獎勵",
    es: "Exploración completada · Pulsa Reclamar resultados para liquidar las recompensas"
  },
  "ui.auto.070": {
    ja: "対象なし",
    "zh-cn": "无目标",
    "zh-tw": "無目標",
    es: "Sin objetivo"
  },
  "ui.auto.071": {
    ja: "残っている自動探検を確認しています。結果を受け取ってから再度派遣してください。",
    "zh-cn": "正在确认剩余的自动探险。请在领取结果后重新派遣。",
    "zh-tw": "正在確認剩餘的自動探險。請在領取結果後重新派遣。",
    es: "Comprobando exploraciones automáticas restantes. Reclama los resultados antes de despachar de nuevo."
  },
  "ui.auto.072": {
    ja: "探検の処理が中断されました。結果受け取りを押して既存の探検を再処理してください。",
    "zh-cn": "探险处理已中断。请点击领取结果重新处理已有的探险。",
    "zh-tw": "探險處理已中斷。請點擊領取結果重新處理已有的探險。",
    es: "El procesamiento de la exploración se interrumpió. Pulsa Reclamar resultados para reanudar la anterior."
  },
  "ui.auto.075": {
    ja: "緑苔の森",
    "zh-cn": "绿苔森林",
    "zh-tw": "綠苔森林",
    es: "Bosque de musgo verde"
  },
  "ui.auto.076": {
    ja: "モンスター狩り",
    "zh-cn": "狩猎怪物",
    "zh-tw": "狩獵怪物",
    es: "Caza de monstruos"
  },
  "ui.auto.077": {
    ja: "バランス運用",
    "zh-cn": "均衡运用",
    "zh-tw": "均衡運作",
    es: "Operación equilibrada"
  },
  "ui.auto.078": {
    ja: "パーティ狩り",
    "zh-cn": "组队狩猎",
    "zh-tw": "組隊狩獵",
    es: "Caza en grupo"
  },
  "ui.auto.079": {
    ja: "積極ファーミング ON",
    "zh-cn": "积极刷取 ON",
    "zh-tw": "積極刷取 ON",
    es: "Farmeo activo SÍ"
  },
  "ui.auto.080": {
    ja: "積極ファーミング OFF",
    "zh-cn": "积极刷取 OFF",
    "zh-tw": "積極刷取 OFF",
    es: "Farmeo activo NO"
  },
  "ui.auto.081": {
    ja: "狩り:",
    "zh-cn": "狩猎:",
    "zh-tw": "狩獵:",
    es: "Caza:"
  },
  "ui.auto.082": {
    ja: "回避:",
    "zh-cn": "闪避:",
    "zh-tw": "閃避:",
    es: "Esquiva:"
  },
  "ui.auto.083": {
    ja: "協力:",
    "zh-cn": "合作:",
    "zh-tw": "合作:",
    es: "Cooperación:"
  },
  "ui.auto.084": {
    ja: "なし",
    "zh-cn": "无",
    "zh-tw": "無",
    es: "Ninguno"
  },
  "ui.auto.085": {
    ja: "戦略選択",
    "zh-cn": "选择战略",
    "zh-tw": "選擇戰略",
    es: "Seleccionar estrategia"
  },
  "ui.auto.086": {
    ja: "トレジャーハンター",
    "zh-cn": "宝藏猎人",
    "zh-tw": "寶藏獵人",
    es: "Cazador de tesoros"
  },
  "ui.auto.087": {
    ja: "食糧不足で敗退",
    "zh-cn": "因粮草匮乏而溃败",
    "zh-tw": "因糧草匱乏而潰敗",
    es: "Derrotado por falta de suministros"
  },
  "ui.auto.group.behavior": {
    ja: "行動傾向",
    "zh-cn": "行为倾向",
    "zh-tw": "行為傾向",
    es: "Tendencia de conducta"
  },
  "ui.auto.group.primary": {
    ja: "主な目標",
    "zh-cn": "主要目标",
    "zh-tw": "主要目標",
    es: "Objetivo principal"
  },
  "ui.auto.group.token": {
    ja: "トークン使用",
    "zh-cn": "使用代币",
    "zh-tw": "使用代幣",
    es: "Uso de fichas"
  },
  "ui.auto.live_running": {
    ja: "自動探検中",
    "zh-cn": "正在自动探险",
    "zh-tw": "正在自動探險",
    es: "En exploración automática"
  },
  "ui.auto.node.resolved": {
    ja: "自動処理が完了しました。次の移動を待機しています。",
    "zh-cn": "自动处理完成。等待下一步移动。",
    "zh-tw": "自動處理完成。等待下一步移動。",
    es: "Procesamiento automático completado. Esperando el siguiente movimiento."
  },
  "ui.auto.takeover": {
    ja: "手動に切り替え",
    "zh-cn": "切换至手动",
    "zh-tw": "切換至手動",
    es: "Cambiar a control manual"
  },
  "ui.auto.takeover_pending": {
    ja: "戦闘後に手動切り替え",
    "zh-cn": "战斗后切换至手动",
    "zh-tw": "戰鬥後切換至手動",
    es: "Cambio manual tras el combate"
  }
};

const result = {};
const unmapped = [];

for (const item of inputData) {
  if (!item.Key.startsWith("ui.auto.")) continue;
  const trans = uiAutoDict[item.Key];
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
  console.error("Unmapped ui.auto:", unmapped);
  process.exit(1);
}

const outPath = path.join(__dirname, "ui_auto.js");
const content = `"use strict";\n\nmodule.exports = ${JSON.stringify(result, null, 2)};\n`;
fs.writeFileSync(outPath, content, "utf8");
console.log(`Successfully generated ui_auto.js with ${Object.keys(result).length} items.`);

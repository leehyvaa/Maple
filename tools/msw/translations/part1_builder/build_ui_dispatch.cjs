"use strict";

const fs = require("fs");
const path = require("path");
const inputData = require("../Adventure_input_part1.json");

const uiDispatchDict = {
  "ui.dispatch.001": {
    ja: "運用中の小隊を読み込み中...",
    "zh-cn": "正在加载运行中的小队...",
    "zh-tw": "正在載入運作中的小隊...",
    es: "Cargando escuadrones activos..."
  },
  "ui.dispatch.002": {
    ja: "サーバー接続が見つかりませんでした。しばらくしてから再度開いてください。",
    "zh-cn": "未找到服务器连接。请稍后重新打开。",
    "zh-tw": "未找到伺服器連線。請稍後重新打開。",
    es: "No se pudo conectar con el servidor. Vuelve a abrirlo en unos momentos."
  },
  "ui.dispatch.006": {
    ja: "編成された隊員なし",
    "zh-cn": "无已配置队员",
    "zh-tw": "無已配置隊員",
    es: "Sin miembros asignados"
  },
  "ui.dispatch.007": {
    ja: "名編成",
    "zh-cn": "人已配置",
    "zh-tw": "人已配置",
    es: " miembros asignados"
  },
  "ui.dispatch.008": {
    ja: "他の小隊の自動探検に参加中の隊員がいます。編成を変更するか該当の探検を完了してください。",
    "zh-cn": "有队员正在参加其他小队的自动探险。请更改阵容或完成该探险。",
    "zh-tw": "有隊員正在參加其他小隊的自動探險。請更改陣容或完成該探險。",
    es: "Hay miembros participando en la exploración automática de otro escuadrón. Cambia la formación o completa dicha expedición."
  },
  "ui.dispatch.014": {
    ja: "小隊を押してからダンジョンを選ぶと、所持している隊員全体から今回の出撃メンバー3名を選択します。",
    "zh-cn": "点击小队并选择副本后，可从拥有的所有队员中选择3名参加本次出征。",
    "zh-tw": "點擊小隊並選擇地下城後，可從擁有的所有隊員中選擇3名參加本次出征。",
    es: "Pulsa en un escuadrón y selecciona una mazmorra para elegir a 3 de tus miembros para esta expedición."
  },
  "ui.dispatch.015": {
    ja: "手動探検が1件進行中です。他の小隊は自動探検のみ出撃できます。",
    "zh-cn": "已有1个手动探险正在进行中。其他小队只能出战自动探险。",
    "zh-tw": "已有1個手動探險正在進行中。其他小隊只能出戰自動探險。",
    es: "Hay una exploración manual en curso. Los demás escuadrones solo pueden salir en exploración automática."
  },
  "ui.dispatch.016": {
    ja: "小隊現況の更新完了",
    "zh-cn": "小队状态更新完成",
    "zh-tw": "小隊狀態更新完成",
    es: "Actualización de estado del escuadrón completada"
  },
  "ui.dispatch.017": {
    ja: "進行中のダンジョン",
    "zh-cn": "进行中的副本",
    "zh-tw": "進行中的地下城",
    es: "Mazmorra en curso"
  },
  "ui.dispatch.018": {
    ja: "● 下級",
    "zh-cn": "● 初级",
    "zh-tw": "● 初級",
    es: "● Inferior"
  },
  "ui.dispatch.019": {
    ja: "下級",
    "zh-cn": "初级",
    "zh-tw": "初級",
    es: "Inferior"
  },
  "ui.dispatch.020": {
    ja: "● 中級",
    "zh-cn": "● 中级",
    "zh-tw": "● 中級",
    es: "● Intermedio"
  },
  "ui.dispatch.021": {
    ja: "中級",
    "zh-cn": "中级",
    "zh-tw": "中級",
    es: "Intermedio"
  },
  "ui.dispatch.022": {
    ja: "● 上級",
    "zh-cn": "● 高级",
    "zh-tw": "● 高級",
    es: "● Superior"
  },
  "ui.dispatch.023": {
    ja: "上級",
    "zh-cn": "高级",
    "zh-tw": "高級",
    es: "Superior"
  },
  "ui.dispatch.024": {
    ja: "● 最上級",
    "zh-cn": "● 特级",
    "zh-tw": "● 特級",
    es: "● Supremo"
  },
  "ui.dispatch.025": {
    ja: "最上級",
    "zh-cn": "特级",
    "zh-tw": "特級",
    es: "Supremo"
  },
  "ui.dispatch.026": {
    ja: "5つのテーマの中から1つを選択してください。同じ等級ボタンを再度押すと次のページが開きます。",
    "zh-cn": "请从5个主题中选择一个。再次点击相同品阶按钮可打开下一页。",
    "zh-tw": "請從5個主題中選擇一個。再次點擊相同品階按鈕可打開下一頁。",
    es: "Elige uno de los cinco temas. Pulsa de nuevo el mismo botón de grado para abrir la página siguiente."
  },
  "ui.dispatch.027": {
    ja: "森林",
    "zh-cn": "密林",
    "zh-tw": "密林",
    es: "Bosque"
  },
  "ui.dispatch.028": {
    ja: "溶岩",
    "zh-cn": "熔岩",
    "zh-tw": "熔岩",
    es: "Lava"
  },
  "ui.dispatch.029": {
    ja: "雪原",
    "zh-cn": "雪原",
    "zh-tw": "雪原",
    es: "Nieve"
  },
  "ui.dispatch.030": {
    ja: "古代遺跡",
    "zh-cn": "古代遗迹",
    "zh-tw": "古代遺跡",
    es: "Ruinas antiguas"
  },
  "ui.dispatch.031": {
    ja: "渓谷",
    "zh-cn": "峡谷",
    "zh-tw": "峽谷",
    es: "Cañón"
  },
  "ui.dispatch.032": {
    ja: "ノード · 推奨 ",
    "zh-cn": "节点 · 推荐 ",
    "zh-tw": "節點 · 推薦 ",
    es: "Nodos · Recomendado "
  },
  "ui.dispatch.033": {
    ja: "不明な隊員",
    "zh-cn": "未知队员",
    "zh-tw": "未知隊員",
    es: "Miembro desconocido"
  },
  "ui.dispatch.034": {
    ja: "引退",
    "zh-cn": "隐退",
    "zh-tw": "隱退",
    es: "Retirado"
  },
  "ui.dispatch.035": {
    ja: "重傷",
    "zh-cn": "重伤",
    "zh-tw": "重傷",
    es: "Herida grave"
  },
  "ui.dispatch.036": {
    ja: "探検中",
    "zh-cn": "探险中",
    "zh-tw": "探險中",
    es: "En exploración"
  },
  "ui.dispatch.037": {
    ja: "育成選択待機",
    "zh-cn": "等待选择培养",
    "zh-tw": "等待選擇培養",
    es: "Esperando desarrollo"
  },
  "ui.dispatch.038": {
    ja: "作業中",
    "zh-cn": "工作中",
    "zh-tw": "工作中",
    es: "Trabajando"
  },
  "ui.dispatch.039": {
    ja: "なし",
    "zh-cn": "无",
    "zh-tw": "無",
    es: "Ninguno"
  },
  "ui.dispatch.040": {
    ja: "軽傷",
    "zh-cn": "轻伤",
    "zh-tw": "輕傷",
    es: "Herida leve"
  },
  "ui.dispatch.041": {
    ja: "確認が必要",
    "zh-cn": "需要确认",
    "zh-tw": "需要確認",
    es: "Requiere confirmación"
  },
  "ui.dispatch.042": {
    ja: "装備",
    "zh-cn": "装备",
    "zh-tw": "裝備",
    es: "Equipo"
  },
  "ui.dispatch.043": {
    ja: "装備 · ",
    "zh-cn": "装备 · ",
    "zh-tw": "裝備 · ",
    es: "Equipo · "
  },
  "ui.dispatch.045": {
    ja: "隊員を選択してください",
    "zh-cn": "请选择队员",
    "zh-tw": "請選擇隊員",
    es: "Selecciona a los miembros"
  },
  "ui.dispatch.046": {
    ja: "状態  ",
    "zh-cn": "状态  ",
    "zh-tw": "狀態  ",
    es: "Estado  "
  },
  "ui.dispatch.047": {
    ja: "出撃可能",
    "zh-cn": "可出战",
    "zh-tw": "可出戰",
    es: "Disponible para expedición"
  },
  "ui.dispatch.048": {
    ja: "\"\n負傷  \"",
    "zh-cn": "\"\n负伤  \"",
    "zh-tw": "\"\n負傷  \"",
    es: "\"\nHerida  \""
  },
  "ui.dispatch.049": {
    ja: "  ·  昇格 ",
    "zh-cn": "  ·  晋级 ",
    "zh-tw": "  ·  晉級 ",
    es: "  ·  Ascenso "
  },
  "ui.dispatch.050": {
    ja: "\"\n潜在能力 \"",
    "zh-cn": "\"\n潜能 \"",
    "zh-tw": "\"\n潛能 \"",
    es: "\"\nPotencial \""
  },
  "ui.dispatch.051": {
    ja: "  ·  能力 ",
    "zh-cn": "  ·  能力 ",
    "zh-tw": "  ·  能力 ",
    es: "  ·  Capacidad "
  },
  "ui.dispatch.058": {
    ja: "武器  ",
    "zh-cn": "武器  ",
    "zh-tw": "武器  ",
    es: "Arma  "
  },
  "ui.dispatch.059": {
    ja: "\"\n防具  \"",
    "zh-cn": "\"\n防具  \"",
    "zh-tw": "\"\n防具  \"",
    es: "\"\nArmadura  \""
  },
  "ui.dispatch.060": {
    ja: "\"\n装飾品  \"",
    "zh-cn": "\"\n饰品  \"",
    "zh-tw": "\"\n飾品  \"",
    es: "\"\nAccesorio  \""
  },
  "ui.dispatch.061": {
    ja: "装備交換",
    "zh-cn": "更换装备",
    "zh-tw": "更換裝備",
    es: "Cambiar equipo"
  },
  "ui.dispatch.065": {
    ja: "変更した装備を出撃情報に反映中...",
    "zh-cn": "正在将更换的装备应用至出征信息...",
    "zh-tw": "正在將更換的裝備套用至出征資訊...",
    es: "Aplicando el equipo modificado a la información de expedición..."
  },
  "ui.dispatch.066": {
    ja: " 状態です。詳細情報は確認できますが出撃選択はできません。",
    "zh-cn": " 状态。虽可查看详细信息，但无法选择出战。",
    "zh-tw": " 狀態。雖可查看詳細資訊，但無法選擇出戰。",
    es: "\" (estado actual). Puedes ver los detalles, pero no seleccionarlo para la expedición.\""
  },
  "ui.dispatch.067": {
    ja: "出撃隊員は正確に3名まで選択できます。",
    "zh-cn": "出征队员必须选择3名。",
    "zh-tw": "出征隊員必須選擇3名。",
    es: "Debes seleccionar exactamente a 3 miembros para la expedición."
  },
  "ui.dispatch.068": {
    ja: "選択済み",
    "zh-cn": "已选择",
    "zh-tw": "已選擇",
    es: "Seleccionado"
  },
  "ui.dispatch.069": {
    ja: "選択 ",
    "zh-cn": "选择 ",
    "zh-tw": "選擇 ",
    es: "Seleccionar "
  },
  "ui.dispatch.070": {
    ja: "重傷・探検中・作業中・治療中の表示はサーバー状態と同期されます。出撃可能な隊員3名を選んでください。",
    "zh-cn": "重伤、探险中、工作中、治疗中标记均与服务器状态同步。请选择3名可出战的队员。",
    "zh-tw": "重傷、探險中、工作中、治療中標記均與伺服器狀態同步。請選擇3名可出戰的隊員。",
    es: "Los estados de herida grave, en exploración, trabajando y en tratamiento se sincronizan con el servidor. Elige a 3 miembros disponibles."
  },
  "ui.dispatch.071": {
    ja: "出撃可能な隊員3名を選択してください。",
    "zh-cn": "请选择3名可出战的队员。",
    "zh-tw": "請選擇3名可出戰的隊員。",
    es: "Selecciona a 3 miembros disponibles para la expedición."
  },
  "ui.dispatch.072": {
    ja: "選択した小隊が見つかりません。",
    "zh-cn": "未找到所选小队。",
    "zh-tw": "未找到所選小隊。",
    es: "No se pudo encontrar el escuadrón seleccionado."
  },
  "ui.dispatch.073": {
    ja: "選択した3名で小隊を確定中...",
    "zh-cn": "正在以所选的3名成员确定小队...",
    "zh-tw": "正在以所選的3名成員確定小隊...",
    es: "Confirmando el escuadrón con los 3 miembros seleccionados..."
  },
  "ui.dispatch.074": {
    ja: "先にキャラクター3名を編成してください。",
    "zh-cn": "请先配置3名角色。",
    "zh-tw": "請先配置3名角色。",
    es: "Asigna primero 3 personajes."
  },
  "ui.dispatch.075": {
    ja: "他の小隊が手動探検中です。自動探検を選択してください。",
    "zh-cn": "其他小队正在进行手动探险。请选择自动探险。",
    "zh-tw": "其他小隊正在進行手動探險。請選擇自動探險。",
    es: "Otro escuadrón está en una exploración manual. Selecciona la exploración automática."
  },
  "ui.dispatch.077": {
    ja: "1 / 2  ダンジョン選択",
    "zh-cn": "1 / 2  选择副本",
    "zh-tw": "1 / 2  選擇地下城",
    es: "1 / 2  Seleccionar mazmorra"
  },
  "ui.dispatch.078": {
    ja: "2 / 2  出撃隊員3名選択",
    "zh-cn": "2 / 2  选择3名出战队员",
    "zh-tw": "2 / 2  選擇3名出戰隊員",
    es: "2 / 2  Seleccionar 3 miembros para combatir"
  },
  "ui.dispatch.079": {
    ja: "自動探検",
    "zh-cn": "自动探险",
    "zh-tw": "自動探險",
    es: "Exploración automática"
  },
  "ui.dispatch.080": {
    ja: "等級とテーマダンジョンを選択してください。同じ等級ボタンを再度押すと次のページが開きます。",
    "zh-cn": "请选择品阶与主题副本。再次点击相同品阶按钮可打开下一页。",
    "zh-tw": "請選擇品階與主題地下城。再次點擊相同品階按鈕可打開下一頁。",
    es: "Elige el grado y la mazmorra temática. Pulsa de nuevo el mismo botón de grado para abrir la página siguiente."
  },
  "ui.dispatch.085": {
    ja: "小隊確定失敗: ",
    "zh-cn": "小队确定失败: ",
    "zh-tw": "小隊確定失敗: ",
    es: "Error al confirmar escuadrón: "
  },
  "ui.dispatch.086": {
    ja: " · 状態を再度ご確認ください。",
    "zh-cn": " · 请重新确认状态。",
    "zh-tw": " · 請重新確認狀態。",
    es: " · Vuelve a comprobar el estado."
  },
  "ui.dispatch.087": {
    ja: "要請失敗: ",
    "zh-cn": "请求失败: ",
    "zh-tw": "請求失敗: ",
    es: "Error en la solicitud: "
  },
  "ui.dispatch.088": {
    ja: "サーバーのダンジョンカタログを読み込めませんでした。",
    "zh-cn": "未能加载服务器副本目录。",
    "zh-tw": "未能載入伺服器地下城目錄。",
    es: "No se pudo cargar el catálogo de mazmorras del servidor."
  },
  "ui.dispatch.089": {
    ja: "小隊編成が保存されました。出撃を準備します。",
    "zh-cn": "小队配置已保存。准备出战。",
    "zh-tw": "小隊配置已儲存。準備出戰。",
    es: "Formación del escuadrón guardada. Preparando salida."
  },
  "ui.dispatch.090": {
    ja: "装備変更の反映完了 · 出撃隊員の選択を続けてください。",
    "zh-cn": "装备更改已应用 · 请继续选择出战队员。",
    "zh-tw": "裝備變更已套用 · 請繼續選擇出戰隊員。",
    es: "Cambios de equipo aplicados · Continúa seleccionando miembros para la expedición."
  },
  "ui.dispatch.094": {
    ja: "変異",
    "zh-cn": "变异",
    "zh-tw": "變異",
    es: "Mutación"
  },
  "ui.dispatch.098": {
    ja: "非開放曜日です",
    "zh-cn": "今日未开放",
    "zh-tw": "今日未開放",
    es: "Cerrado hoy"
  },
  "ui.dispatch.099": {
    ja: "治療中",
    "zh-cn": "治疗中",
    "zh-tw": "治療中",
    es: "En tratamiento"
  },
  "ui.dispatch.closed_day": {
    ja: "非開放曜日",
    "zh-cn": "未开放日",
    "zh-tw": "未開放日",
    es: "Día cerrado"
  },
  "ui.dispatch.promotion": {
    ja: "昇格中",
    "zh-cn": "晋级中",
    "zh-tw": "晉級中",
    es: "En ascenso"
  },
  "ui.dispatch.roster.applied_stats_total": {
    ja: "装備適用能力値合計",
    "zh-cn": "装备加成能力值总计",
    "zh-tw": "裝備加成能力值總計",
    es: "Total de atributos aplicados por equipo"
  },
  "ui.dispatch.roster.below_recommended": {
    ja: "推奨戦闘力より低いです。",
    "zh-cn": "低于推荐战斗力。",
    "zh-tw": "低於推薦戰鬥力。",
    es: "Inferior al poder de combate recomendado."
  },
  "ui.dispatch.roster.boss_fallback": {
    ja: "出現ボス",
    "zh-cn": "出没首领",
    "zh-tw": "出沒首領",
    es: "Jefe que aparece"
  },
  "ui.dispatch.roster.choose_other_suffix": {
    ja: " · 他の隊員を選択してください。",
    "zh-cn": " · 请选择其他队员。",
    "zh-tw": " · 請選擇其他隊員。",
    es: " · Selecciona a otros miembros."
  },
  "ui.dispatch.roster.drop_suffix": {
    ja: " · ドロップ",
    "zh-cn": " · 掉落",
    "zh-tw": " · 掉落",
    es: " · Botín"
  },
  "ui.dispatch.roster.lifetime_prefix": {
    ja: "\r\nダンジョン維持時間 ",
    "zh-cn": "\r\n副本维持时间 ",
    "zh-tw": "\r\n地下城維持時間 ",
    es: "\"\nDuración de la mazmorra \""
  },
  "ui.dispatch.roster.node_suffix": {
    ja: "ノード",
    "zh-cn": "节点",
    "zh-tw": "節點",
    es: "nodos"
  },
  "ui.dispatch.roster.open_today": {
    ja: "[本日開放]",
    "zh-cn": "[今日开放]",
    "zh-tw": "[今日開放]",
    es: "[Abierto hoy]"
  },
  "ui.dispatch.roster.preset_empty_hint_suffix": {
    ja: " · 隊員3名を選択して保存を押してください。",
    "zh-cn": " · 请选择3名队员后点击保存。",
    "zh-tw": " · 請選擇3名隊員後點擊儲存。",
    es: " · Selecciona a 3 miembros y pulsa Guardar."
  },
  "ui.dispatch.roster.preset_empty_suffix": {
    ja: "\r\n空きスロット",
    "zh-cn": "\r\n空栏位",
    "zh-tw": "\r\n空欄位",
    es: "\r\nRanura vacía"
  },
  "ui.dispatch.roster.preset_loaded_suffix": {
    ja: "を読み込みました。",
    "zh-cn": "已加载。",
    "zh-tw": "已載入。",
    es: " cargado."
  },
  "ui.dispatch.roster.preset_prefix": {
    ja: "プリセット ",
    "zh-cn": "预设 ",
    "zh-tw": "預設 ",
    es: "Ajuste "
  },
  "ui.dispatch.roster.preset_result_unknown": {
    ja: "保存結果を確認できませんでした。画面を開き直して確認してください。",
    "zh-cn": "未能确认保存结果。请重新打开界面查看。",
    "zh-tw": "未能確認儲存結果。請重新打開介面查看。",
    es: "No se pudo confirmar el resultado del guardado. Vuelve a abrir la pantalla para comprobar."
  },
  "ui.dispatch.roster.preset_save_failed_prefix": {
    ja: "プリセット保存失敗: ",
    "zh-cn": "预设保存失败: ",
    "zh-tw": "預設儲存失敗: ",
    es: "Error al guardar el ajuste: "
  },
  "ui.dispatch.roster.preset_saved_members_suffix": {
    ja: "に隊員3名を保存しました。",
    "zh-cn": "已保存3名队员。",
    "zh-tw": "已儲存3名隊員。",
    es: " guardado con 3 miembros."
  },
  "ui.dispatch.roster.preset_saved_suffix": {
    ja: "\r\n保存済み",
    "zh-cn": "\r\n已保存",
    "zh-tw": "\r\n已儲存",
    es: "\r\nGuardado"
  },
  "ui.dispatch.roster.preset_saving_suffix": {
    ja: " 保存中…",
    "zh-cn": " 正在保存…",
    "zh-tw": " 正在儲存…",
    es: " guardando…"
  },
  "ui.dispatch.roster.preview_empty": {
    ja: "出現情報はダンジョンを選択すると表示されます。",
    "zh-cn": "选择副本后将显示出没信息。",
    "zh-tw": "選擇地下城後將顯示出沒資訊。",
    es: "La información de aparición se mostrará tras seleccionar una mazmorra."
  },
  "ui.dispatch.roster.recommended_power_prefix": {
    ja: "\r\n推奨戦闘力 ",
    "zh-cn": "\r\n推荐战斗力 ",
    "zh-tw": "\r\n推薦戰鬥力 ",
    es: "\"\nPoder de combate recomendado \""
  },
  "ui.dispatch.roster.recommended_separator": {
    ja: " / 推奨 ",
    "zh-cn": " / 推荐 ",
    "zh-tw": " / 推薦 ",
    es: " / Recomendado "
  },
  "ui.dispatch.roster.retention_prefix": {
    ja: " (維持 ",
    "zh-cn": " (保留 ",
    "zh-tw": " (保留 ",
    es: " (retenido "
  },
  "ui.dispatch.roster.rival_squad_separator": {
    ja: " · 競争小隊 ",
    "zh-cn": " · 竞争小队 ",
    "zh-tw": " · 競爭小隊 ",
    es: " · Escuadrones rivales "
  }
};

const result = {};
const unmapped = [];

for (const item of inputData) {
  if (!item.Key.startsWith("ui.dispatch.")) continue;
  const trans = uiDispatchDict[item.Key];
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
  console.error("Unmapped ui.dispatch:", unmapped);
  process.exit(1);
}

const outPath = path.join(__dirname, "ui_dispatch.js");
const content = `"use strict";\n\nmodule.exports = ${JSON.stringify(result, null, 2)};\n`;
fs.writeFileSync(outPath, content, "utf8");
console.log(`Successfully generated ui_dispatch.js with ${Object.keys(result).length} items.`);

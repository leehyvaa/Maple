"use strict";

const fs = require("node:fs");
const { validateRow } = require("../_locale_merge_validate.cjs");

const b3 = JSON.parse(fs.readFileSync("tools/msw/translations/batches/b3_facility.json", "utf8"));

const trans3 = {
  "ui.facility.001": { ja: "時間", "zh-cn": "时间", "zh-tw": "時間", es: "Horas" },
  "ui.facility.002": { ja: "分", "zh-cn": "分钟", "zh-tw": "分鐘", es: " min" },
  "ui.facility.003": { ja: "時間 ", "zh-cn": "时间 ", "zh-tw": "時間 ", es: "Horas " },
  "ui.facility.004": {
    ja: "まだ適切な隊員を探索中です。",
    "zh-cn": "仍在搜寻合适的队员。",
    "zh-tw": "仍在搜尋合適的隊員。",
    es: "Todavía se busca a un miembro adecuado."
  },
  "ui.facility.005": {
    ja: "スカウト結果を確認中...",
    "zh-cn": "正在确认招募结果...",
    "zh-tw": "正在確認招募結果...",
    es: "Comprobando resultados del reclutamiento..."
  },
  "ui.facility.006": {
    ja: "時間加速器がありません。",
    "zh-cn": "没有时间加速器。",
    "zh-tw": "沒有時間加速器。",
    es: "No hay aceleradores temporales."
  },
  "ui.facility.007": {
    ja: "時間加速器を使用して新しい隊員をスカウト中...",
    "zh-cn": "正在使用时间加速器招募新队员...",
    "zh-tw": "正在使用時間加速器招募新隊員...",
    es: "Reclutando a un nuevo miembro con un acelerador temporal..."
  },
  "ui.facility.009": { ja: "新しい隊員", "zh-cn": "新队员", "zh-tw": "新隊員", es: "Nuevos miembros" },
  "ui.facility.010": { ja: "潜在能力  ", "zh-cn": "潜力  ", "zh-tw": "潛力  ", es: "Potencial  " },
  "ui.facility.011": { ja: "総合能力  ", "zh-cn": "总属性  ", "zh-tw": "總屬性  ", es: "Poder total  " },
  "ui.facility.013": { ja: "傾向  ", "zh-cn": "倾向  ", "zh-tw": "傾向  ", es: "Inclinación  " },
  "ui.facility.015": { ja: "固有スキル  ", "zh-cn": "固有技能  ", "zh-tw": "固有技能  ", es: "Habilidad única  " },
  "ui.facility.016": { ja: "スキルレベル  ", "zh-cn": "技能等级  ", "zh-tw": "技能等級  ", es: "Nivel de habilidad  " },
  "ui.facility.017": {
    ja: "施設と作業の情報を読み込み中...",
    "zh-cn": "正在加载设施与任务信息...",
    "zh-tw": "正在載入設施與任務資訊...",
    es: "Cargando información de instalaciones y tareas..."
  },
  "ui.facility.018": { ja: "バランス", "zh-cn": "平衡", "zh-tw": "平衡", es: "Equilibrio" },
  "ui.facility.019": { ja: "攻撃", "zh-cn": "攻击", "zh-tw": "攻擊", es: "Ataque" },
  "ui.facility.020": { ja: "生存", "zh-cn": "生存", "zh-tw": "生存", es: "Supervivencia" },
  "ui.facility.021": { ja: "探査", "zh-cn": "探查", "zh-tw": "探查", es: "Exploración" },
  "ui.facility.022": { ja: "採集", "zh-cn": "采集", "zh-tw": "採集", es: "Recolección" },
  "ui.facility.023": {
    ja: "施設データを先に読み込んでください。",
    "zh-cn": "请先加载设施数据。",
    "zh-tw": "請先載入設施數據。",
    es: "Carga primero los datos de las instalaciones."
  },
  "ui.facility.024": {
    ja: "成長方針の選好はスカウト本部Lv.7から選択できます。",
    "zh-cn": "招募总部达到Lv.7后可选择成长方针偏好。",
    "zh-tw": "招募總部達到Lv.7後可選擇成長方針偏好。",
    es: "La preferencia de política de crecimiento se puede seleccionar a partir del cuartel de reclutamiento Nv.7."
  },
  "ui.facility.025": {
    ja: "スカウト成長選好を保存中...",
    "zh-cn": "正在保存招募成长偏好...",
    "zh-tw": "正在儲存招募成長偏好...",
    es: "Guardando preferencias de crecimiento del reclutamiento..."
  },
  "ui.facility.026": {
    ja: "プレイヤーのリクエスト境界が見つかりませんでした。",
    "zh-cn": "未找到玩家请求边界。",
    "zh-tw": "未找到玩家請求邊界。",
    es: "No se encontró el límite de la solicitud del jugador."
  },
  "ui.facility.027": {
    ja: "施設アップグレードのリクエスト中...",
    "zh-cn": "正在请求设施升级...",
    "zh-tw": "正在請求設施升級...",
    es: "Solicitando mejora de la instalación..."
  },
  "ui.facility.028": {
    ja: "対象キャラクターを選択してください。",
    "zh-cn": "请选择目标角色。",
    "zh-tw": "請選擇目標角色。",
    es: "Selecciona el personaje objetivo."
  },
  "ui.facility.029": {
    ja: "作業開始のリクエスト中...",
    "zh-cn": "正在请求开始任务...",
    "zh-tw": "正在請求開始任務...",
    es: "Solicitando inicio de tarea..."
  },
  "ui.facility.030": {
    ja: "プレイヤーデータが見つかりませんでした。",
    "zh-cn": "未找到玩家数据。",
    "zh-tw": "未找到玩家數據。",
    es: "No se encontraron datos del jugador."
  },
  "ui.facility.031": {
    ja: "放出見積もりを読み込み中...",
    "zh-cn": "正在加载解雇估算...",
    "zh-tw": "正在載入解雇估算...",
    es: "Cargando estimación de baja..."
  },
  "ui.facility.032": {
    ja: "キャラクターの放出と移籍市場の登録を保存中...",
    "zh-cn": "正在保存角色解雇与转会市场登记...",
    "zh-tw": "正在儲存角色解雇與轉會市場登記...",
    es: "Guardando baja del personaje y registro en el mercado de traspasos..."
  },
  "ui.facility.033": {
    ja: "受取可能な作業がありません。",
    "zh-cn": "没有可领取的任务。",
    "zh-tw": "沒有可領取的任務。",
    es: "No hay tareas listas para reclamar."
  },
  "ui.facility.034": {
    ja: "作業結果を受取中...",
    "zh-cn": "正在领取任务结果...",
    "zh-tw": "正在領取任務結果...",
    es: "Recibiendo resultados de la tarea..."
  },
  "ui.facility.035": {
    ja: "キャンセルする作業がありません。",
    "zh-cn": "没有可取消的任务。",
    "zh-tw": "沒有可取消的任務。",
    es: "No hay tareas que cancelar."
  },
  "ui.facility.036": {
    ja: "作業キャンセルと返金処理中...",
    "zh-cn": "正在取消任务并处理退款...",
    "zh-tw": "正在取消任務並處理退款...",
    es: "Cancelando tarea y procesando reembolso..."
  },
  "ui.facility.037": {
    ja: "時間加速器1個を使用して昇格即時完了をリクエストしました。",
    "zh-cn": "已使用1个时间加速器请求即时完成晋级。",
    "zh-tw": "已使用1個時間加速器請求即時完成晉級。",
    es: "Se solicitó completar el ascenso al instante usando 1 acelerador temporal."
  },
  "ui.facility.038": { ja: " 短縮中...", "zh-cn": " 缩短中...", "zh-tw": " 縮短中...", es: " Reduciendo..." },
  "ui.facility.039": {
    ja: "時間加速器が必要です。ショップで購入できます。",
    "zh-cn": "需要时间加速器。可在商店中购买。",
    "zh-tw": "需要時間加速器。可在商店中購買。",
    es: "Se necesita un acelerador temporal. Cómpralo en la tienda."
  },
  "ui.facility.040": {
    ja: "配置可能な教官がいません。",
    "zh-cn": "没有可指派的教官。",
    "zh-tw": "沒有可指派的教官。",
    es: "No hay instructores disponibles para asignar."
  },
  "ui.facility.041": {
    ja: "教官配置のリクエスト中...",
    "zh-cn": "正在请求指派教官...",
    "zh-tw": "正在請求指派教官...",
    es: "Solicitando asignación de instructor..."
  },
  "ui.facility.042": {
    ja: "教官解除のリクエスト中...",
    "zh-cn": "正在请求解除教官...",
    "zh-tw": "正在請求解除教官...",
    es: "Solicitando desasignación de instructor..."
  },
  "ui.facility.043": {
    ja: "新しい隊員が遠征隊に合流しました。",
    "zh-cn": "新队员加入了远征队。",
    "zh-tw": "新隊員加入了遠征隊。",
    es: "Un nuevo miembro se ha unido a la expedición."
  },
  "ui.facility.044": { ja: "即時完了失敗: ", "zh-cn": "即时完成失败: ", "zh-tw": "即時完成失敗: ", es: "Fallo al completar al instante: " },
  "ui.facility.045": { ja: "リクエスト失敗: ", "zh-cn": "请求失败: ", "zh-tw": "請求失敗: ", es: "Fallo en la solicitud: " },
  "ui.facility.046": {
    ja: "を遠征隊から放出します。",
    "zh-cn": "从远征队中解雇。",
    "zh-tw": "從遠征隊中解雇。",
    es: " será dado de baja de la expedición."
  },
  "ui.facility.047": {
    ja: "\"\n\n即時受取システム固定報酬: \"",
    "zh-cn": "\"\n\n立即获得的系统固定奖励: \"",
    "zh-tw": "\"\n\n立即獲得的系統固定獎勵: \"",
    es: "\"\n\nRecompensas fijas del sistema obtenidas al instante: \""
  },
  "ui.facility.048": { ja: " メル", "zh-cn": " 金币", "zh-tw": " 楓幣", es: " Meso" },
  "ui.facility.049": {
    ja: "\"\n移籍市場オークション開始価格: \"",
    "zh-cn": "\"\n转会市场拍卖起拍价: \"",
    "zh-tw": "\"\n轉會市場拍賣起拍價: \"",
    es: "\"\nPrecio inicial de subasta en el mercado de traspasos: \""
  },
  "ui.facility.050": {
    ja: "\n\n落札金は放出者に支給されません。7日間入札がない場合、キャラクターは永久削除されます。",
    "zh-cn": "\n\n中标金额不会支付给解雇者。若7天内无人竞拍，角色将被永久删除。",
    "zh-tw": "\n\n得標金額不會支付給解雇者。若7天內無人競標，角色將被永久刪除。",
    es: "\n\nLa puja ganadora no se pagará al emisor. Si no hay pujas durante 7 días, el personaje se eliminará de forma permanente."
  },
  "ui.facility.051": {
    ja: "放出完了 · 固定報酬 ",
    "zh-cn": "解雇完成 · 固定奖励 ",
    "zh-tw": "解雇完成 · 固定獎勵 ",
    es: "Baja completada · Recompensa fija "
  },
  "ui.facility.052": {
    ja: "スカウト成長選好が保存されました。",
    "zh-cn": "招募成长偏好已保存。",
    "zh-tw": "招募成長偏好已儲存。",
    es: "Se han guardado las preferencias de crecimiento de reclutamiento."
  },
  "ui.facility.053": { ja: "遠征隊員", "zh-cn": "远征队员", "zh-tw": "遠征隊員", es: "Miembro de la expedición" },
  "ui.facility.054": { ja: "なし", "zh-cn": "无", "zh-tw": "無", es: "Ninguno" },
  "ui.facility.055": { ja: "軽傷", "zh-cn": "轻伤", "zh-tw": "輕傷", es: "Herida leve" },
  "ui.facility.056": { ja: "重傷", "zh-cn": "重伤", "zh-tw": "重傷", es: "Herida grave" },
  "ui.facility.057": { ja: "確認必要", "zh-cn": "需要确认", "zh-tw": "需要確認", es: "Confirmación requerida" },
  "ui.facility.058": { ja: "スカウト", "zh-cn": "招募", "zh-tw": "招募", es: "Reclutamiento" },
  "ui.facility.059": { ja: "軽傷治療", "zh-cn": "轻伤治疗", "zh-tw": "輕傷治療", es: "Tratamiento de heridas leves" },
  "ui.facility.060": { ja: "重傷治療", "zh-cn": "重伤治疗", "zh-tw": "重傷治療", es: "Tratamiento de heridas graves" },
  "ui.facility.061": { ja: "昇格準備", "zh-cn": "晋级准备", "zh-tw": "晉級準備", es: "Preparación para el ascenso" },
  "ui.facility.062": { ja: "施設作業", "zh-cn": "设施任务", "zh-tw": "設施任務", es: "Operaciones de instalaciones" },
  "ui.facility.063": { ja: "進行中", "zh-cn": "进行中", "zh-tw": "進行中", es: "En curso" },
  "ui.facility.064": { ja: "完了", "zh-cn": "完成", "zh-tw": "完成", es: "Completado" },
  "ui.facility.065": { ja: "受取完了", "zh-cn": "领取完成", "zh-tw": "領取完成", es: "Reclamado" },
  "ui.facility.066": { ja: "キャンセル済み", "zh-cn": "已取消", "zh-tw": "已取消", es: "Cancelado" },
  "ui.facility.067": { ja: "状態確認中", "zh-cn": "正在确认状态", "zh-tw": "正在確認狀態", es: "Comprobando estado" },
  "ui.facility.068": { ja: "スカウト券 ", "zh-cn": "招募券 ", "zh-tw": "招募券 ", es: "Boleto de reclutamiento " },
  "ui.facility.069": { ja: "   ·   時間加速器 ", "zh-cn": "   ·   时间加速器 ", "zh-tw": "   ·   時間加速器 ", es: "   ·   Acelerador temporal " },
  "ui.facility.070": { ja: "   ·   本部 Lv.", "zh-cn": "   ·   总部 Lv.", "zh-tw": "   ·   總部 Lv.", es: "   ·   Cuartel general Nv." },
  "ui.facility.071": {
    ja: "新しい隊員を探索できます。",
    "zh-cn": "可以搜寻新队员。",
    "zh-tw": "可以搜尋新隊員。",
    es: "Puedes buscar a un nuevo miembro."
  },
  "ui.facility.072": { ja: "スカウト派遣", "zh-cn": "派遣招募", "zh-tw": "派遣招募", es: "Enviar reclutas" },
  "ui.facility.073": {
    ja: "ロック\nスカウト本部 Lv.",
    "zh-cn": "未解锁\n招募总部 Lv.",
    "zh-tw": "未解鎖\n招募總部 Lv.",
    es: "Bloqueado\nCuartel de reclutamiento Nv."
  },
  "ui.facility.074": { ja: " 必要", "zh-cn": " 需要", "zh-tw": " 需要", es: " requerido" },
  "ui.facility.075": { ja: "ロック中", "zh-cn": "已锁定", "zh-tw": "已鎖定", es: "Bloqueado" },
  "ui.facility.076": {
    ja: "探索完了\n新しい隊員を確認してください。",
    "zh-cn": "探索完成\n请确认新队员。",
    "zh-tw": "探索完成\n請確認新隊員。",
    es: "Exploración completada\nComprueba los nuevos miembros."
  },
  "ui.facility.077": { ja: "スカウト完了", "zh-cn": "招募完成", "zh-tw": "招募完成", es: "Reclutamiento completado" },
  "ui.facility.078": { ja: "隊員を探索中です。", "zh-cn": "正在搜寻队员。", "zh-tw": "正在搜尋隊員。", es: "Buscando a un miembro." },
  "ui.facility.079": { ja: "探索進行中", "zh-cn": "探索进行中", "zh-tw": "探索進行中", es: "Exploración en curso" },
  "ui.facility.080": {
    ja: "時間加速器使用 · 所持 ",
    "zh-cn": "使用时间加速器 · 持有 ",
    "zh-tw": "使用時間加速器 · 持有 ",
    es: "Usar acelerador temporal · En posesión "
  },
  "ui.facility.081": { ja: "施設データがありません。", "zh-cn": "没有设施数据。", "zh-tw": "沒有設施數據。", es: "No hay datos de instalaciones." },
  "ui.facility.082": { ja: "マス · ", "zh-cn": "格 · ", "zh-tw": "格 · ", es: "Casilla · " },
  "ui.facility.083": { ja: "から選好加重適用", "zh-cn": "起应用偏好权重", "zh-tw": "起套用偏好權重", es: "Aplicar ponderación de preferencia desde" },
  "ui.facility.084": { ja: "相対加重 +", "zh-cn": "相对权重 +", "zh-tw": "相對權重 +", es: "Ponderación relativa +" },
  "ui.facility.085": { ja: " · 実効 ", "zh-cn": " · 实效 ", "zh-tw": " · 實效 ", es: " · Efectivo " },
  "ui.facility.086": {
    ja: "成長選好 · Lv.",
    "zh-cn": "成长偏好 · Lv.",
    "zh-tw": "成長偏好 · Lv.",
    es: "Preferencia de crecimiento · Nv."
  },
  "ui.facility.087": { ja: " 解放", "zh-cn": " 解锁", "zh-tw": " 解鎖", es: " Desbloqueado" },
  "ui.facility.088": {
    ja: "成長選好 · ",
    "zh-cn": "成长偏好 · ",
    "zh-tw": "成長偏好 · ",
    es: "Preferencia de crecimiento · "
  },
  "ui.facility.089": {
    ja: "スカウト本部 Lv.",
    "zh-cn": "招募总部 Lv.",
    "zh-tw": "招募總部 Lv.",
    es: "Cuartel de reclutamiento Nv."
  },
  "ui.facility.090": { ja: "\"\n潜在 \"", "zh-cn": "\"\n潜力 \"", "zh-tw": "\"\n潛力 \"", es: "\"\nPotencial \"" },
  "ui.facility.091": { ja: " · ", "zh-cn": " · ", "zh-tw": " · ", es: " · " },
  "ui.facility.092": {
    ja: "\"\n成長選好 \"",
    "zh-cn": "\"\n成长偏好 \"",
    "zh-tw": "\"\n成長偏好 \"",
    es: "\"\nPreferencia de crecimiento \""
  },
  "ui.facility.093": { ja: "\n治療所 Lv.", "zh-cn": "\n诊所 Lv.", "zh-tw": "\n診所 Lv.", es: "\nClínica Nv." },
  "ui.facility.094": { ja: "\"\n財貨 \"", "zh-cn": "\"\n货币 \"", "zh-tw": "\"\n貨幣 \"", es: "\"\nRecursos \"" },
  "ui.facility.095": { ja: " · 鉱石下級 ", "zh-cn": " · 矿石下级 ", "zh-tw": " · 礦石下級 ", es: " · Mineral inferior " },
  "ui.facility.096": { ja: " · 上級 ", "zh-cn": " · 上级 ", "zh-tw": " · 上級 ", es: " · Superior " },
  "ui.facility.097": { ja: "\"\n希少 \"", "zh-cn": "\"\n稀有 \"", "zh-tw": "\"\n稀有 \"", es: "\"\nRaro \"" },
  "ui.facility.098": { ja: " · スカウト券 ", "zh-cn": " · 招募券 ", "zh-tw": " · 招募券 ", es: " · Boleto de reclutamiento " },
  "ui.facility.099": { ja: " · 時間加速器 ", "zh-cn": " · 时间加速器 ", "zh-tw": " · 時間加速器 ", es: " · Acelerador temporal " },
  "ui.facility.100": { ja: " · 印章 ", "zh-cn": " · 印章 ", "zh-tw": " · 印章 ", es: " · Sello " },
  "ui.facility.101": { ja: " · 超越コア ", "zh-cn": " · 超越核心 ", "zh-tw": " · 超越核心 ", es: " · Núcleo trascendental " },
  "ui.facility.102": { ja: "\n時間加速器 ", "zh-cn": "\n时间加速器 ", "zh-tw": "\n時間加速器 ", es: "\nAcelerador temporal " },
  "ui.facility.103": {
    ja: "個を消費して即時完了",
    "zh-cn": "个以立即完成",
    "zh-tw": "個以立即完成",
    es: " consumido para completar al instante"
  },
  "ui.facility.104": { ja: " 短縮", "zh-cn": " 缩短", "zh-tw": " 縮短", es: " reducido" },
  "ui.facility.105": { ja: "対象キャラクターなし", "zh-cn": "无目标角色", "zh-tw": "無目標角色", es: "Sin personaje objetivo" },
  "ui.facility.106": { ja: "対象: ", "zh-cn": "对象: ", "zh-tw": "對象: ", es: "Objetivo: " },
  "ui.facility.107": { ja: "  昇格 ", "zh-cn": "  晋级 ", "zh-tw": "  晉級 ", es: "  Ascenso " },
  "ui.facility.108": { ja: "  潜在 ", "zh-cn": "  潜力 ", "zh-tw": "  潛力 ", es: "  Potencial " },
  "ui.facility.109": { ja: "  負傷 ", "zh-cn": "  负伤 ", "zh-tw": "  負傷 ", es: "  Herida " },
  "ui.facility.110": {
    ja: "進行中の作業がありません。",
    "zh-cn": "没有进行中的任务。",
    "zh-tw": "沒有進行中的任務。",
    es: "No hay tareas en curso."
  },
  "ui.facility.111": { ja: "昇格 ", "zh-cn": "晋级 ", "zh-tw": "晉級 ", es: "Ascenso " },
  "ui.facility.112": {
    ja: "中 · 即時完了 · 所持 ",
    "zh-cn": "中 · 即时完成 · 持有 ",
    "zh-tw": "中 · 即時完成 · 持有 ",
    es: " en curso · Completar al instante · En posesión "
  },
  "ui.facility.113": {
    ja: "完了した作業を受け取ることができます。",
    "zh-cn": "可以领取已完成的任务。",
    "zh-tw": "可以領取已完成的任務。",
    es: "Puedes reclamar las tareas completadas."
  },
  "ui.facility.114": {
    ja: "サーバー保存データと同期完了",
    "zh-cn": "已与服务器保存数据同步",
    "zh-tw": "已與伺服器儲存數據同步",
    es: "Sincronización con los datos guardados en el servidor completada"
  },
  "ui.facility.clinic.available": { ja: "治療可能", "zh-cn": "可治疗", "zh-tw": "可治療", es: "Tratamiento disponible" },
  "ui.facility.clinic.benefit_heal": {
    ja: "重傷治療時間 %s → %s",
    "zh-cn": "重伤治疗时间 %s → %s",
    "zh-tw": "重傷治療時間 %s → %s",
    es: "Tiempo de tratamiento de heridas graves %s → %s"
  },
  "ui.facility.clinic.benefit_hint": { ja: "アップグレード効果", "zh-cn": "升级效果", "zh-tw": "升級效果", es: "Efectos de mejora" },
  "ui.facility.clinic.benefit_instant": {
    ja: "即時完了割引 %s%% → %s%%",
    "zh-cn": "即时完成折扣 %s%% → %s%%",
    "zh-tw": "即時完成折扣 %s%% → %s%%",
    es: "Descuento por completar al instante %s%% → %s%%"
  },
  "ui.facility.clinic.benefit_none": { ja: "なし", "zh-cn": "无", "zh-tw": "無", es: "Ninguno" },
  "ui.facility.clinic.benefit_potential": {
    ja: "潜在能力 %s以上確率 %s%% → %s%%",
    "zh-cn": "潜力 %s以上概率 %s%% → %s%%",
    "zh-tw": "潛力 %s以上機率 %s%% → %s%%",
    es: "Probabilidad de potencial %s o superior %s%% → %s%%"
  },
  "ui.facility.clinic.benefit_preference": {
    ja: "成長選好ボーナス %s → %s",
    "zh-cn": "成长偏好加成 %s → %s",
    "zh-tw": "成長偏好加成 %s → %s",
    es: "Bonificación de preferencia de crecimiento %s → %s"
  },
  "ui.facility.clinic.benefit_slots": {
    ja: "スカウトスロット %s → %s",
    "zh-cn": "招募栏位 %s → %s",
    "zh-tw": "招募欄位 %s → %s",
    es: "Ranuras de reclutamiento %s → %s"
  },
  "ui.facility.clinic.benefit_time": {
    ja: "スカウト時間 %s → %s",
    "zh-cn": "招募时间 %s → %s",
    "zh-tw": "招募時間 %s → %s",
    es: "Tiempo de reclutamiento %s → %s"
  },
  "ui.facility.clinic.cancel": { ja: "キャンセル", "zh-cn": "取消", "zh-tw": "取消", es: "Cancelar" },
  "ui.facility.clinic.cancel_heal": { ja: "治療キャンセル", "zh-cn": "取消治疗", "zh-tw": "取消治療", es: "Cancelar tratamiento" },
  "ui.facility.clinic.cancel_hint": {
    ja: "進行中の治療をキャンセルしますか？",
    "zh-cn": "确定要取消正在进行的治疗吗？",
    "zh-tw": "確定要取消正在進行的治療嗎？",
    es: "¿Deseas cancelar el tratamiento en curso?"
  },
  "ui.facility.clinic.claim": { ja: "受け取る", "zh-cn": "领取", "zh-tw": "領取", es: "Reclamar" },
  "ui.facility.clinic.confirm": { ja: "確認", "zh-cn": "确认", "zh-tw": "確認", es: "Confirmar" },
  "ui.facility.clinic.cost_hint": { ja: "必要費用", "zh-cn": "所需费用", "zh-tw": "所需費用", es: "Coste requerido" },
  "ui.facility.clinic.empty": { ja: "空きベッド", "zh-cn": "空病床", "zh-tw": "空病床", es: "Cama vacía" },
  "ui.facility.clinic.free_summary": {
    ja: "登録無料 · %s",
    "zh-cn": "免费登记 · %s",
    "zh-tw": "免費登記 · %s",
    es: "Registro gratuito · %s"
  },
  "ui.facility.clinic.healing": { ja: "治療中", "zh-cn": "治疗中", "zh-tw": "治療中", es: "En tratamiento" },
  "ui.facility.clinic.info": {
    ja: "重傷隊員を無料で登録します。基本治療2時間 · メルで即時完了",
    "zh-cn": "免费登记重伤队员。基础治疗时间2小时 · 使用金币可即时完成",
    "zh-tw": "免費登記重傷隊員。基礎治療時間2小時 · 使用楓幣可即時完成",
    es: "Registra gratis a un miembro con heridas graves. Duración base: 2 horas. Completa al instante con Meso."
  },
  "ui.facility.clinic.instant": { ja: "即時完了", "zh-cn": "即时完成", "zh-tw": "即時完成", es: "Completar ahora" },
  "ui.facility.clinic.instant_details": {
    ja: "今すぐ治療を完了します。\n費用: %s メル\n所持: %s メル",
    "zh-cn": "立即完成治疗。\n费用: %s 金币\n持有: %s 金币",
    "zh-tw": "立即完成治療。\n費用: %s 楓幣\n持有: %s 楓幣",
    es: "Completar tratamiento ahora.\nCoste: %s Meso\nEn posesión: %s Meso"
  },
  "ui.facility.clinic.instant_reload": {
    ja: "治療情報をもう一度読み込んでください。",
    "zh-cn": "请重新加载治疗信息。",
    "zh-tw": "請重新載入治療資訊。",
    es: "Vuelve a cargar la información del tratamiento."
  },
  "ui.facility.clinic.instant_title": {
    ja: "治療の即時完了",
    "zh-cn": "立即完成治疗",
    "zh-tw": "立即完成治療",
    es: "Completar tratamiento ahora"
  },
  "ui.facility.clinic.max": {
    ja: "最大レベルです。",
    "zh-cn": "已达到最高等级。",
    "zh-tw": "已達到最高等級。",
    es: "Nivel máximo alcanzado."
  },
  "ui.facility.clinic.natural_recovery": { ja: "自然回復中", "zh-cn": "自然恢复中", "zh-tw": "自然恢復中", es: "Recuperación natural" },
  "ui.facility.clinic.ready": { ja: "治療完了", "zh-cn": "治疗完成", "zh-tw": "治療完成", es: "Tratamiento completado" },
  "ui.facility.clinic.scout": { ja: "スカウト本部", "zh-cn": "招募总部", "zh-tw": "招募總部", es: "Cuartel de reclutamiento" },
  "ui.facility.clinic.select": {
    ja: "治療する隊員を選択",
    "zh-cn": "选择要治疗的队员",
    "zh-tw": "選擇要治療的隊員",
    es: "Selecciona un miembro para tratar"
  },
  "ui.facility.clinic.slot": { ja: "治療スロット", "zh-cn": "治疗病床", "zh-tw": "治療病床", es: "Cama de tratamiento" },
  "ui.facility.clinic.title": { ja: "治療所", "zh-cn": "诊所", "zh-tw": "診所", es: "Clínica" },
  "ui.facility.clinic.unavailable": { ja: "治療不可", "zh-cn": "不可治疗", "zh-tw": "不可治療", es: "Tratamiento no disponible" },
  "ui.facility.clinic.upgrade": { ja: "アップグレード", "zh-cn": "升级", "zh-tw": "升級", es: "Mejorar" },
  "ui.facility.expedition_level.label": {
    ja: "必要遠征隊レベル",
    "zh-cn": "所需远征队等级",
    "zh-tw": "所需遠征隊等級",
    es: "Nivel de expedición requerido"
  },
  "ui.facility.expedition_level.low": {
    ja: "遠征隊レベルが不足しています。",
    "zh-cn": "远征队等级不足。",
    "zh-tw": "遠征隊等級不足。",
    es: "El nivel de la expedición es demasiado bajo."
  },
  "ui.facility.points.label": { ja: "施設ポイント", "zh-cn": "设施点数", "zh-tw": "設施點數", es: "Puntos de instalación" },
  "ui.facility.points.low": {
    ja: "施設ポイントが不足しています。",
    "zh-cn": "设施点数不足。",
    "zh-tw": "設施點數不足。",
    es: "No hay suficientes puntos de instalación."
  },
  "ui.facility.progress.applied": {
    ja: "新しい施設レベルが適用されました。",
    "zh-cn": "新设施等级已应用。",
    "zh-tw": "新設施等級已套用。",
    es: "Se ha aplicado el nuevo nivel de la instalación."
  },
  "ui.facility.progress.clinic_duration": {
    ja: "重傷治療時間  %s時間 → %s時間",
    "zh-cn": "重伤治疗时间  %s小时 → %s小时",
    "zh-tw": "重傷治療時間  %s小時 → %s小時",
    es: "Tiempo de tratamiento de heridas graves  %s h → %s h"
  },
  "ui.facility.progress.scout_duration": {
    ja: "スカウト所要時間  %s時間 → %s時間",
    "zh-cn": "招募所需时间  %s小时 → %s小时",
    "zh-tw": "招募所需時間  %s小時 → %s小時",
    es: "Tiempo de reclutamiento  %s h → %s h"
  },
  "ui.facility.progress.scout_slots": {
    ja: "スカウトスロット  %s枠 → %s枠",
    "zh-cn": "招募栏位  %s个 → %s个",
    "zh-tw": "招募欄位  %s個 → %s個",
    es: "Ranuras de reclutamiento  %s → %s"
  },
  "ui.facility.scout_avatar_failed": {
    ja: "外見を読み込めませんでした。",
    "zh-cn": "未能加载外观。",
    "zh-tw": "未能載入外觀。",
    es: "Error al cargar la apariencia."
  },
  "ui.facility.scout_revealing": {
    ja: "新しい隊員を迎えています…",
    "zh-cn": "正在迎接新队员…",
    "zh-tw": "正在迎接新隊員…",
    es: "Dando la bienvenida al nuevo miembro…"
  },
  "ui.facility.scout.duration": { ja: "%s時間", "zh-cn": "%s小时", "zh-tw": "%s小時", es: "%sh" }
};

fs.writeFileSync("tools/msw/translations/batches/trans_b3.json", JSON.stringify(trans3, null, 2), "utf8");

let allErrors = [];
for (const r of b3) {
  const t = trans3[r.Key];
  if (!t) {
    allErrors.push(`MISSING_KEY:${r.Key}`);
    continue;
  }
  const row = { ...r, ...t };
  const errs = validateRow(row);
  if (errs.length > 0) allErrors.push(...errs);
}
console.log("Batch 3 count:", Object.keys(trans3).length, "Expected:", b3.length, "Errors:", allErrors);

"use strict";

const part2 = {
  "ui.asset.185": {
    "ja": "優先方針の変更",
    "zh-cn": "更改偏好方针",
    "zh-tw": "更改偏好方針",
    "es": "Cambiar pauta de preferencia"
  },
  "ui.asset.186": {
    "ja": "治療所の強化",
    "zh-cn": "强化治疗所",
    "zh-tw": "強化治療所",
    "es": "Mejorar clínica"
  },
  "ui.asset.187": {
    "ja": "読み込み中...",
    "zh-cn": "加载中...",
    "zh-tw": "載入中...",
    "es": "Cargando..."
  },
  "ui.asset.188": {
    "ja": "施設と所持財貨",
    "zh-cn": "设施与持有货币",
    "zh-tw": "設施與持有貨幣",
    "es": "Instalaciones y recursos en posesión"
  },
  "ui.asset.189": {
    "ja": "昇格6時間短縮",
    "zh-cn": "晋级缩短6小时",
    "zh-tw": "晉級縮短6小時",
    "es": "Ascenso reducido en 6 horas"
  },
  "ui.asset.190": {
    "ja": "スカウト本部の強化",
    "zh-cn": "强化招募总部",
    "zh-tw": "強化招募總部",
    "es": "Mejorar cuartel general de reclutamiento"
  },
  "ui.asset.191": {
    "ja": "教官の配置",
    "zh-cn": "指派教官",
    "zh-tw": "指派教官",
    "es": "Asignar instructor"
  },
  "ui.asset.192": {
    "ja": "作業キャンセル",
    "zh-cn": "取消作业",
    "zh-tw": "取消作業",
    "es": "Cancelar tarea"
  },
  "ui.asset.193": {
    "ja": "完了受取",
    "zh-cn": "领取完成奖励",
    "zh-tw": "領取完成獎勵",
    "es": "Reclamar completado"
  },
  "ui.asset.194": {
    "ja": "作業 · 教官",
    "zh-cn": "作业 · 教官",
    "zh-tw": "作業 · 教官",
    "es": "Tarea · Instructor"
  },
  "ui.asset.196": {
    "ja": "放出する",
    "zh-cn": "放逐",
    "zh-tw": "放出",
    "es": "Liberar"
  },
  "ui.asset.197": {
    "ja": "引退する",
    "zh-cn": "退役",
    "zh-tw": "退休",
    "es": "Retirarse"
  },
  "ui.asset.199": {
    "ja": "次のキャラクター",
    "zh-cn": "下一个角色",
    "zh-tw": "下一個角色",
    "es": "Siguiente personaje"
  },
  "ui.asset.200": {
    "ja": "対象: 読み込み中...",
    "zh-cn": "目标: 加载中...",
    "zh-tw": "目標: 載入中...",
    "es": "Objetivo: Cargando..."
  },
  "ui.asset.201": {
    "ja": "教官の解除",
    "zh-cn": "卸任教官",
    "zh-tw": "卸任教官",
    "es": "Quitar instructor"
  },
  "ui.asset.203": {
    "ja": "キャラクター放出の確認",
    "zh-cn": "确认放逐角色",
    "zh-tw": "確認放出角色",
    "es": "Confirmar liberación de personaje"
  },
  "ui.asset.204": {
    "ja": "サーバーデータと同期中...",
    "zh-cn": "正在与服务器数据同步...",
    "zh-tw": "正在與伺服器資料同步...",
    "es": "Sincronizando con los datos del servidor..."
  },
  "ui.asset.206": {
    "ja": "即時完了券を使用",
    "zh-cn": "使用即时完成券",
    "zh-tw": "使用即時完成券",
    "es": "Usar boleto de compleción inmediata"
  },
  "ui.asset.207": {
    "ja": "スロット情報を読み込み中...",
    "zh-cn": "正在加载槽位信息...",
    "zh-tw": "正在載入欄位資訊...",
    "es": "Cargando información de ranuras..."
  },
  "ui.asset.208": {
    "ja": "スカウトスロット1",
    "zh-cn": "招募槽位1",
    "zh-tw": "招募欄位1",
    "es": "Ranura de reclutamiento 1"
  },
  "ui.asset.209": {
    "ja": "スカウトスロット2",
    "zh-cn": "招募槽位2",
    "zh-tw": "招募欄位2",
    "es": "Ranura de reclutamiento 2"
  },
  "ui.asset.210": {
    "ja": "スカウトスロット3",
    "zh-cn": "招募槽位3",
    "zh-tw": "招募欄位3",
    "es": "Ranura de reclutamiento 3"
  },
  "ui.asset.211": {
    "ja": "スカウト本部 · 隊員探索",
    "zh-cn": "招募总部 · 队员搜寻",
    "zh-tw": "招募總部 · 隊員搜尋",
    "es": "Cuartel general de reclutamiento · Búsqueda de miembros"
  },
  "ui.asset.212": {
    "ja": "スカウト券 0 · 即時完了券 0",
    "zh-cn": "招募券 0 · 即时完成券 0",
    "zh-tw": "招募券 0 · 即時完成券 0",
    "es": "Boleto de reclutamiento 0 · Boleto de compleción inmediata 0"
  },
  "ui.asset.213": {
    "ja": "遠征隊に合流",
    "zh-cn": "加入远征队",
    "zh-tw": "加入遠征隊",
    "es": "Unirse a la expedición"
  },
  "ui.asset.214": {
    "ja": "新しい隊員情報を公開します。",
    "zh-cn": "公开新队员信息。",
    "zh-tw": "公開新隊員資訊。",
    "es": "Se revela la información del nuevo miembro."
  },
  "ui.asset.215": {
    "ja": "新たな隊員をスカウト！",
    "zh-cn": "招募新队员！",
    "zh-tw": "招募新隊員！",
    "es": "¡Reclutando nuevo miembro!"
  },
  "ui.asset.216": {
    "ja": "治療所",
    "zh-cn": "治疗所",
    "zh-tw": "治療所",
    "es": "Clínica"
  },
  "ui.asset.219": {
    "ja": "連盟チャットと告知を確認し、戦闘力に影響しない連盟シンボルを飾ります。",
    "zh-cn": "查看联盟聊天与公告，装饰不影响战斗力的联盟象征。",
    "zh-tw": "查看聯盟聊天與公告，裝飾不影響戰鬥力的聯盟象徵。",
    "es": "Revisa el chat y anuncios de la alianza y decora el emblema sin afectar las estadísticas de combate."
  },
  "ui.asset.220": {
    "ja": "最近の会話を読み込み中です。",
    "zh-cn": "正在加载最近的对话。",
    "zh-tw": "正在載入最近的對話。",
    "es": "Cargando conversaciones recientes."
  },
  "ui.asset.221": {
    "ja": "更新",
    "zh-cn": "刷新",
    "zh-tw": "重新整理",
    "es": "Actualizar"
  },
  "ui.asset.222": {
    "ja": "送信",
    "zh-cn": "发送",
    "zh-tw": "發送",
    "es": "Enviar"
  },
  "ui.asset.223": {
    "ja": "告知として登録",
    "zh-cn": "登记为公告",
    "zh-tw": "登記為公告",
    "es": "Registrar como anuncio"
  },
  "ui.asset.224": {
    "ja": "連盟チャット",
    "zh-cn": "联盟聊天",
    "zh-tw": "聯盟聊天",
    "es": "Chat de alianza"
  },
  "ui.asset.225": {
    "ja": "紋章 · カシの木",
    "zh-cn": "纹章 · 橡树",
    "zh-tw": "紋章 · 橡樹",
    "es": "Blasón · Roble"
  },
  "ui.asset.226": {
    "ja": "ホール · 書庫",
    "zh-cn": "大厅 · 书库",
    "zh-tw": "大廳 · 書庫",
    "es": "Salón · Biblioteca"
  },
  "ui.asset.227": {
    "ja": "記念碑 · 連隊",
    "zh-cn": "纪念碑 · 军团",
    "zh-tw": "紀念碑 · 軍團",
    "es": "Monumento · Regimiento"
  },
  "ui.asset.228": {
    "ja": "連盟シンボルを読み込み中です。",
    "zh-cn": "正在加载联盟象征。",
    "zh-tw": "正在載入聯盟象徵。",
    "es": "Cargando emblema de la alianza."
  },
  "ui.asset.229": {
    "ja": "戦利品 · ボスハンター",
    "zh-cn": "战利品 · 首领猎人",
    "zh-tw": "戰利品 · 首領獵人",
    "es": "Botín · Cazador de jefes"
  },
  "ui.asset.230": {
    "ja": "告知なし",
    "zh-cn": "无公告",
    "zh-tw": "無公告",
    "es": "Sin anuncios"
  },
  "ui.asset.231": {
    "ja": "現況更新",
    "zh-cn": "更新现状",
    "zh-tw": "更新現狀",
    "es": "Actualizar estado"
  },
  "ui.asset.232": {
    "ja": "連盟出席",
    "zh-cn": "联盟签到",
    "zh-tw": "聯盟簽到",
    "es": "Asistencia de la alianza"
  },
  "ui.asset.233": {
    "ja": "連盟の創設 · 加入 · 貢献 · 共同目標を管理します。サーバーで確定した情報のみ表示されます。",
    "zh-cn": "管理联盟创建、加入、贡献与共同目标。仅显示服务器确认的信息。",
    "zh-tw": "管理聯盟創立、加入、貢獻與共同目標。僅顯示伺服器確認的資訊。",
    "es": "Administra la creación, ingreso, contribución y objetivos comunes de la alianza. Solo se muestra la información confirmada por el servidor."
  },
  "ui.asset.234": {
    "ja": "連盟創設",
    "zh-cn": "创建联盟",
    "zh-tw": "創立聯盟",
    "es": "Crear alianza"
  },
  "ui.asset.235": {
    "ja": "貢献度寄付",
    "zh-cn": "捐献贡献度",
    "zh-tw": "捐獻貢獻度",
    "es": "Donar contribución"
  },
  "ui.asset.236": {
    "ja": "連盟加入",
    "zh-cn": "加入联盟",
    "zh-tw": "加入聯盟",
    "es": "Unirse a la alianza"
  },
  "ui.asset.237": {
    "ja": "連盟脱退",
    "zh-cn": "退出联盟",
    "zh-tw": "退出聯盟",
    "es": "Abandonar alianza"
  },
  "ui.asset.238": {
    "ja": "ミッション完了",
    "zh-cn": "任务完成",
    "zh-tw": "任務完成",
    "es": "Misión completada"
  },
  "ui.asset.239": {
    "ja": "連盟本部",
    "zh-cn": "联盟总部",
    "zh-tw": "聯盟總部",
    "es": "Cuartel general de la alianza"
  },
  "ui.asset.240": {
    "ja": "対抗戦報酬",
    "zh-cn": "对战奖励",
    "zh-tw": "對戰獎勵",
    "es": "Recompensas de competición"
  },
  "ui.asset.244": {
    "ja": "シーズン登録 · 順位 · 報酬を確認します。正式シーズン前は準備状態として案内されます。",
    "zh-cn": "确认赛季登记、排名与奖励。正式赛季前将提示为准备状态。",
    "zh-tw": "確認賽季登記、排名與獎勵。正式賽季前將提示為準備狀態。",
    "es": "Consulta el registro de temporada, clasificaciones y recompensas. Antes de la temporada oficial se muestra como estado de preparación."
  },
  "ui.asset.245": {
    "ja": "大会現況",
    "zh-cn": "赛事现状",
    "zh-tw": "賽事現狀",
    "es": "Estado de la competición"
  },
  "ui.asset.246": {
    "ja": "選択リーグ登録",
    "zh-cn": "登记所选联赛",
    "zh-tw": "登記所選聯賽",
    "es": "Registrar en liga seleccionada"
  },
  "ui.asset.255": {
    "ja": "チャンピオンシップ",
    "zh-cn": "冠军赛",
    "zh-tw": "冠軍賽",
    "es": "Campeonato"
  },
  "ui.asset.257": {
    "ja": "施設ショートカット",
    "zh-cn": "设施快捷入口",
    "zh-tw": "設施捷徑",
    "es": "Acceso rápido a instalaciones"
  },
  "ui.asset.258": {
    "ja": "探検記録",
    "zh-cn": "探险记录",
    "zh-tw": "探險記錄",
    "es": "Registros de exploración"
  },
  "ui.asset.260": {
    "ja": "整備する",
    "zh-cn": "休整",
    "zh-tw": "整備",
    "es": "Mantenimiento"
  },
  "ui.asset.261": {
    "ja": "探検する",
    "zh-cn": "前往探险",
    "zh-tw": "前往探險",
    "es": "Explorar"
  },
  "ui.asset.262": {
    "ja": "治療所",
    "zh-cn": "治疗所",
    "zh-tw": "治療所",
    "es": "Clínica"
  },
  "ui.asset.268": {
    "ja": "商店",
    "zh-cn": "商店",
    "zh-tw": "商店",
    "es": "Tienda"
  },
  "ui.asset.269": {
    "ja": "移籍市場",
    "zh-cn": "转会市场",
    "zh-tw": "轉會市場",
    "es": "Mercado de transferencias"
  },
  "ui.asset.274": {
    "ja": "次の記録",
    "zh-cn": "下一条记录",
    "zh-tw": "下一筆記錄",
    "es": "Siguiente registro"
  },
  "ui.asset.275": {
    "ja": "前の記録",
    "zh-cn": "上一条记录",
    "zh-tw": "上一筆記錄",
    "es": "Registro anterior"
  },
  "ui.asset.283": {
    "ja": "運営準備完了",
    "zh-cn": "运营准备就绪",
    "zh-tw": "營運準備就緒",
    "es": "Operaciones listas"
  },
  "ui.asset.291": {
    "ja": "小隊が資源の位置へ移動します。",
    "zh-cn": "小队正在前往资源位置。",
    "zh-tw": "小隊正在前往資源位置。",
    "es": "El escuadrón se desplaza a la posición de recursos."
  },
  "ui.asset.293": {
    "ja": ">",
    "zh-cn": ">",
    "zh-tw": ">",
    "es": ">"
  },
  "ui.asset.296": {
    "ja": "MAX",
    "zh-cn": "MAX",
    "zh-tw": "MAX",
    "es": "MÁX"
  },
  "ui.asset.298": {
    "ja": "封印の箱",
    "zh-cn": "封印宝箱",
    "zh-tw": "封印寶箱",
    "es": "Cofre sellado"
  },
  "ui.asset.299": {
    "ja": "資源地帯の探索",
    "zh-cn": "探索资源地带",
    "zh-tw": "探索資源地帶",
    "es": "Exploración de zona de recursos"
  },
  "ui.asset.300": {
    "ja": "罠を感知！偵察隊員が解除を開始します。",
    "zh-cn": "侦测到陷阱！侦察队员开始拆除。",
    "zh-tw": "偵測到陷阱！偵察隊員開始解除。",
    "es": "¡Trampa detectada! El explorador comienza a desactivarla."
  },
  "ui.asset.301": {
    "ja": "戦闘開始",
    "zh-cn": "开始战斗",
    "zh-tw": "開始戰鬥",
    "es": "Iniciar combate"
  },
  "ui.asset.302": {
    "ja": "同じノードに到着しました。行動を選択してください。",
    "zh-cn": "已到达相同节点。请选择行动。",
    "zh-tw": "已到達相同節點。請選擇行動。",
    "es": "Llegada al mismo nodo. Elige una acción."
  },
  "ui.asset.303": {
    "ja": "協力する",
    "zh-cn": "合作",
    "zh-tw": "合作",
    "es": "Cooperar"
  },
  "ui.asset.304": {
    "ja": "後退する",
    "zh-cn": "撤退",
    "zh-tw": "撤退",
    "es": "Retirarse"
  },
  "ui.asset.305": {
    "ja": "他の探検小隊と遭遇",
    "zh-cn": "与其他探险小队相遇",
    "zh-tw": "與其他探險小隊遭遇",
    "es": "Encuentro con otro escuadrón de exploración"
  },
  "ui.asset.306": {
    "ja": "記憶を確認して継続",
    "zh-cn": "查看记忆并继续",
    "zh-tw": "查看記憶並繼續",
    "es": "Confirmar memoria y continuar"
  },
  "ui.asset.307": {
    "ja": "古いルーンが輝き、森の記憶を見せます。",
    "zh-cn": "古老的符文发光，展现森林的记忆。",
    "zh-tw": "古老的符文發光，展現森林的記憶。",
    "es": "La runa antigua brilla y revela los recuerdos del bosque."
  },
  "ui.asset.308": {
    "ja": "森のルーン祭壇",
    "zh-cn": "森林符文祭坛",
    "zh-tw": "森林符文祭壇",
    "es": "Altar rúnico del bosque"
  },
  "ui.asset.310": {
    "ja": "黄色  味方小隊\n空色  他プレイヤー小隊\n赤色  生成小隊\n緑の線  移動可能ルート\n橙の線  感知した危険ルート\n青色  確認済みノード",
    "zh-cn": "黄色  我方小队\n浅蓝  其他玩家小队\n红色  生成小队\n绿色连线  可移动路径\n橙色连线  感知到的危险路径\n蓝色  已确认节点",
    "zh-tw": "黃色  我方小隊\n淺藍  其他玩家小隊\n紅色  生成小隊\n綠色連線  可移動路徑\n橙色連線  感知到的危險路徑\n藍色  已確認節點",
    "es": "Amarillo  Mi escuadrón\nCeleste  Escuadrón de otro usuario\nRojo  Escuadrón generado\nLínea verde  Ruta disponible\nLínea naranja  Ruta de peligro detectada\nAzul  Nodo confirmado"
  },
  "ui.asset.311": {
    "ja": "競争小隊の準備中",
    "zh-cn": "竞争小队准备中",
    "zh-tw": "競爭小隊準備中",
    "es": "Preparando escuadrón rival"
  },
  "ui.asset.312": {
    "ja": "探検状態",
    "zh-cn": "探险状态",
    "zh-tw": "探險狀態",
    "es": "Estado de exploración"
  },
  "ui.asset.313": {
    "ja": "AI",
    "zh-cn": "AI",
    "zh-tw": "AI",
    "es": "IA"
  },
  "ui.asset.329": {
    "ja": "1 / 1",
    "zh-cn": "1 / 1",
    "zh-tw": "1 / 1",
    "es": "1 / 1"
  },
  "ui.asset.333": {
    "ja": "商品を選択すると最終確認できます。",
    "zh-cn": "选择商品后可进行最终确认。",
    "zh-tw": "選擇商品後可進行最終確認。",
    "es": "Selecciona un producto para la confirmación final."
  },
  "ui.asset.334": {
    "ja": "サーバーの商品情報を待機しています。",
    "zh-cn": "正在等待服务器商品信息。",
    "zh-tw": "正在等待伺服器商品資訊。",
    "es": "Esperando información de productos del servidor."
  },
  "ui.asset.335": {
    "ja": "商品説明",
    "zh-cn": "商品说明",
    "zh-tw": "商品說明",
    "es": "Descripción del producto"
  },
  "ui.asset.336": {
    "ja": "商品名",
    "zh-cn": "商品名称",
    "zh-tw": "商品名稱",
    "es": "Nombre del producto"
  },
  "ui.asset.337": {
    "ja": "キャッシュ 0",
    "zh-cn": "点券 0",
    "zh-tw": "點數 0",
    "es": "Moneda de pago 0"
  },
  "ui.asset.338": {
    "ja": "遠征隊商店",
    "zh-cn": "远征队商店",
    "zh-tw": "遠征隊商店",
    "es": "Tienda de la expedición"
  },
  "ui.asset.340": {
    "ja": "一般スキル候補",
    "zh-cn": "普通技能候选",
    "zh-tw": "普通技能候選",
    "es": "Candidato a habilidad general"
  },
  "ui.asset.341": {
    "ja": "新スキルを選択した後、交換するスロットを選んでください。スロット満席時に新スキルを拒否するとランクに応じて熟練の石を獲得します。",
    "zh-cn": "选择新技能后请选择要替换的槽位。槽位已满时若拒绝新技能，将根据阶级获得熟练之石。",
    "zh-tw": "選擇新技能後請選擇要替換的欄位。欄位已滿時若拒絕新技能，將根據階級獲得熟練之石。",
    "es": "Elige una nueva habilidad y la ranura a reemplazar. Si las ranuras están llenas y rechazas la nueva habilidad, recibirás piedras de maestría según la división."
  },
  "ui.asset.342": {
    "ja": "伝承スキル候補",
    "zh-cn": "传承技能候选",
    "zh-tw": "傳承技能候選",
    "es": "Candidato a habilidad de herencia"
  },
  "ui.asset.343": {
    "ja": "熟練の石を受け取る",
    "zh-cn": "领取熟练之石",
    "zh-tw": "領取熟練之石",
    "es": "Reclamar piedras de maestría"
  },
  "ui.asset.344": {
    "ja": "空き",
    "zh-cn": "空置",
    "zh-tw": "空置",
    "es": "Vacío"
  },
  "ui.asset.345": {
    "ja": "空き",
    "zh-cn": "空置",
    "zh-tw": "空置",
    "es": "Vacío"
  },
  "ui.asset.346": {
    "ja": "空き",
    "zh-cn": "空置",
    "zh-tw": "空置",
    "es": "Vacío"
  },
  "ui.asset.347": {
    "ja": "空き",
    "zh-cn": "空置",
    "zh-tw": "空置",
    "es": "Vacío"
  },
  "ui.asset.348": {
    "ja": "空き",
    "zh-cn": "空置",
    "zh-tw": "空置",
    "es": "Vacío"
  },
  "ui.asset.349": {
    "ja": "サーバー確定前は能力値とスキルが変更されません。",
    "zh-cn": "服务器确认前，属性与技能不会变更。",
    "zh-tw": "伺服器確認前，屬性與技能不會變更。",
    "es": "Los atributos y las habilidades no cambiarán hasta que se confirmen en el servidor."
  },
  "ui.asset.351": {
    "ja": "入札する",
    "zh-cn": "竞拍",
    "zh-tw": "出價競標",
    "es": "Pujar"
  }
};

module.exports = part2;

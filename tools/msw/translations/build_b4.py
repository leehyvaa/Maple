# -*- coding: utf-8 -*-
import json

trans4 = {
  'ui.growthqueue.001': { 'ja': 'レベルアップ結果', 'zh-cn': '升级结果', 'zh-tw': '升級結果', 'es': 'Resultados de subida de nivel' },
  'ui.growthqueue.002': { 'ja': '上昇したステータス', 'zh-cn': '提升的属性', 'zh-tw': '提升的屬性', 'es': 'Atributos aumentados' },
  'ui.growthqueue.003': { 'ja': '確認', 'zh-cn': '确认', 'zh-tw': '確認', 'es': 'Confirmar' },
  'ui.growthqueue.004': {
    'ja': '追加されたステータスはありません。',
    'zh-cn': '没有额外增加的属性。',
    'zh-tw': '沒有額外增加的屬性。',
    'es': 'No hay atributos adicionales.'
  },
  'ui.growthqueue.005': {
    'ja': '続いてスキルを選択できます。',
    'zh-cn': '随后可以选择技能。',
    'zh-tw': '隨後可以選擇技能。',
    'es': 'A continuación puedes seleccionar una habilidad.'
  },
  'ui.growthqueue.006': {
    'ja': '今回のレベルでは能力値の変化はありません。',
    'zh-cn': '本级属性无变化。',
    'zh-tw': '本級屬性無變化。',
    'es': 'No hay cambios de atributos en este nivel.'
  },
  'ui.headquarters.002': { 'ja': '画面が見つかりません。', 'zh-cn': '未找到界面。', 'zh-tw': '未找到介面。', 'es': 'Pantalla no encontrada.' },
  'ui.headquarters.003': { 'ja': '遠征隊運営室', 'zh-cn': '远征队指挥室', 'zh-tw': '遠征隊指揮室', 'es': 'Sala de operaciones de la expedición' },
  'ui.headquarters.004': { 'ja': '連合', 'zh-cn': '联盟', 'zh-tw': '聯盟', 'es': 'Alianza' },
  'ui.headquarters.005': { 'ja': '連合ソーシャルホール', 'zh-cn': '联盟社交大厅', 'zh-tw': '聯盟社交大廳', 'es': 'Sala social de la alianza' },
  'ui.headquarters.006': { 'ja': 'シーズンチャンピオンシップ', 'zh-cn': '赛季锦标赛', 'zh-tw': '賽季錦標賽', 'es': 'Campeonato de la temporada' },
  'ui.headquarters.007': { 'ja': '読み込み中', 'zh-cn': '加载中', 'zh-tw': '載入中', 'es': 'Cargando' },
  'ui.headquarters.008': { 'ja': '確認必要', 'zh-cn': '需要确认', 'zh-tw': '需要確認', 'es': 'Confirmación requerida' },
  'ui.headquarters.009': { 'ja': 'サーバー接続済み', 'zh-cn': '服务器已连接', 'zh-tw': '伺服器已連接', 'es': 'Servidor conectado' },
  'ui.headquarters.010': { 'ja': '閉鎖', 'zh-cn': '已关闭', 'zh-tw': '已關閉', 'es': 'Cerrado' },
  'ui.headquarters.011': { 'ja': 'サーバー確定', 'zh-cn': '服务器已确认', 'zh-tw': '伺服器已確認', 'es': 'Servidor confirmado' },
  'ui.headquarters.012': { 'ja': '表示する内容がありません', 'zh-cn': '暂无内容显示', 'zh-tw': '暫無內容顯示', 'es': 'Nada que mostrar' },
  'ui.headquarters.013': { 'ja': '処理中', 'zh-cn': '处理中', 'zh-tw': '處理中', 'es': 'Procesando' },
  'ui.headquarters.014': {
    'ja': '加入している連合がありません。',
    'zh-cn': '未加入任何联盟。',
    'zh-tw': '未加入任何聯盟。',
    'es': 'No te has unido a ninguna alianza.'
  },
  'ui.headquarters.015': {
    'ja': 'すでに連合に加入しています。',
    'zh-cn': '已加入联盟。',
    'zh-tw': '已加入聯盟。',
    'es': 'Ya eres miembro de una alianza.'
  },
  'ui.headquarters.016': {
    'ja': '連合の定員がいっぱいです。',
    'zh-cn': '联盟人数已满。',
    'zh-tw': '聯盟人數已滿。',
    'es': 'El aforo de la alianza está completo.'
  },
  'ui.headquarters.017': {
    'ja': '今シーズンの参加登録は締め切られました。',
    'zh-cn': '本赛季报名已截止。',
    'zh-tw': '本賽季報名已截止。',
    'es': 'El registro para esta temporada ha cerrado.'
  },
  'ui.headquarters.018': {
    'ja': '完成した一般小隊2個が必要です。',
    'zh-cn': '需要2个编制完整的普通小队。',
    'zh-tw': '需要2個編制完整的普通小隊。',
    'es': 'Se necesitan 2 escuadrones estándar completos.'
  },
  'ui.headquarters.019': {
    'ja': 'リクエストを完了できませんでした。しばらくしてからもう一度お試しください。',
    'zh-cn': '未能完成请求，请稍后重试。',
    'zh-tw': '未能完成請求，請稍後重試。',
    'es': 'No se pudo completar la solicitud. Inténtalo de nuevo más tarde.'
  },
  'ui.headquarters.021': {
    'ja': 'プレイヤーデータが見つかりませんでした。',
    'zh-cn': '未找到玩家数据。',
    'zh-tw': '未找到玩家數據。',
    'es': 'No se encontraron datos del jugador.'
  },
  'ui.headquarters.022': { 'ja': '連合照会', 'zh-cn': '查询联盟', 'zh-tw': '查詢聯盟', 'es': 'Consultar alianza' },
  'ui.headquarters.023': { 'ja': '加入処理', 'zh-cn': '处理加入', 'zh-tw': '處理加入', 'es': 'Procesar ingreso' },
  'ui.headquarters.024': { 'ja': '脱退処理', 'zh-cn': '处理退出', 'zh-tw': '處理退出', 'es': 'Procesar salida' },
  'ui.headquarters.025': { 'ja': '出席処理', 'zh-cn': '处理签到', 'zh-tw': '處理簽到', 'es': 'Procesar asistencia' },
  'ui.headquarters.026': { 'ja': 'ミッション反映', 'zh-cn': '同步任务', 'zh-tw': '同步任務', 'es': 'Actualizar misiones' },
  'ui.headquarters.027': { 'ja': '貢献度ショップ', 'zh-cn': '贡献度商店', 'zh-tw': '貢獻度商店', 'es': 'Tienda de contribución' },
  'ui.headquarters.028': { 'ja': '対抗戦派遣', 'zh-cn': '对抗战派遣', 'zh-tw': '對抗戰派遣', 'es': 'Despacho a la guerra de clanes' },
  'ui.headquarters.029': { 'ja': '個人報酬保存', 'zh-cn': '保存个人奖励', 'zh-tw': '儲存個人獎勵', 'es': 'Guardar recompensas personales' },
  'ui.headquarters.030': { 'ja': '連合ソーシャル照会', 'zh-cn': '查询联盟社交', 'zh-tw': '查詢聯盟社交', 'es': 'Consultar red de la alianza' },
  'ui.headquarters.031': {
    'ja': '送信するメッセージを入力してください。',
    'zh-cn': '请输入要发送的消息。',
    'zh-tw': '請輸入要發送的訊息。',
    'es': 'Introduce el mensaje que deseas enviar.'
  },
  'ui.headquarters.032': { 'ja': 'メッセージ送信', 'zh-cn': '发送消息', 'zh-tw': '發送訊息', 'es': 'Enviar mensaje' },
  'ui.headquarters.033': {
    'ja': 'お知らせの内容を入力してください。',
    'zh-cn': '请输入公告内容。',
    'zh-tw': '請輸入公告內容。',
    'es': 'Introduce el contenido del aviso.'
  },
  'ui.headquarters.034': { 'ja': 'お知らせ登録', 'zh-cn': '发布公告', 'zh-tw': '發布公告', 'es': 'Registrar aviso' },
  'ui.headquarters.035': { 'ja': '連合のシンボル適用', 'zh-cn': '应用联盟标志', 'zh-tw': '套用聯盟標誌', 'es': 'Aplicar emblema de la alianza' },
  'ui.headquarters.036': { 'ja': '基本紋章', 'zh-cn': '基础纹章', 'zh-tw': '基礎紋章', 'es': 'Blasón básico' },
  'ui.headquarters.037': { 'ja': '樫の紋章', 'zh-cn': '橡木纹章', 'zh-tw': '橡木紋章', 'es': 'Blasón de roble' },
  'ui.headquarters.038': { 'ja': '基本ホール', 'zh-cn': '基础大厅', 'zh-tw': '基礎大廳', 'es': 'Sala básica' },
  'ui.headquarters.039': { 'ja': '古文書の書庫', 'zh-cn': '古籍藏书阁', 'zh-tw': '古籍藏書館', 'es': 'Biblioteca de tomos antiguos' },
  'ui.headquarters.040': { 'ja': '戦利品なし', 'zh-cn': '无战利品', 'zh-tw': '無戰利品', 'es': 'Sin botín' },
  'ui.headquarters.041': { 'ja': 'ボスハンターの戦利品', 'zh-cn': '首领猎人战利品', 'zh-tw': '首領獵人戰利品', 'es': 'Botín de cazador de jefes' },
  'ui.headquarters.042': { 'ja': '記念物なし', 'zh-cn': '无纪念物', 'zh-tw': '無紀念物', 'es': 'Sin monumentos' },
  'ui.headquarters.043': { 'ja': '連帯の記念物', 'zh-cn': '团结纪念碑', 'zh-tw': '團結紀念碑', 'es': 'Monumento a la solidaridad' },
  'ui.headquarters.044': { 'ja': '"\n共同ダンジョン "', 'zh-cn': '"\n公共副本 "', 'zh-tw': '"\n公共地下城 "', 'es': '"\nMazmorra compartida "' },
  'ui.headquarters.045': { 'ja': '"  ·  小隊 "', 'zh-cn': '"  ·  小队 "', 'zh-tw': '"  ·  小隊 "', 'es': '"  ·  Escuadrón "' },
  'ui.headquarters.046': { 'ja': '"\n資源 "', 'zh-cn': '"\n资源 "', 'zh-tw': '"\n資源 "', 'es': '"\nRecursos "' },
  'ui.headquarters.047': { 'ja': '" · ボス "', 'zh-cn': '" · 首领 "', 'zh-tw': '" · 首領 "', 'es': '" · Jefe "' },
  'ui.headquarters.048': { 'ja': '" · 探査 "', 'zh-cn': '" · 探查 "', 'zh-tw': '" · 探查 "', 'es': '" · Exploración "' },
  'ui.headquarters.049': { 'ja': '" · 生存 "', 'zh-cn': '" · 生存 "', 'zh-tw': '" · 生存 "', 'es': '" · Supervivencia "' },
  'ui.headquarters.050': { 'ja': '" · 協力 "', 'zh-cn': '" · 合作 "', 'zh-tw': '" · 合作 "', 'es': '" · Cooperación "' },
  'ui.headquarters.051': {
    'ja': '\n個人報酬メル +',
    'zh-cn': '\n个人奖励金币 +',
    'zh-tw': '\n個人獎勵楓幣 +',
    'es': '\nRecompensa personal Meso +'
  },
  'ui.headquarters.052': { 'ja': '"連合 "', 'zh-cn': '"联盟 "', 'zh-tw': '"聯盟 "', 'es': '"Alianza "' },
  'ui.headquarters.053': { 'ja': '"  ·  人数 "', 'zh-cn': '"  ·  人数 "', 'zh-tw': '"  ·  人數 "', 'es': '"  ·  Miembros "' },
  'ui.headquarters.054': { 'ja': '"\nレベル "', 'zh-cn': '"\n等级 "', 'zh-tw': '"\n等級 "', 'es': '"\nNivel "' },
  'ui.headquarters.055': { 'ja': '"  ·  金庫 "', 'zh-cn': '"  ·  金库 "', 'zh-tw': '"  ·  金庫 "', 'es': '"  ·  Caja fuerte "' },
  'ui.headquarters.056': {
    'ja': 'まだ登録された連合の会話がありません。',
    'zh-cn': '暂无已登记的联盟对话。',
    'zh-tw': '暫無已登記的聯盟對話。',
    'es': 'Todavía no hay conversaciones registradas de la alianza.'
  },
  'ui.headquarters.057': { 'ja': '"お知らせ · "', 'zh-cn': '"公告 · "', 'zh-tw': '"公告 · "', 'es': '"Aviso · "' },
  'ui.headquarters.058': {
    'ja': 'お知らせ · 登録された内容がありません。',
    'zh-cn': '公告 · 暂无已发布内容。',
    'zh-tw': '公告 · 暫無已發布內容。',
    'es': 'Aviso · No hay contenido registrado.'
  },
  'ui.headquarters.059': { 'ja': '"紋章 "', 'zh-cn': '"纹章 "', 'zh-tw': '"紋章 "', 'es': '"Blasón "' },
  'ui.headquarters.060': { 'ja': '" · ホール "', 'zh-cn': '" · 大厅 "', 'zh-tw': '" · 大廳 "', 'es': '" · Sala "' },
  'ui.headquarters.061': { 'ja': '"\n戦利品 "', 'zh-cn': '"\n战利品 "', 'zh-tw': '"\n戰利品 "', 'es': '"\nBotín "' },
  'ui.headquarters.062': { 'ja': '" · 記念物 "', 'zh-cn': '" · 纪念物 "', 'zh-tw': '" · 紀念物 "', 'es': '" · Monumento "' },
  'ui.headquarters.063': { 'ja': '"\n解放 "', 'zh-cn': '"\n解锁 "', 'zh-tw': '"\n解鎖 "', 'es': '"\nDesbloquear "' },
  'ui.headquarters.064': { 'ja': '"種 · 戦闘ボーナス "', 'zh-cn': '"种 · 战斗加成 "', 'zh-tw': '"種 · 戰鬥加成 "', 'es': '" tipos · Bonificación de combate "' },
  'ui.headquarters.065': { 'ja': '" · 自分のスコア "', 'zh-cn': '" · 我的得分 "', 'zh-tw': '" · 我的得分 "', 'es': '" · Mi puntuación "' },
  'ui.headquarters.066': { 'ja': 'シーズン照会', 'zh-cn': '查询赛季', 'zh-tw': '查詢賽季', 'es': 'Consultar temporada' },
  'ui.headquarters.067': { 'ja': '✓ チャンピオンシップ A', 'zh-cn': '✓ 锦标赛 A', 'zh-tw': '✓ 錦標賽 A', 'es': '✓ Campeonato A' },
  'ui.headquarters.068': { 'ja': 'チャンピオンシップ A', 'zh-cn': '锦标赛 A', 'zh-tw': '錦標賽 A', 'es': 'Campeonato A' },
  'ui.headquarters.069': { 'ja': '✓ チャンピオンシップ B', 'zh-cn': '✓ 锦标赛 B', 'zh-tw': '✓ 錦標賽 B', 'es': '✓ Campeonato B' },
  'ui.headquarters.070': { 'ja': 'チャンピオンシップ B', 'zh-cn': '锦标赛 B', 'zh-tw': '錦標賽 B', 'es': 'Campeonato B' },
  'ui.headquarters.071': { 'ja': 'A名簿提出', 'zh-cn': '提交名单 A', 'zh-tw': '提交名單 A', 'es': 'Enviar lista A' },
  'ui.headquarters.072': { 'ja': 'B名簿提出', 'zh-cn': '提交名单 B', 'zh-tw': '提交名單 B', 'es': 'Enviar lista B' },
  'ui.headquarters.074': { 'ja': 'チャンピオンシップ A', 'zh-cn': '锦标赛 A', 'zh-tw': '錦標賽 A', 'es': 'Campeonato A' },
  'ui.headquarters.075': { 'ja': 'チャンピオンシップ B', 'zh-cn': '锦标赛 B', 'zh-tw': '錦標賽 B', 'es': 'Campeonato B' },
  'ui.headquarters.076': { 'ja': '" リーグ登録"', 'zh-cn': '" 联赛登记"', 'zh-tw': '" 聯賽登記"', 'es': '" Registro en la liga"' },
  'ui.headquarters.079': { 'ja': '登録期間', 'zh-cn': '报名时间', 'zh-tw': '報名時間', 'es': 'Período de registro' },
  'ui.headquarters.080': { 'ja': '予選進行', 'zh-cn': '预赛进行中', 'zh-tw': '預賽進行中', 'es': 'Ronda preliminar' },
  'ui.headquarters.081': { 'ja': '試合進行', 'zh-cn': '比赛进行中', 'zh-tw': '比賽進行中', 'es': 'Partido en curso' },
  'ui.headquarters.082': { 'ja': '終了', 'zh-cn': '已结束', 'zh-tw': '已結束', 'es': 'Finalizado' },
  'ui.headquarters.086': { 'ja': '戦場の霧', 'zh-cn': '战争迷雾', 'zh-tw': '戰爭迷霧', 'es': 'Niebla de guerra' },
  'ui.headquarters.087': { 'ja': '補給不足', 'zh-cn': '补给不足', 'zh-tw': '補給不足', 'es': 'Escasez de suministros' },
  'ui.headquarters.088': { 'ja': '精鋭出現', 'zh-cn': '精英出现', 'zh-tw': '精英出現', 'es': 'Aparición de élites' },
  'ui.headquarters.089': { 'ja': '森の遺跡', 'zh-cn': '林间遗迹', 'zh-tw': '林間遺跡', 'es': 'Ruinas del bosque' },
  'ui.headquarters.090': { 'ja': '火山洞窟', 'zh-cn': '火山洞穴', 'zh-tw': '火山洞穴', 'es': 'Cueva volcánica' },
  'ui.headquarters.091': { 'ja': '雪原', 'zh-cn': '雪原', 'zh-tw': '雪原', 'es': 'Campo de nieve' },
  'ui.headquarters.092': { 'ja': '"シーズン "', 'zh-cn': '"赛季 "', 'zh-tw': '"賽季 "', 'es': '"Temporada "' },
  'ui.headquarters.093': { 'ja': '" リーグ · "', 'zh-cn': '" 联赛 · "', 'zh-tw': '" 聯賽 · "', 'es': '" Liga · "' },
  'ui.headquarters.094': { 'ja': '"参加アカウント "', 'zh-cn': '"参赛账号 "', 'zh-tw': '"參賽帳號 "', 'es': '"Cuentas participantes "' },
  'ui.headquarters.096': { 'ja': '"大会条件 "', 'zh-cn': '"锦标赛条件 "', 'zh-tw': '"錦標賽條件 "', 'es': '"Condiciones del torneo "' },
  'ui.headquarters.097': { 'ja': '基本ルール', 'zh-cn': '基础规则', 'zh-tw': '基礎規則', 'es': 'Reglas básicas' },
  'ui.headquarters.098': { 'ja': '" · 地形 "', 'zh-cn': '" · 地形 "', 'zh-tw': '" · 地形 "', 'es': '" · Terreno "' },
  'ui.headquarters.099': { 'ja': '基本地形', 'zh-cn': '基础地形', 'zh-tw': '基礎地形', 'es': 'Terreno básico' },
  'ui.headquarters.100': { 'ja': '"自分の登録 "', 'zh-cn': '"我的登记 "', 'zh-tw': '"我的登記 "', 'es': '"Mi registro "' },
  'ui.headquarters.101': { 'ja': '" · 凍結名簿 "', 'zh-cn': '" · 锁定名单 "', 'zh-tw': '" · 鎖定名單 "', 'es': '" · Lista congelada "' },
  'ui.headquarters.102': { 'ja': '個', 'zh-cn': '个', 'zh-tw': '個', 'es': ' objetos' },
  'ui.headquarters.103': {
    'ja': '自分の登録なし · 9名の名簿を提出してください',
    'zh-cn': '暂无我的登记 · 请提交9人名单',
    'zh-tw': '暫無我的登記 · 請提交9人名單',
    'es': 'Sin registro · Envía una lista de 9 miembros'
  },
  'ui.headquarters.104': {
    'ja': '待機 · 本人を含む6名が集まると試合が始まります',
    'zh-cn': '等待中 · 包含自己在内集齐6人即开始比赛',
    'zh-tw': '等待中 · 包含自己在內集齊6人即開始比賽',
    'es': 'En espera · Se inicia una partida cuando se reúnen 6 exploradores incluyéndote a ti'
  },
  'ui.headquarters.108': {
    'ja': '課金・連合戦闘ボーナス 0 · サーバー自動進行',
    'zh-cn': '充值·联盟战斗加成 0 · 服务器自动进行',
    'zh-tw': '儲值·聯盟戰鬥加成 0 · 伺服器自動進行',
    'es': 'Bonificación de combate por compras/alianza: 0 · Progreso automático del servidor'
  },
  'ui.headquarters.110': {
    'ja': 'オフシーズン · 次の大会の準備中',
    'zh-cn': '休赛期 · 正在筹备下届锦标赛',
    'zh-tw': '休賽期 · 正在籌備下屆錦標賽',
    'es': 'Fuera de temporada · Preparando el próximo torneo'
  },
  'ui.headquarters.111': { 'ja': '罠密集', 'zh-cn': '陷阱密集', 'zh-tw': '陷阱密集', 'es': 'Trampas densas' },
  'ui.headquarters.112': { 'ja': '迅速追撃', 'zh-cn': '迅捷追击', 'zh-tw': '迅捷追擊', 'es': 'Persecución veloz' },
  'ui.headquarters.113': { 'ja': '魔力奔流', 'zh-cn': '魔力奔流', 'zh-tw': '魔力奔流', 'es': 'Oleada arcana' },
  'ui.headquarters.114': { 'ja': '重装甲の敵', 'zh-cn': '重装甲敌人', 'zh-tw': '重裝甲敵人', 'es': 'Enemigos acorazados' },
  'ui.headquarters.115': { 'ja': '持続負傷', 'zh-cn': '持续伤痛', 'zh-tw': '持續傷痛', 'es': 'Heridas persistentes' },
  'ui.headquarters.116': { 'ja': '風の渓谷', 'zh-cn': '疾风峡谷', 'zh-tw': '疾風峽谷', 'es': 'Cañón del viento' },
  'ui.headquarters.117': { 'ja': '古代鉱山', 'zh-cn': '古代矿山', 'zh-tw': '古代礦山', 'es': 'Mina ancestral' },
  'ui.headquarters.118': { 'ja': '空中要塞', 'zh-cn': '空中要塞', 'zh-tw': '空中要塞', 'es': 'Fortaleza aérea' },
  'ui.headquarters.119': {
    'ja': '連合理事長は脱退できません。脱退するには連合理事長の座を委任する必要があります。',
    'zh-cn': '盟主无法退出联盟。若要退出，必须先转让盟主之位。',
    'zh-tw': '盟主無法退出聯盟。若要退出，必須先委任盟主之位。',
    'es': 'El líder de la alianza no puede salir. Para salir, debe traspasar el liderazgo primero.'
  },
  'ui.headquarters.120': {
    'ja': '委任できる他の連合員がいません。',
    'zh-cn': '没有可委任的其他联盟成员。',
    'zh-tw': '沒有可委任的其他聯盟成員。',
    'es': 'No hay otro miembro de la alianza al que traspasar el liderazgo.'
  },
  'ui.headquarters.121': {
    'ja': '委任する連合員を先に選択してください。',
    'zh-cn': '请先选择要委任的联盟成员。',
    'zh-tw': '請先選擇要委任的聯盟成員。',
    'es': 'Selecciona primero al miembro de la alianza al que deseas traspasar el liderazgo.'
  },
  'ui.headquarters.122': {
    'ja': '選択された連合員が無効です。',
    'zh-cn': '所选联盟成员无效。',
    'zh-tw': '所選聯盟成員無效。',
    'es': 'El miembro de la alianza seleccionado ya no es válido.'
  },
  'ui.headquarters.123': { 'ja': '"[連合理事長] "', 'zh-cn': '"[盟主] "', 'zh-tw': '"[盟主] "', 'es': '"[Líder de alianza] "' },
  'ui.headquarters.124': { 'ja': '"[副理事長] "', 'zh-cn': '"[副盟主] "', 'zh-tw': '"[副盟主] "', 'es': '"[Oficial] "' },
  'ui.headquarters.125': { 'ja': '"[連合員] "', 'zh-cn': '"[成员] "', 'zh-tw': '"[成員] "', 'es': '"[Miembro] "' },
  'ui.headquarters.126': { 'ja': '" (自分)"', 'zh-cn': '" (我)"', 'zh-tw': '" (我)"', 'es': '" (Yo)"' },
  'ui.headquarters.127': { 'ja': '" ★委任選択"', 'zh-cn': '" ★选择委任"', 'zh-tw': '" ★選擇委任"', 'es': '" ★Selección de traspaso"' },
  'ui.headquarters.128': { 'ja': '" (貢献度: "', 'zh-cn': '" (贡献度: "', 'zh-tw': '" (貢獻度: "', 'es': '" (Contribución: "' },
  'ui.headquarters.129': { 'ja': '"[連合員一覧 ("', 'zh-cn': '"[联盟成员列表 ("', 'zh-tw': '"[聯盟成員名單 ("', 'es': '"[Lista de miembros de la alianza ("' },
  'ui.headquarters.130': { 'ja': '"名)]"', 'zh-cn': '"人)]"', 'zh-tw': '"人)]"', 'es': '" miembros)]"' },
  'ui.headquarters.131': {
    'ja': '出陣名簿 · 1〜3番が今回のラウンドに出陣',
    'zh-cn': '出战名单 · 1~3号将在本轮出战',
    'zh-tw': '出戰名單 · 1~3號將在本輪出戰',
    'es': 'Lista de combate · Los números 1 a 3 compiten en esta ronda'
  },
  'ui.headquarters.energy_purchase.cancel': { 'ja': 'キャンセル', 'zh-cn': '取消', 'zh-tw': '取消', 'es': 'Cancelar' },
  'ui.headquarters.energy_purchase.confirm': { 'ja': '購入', 'zh-cn': '购买', 'zh-tw': '購買', 'es': 'Comprar' },
  'ui.headquarters.energy_purchase.cost': {
    'ja': '次元の結晶{0}個使用（所持 {1}）',
    'zh-cn': '使用{0}个次元结晶（持有 {1}）',
    'zh-tw': '使用{0}個次元結晶（持有 {1}）',
    'es': 'Usar {0} cristales dimensionales (En posesión: {1})'
  },
  'ui.headquarters.energy_purchase.crystal_low': {
    'ja': '次元の結晶が不足しています。',
    'zh-cn': '次元结晶不足。',
    'zh-tw': '次元結晶不足。',
    'es': 'No hay suficientes cristales dimensionales.'
  },
  'ui.headquarters.energy_purchase.desc': {
    'ja': '次元の結晶{0}個でエネルギー{1}をチャージします。',
    'zh-cn': '消耗{0}个次元结晶充能{1}点能量。',
    'zh-tw': '消耗{0}個次元結晶充能{1}點能量。',
    'es': 'Consume {0} cristales dimensionales para recargar {1} de energía.'
  },
  'ui.headquarters.energy_purchase.done': {
    'ja': 'エネルギー{0}をチャージしました。',
    'zh-cn': '已充能{0}点能量。',
    'zh-tw': '已充能{0}點能量。',
    'es': 'Se recargó {0} de energía.'
  },
  'ui.headquarters.energy_purchase.energy': {
    'ja': 'エネルギー {0} → {1}',
    'zh-cn': '能量 {0} → {1}',
    'zh-tw': '能量 {0} → {1}',
    'es': 'Energía {0} → {1}'
  },
  'ui.headquarters.energy_purchase.failed': {
    'ja': '購入できませんでした。({0})',
    'zh-cn': '购买失败。({0})',
    'zh-tw': '購買失敗。({0})',
    'es': 'No se pudo realizar la compra. ({0})'
  },
  'ui.headquarters.energy_purchase.full': {
    'ja': 'これ以上エネルギーを所持できません。（最大 {0}）',
    'zh-cn': '无法持有更多能量。（最大 {0}）',
    'zh-tw': '無法持有更多能量。（最大 {0}）',
    'es': 'No puedes tener más energía. (Máx. {0})'
  },
  'ui.headquarters.energy_purchase.limit': {
    'ja': 'エネルギーは最大{0}まで所持できます。',
    'zh-cn': '能量最多可持有{0}点。',
    'zh-tw': '能量最多可持有{0}點。',
    'es': 'Puedes tener hasta {0} de energía como máximo.'
  },
  'ui.headquarters.energy_purchase.submitting': {
    'ja': '購入中...',
    'zh-cn': '正在购买...',
    'zh-tw': '正在購買...',
    'es': 'Comprando...'
  },
  'ui.headquarters.energy_purchase.title': {
    'ja': 'エネルギーチャージ',
    'zh-cn': '充能能量',
    'zh-tw': '充能能量',
    'es': 'Recargar energía'
  }
}

with open('tools/msw/translations/batches/trans_b4.json', 'w', encoding='utf-8') as f:
    json.dump(trans4, f, ensure_ascii=False, indent=2)

print(f"Wrote trans_b4.json: {len(trans4)} items")

/**
 * Generator script for LocaleCoreExperienceData.json
 * Translates LocaleCoreExperienceData.csv into ja, zh-cn, zh-tw, es.
 */
const fs = require('fs');
const path = require('path');

const translations = {};

// Helper to add translation
function add(key, ja, zh_cn, zh_tw, es) {
  translations[key] = {
    ja,
    "zh-cn": zh_cn,
    "zh-tw": zh_tw,
    es
  };
}

// ----------------------------------------------------
// 1. DIALOG INTRO (8 rows)
// ----------------------------------------------------
add(
  "dialog.intro.1",
  "遠征隊へようこそ。",
  "欢迎来到远征队。",
  "歡迎來到遠征隊。",
  "Te damos la bienvenida a la expedición."
);
add(
  "dialog.intro.2",
  "目標を達成して報酬を集め、遠征隊を成長させましょう。",
  "完成目标并收集奖励，壮大你的远征队吧。",
  "完成目標並收集獎勵，壯大你的遠征隊吧。",
  "Cumple objetivos y reúne recompensas para hacer crecer tu expedición."
);
add(
  "dialog.intro.3",
  "準備はよろしいですか？",
  "准备好了吗？",
  "準備好了嗎？",
  "¿Todo listo?"
);
add(
  "dialog.intro.4",
  "いいですね。最初の探検を始めましょう。",
  "很好。开始你的第一次探险吧。",
  "很好。開始你的第一次探險吧。",
  "Muy bien. Comienza tu primera exploración."
);
add(
  "dialog.intro.player",
  "探検家",
  "探险家",
  "探險家",
  "Explorador"
);
add(
  "dialog.intro.ready",
  "準備できました",
  "准备好了",
  "準備好了",
  "Estoy listo"
);
add(
  "dialog.intro.repeat",
  "もう一度説明してください",
  "请再解释一遍",
  "請再說明一次",
  "Explícamelo de nuevo"
);
add(
  "dialog.intro.speaker",
  "遠征隊案内人",
  "远征队向导",
  "遠征隊嚮導",
  "Guía de expedición"
);

// ----------------------------------------------------
// 2. ERROR MESSAGES (3 rows)
// ----------------------------------------------------
add(
  "error.auth_invalid",
  "リクエストの所有者が正しくありません",
  "请求所有者无效",
  "請求所有者無效",
  "El propietario de la solicitud no es válido"
);
add(
  "error.internal_error",
  "内部エラーが発生しました",
  "发生内部错误",
  "發生內部錯誤",
  "Se produjo un error interno"
);
add(
  "error.load_not_ready",
  "プレイヤーデータがまだ準備できていません",
  "玩家数据尚未准备就绪",
  "玩家資料尚未準備就緒",
  "Los datos del jugador aún no están listos"
);

// ----------------------------------------------------
// 3. FOUNDATION (1 row)
// ----------------------------------------------------
add(
  "foundation.ready",
  "基盤準備完了",
  "基础准备就绪",
  "基礎準備就緒",
  "Base lista"
);

// ----------------------------------------------------
// 4. COMMON BUTTONS (1 row)
// ----------------------------------------------------
add(
  "ui.p2.common.cancel",
  "キャンセル",
  "取消",
  "取消",
  "Cancelar"
);

// ----------------------------------------------------
// 5. AUTO EXPLORATION HELP (10 rows + 2 common help buttons)
// ----------------------------------------------------
add(
  "ui.p2.common.help.auto_exploration.behavior.body",
  "積極ファーミングをオンにすると、リスクを冒してより長く留まり、戦利品を集めます。",
  "开启积极刷怪后，小队将冒更多风险驻留更久以收集战利品。",
  "開啟積極刷怪後，小隊將冒更多風險駐留更久以收集戰利品。",
  "Al activar la recolección audaz, el escuadrón asumirá más riesgos y se quedará más tiempo para reunir botín."
);
add(
  "ui.p2.common.help.auto_exploration.behavior.title",
  "行動傾向",
  "行动倾向",
  "行動傾向",
  "Comportamiento"
);
add(
  "ui.p2.common.help.auto_exploration.claim.body",
  "探検が終了すると、ここで結果と報酬を受け取ります。進行が止まっているように見える場合は、状態更新を押してください。",
  "探险结束后在此领取结果与奖励。如果进度看似停滞，请点击刷新状态。",
  "探險結束後在此領取結果與獎勵。如果進度看似停滯，請點擊重新整理狀態。",
  "Recoge los resultados y las recompensas aquí al finalizar la exploración. Si el progreso parece haberse detenido, pulsa Actualizar estado."
);
add(
  "ui.p2.common.help.auto_exploration.claim.title",
  "結果の受け取り",
  "领取结果",
  "領取結果",
  "Reclamar resultados"
);
add(
  "ui.p2.common.help.auto_exploration.dispatch.body",
  "選択した指示に従って小隊を派遣します。他のメニューを利用している間も自動探検は継続します。",
  "按所选方针派遣小队。在使用其他菜单期间，自动探险仍会继续进行。",
  "按所選方針派遣小隊。在使用其他選單期間，自動探險仍會繼續進行。",
  "Envía al escuadrón con las órdenes seleccionadas. La exploración automática continuará mientras usas otros menús."
);
add(
  "ui.p2.common.help.auto_exploration.dispatch.title",
  "派遣開始",
  "开始派遣",
  "開始派遣",
  "Iniciar despacho"
);
add(
  "ui.p2.common.help.auto_exploration.primary.body",
  "小隊が最優先で狙う目標です。モンスター討伐・バランス運用・宝の探索・ボス攻略・パーティ狩りの中から選び、宝ボタンをもう一度押すとトレジャーハンターに切り替わります。",
  "小队优先瞄准的目标。可在怪物狩猎、平衡运作、寻宝探索、首领攻略、组队狩猎中选择，再次点击寻宝按钮即可切换为寻宝猎人。",
  "小隊最優先瞄準的目標。可在怪物狩獵、平衡運作、尋寶探索、首領攻略、組隊狩獵中選擇，再次點擊尋寶按鈕即可切換為尋寶獵人。",
  "El objetivo prioritario del escuadrón. Elige entre Caza de monstruos, Operación equilibrada, Búsqueda de tesoros, Conquista de jefes o Caza en grupo. Vuelve a pulsar Tesoro para cambiar a Cazador de tesoros."
);
add(
  "ui.p2.common.help.auto_exploration.primary.title",
  "主な目標",
  "主要目标",
  "主要目標",
  "Objetivo principal"
);
add(
  "ui.p2.common.help.auto_exploration.token.body",
  "他の小隊に遭遇した際、狩り・回避・協力のどれをより優先するかをトークンで決定します。",
  "通过代币决定遭遇其他小队时更倾向于选择狩猎、闪避还是合作。",
  "透過代幣決定遭遇其他小隊時更傾向於選擇狩獵、閃避還是合作。",
  "Las fichas determinan si el escuadrón tenderá a cazar, evitar o cooperar al encontrarse con otros escuadrones."
);
add(
  "ui.p2.common.help.auto_exploration.token.title",
  "トークン使用",
  "使用代币",
  "使用代幣",
  "Uso de fichas"
);
add(
  "ui.p2.common.help.button",
  "?",
  "?",
  "?",
  "?"
);
add(
  "ui.p2.common.help.close_hint",
  "画面の任意の場所をタップすると閉じます。",
  "轻按屏幕任意位置即可关闭。",
  "輕觸螢幕任意處即可關閉。",
  "Toca en cualquier parte de la pantalla para cerrar."
);

// ----------------------------------------------------
// 6. DUNGEON EXPEDITION HELP (14 rows)
// ----------------------------------------------------
add(
  "ui.p2.common.help.dungeon_expedition.analysis.body",
  "選択した小隊の長所と短所を表示します。",
  "显示所选小队的优势与弱点。",
  "顯示所選小隊的優勢與弱點。",
  "Muestra las fortalezas y debilidades del escuadrón seleccionado."
);
add(
  "ui.p2.common.help.dungeon_expedition.analysis.title",
  "小隊分析",
  "小队分析",
  "小隊分析",
  "Análisis del escuadrón"
);
add(
  "ui.p2.common.help.dungeon_expedition.depart.body",
  "タップで隊員選択、3人を選んだ後にもう一度タップするとエネルギー10で出陣",
  "点击选择队员，选好3名队员后再次点击将消耗10点能量出征",
  "點擊選擇隊員，選好3名隊員後再次點擊將消耗10點能量出征",
  "Toca para elegir miembros. Con 3 seleccionados, vuelve a tocar para partir usando 10 de energía."
);
add(
  "ui.p2.common.help.dungeon_expedition.depart.title",
  "次へ・出陣",
  "下一步 · 出征",
  "下一步 · 出征",
  "Siguiente · Partir"
);
add(
  "ui.p2.common.help.dungeon_expedition.dungeon.body",
  "テーマごとにモンスターの弱点が存在します。草むらは風、雪原は火炎、溶岩は氷、峡谷は地に弱く、古代遺跡には弱点がありません。弱点を突くと属性ダメージが2倍になります。",
  "每个主题的怪物都有弱点。草丛弱风、雪原弱火、熔岩弱冰、峡谷弱地，古代遗迹没有弱点。击中弱点时属性伤害翻倍。",
  "每個主題的怪物都有弱點。草叢弱風、雪原弱火、熔岩弱冰、峽谷弱地，古代遺跡沒有弱點。擊中弱點時屬性傷害翻倍。",
  "Los monstruos de cada temática tienen debilidades: Matorral al Viento, Campo nevado al Fuego, Lava al Hielo y Cañón a la Tierra. Las Ruinas antiguas no tienen debilidades. Atacar una debilidad duplica el daño elemental."
);
add(
  "ui.p2.common.help.dungeon_expedition.dungeon.title",
  "テーマと弱点",
  "主题与弱点",
  "主題與弱點",
  "Temáticas y debilidades"
);
add(
  "ui.p2.common.help.dungeon_expedition.grade.body",
  "ランクが高いほど、報酬も危険も大きくなります。",
  "评级越高，奖励与危险也越大。",
  "評級越高，獎勵與危險也越大。",
  "A mayor rango, mayores serán las recompensas y los riesgos."
);
add(
  "ui.p2.common.help.dungeon_expedition.grade.title",
  "ダンジョンランク",
  "副本评级",
  "地下城評級",
  "Rango de mazmorra"
);
add(
  "ui.p2.common.help.dungeon_expedition.info.body",
  "選択したダンジョンの報酬と特徴を確認します。",
  "查看所选副本的奖励与特征。",
  "查看所選地下城的獎勵與特徵。",
  "Consulta las recompensas y características de la mazmorra seleccionada."
);
add(
  "ui.p2.common.help.dungeon_expedition.info.title",
  "ダンジョン情報",
  "副本信息",
  "地下城資訊",
  "Información de mazmorra"
);
add(
  "ui.p2.common.help.dungeon_expedition.members.body",
  "出陣する隊員3人を選択します。重傷の隊員は選択できません。",
  "选择出征的3名队员。重伤队员无法选择。",
  "選擇出征的3名隊員。重傷隊員無法選擇。",
  "Elige a 3 miembros para la expedición. Los miembros gravemente heridos no pueden participar."
);
add(
  "ui.p2.common.help.dungeon_expedition.members.title",
  "隊員リスト",
  "队员列表",
  "隊員列表",
  "Lista de miembros"
);
add(
  "ui.p2.common.help.dungeon_expedition.mutation.body",
  "曜日ごとに変化するダンジョンです。難易度編集で制約を選ぶほどスコアが上がり、スコアに応じて経験値・戦利品・メルの報酬が増加します。",
  "每日轮换的副本。在编辑难度中选择的限制越多，积分越高，并根据积分提高经验值、战利品与金币奖励。",
  "每日輪換的地下城。在編輯難度中選擇的限制越多，積分越高，並根據積分提高經驗值、戰利品與楓幣獎勵。",
  "Una mazmorra que cambia según el día de la semana. Elige restricciones en Editar dificultad para aumentar tu puntuación; una mayor puntuación aumentará la experiencia, el botín y los mesos."
);
add(
  "ui.p2.common.help.dungeon_expedition.mutation.title",
  "変異ダンジョン",
  "变异副本",
  "變異地下城",
  "Mazmorra de mutación"
);

// ----------------------------------------------------
// 7. FACILITY & LIFECYCLE HELP (8 rows)
// ----------------------------------------------------
add(
  "ui.p2.common.help.facility.points.body",
  "隊員が引退して教官になると蓄積されます。施設を強化する際に使用します。",
  "队员退役成为教官时积攒。用于强化设施。",
  "隊員退役成為教官時累積。用於強化設施。",
  "Se acumulan cuando un miembro se retira y se convierte en instructor. Se usan para mejorar instalaciones."
);
add(
  "ui.p2.common.help.facility.points.title",
  "施設ポイント",
  "设施点数",
  "設施點數",
  "Puntos de instalación"
);
add(
  "ui.p2.common.help.lifecycle.patients.body",
  "治療する重傷隊員を選びます。重傷隊員は完治するまで出陣できません。",
  "选择需要治疗的重伤队员。重伤队员在痊愈前无法出征。",
  "選擇需要治療的重傷隊員。重傷隊員在痊癒前無法出征。",
  "Elige miembros gravemente heridos para tratar. No podrán partir hasta que se recuperen."
);
add(
  "ui.p2.common.help.lifecycle.patients.title",
  "治療する隊員の選択",
  "选择治疗队员",
  "選擇治療隊員",
  "Seleccionar pacientes"
);
add(
  "ui.p2.common.help.lifecycle.slot.body",
  "「+」を押して重傷隊員を登録すると、無料で治療が始まります。急ぎの場合はメルで即時完了できます。",
  "点击+登记重伤队员即可免费开始治疗。情况紧急时可用金币立即完成。",
  "點擊+登記重傷隊員即可免費開始治療。情況緊急時可用楓幣立即完成。",
  "Toca + para registrar a un miembro gravemente herido; el tratamiento es gratuito. Si tienes prisa, puedes completarlo al instante con mesos."
);
add(
  "ui.p2.common.help.lifecycle.slot.title",
  "治療スロット",
  "治疗栏位",
  "治療欄位",
  "Espacio de tratamiento"
);
add(
  "ui.p2.common.help.lifecycle.upgrade.body",
  "施設ポイントで強化すると、治療時間が短縮され、即時完了の費用が安くなります。",
  "用设施点数强化后，可缩短治疗时间并降低立即完成的花费。",
  "用設施點數強化後，可縮短治療時間並降低立即完成的花費。",
  "Mejóralo con puntos de instalación para acortar el tiempo de tratamiento y abaratar la finalización inmediata."
);
add(
  "ui.p2.common.help.lifecycle.upgrade.title",
  "治療所強化",
  "强化治疗所",
  "強化治療所",
  "Mejorar enfermería"
);

// ----------------------------------------------------
// 8. MANAGEMENT HELP (8 rows)
// ----------------------------------------------------
add(
  "ui.p2.common.help.management.filter.body",
  "全体・出陣可能・配置中の隊員を絞り込んで表示し、右側のボタンで整列基準を変更します。",
  "筛选查看全部、可出征、分配中的队员，并可通过右侧按钮切换排序标准。",
  "篩選查看全部、可出征、分配中的隊員，並可透過右側按鈕切換排序標準。",
  "Filtra entre todos los miembros, disponibles o asignados, y cambia el criterio de orden con el botón derecho."
);
add(
  "ui.p2.common.help.management.filter.title",
  "フィルター・並び替え",
  "筛选 · 排序",
  "篩選 · 排序",
  "Filtrar · Ordenar"
);
add(
  "ui.p2.common.help.management.quick.body",
  "選択した隊員のステータスと状態を素早く確認します。",
  "快速确认所选队员的属性与状态。",
  "快速確認所選隊員的屬性與狀態。",
  "Consulta rápidamente las estadísticas y el estado del miembro seleccionado."
);
add(
  "ui.p2.common.help.management.quick.title",
  "選択した隊員",
  "所选队员",
  "所選隊員",
  "Miembro seleccionado"
);
add(
  "ui.p2.common.help.management.roster.body",
  "カードをタップして選択し、もう一度タップすると詳細情報が表示されます。",
  "点击卡片进行选择，再次点击即可打开详细信息。",
  "點擊卡片進行選擇，再次點擊即可開啟詳細資訊。",
  "Toca una tarjeta para seleccionarla y vuelve a tocar para ver sus detalles."
);
add(
  "ui.p2.common.help.management.roster.title",
  "隊員リスト",
  "队员列表",
  "隊員列表",
  "Lista de miembros"
);
add(
  "ui.p2.common.help.management.tabs.body",
  "キャラクタータブでは隊員を、教官タブでは引退して教官となった隊員を管理します。",
  "角色标签页管理队员，教官标签页管理退役后成为教官的队员。",
  "角色分頁管理隊員，教官分頁管理退役後成為教官的隊員。",
  "La pestaña Personajes administra a los miembros; la pestaña Instructores administra a los miembros retirados."
);
add(
  "ui.p2.common.help.management.tabs.title",
  "キャラクター・教官",
  "角色 · 教官",
  "角色 · 教官",
  "Personajes · Instructores"
);

// ----------------------------------------------------
// 9. MANUAL DUNGEON HELP (16 rows)
// ----------------------------------------------------
add(
  "ui.p2.common.help.manual_dungeon.abandon.body",
  "直ちに帰還しますが、報酬とエネルギーは戻りません。",
  "立即返回，但无法收回奖励与能量。",
  "立即返回，但無法收回獎勵與能量。",
  "Regresa de inmediato, pero perderás las recompensas y la energía."
);
add(
  "ui.p2.common.help.manual_dungeon.abandon.title",
  "探検中断",
  "放弃探险",
  "放棄探險",
  "Abandonar exploración"
);
add(
  "ui.p2.common.help.manual_dungeon.actions.body",
  "現在マスで行える行動と戦術行動です。一度使用した行動はボタンの上にクールダウンが表示されます。",
  "当前格可执行的行动与战术行动。使用过的行动会在按钮上方显示冷却时间。",
  "當前格可執行的行動與戰術行動。使用過的行動會在按鈕上方顯示冷卻時間。",
  "Acciones disponibles en esta casilla y acciones tácticas. Las acciones utilizadas mostrarán su tiempo de reutilización sobre el botón."
);
add(
  "ui.p2.common.help.manual_dungeon.actions.title",
  "行動",
  "行动",
  "行動",
  "Acciones"
);
add(
  "ui.p2.common.help.manual_dungeon.bag.body",
  "獲得した戦利品です。ドラッグして配置を入れ替え、整列でランク順に整理し、ゴミ箱へドラッグして破棄できます。",
  "获得的战利品。可拖拽交换位置，按评级排序整理，或拖至垃圾桶丢弃。",
  "獲得的戰利品。可拖曳交換位置，按評級排序整理，或拖至垃圾桶丟棄。",
  "Botín obtenido. Arrastra para cambiar de lugar, ordena por rango o arrastra a la papelera para descartar."
);
add(
  "ui.p2.common.help.manual_dungeon.bag.title",
  "探検バッグ",
  "探险背包",
  "探險背包",
  "Bolsa de exploración"
);
add(
  "ui.p2.common.help.manual_dungeon.map.body",
  "接続されたマスを押して移動します。中央にボスがいます。",
  "点击相连的格子进行移动。首领在中央等待。",
  "點擊相連的格子進行移動。首領在中央等待。",
  "Toca una casilla conectada para moverte. El jefe se encuentra en el centro."
);
add(
  "ui.p2.common.help.manual_dungeon.map.title",
  "探検マップ",
  "探险地图",
  "探險地圖",
  "Mapa de exploración"
);
add(
  "ui.p2.common.help.manual_dungeon.mobility.body",
  "行動ゲージがチャージされる速度です。ゲージが満タンになると次のマスへ移動します。",
  "行动条填充的速度。行动条充满后才能移动至下一格。",
  "行動條填充的速度。行動條充滿後才能移動至下一格。",
  "Velocidad a la que se llena el medidor de acción. Te moverás a la siguiente casilla cuando esté lleno."
);
add(
  "ui.p2.common.help.manual_dungeon.mobility.title",
  "機動力",
  "机动力",
  "機動力",
  "Movilidad"
);
add(
  "ui.p2.common.help.manual_dungeon.party.body",
  "隊員3人のHPと状態異常です。",
  "3名队员的生命值与异常状态。",
  "3名隊員的生命值與異常狀態。",
  "PS y estados alterados de los 3 miembros."
);
add(
  "ui.p2.common.help.manual_dungeon.party.title",
  "小隊状態",
  "小队状态",
  "小隊狀態",
  "Estado del escuadrón"
);
add(
  "ui.p2.common.help.manual_dungeon.port.body",
  "時間が経過すると休憩マスに脱出ポッドが開きます。ポッドから脱出することで戦利品を確実に持ち帰れます。",
  "随着时间推移，休息格将开启逃生舱。只有通过逃生舱撤离，战利品才会真正归你所有。",
  "隨著時間流逝，休息格將開啟逃生艙。只有透過逃生艙撤離，戰利品才會真正歸你所有。",
  "Con el tiempo, se abrirá un puerto de escape en las casillas de descanso. El botín será tuyo solo si escapas por él."
);
add(
  "ui.p2.common.help.manual_dungeon.port.title",
  "脱出ポッド",
  "逃生舱",
  "逃生艙",
  "Puerto de escape"
);
add(
  "ui.p2.common.help.manual_dungeon.supply.body",
  "移動するたびに減少し、尽きると強制的に帰還させられます。休憩マスで補充できます。",
  "每次移动都会减少，耗尽时将被强制遣返。可在休息格补充。",
  "每次移動都會減少，耗盡時將被強制遣返。可在休息格補充。",
  "Disminuye con cada movimiento; si se agota, volverás a la fuerza. Rellénalos en casillas de descanso."
);
add(
  "ui.p2.common.help.manual_dungeon.supply.title",
  "補給品",
  "补给品",
  "補給品",
  "Suministros"
);

// ----------------------------------------------------
// 10. NODE HELP (14 rows)
// ----------------------------------------------------
add(
  "ui.p2.common.help.node_event.action.body",
  "様々なイベントが発生します。隊員1人または小隊全体の特定のステータスが選択肢の結果に影響します。一度使用するとクールダウンが発生します。",
  "会发生各类事件。单个队员或全队的特定属性将影响选项结果。使用一次后会进入冷却。",
  "會發生各類事件。單個隊員或全隊的特定屬性將影響選項結果。使用一次後會進入冷卻。",
  "Aquí ocurren todo tipo de eventos. Las estadísticas de un miembro o de todo el escuadrón influyen en las opciones. Entra en tiempo de recarga tras usarse."
);
add(
  "ui.p2.common.help.node_event.action.title",
  "イベントノード",
  "事件节点",
  "事件節點",
  "Nodo de evento"
);
add(
  "ui.p2.common.help.node_event.journal.body",
  "イベントや戦闘の結果がここに順番に記録されます。",
  "事件与战斗结果将按顺序记录在此。",
  "事件與戰鬥結果將按順序記錄在此。",
  "Los resultados de eventos y combates se registran aquí en orden."
);
add(
  "ui.p2.common.help.node_event.journal.title",
  "探検記録",
  "探险日志",
  "探險日誌",
  "Diario de exploración"
);
add(
  "ui.p2.common.help.node_farming.action.body",
  "ここで採掘するとマナ石を獲得でき、集めたマナ石は探検終了時にメルに換金されます。一度使用するとクールダウンが発生し、残り時間はボタンの上に表示されます。",
  "在此采矿可获得魔力石，收集的魔力石将在探险结束时转化为金币。使用一次后进入冷却，剩余时间显示在按钮上方。",
  "在此採礦可獲得魔力石，收集的魔力石將在探險結束時轉化為楓幣。使用一次後進入冷卻，剩餘時間顯示在按鈕上方。",
  "Extrae aquí piedras de maná; se convertirán en mesos al finalizar la exploración. Entra en tiempo de recarga tras usarse, indicado sobre el botón."
);
add(
  "ui.p2.common.help.node_farming.action.title",
  "資源ノード",
  "资源节点",
  "資源節點",
  "Nodo de recursos"
);
add(
  "ui.p2.common.help.node_farming.bag.body",
  "集めた資源と戦利品が保管されます。脱出に成功して初めて獲得できます。",
  "收集的资源与战利品将堆放在此。成功撤离后才能真正归你所有。",
  "收集的資源與戰利品將堆放在此。成功撤離後才能真正歸你所有。",
  "Los recursos y el botín obtenidos se acumulan aquí. Serán tuyos cuando escapes."
);
add(
  "ui.p2.common.help.node_farming.bag.title",
  "探検バッグ",
  "探险背包",
  "探險背包",
  "Bolsa de exploración"
);
add(
  "ui.p2.common.help.node_monster.action.body",
  "戦闘前に隊員を好みのマスに配置すると、戦闘は自動で進行します。一度使用するとクールダウンが発生します。",
  "战斗前将队员部署在任意格位，战斗将自动进行。使用一次后进入冷却。",
  "戰鬥前將隊員部署在任意格位，戰鬥將自動進行。使用一次後進入冷卻。",
  "Coloca a tus miembros en las casillas deseadas antes del combate; la batalla se desarrollará automáticamente. Entra en tiempo de recarga tras usarse."
);
add(
  "ui.p2.common.help.node_monster.action.title",
  "モンスターノード",
  "怪物节点",
  "怪物節點",
  "Nodo de monstruos"
);
add(
  "ui.p2.common.help.node_monster.boss.body",
  "中央のボスに挑戦してみましょう。他の遠征隊も同時にこのダンジョンを攻略しています。",
  "挑战中央的首领。其他远征队也在同时攻略该副本。",
  "挑戰中央的首領。其他遠征隊也在同時攻略該地下城。",
  "Desafía al jefe en el centro. Otras expediciones también están explorando esta mazmorra al mismo tiempo."
);
add(
  "ui.p2.common.help.node_monster.boss.title",
  "ボスと他の遠征隊",
  "首领与其他远征队",
  "首領與其他遠征隊",
  "El jefe y otras expediciones"
);
add(
  "ui.p2.common.help.node_monster.stones.body",
  "倒したモンスターがスキル石をドロップすることがあります。隊員に装備してスキルシナジーを完成させましょう。",
  "击败的怪物可能会掉落技能石。为队员装备以激活技能协同。",
  "擊敗的怪物可能會掉落技能石。為隊員裝備以啟動技能協同。",
  "Los monstruos derrotados pueden soltar piedras de habilidad. Equípalas en los miembros para crear sinergias de habilidades."
);
add(
  "ui.p2.common.help.node_monster.stones.title",
  "スキル石",
  "技能石",
  "技能石",
  "Piedras de habilidad"
);
add(
  "ui.p2.common.help.node_rest.action.body",
  "ここで休息すると補給品を補充できます。一度使用するとクールダウンが発生し、残り時間はボタンの上に表示されます。",
  "在此休息可补充补给品。使用一次后进入冷却，剩余时间显示在按钮上方。",
  "在此休息可補充補給品。使用一次後進入冷卻，剩餘時間顯示在按鈕上方。",
  "Descansa aquí para reponer suministros. Entra en tiempo de recarga tras usarse, indicado sobre el botón."
);
add(
  "ui.p2.common.help.node_rest.action.title",
  "休息ノード",
  "休息节点",
  "休息節點",
  "Nodo de descanso"
);
add(
  "ui.p2.common.help.node_rest.port.body",
  "時間が経過すると休息ノードに脱出ポッドが開き、ボスを倒した場所にも出現します。ポッドから脱出すれば集めた資源を100%保持して帰還できます。",
  "随着时间推移，休息节点会开启逃生舱，击败首领后该位置也会出现逃生舱。通过逃生舱撤离可携带100%收集的资源返回。",
  "隨著時間流逝，休息節點會開啟逃生艙，擊敗首領後該位置也會出現逃生艙。透過逃生艙撤離可攜帶100%收集的資源返回。",
  "Con el tiempo se abrirá un puerto de escape en los nodos de descanso, y también tras vencer al jefe. Salir por el puerto te permite conservar el 100% de los recursos obtenidos."
);
add(
  "ui.p2.common.help.node_rest.port.title",
  "脱出ポッド",
  "逃生舱",
  "逃生艙",
  "Puerto de escape"
);
add(
  "ui.p2.common.help.node_rest.supply.body",
  "移動するたびに減少し、尽きるとダンジョンから脱落します。",
  "每次移动都会减少，耗尽时将从副本中淘汰出局。",
  "每次移動都會減少，耗盡時將從地下城中淘汰出局。",
  "Disminuyen con cada movimiento; si se agotan, serás expulsado de la mazmorra."
);
add(
  "ui.p2.common.help.node_rest.supply.title",
  "補給品",
  "补给品",
  "補給品",
  "Suministros"
);

// ----------------------------------------------------
// 11. OBJECTIVES, SCOUT, TRANSFER MARKET HELP (26 rows)
// ----------------------------------------------------
add(
  "ui.p2.common.help.objectives.achievements.body",
  "一度だけ受け取れる報酬です。",
  "仅限领取一次的奖励。",
  "僅限領取一次的獎勵。",
  "Recompensas de un solo uso."
);
add(
  "ui.p2.common.help.objectives.achievements.title",
  "実績",
  "成就",
  "成就",
  "Logros"
);
add(
  "ui.p2.common.help.objectives.claim_all.body",
  "受け取り可能なすべての報酬を一括で受け取ります。",
  "一次性领取所有可领取的奖励。",
  "一次性領取所有可領取的獎勵。",
  "Reclama todas las recompensas disponibles a la vez."
);
add(
  "ui.p2.common.help.objectives.claim_all.title",
  "すべて受け取る",
  "全部领取",
  "全部領取",
  "Reclamar todo"
);
add(
  "ui.p2.common.help.objectives.points.body",
  "ポイントが段階に達するたびに段階報酬を受け取ることができます。",
  "积分达到对应阶段时即可领取阶段奖励。",
  "積分達到對應階段時即可領取階段獎勵。",
  "Cada hito que alcancen tus puntos desbloqueará una recompensa de fase."
);
add(
  "ui.p2.common.help.objectives.points.title",
  "本日の活動ポイント",
  "今日活跃度",
  "今日活躍度",
  "Puntos de actividad de hoy"
);
add(
  "ui.p2.common.help.objectives.quests.body",
  "毎日04:00にリセットされます。完了した任務の報酬を受け取ると活動ポイントが蓄積されます。",
  "每天04:00重置。领取已完成任务的奖励可累积活跃度。",
  "每天04:00重置。領取已完成任務的獎勵可累積活躍度。",
  "Se reinicia a diario a las 04:00. Reclamar una misión completada otorga puntos de actividad."
);
add(
  "ui.p2.common.help.objectives.quests.title",
  "デイリー任務",
  "每日任务",
  "每日任務",
  "Misiones diarias"
);
add(
  "ui.p2.common.help.scout.preference.body",
  "希望する育成方針を選択します。施設Lv.7から利用可能です。",
  "选择偏好的成长倾向。设施等级达到Lv.7后可用。",
  "選擇偏好的成長傾向。設施等級達到Lv.7後可用。",
  "Elige la dirección de desarrollo deseada. Disponible a partir del nivel 7 de instalación."
);
add(
  "ui.p2.common.help.scout.preference.title",
  "育成方針",
  "成长偏好",
  "成長偏好",
  "Preferencia de crecimiento"
);
add(
  "ui.p2.common.help.scout.rates.body",
  "潜在力ランク別の確率です。隊員ごとにステータス・潜在力・固有スキルがすべて異なります。",
  "各潜力区间的概率。每名队员的属性、潜力与固有技能均不相同。",
  "各潛力區間的機率。每名隊員的屬性、潛力與固有技能均不相同。",
  "Probabilidades por rango de potencial. Cada miembro tiene estadísticas, potencial y una habilidad única diferentes."
);
add(
  "ui.p2.common.help.scout.rates.title",
  "スカウト確率",
  "招募概率",
  "招募機率",
  "Probabilidades de reclutamiento"
);
add(
  "ui.p2.common.help.scout.slot.body",
  "空きスロットにスカウト券を1枚使用すると募集が開始され、一定時間後に新しい隊員が到着します。",
  "在空闲栏位使用1张招募券即可开始招募，一段时间后新队员将会抵达。",
  "在空閒欄位使用1張招募券即可開始招募，一段時間後新隊員將會抵達。",
  "Usa 1 boleto de reclutamiento en un espacio vacío para comenzar. Un nuevo miembro llegará pasado un tiempo."
);
add(
  "ui.p2.common.help.scout.slot.title",
  "スカウトスロット",
  "招募栏位",
  "招募欄位",
  "Espacio de reclutamiento"
);
add(
  "ui.p2.common.help.scout.tickets.body",
  "左側はスカウト券、右側は即時完了券です。即時完了券を使うと待たずにすぐ獲得できます。スカウト券はトークンショップで購入できます。",
  "左侧为招募券，右侧为立即完成券。使用立即完成券无需等待即可立刻完成。招募券可在代币商店获取。",
  "左側為招募券，右側為立即完成券。使用立即完成券無需等待即可立刻完成。招募券可在代幣商店獲取。",
  "Izquierda: boletos de reclutamiento. Derecha: boletos de finalización instantánea, que terminan el proceso de inmediato. Consigue boletos de reclutamiento en la tienda de fichas."
);
add(
  "ui.p2.common.help.scout.tickets.title",
  "所持チケット",
  "持有票券",
  "持有票券",
  "Boletos en posesión"
);
add(
  "ui.p2.common.help.scout.upgrade.body",
  "施設ポイントで強化すると、スロット数が増加し待機時間が短縮されます。",
  "用设施点数强化后，可增加栏位并减少等待时间。",
  "用設施點數強化後，可增加欄位並減少等待時間。",
  "Gasta puntos de instalación para mejorar los espacios y reducir el tiempo de espera."
);
add(
  "ui.p2.common.help.scout.upgrade.title",
  "施設強化",
  "设施强化",
  "設施強化",
  "Mejora de instalación"
);
add(
  "ui.p2.common.help.transfer_market.balance.body",
  "入札に使用できるメルです。",
  "可用于竞拍的金币。",
  "可用於競標的楓幣。",
  "Mesos disponibles para pujar."
);
add(
  "ui.p2.common.help.transfer_market.balance.title",
  "所持メル",
  "持有金币",
  "持有楓幣",
  "Mesos en posesión"
);
add(
  "ui.p2.common.help.transfer_market.bid.body",
  "金額を入力して入札します。締切時に最高額を提示した遠征隊が獲得し、落札できなかった場合は入札金が返還されます。",
  "输入金额进行竞拍。竞拍截止时出价最高的远征队将拍得该队员，若竞拍失败则退还竞拍金。",
  "輸入金額進行競標。競標截止時出價最高的遠征隊將拍得該隊員，若競標失敗則退還競標金。",
  "Ingresa una cantidad y puja. La expedición con la puja más alta al cierre se lo llevará; si te superan, se te reembolsarán los mesos."
);
add(
  "ui.p2.common.help.transfer_market.bid.title",
  "入札",
  "竞拍",
  "競標",
  "Pujar"
);
add(
  "ui.p2.common.help.transfer_market.listings.body",
  "他の遠征隊が放出した隊員と、毎日新しく登録される隊員です。行をタップすると右側に詳細が表示されます。",
  "其他远征队解雇的队员以及每日新上架的队员。点击列表行可在右侧查看详情。",
  "其他遠征隊解雇的隊員以及每日新上架的隊員。點擊列表行可在右側查看詳情。",
  "Miembros liberados por otras expediciones y novedades diarias. Toca una fila para ver los detalles a la derecha."
);
add(
  "ui.p2.common.help.transfer_market.listings.title",
  "売り出しリスト",
  "挂牌列表",
  "掛牌列表",
  "Lista de transferencias"
);
add(
  "ui.p2.common.help.transfer_market.refresh.body",
  "最新の売り出し情報と価格を再読み込みします。",
  "重新加载最新的挂牌信息与价格。",
  "重新載入最新的掛牌資訊與價格。",
  "Recarga las últimas transferencias y precios."
);
add(
  "ui.p2.common.help.transfer_market.refresh.title",
  "リスト更新",
  "刷新名单",
  "更新名單",
  "Actualizar lista"
);

// ----------------------------------------------------
// 12. TUTORIAL (35 rows)
// ----------------------------------------------------
add(
  "ui.p2.common.tutorial.claim_first_expedition.body",
  "「最初の探検」報酬としてスキル石「灼熱の核弾」を受け取りましょう。",
  "领取[第一次探险]奖励：技能石[灼热核弹]。",
  "領取[第一次探險]獎勵：技能石[灼熱核彈]。",
  "Reclama la piedra de habilidad [Núcleo ardiente] de [Primera exploración]."
);
add(
  "ui.p2.common.tutorial.claim_first_expedition.title",
  "スキル石の受け取り",
  "领取技能石",
  "領取技能石",
  "Reclamar piedra de habilidad"
);
add(
  "ui.p2.common.tutorial.close_objectives.body",
  "灼熱の核弾は魔法使いと相性抜群です。ウィンドウを閉じて装備しに行きましょう。",
  "灼热核弹非常适合法师。关闭窗口去装备吧。",
  "灼熱核彈非常適合魔法師。關閉視窗去裝備吧。",
  "Núcleo ardiente va muy bien con el mago. Cierra la ventana y ve a equiparla."
);
add(
  "ui.p2.common.tutorial.close_objectives.title",
  "魔法使いに装備する",
  "装备给法师",
  "裝備給魔法師",
  "Equipar en el mago"
);
add(
  "ui.p2.common.tutorial.complete",
  "準備完了！スキルを組み合わせて小隊を育成することが遠征隊の鍵です。各画面の左上にある「?」ボタンでいつでも説明を確認できます。",
  "准备就绪！组合技能培养小队是远征队的核心。随时可以点击各界面左上方的“?”按钮查看说明。",
  "準備就緒！組合技能培養小隊是遠征隊的核心。隨時可以點擊各介面左上方的「?」按鈕查看說明。",
  "¡Todo listo! Combinar habilidades para potenciar tu escuadrón es la clave de la expedición. Pulsa ? en la esquina superior izquierda de cualquier pantalla para ver la ayuda."
);
add(
  "ui.p2.common.tutorial.confirm_dungeon.body",
  "「選択完了」を押して隊員選択へ進みましょう。",
  "点击完成选择以进入队员选择界面。",
  "點擊完成選擇以進入隊員選擇介面。",
  "Toca Confirmar para pasar a la selección de miembros."
);
add(
  "ui.p2.common.tutorial.confirm_dungeon.title",
  "ダンジョン確定",
  "确认副本",
  "確認地下城",
  "Confirmar mazmorra"
);
add(
  "ui.p2.common.tutorial.confirm_members.body",
  "「選択完了」を押すとエネルギー10を消費して探検が始まります。",
  "点击完成选择将消耗10点能量并开始探险。",
  "點擊完成選擇將消耗10點能量並開始探險。",
  "Toca Confirmar para gastar 10 de energía y comenzar la exploración."
);
add(
  "ui.p2.common.tutorial.confirm_members.title",
  "出陣！",
  "出征！",
  "出征！",
  "¡Partir!"
);
add(
  "ui.p2.common.tutorial.enter_expedition.body",
  "初期隊員3人が合流しました。「探検する」を押して最初の探検に出発しましょう。",
  "初始3名队员已加入。点击探险踏上第一次旅程吧。",
  "初始3名隊員已加入。點擊探險踏上第一次旅程吧。",
  "Tus 3 miembros iniciales se han unido. Toca Explorar para salir en tu primera expedición."
);
add(
  "ui.p2.common.tutorial.enter_expedition.title",
  "最初の探検",
  "第一次探险",
  "第一次探險",
  "Primera exploración"
);
add(
  "ui.p2.common.tutorial.equip_skill_stone.body",
  "「適用」を押し、確認のためにもう一度押してください。",
  "点击应用，然后再次点击以确认。",
  "點擊套用，然後再次點擊以確認。",
  "Toca Aplicar y vuelve a tocar para confirmar."
);
add(
  "ui.p2.common.tutorial.equip_skill_stone.title",
  "装備する",
  "装备",
  "裝備",
  "Equipar"
);
add(
  "ui.p2.common.tutorial.move_node.body",
  "繋がっているノードを押して移動してください。初めて到達した種類のノードでは説明が表示されます。",
  "点击相连的节点进行移动。首次抵达新类型的节点时会显示说明。",
  "點擊相連的節點進行移動。首次抵達新類型的節點時會顯示說明。",
  "Toca un nodo conectado para moverte. Al llegar a un nuevo tipo de nodo se mostrará su explicación."
);
add(
  "ui.p2.common.tutorial.move_node.title",
  "ノード移動",
  "移动节点",
  "移動節點",
  "Moverse entre nodos"
);
add(
  "ui.p2.common.tutorial.open_achievements.body",
  "実績タブを開いてください。",
  "打开成就标签页。",
  "打開成就分頁。",
  "Abre la pestaña de logros."
);
add(
  "ui.p2.common.tutorial.open_achievements.title",
  "実績",
  "成就",
  "成就",
  "Logros"
);
add(
  "ui.p2.common.tutorial.open_mage_detail.body",
  "魔法使いのカードを選択し、右側パネルの詳細情報ボタンを押してください。",
  "选择法师卡片后，点击右侧面板的查看详情按钮。",
  "選擇魔法師卡片後，點擊右側面板的查看詳情按鈕。",
  "Selecciona la tarjeta del mago y pulsa Ver detalles en el panel derecho."
);
add(
  "ui.p2.common.tutorial.open_mage_detail.title",
  "魔法使いを選択",
  "选择法师",
  "選擇魔法師",
  "Seleccionar al mago"
);
add(
  "ui.p2.common.tutorial.open_management.body",
  "「管理」で隊員の装備とスキルを整えます。",
  "在整备中管理队员的装备与技能。",
  "在整備中管理隊員的裝備與技能。",
  "Gestiona el equipo y las habilidades de tus miembros en Gestión."
);
add(
  "ui.p2.common.tutorial.open_management.title",
  "管理",
  "整备",
  "整備",
  "Gestión"
);
add(
  "ui.p2.common.tutorial.open_objectives.body",
  "任務から最初の探検報酬を受け取りましょう。",
  "前往任务界面领取第一次探险的奖励吧。",
  "前往任務介面領取第一次探險的獎勵吧。",
  "Abre Misiones para reclamar la recompensa de tu primera exploración."
);
add(
  "ui.p2.common.tutorial.open_objectives.title",
  "最初の探検完了！",
  "第一次探险完成！",
  "第一次探險完成！",
  "¡Primera exploración completada!"
);
add(
  "ui.p2.common.tutorial.open_scout.body",
  "隊員がもっと必要になったらスカウトで募集します。スカウト本部を見てみましょう。",
  "当需要更多队员时可通过招募吸纳。去招募总部看看吧。",
  "當需要更多隊員時可透過招募吸納。去招募總部看看吧。",
  "Cuando necesites más miembros, reclútalos con Escultismo. Echa un vistazo al cuartel de reclutamiento."
);
add(
  "ui.p2.common.tutorial.open_scout.title",
  "新しい隊員はスカウトで",
  "通过招募获得新队员",
  "透過招募獲得新隊員",
  "Recluta nuevos miembros"
);
add(
  "ui.p2.common.tutorial.open_skill_loadout.body",
  "「スキル装備」を押してください。",
  "点击装备技能。",
  "點擊裝備技能。",
  "Toca Habilidades."
);
add(
  "ui.p2.common.tutorial.open_skill_loadout.title",
  "スキル装備",
  "装备技能",
  "裝備技能",
  "Equipar habilidades"
);
add(
  "ui.p2.common.tutorial.select_dungeon.body",
  "初級の森ダンジョン「緑苔の森」を選択してください。",
  "选择初级森林副本“绿苔森林”。",
  "選擇初級森林地下城「綠苔森林」。",
  "Selecciona la mazmorra de bosque inferior Bosque de Musgo Verde."
);
add(
  "ui.p2.common.tutorial.select_dungeon.title",
  "初級森林ダンジョン",
  "初级森林副本",
  "初級森林地下城",
  "Mazmorra de bosque inferior"
);
add(
  "ui.p2.common.tutorial.select_members.body",
  "一緒に出発する隊員3人を選んでください。",
  "选择一同前往的3名队员。",
  "選擇一同前往的3名隊員。",
  "Elige a los 3 miembros que irán contigo."
);
add(
  "ui.p2.common.tutorial.select_members.title",
  "隊員3人の編成",
  "编制3名队员",
  "編制3名隊員",
  "Formar grupo de 3"
);
add(
  "ui.p2.common.tutorial.select_skill_slot.body",
  "空いている1番目のスキル枠を選択してください。",
  "选择空闲的1号技能格。",
  "選擇空閒的1號技能格。",
  "Selecciona la ranura de habilidad 1 vacía."
);
add(
  "ui.p2.common.tutorial.select_skill_slot.title",
  "空きスキル枠",
  "空闲技能格",
  "空閒技能格",
  "Ranura de habilidad vacía"
);
add(
  "ui.p2.common.tutorial.select_skill_stone.body",
  "魔法使いの固有スキル「火種」で火傷を与えると、「灼熱の核弾」が火傷を延長し、より大きなダメージを与えます。スキル石を選択してください。",
  "法师的固有技能[火种]造成灼伤后，[灼热核弹]能延长灼伤并造成更高伤害。请选择技能石。",
  "魔法師的固有技能[火種]造成灼傷後，[灼熱核彈]能延長灼傷並造成更高傷害。請選擇技能石。",
  "Cuando la habilidad única del mago [Ascua] causa quemadura, [Núcleo ardiente] prolonga la quemadura y causa mayor daño. Selecciona la piedra de habilidad."
);
add(
  "ui.p2.common.tutorial.select_skill_stone.title",
  "スキル連携",
  "技能协同",
  "技能協同",
  "Sinergia de habilidades"
);

// ----------------------------------------------------
// 13. DIALOG BUTTONS (3 rows)
// ----------------------------------------------------
add(
  "ui.p2.dialog.choice",
  "選択肢",
  "选项",
  "選項",
  "Opción"
);
add(
  "ui.p2.dialog.next",
  "次へ",
  "下一步",
  "下一步",
  "Siguiente"
);
add(
  "ui.p2.dialog.skip",
  "会話終了",
  "结束对话",
  "結束對話",
  "Finalizar diálogo"
);

// ----------------------------------------------------
// 14. SETTINGS (26 rows)
// ----------------------------------------------------
add(
  "ui.settings.001",
  "設定",
  "设置",
  "設定",
  "Ajustes"
);
add(
  "ui.settings.004",
  "サウンドと画面効果をお好みに合わせて調整してください。",
  "根据个人喜好调整音量与画面动态效果。",
  "根據個人喜好調整音量與畫面動態效果。",
  "Ajusta el sonido y los movimientos de pantalla a tu gusto."
);
add(
  "ui.settings.005",
  "戻る",
  "返回",
  "返回",
  "Volver"
);
add(
  "ui.settings.006",
  "ゲーム言語",
  "游戏语言",
  "遊戲語言",
  "Idioma del juego"
);
add(
  "ui.settings.007",
  "韓国語",
  "韩语",
  "韓語",
  "Coreano"
);
add(
  "ui.settings.008",
  "英語",
  "英语",
  "英語",
  "Inglés"
);
add(
  "ui.settings.009",
  "言語：",
  "语言：",
  "語言：",
  "Idioma:"
);
add(
  "ui.settings.010",
  "利用可能な言語がありません。",
  "没有可用的语言。",
  "沒有可用的語言。",
  "No hay idiomas disponibles."
);
add(
  "ui.settings.011",
  "主音量",
  "主音量",
  "主音量",
  "Volumen principal"
);
add(
  "ui.settings.012",
  "BGM音量",
  "背景音乐音量",
  "背景音樂音量",
  "Volumen de BGM"
);
add(
  "ui.settings.013",
  "効果音",
  "音效音量",
  "音效音量",
  "Volumen de efectos"
);
add(
  "ui.settings.014",
  "オフ",
  "关",
  "關",
  "Desactivado"
);
add(
  "ui.settings.015",
  "オン",
  "开",
  "開",
  "Activado"
);
add(
  "ui.settings.016",
  "お問い合わせ用アカウントコード",
  "客服咨询账号代码",
  "客服諮詢帳號代碼",
  "Código de cuenta para soporte"
);
add(
  "ui.settings.017",
  "コード選択",
  "选择代码",
  "選擇代碼",
  "Seleccionar código"
);
add(
  "ui.settings.018",
  "お問い合わせの際は、このコードを一緒にお送りください。PCでは入力欄を選択後、Ctrl+A、Ctrl+Cでコピーしてください。",
  "咨询客服时请附上此代码。在PC端选中文本框后，按Ctrl+A和Ctrl+C进行复制。",
  "諮詢客服時請附上此代碼。在PC端選中文本框後，按Ctrl+A和Ctrl+C進行複製。",
  "Incluye este código al contactar con soporte. En PC, selecciona el campo y usa Ctrl+A y Ctrl+C para copiar."
);
add(
  "ui.settings.019",
  "コード確認中・コード選択を押して再確認",
  "正在获取代码 · 点击选择代码重试",
  "正在獲取代碼 · 點擊選擇代碼重試",
  "Cargando código · Pulsa Seleccionar código para reintentar"
);
add(
  "ui.settings.020",
  "画面の揺れを軽減",
  "减弱画面动态",
  "減少畫面動態",
  "Reducir movimiento"
);
add(
  "ui.settings.021",
  "ルール図鑑",
  "规则图鉴",
  "規則圖鑑",
  "Códice de reglas"
);
add(
  "ui.settings.022",
  "戦闘・探検ルールとゲームデータ集",
  "战斗与探险规则及游戏数据合集",
  "戰鬥與探險規則及遊戲資料合集",
  "Compendio de reglas de combate, exploración y datos del juego"
);
add(
  "ui.settings.023",
  "図鑑を開く",
  "打开图鉴",
  "開啟圖鑑",
  "Abrir códice"
);
add(
  "ui.settings.locale.es",
  "スペイン語",
  "西班牙语",
  "西班牙語",
  "Español"
);
add(
  "ui.settings.locale.ja",
  "日本語",
  "日语",
  "日語",
  "Japonés"
);
add(
  "ui.settings.locale.zh_cn",
  "中国語（簡体字）",
  "中文（简体）",
  "中文（簡體）",
  "Chino simplificado"
);
add(
  "ui.settings.locale.zh_tw",
  "中国語（繁体字）",
  "中文（繁体）",
  "中文（繁體）",
  "Chino tradicional"
);
add(
  "ui.settings.platform_language",
  "言語はMSWメニュー → ワールド言語から変更してください。",
  "请在MSW菜单 → 世界语言中更改语言。",
  "請在MSW選單 → 世界語言中更改語言。",
  "Cambia el idioma en el menú de MSW → Idioma del mundo."
);

// ----------------------------------------------------
// 15. SUPPORT / CS (62 rows)
// ----------------------------------------------------
add(
  "ui.support.accept",
  "お問い合わせ対応に必要な情報およびゲーム記録の収集・利用に同意します。",
  "我同意收集并使用处理咨询所需的信息和游戏记录。",
  "我同意收集並使用處理諮詢所需的資訊和遊戲紀錄。",
  "Doy mi consentimiento para la recopilación y uso de la información y registros de juego necesarios para atender mi consulta."
);
add(
  "ui.support.attach",
  "エラー確認用ゲーム記録の添付（任意）",
  "附加用于排查错误的游戏记录（选填）",
  "附加用於排查錯誤的遊戲紀錄（選填）",
  "Adjuntar registro de juego para diagnóstico (opcional)"
);
add(
  "ui.support.body_hint",
  "どこでどのような問題が発生したかご記入ください。（最大600文字）",
  "请描述问题发生的地点与具体情况。（最多600字）",
  "請描述問題發生的地點與具體情況。（最多600字）",
  "Describe dónde ocurrió el problema y qué sucedió (hasta 600 caracteres)."
);
add(
  "ui.support.body_label",
  "お問い合わせ内容",
  "咨询内容",
  "諮詢內容",
  "Mensaje"
);
add(
  "ui.support.BUG",
  "バグ・不具合の報告",
  "漏洞/错误报告",
  "漏洞/錯誤回報",
  "Informe de error o bug"
);
add(
  "ui.support.case_back",
  "お問い合わせに戻る",
  "返回咨询",
  "返回諮詢",
  "Volver a la consulta"
);
add(
  "ui.support.case_complete",
  "統合完了。入力欄のすべてをコピーしてsupport_case_download.htmlに貼り付け、JSONを保存してください。",
  "整合完成。复制输入框全部内容并粘贴至support_case_download.html中保存为JSON。",
  "整合完成。複製輸入框全部內容並貼上至support_case_download.html中儲存為JSON。",
  "Completado. Copia todo el texto en support_case_download.html y guarda el JSON."
);
add(
  "ui.support.case_export",
  "このお問い合わせログをダウンロード",
  "下载此咨询日志",
  "下載此諮詢日誌",
  "Descargar registro de esta consulta"
);
add(
  "ui.support.case_failed",
  "エクスポートを完了できませんでした。Oracle収集サーバーの設定と転送状態を確認し、再度エクスポートしてください。",
  "未能完成导出。请检查Oracle收集服务器设置与传输状态后再试。",
  "未能完成匯出。請檢查Oracle收集伺服器設定與傳輸狀態後再試。",
  "No se pudo completar la exportación. Comprueba la configuración y el estado de transferencia del servidor Oracle e inténtalo de nuevo."
);
add(
  "ui.support.case_hint",
  "内容をすべて選択してコピーし、すべてのパーツを順番に保管してください。再照会データは5分間保持されます。",
  "请全选并复制内容，并按顺序保存所有片段。重新查询的资料将保留5分钟。",
  "請全選並複製內容，並按順序儲存所有片段。重新查詢的資料將保留5分鐘。",
  "Selecciona y copia todo el texto. Guarda cada parte en orden. Los datos caducan tras 5 minutos."
);
add(
  "ui.support.case_next",
  "次のパーツ",
  "下一片段",
  "下一片段",
  "Parte siguiente"
);
add(
  "ui.support.case_prev",
  "前のパーツ",
  "上一片段",
  "上一片段",
  "Parte anterior"
);
add(
  "ui.support.case_preview",
  "プレビュー / 全体グループ（全記録はエクスポートに含まれます）：",
  "预览 / 全部组别（完整记录将包含在导出中）：",
  "預覽 / 全部組別（完整紀錄將包含在匯出中）：",
  "Vista previa / grupos totales (los registros completos se incluyen en la exportación):"
);
add(
  "ui.support.case_purchase",
  "任意：MSW購入ID",
  "选填：MSW购买ID",
  "選填：MSW購買ID",
  "Opcional: ID de compra de MSW"
);
add(
  "ui.support.case_reference",
  "任意：リクエスト、探検、取引ID",
  "选填：请求、探险、交易ID",
  "選填：請求、探險、交易ID",
  "Opcional: ID de solicitud, expedición o transacción"
);
add(
  "ui.support.case_sending",
  "統合記録をOracle保管サーバーへ転送中です。少々お待ちください。",
  "正在将整合记录传输至Oracle存档服务器。请稍候。",
  "正在將整合紀錄傳輸至Oracle存檔伺服器。請稍候。",
  "Enviando registros combinados al servidor de archivo Oracle. Espera un momento."
);
add(
  "ui.support.case_sent",
  "以下のアドレスをコピーしてブラウザに貼り付けてください。5分後に期限切れとなった場合は再リクエストしてください。",
  "请复制以下网址并粘贴至浏览器中。若5分钟后过期请重新申请。",
  "請複製以下網址並貼上至瀏覽器中。若5分鐘後過期請重新申請。",
  "Copia la siguiente dirección en tu navegador. Si caduca tras 5 minutos, vuelve a solicitarla."
);
add(
  "ui.support.case_setup",
  "Oracle収集サーバーの接続設定がありません。該当実行環境のLiveOps転送設定を確認してください。",
  "缺少Oracle收集服务器连接配置。请检查该运行环境的LiveOps传输设置。",
  "缺少Oracle收集伺服器連線設定。請檢查該執行環境的LiveOps傳輸設定。",
  "No hay configuración de conexión con el servidor Oracle. Comprueba los ajustes de transmisión LiveOps de este entorno."
);
add(
  "ui.support.category_label",
  "カテゴリー：",
  "分类：",
  "分類：",
  "Categoría:"
);
add(
  "ui.support.close",
  "閉じる",
  "关闭",
  "關閉",
  "Cerrar"
);
add(
  "ui.support.counts",
  "添付グループ / 容量除外アクション / メモリ上限除外アクション / 期限切れアクション：",
  "附加组别 / 超额排除动作 / 内存上限排除动作 / 过期动作：",
  "附加組別 / 超額排除動作 / 記憶體上限排除動作 / 過期動作：",
  "Grupos adjuntos / acciones omitidas por tamaño / acciones excluidas por memoria / acciones caducadas:"
);
add(
  "ui.support.daily_limited",
  "アカウントあたり1日10件までお問い合わせいただけます。韓国時間の午前0時以降に再度送信してください。",
  "每个账号每天最多可提交10条咨询。请在韩国时间午夜后重新发送。",
  "每個帳號每天最多可提交10條諮詢。請在韓國時間午夜後重新發送。",
  "Cada cuenta puede enviar hasta 10 consultas al día. Vuelve a intentarlo después de la medianoche (hora de Corea)."
);
add(
  "ui.support.details",
  "詳細を見る",
  "查看详情",
  "查看詳情",
  "Ver detalles"
);
add(
  "ui.support.empty",
  "このページに表示するお問い合わせはありません。次のページがある場合は続けてご確認ください。",
  "此页面没有要显示的咨询。若有下一页请继续查看。",
  "此頁面沒有要顯示的諮詢。若有下一頁請繼續查看。",
  "No hay consultas en esta página. Si hay una página siguiente, continúa revisando."
);
add(
  "ui.support.failed",
  "照会できませんでした。しばらくしてから再読み込みしてください。",
  "查询失败。请稍后刷新。",
  "查詢失敗。請稍後重新整理。",
  "No se pudo cargar. Actualiza en unos momentos."
);
add(
  "ui.support.FEEDBACK",
  "ゲーム改善のご意見",
  "游戏改进建议",
  "遊戲改進建議",
  "Sugerencias de mejora"
);
add(
  "ui.support.forbidden",
  "お問い合わせ一覧の閲覧権限がありません。",
  "无权查看咨询收件箱。",
  "無權查看諮詢收件匣。",
  "No tienes permiso para ver el buzón de soporte."
);
add(
  "ui.support.frozen",
  "再送信時は初回送信時の記録と相対時間をそのまま使用します。",
  "重新发送时将沿用首次发送的记录与相对时间。",
  "重新發送時將沿用首次發送的紀錄與相對時間。",
  "Al reintentar se mantendrán el registro y el tiempo relativo del envío inicial."
);
add(
  "ui.support.guide",
  "問題の再現手順をご記入ください。受付完了の案内を確認して初めて送信完了となります。",
  "请提供重现问题的步骤。确认受理完成提示后方为发送成功。",
  "請提供重現問題的步驟。確認受理完成提示後方為發送成功。",
  "Describe los pasos para reproducir el problema. El envío no se completará hasta confirmar la recepción."
);
add(
  "ui.support.inbox",
  "お問い合わせ箱",
  "咨询收件箱",
  "諮詢收件匣",
  "Buzón de soporte"
);
add(
  "ui.support.incident_empty",
  "未記入",
  "未填写",
  "未填寫",
  "No especificado"
);
add(
  "ui.support.incident_guide",
  "追伸：正確でなくても構いません。問題が発生してからおよそどれくらい経過したかをご記入ください。",
  "附言：无需完全准确。请填写问题发生后大致过去了多久。",
  "附言：無需完全準確。請填寫問題發生後大致過去了多久。",
  "Nota: No es necesario que sea exacto. Indica aproximadamente cuánto tiempo ha pasado desde el incidente."
);
add(
  "ui.support.incident_hint",
  "例：約5分前、約1時間前。正確でなくても問題ありません。不明な場合は空欄でも構いません。",
  "例：约5分钟前、约1小时前，不准确也没关系。不清楚可以留空。",
  "例：約5分鐘前、約1小時前，不準確也沒關係。不清楚可以留空。",
  "Ej.: hace unos 5 minutos, hace 1 hora. Un cálculo aproximado basta. Déjalo en blanco si no lo sabes."
);
add(
  "ui.support.incident_label",
  "発生時期（任意）",
  "发生时间（选填）",
  "發生時間（選填）",
  "Momento del incidente (opcional)"
);
add(
  "ui.support.inspect",
  "サーバー記録、アカウント照会",
  "服务器记录、账号查询",
  "伺服器紀錄、帳號查詢",
  "Registros de servidor / Cuenta"
);
add(
  "ui.support.invalid",
  "お問い合わせ内容と同意事項をご確認ください。内容は600文字・1,800バイト、発生時期は80文字・240バイトまでです。",
  "请检查咨询内容与同意事项。内容限制为600字、1,800字节，发生时间限制为80字、240字节。",
  "請檢查諮詢內容與同意事項。內容限制為600字、1,800位元組，發生時間限制為80字、240位元組。",
  "Verifica el mensaje y el consentimiento. Mensaje: hasta 600 caracteres y 1800 bytes; momento del incidente: 80 caracteres y 240 bytes."
);
add(
  "ui.support.loaded",
  "お問い合わせ内容を読み込みました。アカウント照会は現在の保存データを表示します。",
  "已加载咨询内容。账号查询将显示当前存档数据。",
  "已載入諮詢內容。帳號查詢將顯示目前存檔資料。",
  "Se ha cargado la consulta. La inspección de cuenta muestra los datos guardados actuales."
);
add(
  "ui.support.loading",
  "処理中…",
  "处理中…",
  "處理中…",
  "Procesando…"
);
add(
  "ui.support.next",
  "次のリスト",
  "下一列表",
  "下一列表",
  "Página siguiente"
);
add(
  "ui.support.not_attached",
  "記録を添付しない",
  "未附加记录",
  "未附加紀錄",
  "Sin registros adjuntos"
);
add(
  "ui.support.notice",
  "お問い合わせ対応のため、アカウントコード、お問い合わせ内容、発生時期、受付時刻を30日間保管します。選択したゲーム記録はエラー確認のために併せて利用されます。同意を拒否することも可能ですが、お問い合わせの受付のみ制限されゲームの利用には影響ありません。個人情報やパスワードは入力しないでください。",
  "为解决咨询，我们将保留账号代码、咨询内容、发生时间与受理时间30天。所选游戏记录将用于排查错误。您可以拒绝同意，届时仅限制提交咨询，不影响游戏体验。请勿填写个人信息或密码。",
  "為解決諮詢，我們將保留帳號代碼、諮詢內容、發生時間與受理時間30天。所選遊戲紀錄將用於排查錯誤。您可以拒絕同意，屆時僅限制提交諮詢，不影響遊戲體驗。請勿填寫個人資訊或密碼。",
  "Conservamos el código de cuenta, consulta, momento del incidente y fecha de recepción durante 30 días para resolver tu solicitud. Los registros de juego opcionales ayudan a investigar errores. Puedes rechazarlo; solo se limitará el envío de la consulta, no el juego. No introduzcas datos personales ni contraseñas."
);
// Exactly 4 newlines (\n\n twice)
add(
  "ui.support.notice_detail",
  "- お問い合わせ対応のため、アカウントコード、お問い合わせ分野、お問い合わせ内容、発生時期、受付時刻を収集し、受付時刻基準で2時間のゲーム記録を添付します。\n\n- お問い合わせ保存データはMSWに30日間保管され、お問い合わせ通知はDiscordへ送信され、統合記録は開発者管理サーバーに保管されます。\n\n- 同意を拒否することができます。その場合お問い合わせの受付は制限されますが、ゲームの利用には影響ありません。",
  "- 为处理咨询，我们将收集账号代码、咨询类别、咨询内容、发生时间与受理时间，并附带受理时间前2小时的游戏记录。\n\n- 咨询存档将在MSW保留30天，咨询通知将发送至Discord，整合记录将保存在开发者管理服务器中。\n\n- 您可以拒绝同意。虽然咨询提交将受限，但不会影响正常游戏体验。",
  "- 為處理諮詢，我們將收集帳號代碼、諮詢類別、諮詢內容、發生時間與受理時間，並附帶受理時間前2小時的遊戲紀錄。\n\n- 諮詢存檔將在MSW保留30天，諮詢通知將發送至Discord，整合紀錄將保存在開發者管理伺服器中。\n\n- 您可以拒絕同意。雖然諮詢提交將受限，但不會影響正常遊戲體驗。",
  "- Para gestionar tu consulta, recopilamos el código de cuenta, categoría, mensaje, momento del incidente y fecha de recepción, y adjuntamos los registros de juego de las 2 horas anteriores.\n\n- El registro se conservará en MSW durante 30 días. Las notificaciones se enviarán a Discord y los registros combinados se guardarán en el servidor del desarrollador.\n\n- Puedes rechazarlo. Esto impedirá enviar la consulta, pero no afectará a tu experiencia de juego."
);
add(
  "ui.support.OTHER",
  "その他",
  "其他",
  "其他",
  "Otro"
);
add(
  "ui.support.PAYMENT",
  "決済および財貨",
  "支付与货币",
  "支付與貨幣",
  "Pagos y divisas"
);
add(
  "ui.support.preview",
  "添付プレビュー、収集時点基準の経過秒数 / 行動 / 結果 / 繰り返し回数（期間）",
  "附件预览 ， 采集时间点前秒数 / 动作 / 结果 / 重复次数（时段）",
  "附件預覽 ， 採集時間點前秒數 / 動作 / 結果 / 重複次數（時段）",
  "Vista previa de adjunto , segundos antes de captura / acción / resultado / recuento (periodo)"
);
add(
  "ui.support.privacy_hint",
  "名前、連絡先、パスワードなどはお問い合わせに記入しないでください。",
  "请勿在咨询中填写姓名、联系方式或密码等信息。",
  "請勿在諮詢中填寫姓名、聯絡方式或密碼等資訊。",
  "No introduzcas nombres, datos de contacto ni contraseñas en tu consulta."
);
add(
  "ui.support.rate_limited",
  "お問い合わせは30秒間隔で送信できます。しばらくしてから再送信してください。",
  "咨询每隔30秒才可发送一次。请稍后再试。",
  "諮詢每隔30秒才可發送一次。請稍後再試。",
  "Las consultas se pueden enviar cada 30 segundos. Inténtalo de nuevo dentro de unos momentos."
);
// Exactly 3 newlines (\n then \n\n)
add(
  "ui.support.receipt_BUG",
  "貴重なご報告ありがとうございます。\nバグの再現および修正に大変役立ちます。迅速な改善に努めます。\n\n※ ご提案やご報告への個別返信はいたしかねますが、すべての内容をくまなく確認しております。",
  "感谢您的宝贵反馈。\n这对我们重现和修复漏洞非常有帮助。我们将尽快优化改进。\n\n※ 建议与反馈恕无法逐一回复，但我们会认真核实全部内容。",
  "感謝您的寶貴反饋。\n這對我們重現和修復漏洞非常有幫助。我們將盡快優化改進。\n\n※ 建議與反饋恕無法逐一回覆，但我們會認真核實全部內容。",
  "Gracias por tu valioso informe.\nNos ayuda enormemente a reproducir y solucionar errores. Trabajaremos para mejorarlo cuanto antes.\n\nNota: No podemos responder individualmente a cada sugerencia o informe, pero revisamos cada uno con detenimiento."
);
add(
  "ui.support.receipt_confirm",
  "確認",
  "确认",
  "確認",
  "Aceptar"
);
// Exactly 3 newlines (\n then \n\n)
add(
  "ui.support.receipt_FEEDBACK",
  "貴重なご意見ありがとうございます。\nいただいたご提案は開発チームで綿密に検討いたします。\n\n※ ご提案やご報告への個別返信はいたしかねますが、すべての内容をくまなく確認しております。",
  "感谢您的宝贵意见。\n开发团队将认真评估您的建议。\n\n※ 建议与反馈恕无法逐一回复，但我们会认真核实全部内容。",
  "感謝您的寶貴意見。\n開發團隊將認真評估您的建議。\n\n※ 建議與反饋恕無法逐一回覆，但我們會認真核實全部內容。",
  "Gracias por tus valiosos comentarios.\nNuestro equipo de desarrollo revisará detenidamente tu sugerencia.\n\nNota: No podemos responder individualmente a cada sugerencia o informe, pero revisamos cada uno con detenimiento."
);
// Exactly 5 newlines (\n then \n\n then \n then \n)
add(
  "ui.support.receipt_OTHER",
  "お問い合わせいただきありがとうございます。\nいただいた内容は担当者が詳しく確認のうえ対応いたします。\n\n※ 個別対応が必要なお問い合わせは、確認まで営業日基準で1〜2日ほどかかる場合があります。\n※ 個別対応に対する回答は、ゲーム内のポストからご確認いただけます。\n※ ご提案やご報告への個別返信はいたしかねますが、すべての内容をくまなく確認しております。",
  "感谢您的咨询。\n相关负责人将仔细核实您提交的内容并予以处理。\n\n※ 需要单独处理的咨询可能需要约1至2个工作日进行核实。\n※ 针对单独处理的回复可在游戏内邮箱中查看。\n※ 建议与反馈恕无法逐一回复，但我们会认真核实全部内容。",
  "感謝您的諮詢。\n相關負責人將仔細核實您提交的內容並予以處理。\n\n※ 需要單獨處理的諮詢可能需要約1至2個工作天進行核實。\n※ 針對單獨處理的回覆可在遊戲內信箱中查看。\n※ 建議與反饋恕無法逐一回覆，但我們會認真核實全部內容。",
  "Gracias por contactar con nosotros.\nNuestro equipo revisará detenidamente tu consulta para tramitarla.\n\nNota: Las consultas que requieran una acción individual pueden tardar de 1 a 2 días laborables en revisarse.\nLas respuestas sobre acciones individuales se pueden consultar en el buzón del juego.\nNo podemos responder individualmente a cada sugerencia o informe, pero revisamos cada uno con detenimiento."
);
// Exactly 4 newlines (\n then \n\n then \n)
add(
  "ui.support.receipt_PAYMENT",
  "ご不便をおかけして申し訳ございません。\n決済および財貨のエラーは最優先で確認中です。対応が完了次第、ゲーム内のポストにてご案内いたします。\n\n※ 個別対応が必要なお問い合わせは、確認まで営業日基準で1〜2日ほどかかる場合があります。\n※ 個別対応に対する回答は、ゲーム内のポストからご確認いただけます。",
  "给您带来的不便我们深表歉意。\n支付与货币相关问题正在优先核实中。处理完毕后将通过游戏内邮件通知您。\n\n※ 需要单独处理的咨询可能需要约1至2个工作日进行核实。\n※ 针对单独处理的回复可在游戏内邮箱中查看。",
  "給您帶來的不便我們深表歉意。\n支付與貨幣相關問題正在優先核實中。處理完畢後將透過遊戲內信件通知您。\n\n※ 需要單獨處理的諮詢可能需要約1至2個工作天進行核實。\n※ 針對單獨處理的回覆可在遊戲內信箱中查看。",
  "Lamentamos las molestias ocasionadas.\nLos problemas de pagos y divisas se revisan con máxima prioridad. Te avisaremos a través del correo del juego en cuanto se resuelvan.\n\nNota: Las consultas que requieran una acción individual pueden tardar de 1 a 2 días laborables en revisarse.\nLas respuestas sobre acciones individuales se pueden consultar en el buzón del juego."
);
add(
  "ui.support.receipt_title",
  "受付が完了しました。",
  "受理完成。",
  "受理完成。",
  "Se ha recibido tu consulta."
);
add(
  "ui.support.refresh",
  "更新",
  "刷新",
  "重新整理",
  "Actualizar"
);
add(
  "ui.support.retry",
  "同一のお問い合わせを再確認",
  "再次核对相同咨询",
  "再次核對相同諮詢",
  "Reintentar la misma consulta"
);
add(
  "ui.support.select",
  "一覧からお問い合わせを選択してください。「次のリスト」で続けて確認できます。",
  "请从列表中选择咨询。可通过下一列表继续查看。",
  "請從列表中選擇諮詢。可透過下一列表繼續查看。",
  "Selecciona una consulta de la lista. Usa Página siguiente para continuar."
);
add(
  "ui.support.send",
  "送信",
  "发送",
  "發送",
  "Enviar"
);
add(
  "ui.support.sent",
  "運営者のお問い合わせ箱に受け付けました。お問い合わせ番号：",
  "已提交至管理员咨询箱。咨询编号：",
  "已提交至管理員諮詢匣。諮詢編號：",
  "Entregado al buzón de administración. ID de consulta:"
);
add(
  "ui.support.server_records",
  "サーバー支給・取引記録は、下のアカウント照会で別途確認します。添付記録とは記録の出所が異なります。",
  "服务器发放与交易记录请在下方账号查询中单独确认。与附件记录的来源不同。",
  "伺服器發放與交易紀錄請在下方帳號查詢中單獨確認。與附件紀錄的來源不同。",
  "Los registros de concesión del servidor y de comercio se revisan por separado en la inspección de cuenta. Su procedencia es distinta a la de los archivos adjuntos."
);
add(
  "ui.support.title",
  "お問い合わせ",
  "联系客服",
  "聯繫客服",
  "Contactar con soporte"
);
add(
  "ui.support.unconfirmed",
  "受付が確認されませんでした。しばらくしてから「同一のお問い合わせを再確認」を押してください。既存の内容を維持して重複受付を防ぎます。",
  "未确认受理结果。请稍后点击再次核对相同咨询。保留原内容可避免重复提交。",
  "未確認受理結果。請稍後點擊再次核對相同諮詢。保留原內容可避免重複提交。",
  "No se ha confirmado la recepción. Pulsa Reintentar la misma consulta en unos momentos. Se conserva el mensaje original para evitar duplicados."
);
add(
  "ui.support.unverified",
  "添付：クライアント参考記録（決済完了や規約違反の証明ではありません）",
  "附件：客户端参考记录（并非支付完成或违规的证据）",
  "附件：用戶端參考紀錄（並非支付完成或違規的證據）",
  "Adjunto: datos de diagnóstico del cliente (no constituye prueba de pago ni de infracción)"
);

// Write to JSON
const outputPath = path.join(__dirname, "LocaleCoreExperienceData.json");
fs.writeFileSync(outputPath, JSON.stringify(translations, null, 2), "utf8");
console.log(`Successfully generated translations for ${Object.keys(translations).length} keys to ${outputPath}`);

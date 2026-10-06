# -*- coding: utf-8 -*-
import json

trans5 = {
  'ui.league.001': { 'ja': '私たちの遠征隊', 'zh-cn': '我方远征队', 'zh-tw': '我方遠征隊', 'es': 'Nuestra expedición' },
  'ui.league.002': {
    'ja': '遠征隊リーグ · シーズンを準備しています。',
    'zh-cn': '远征队联赛 · 正在筹备赛季。',
    'zh-tw': '遠征隊聯賽 · 正在籌備賽季。',
    'es': 'Liga de expediciones: preparando la temporada.'
  },
  'ui.league.003': { 'ja': 'ラウンド', 'zh-cn': '回合', 'zh-tw': '回合', 'es': 'Ronda' },
  'ui.league.004': { 'ja': '昇格プレーオフ', 'zh-cn': '晋级附加赛', 'zh-tw': '晉級附加賽', 'es': 'Playoff de ascenso' },
  'ui.league.005': { 'ja': '遠征隊リーグ', 'zh-cn': '远征队联赛', 'zh-tw': '遠征隊聯賽', 'es': 'Liga de expediciones' },
  'ui.league.006': { 'ja': '自分の順位', 'zh-cn': '我的排名', 'zh-tw': '我的排名', 'es': 'Mi clasificación' },
  'ui.league.007': { 'ja': 'リーグを進行する', 'zh-cn': '进行联赛比赛', 'zh-tw': '進行聯賽比賽', 'es': 'Jugar partido de liga' },
  'ui.league.008': { 'ja': '進行券チャージ', 'zh-cn': '购买入场券', 'zh-tw': '購買入場券', 'es': 'Recargar pases' },
  'ui.league.009': {
    'ja': 'リーグ進行券をチャージしました。',
    'zh-cn': '已购买联赛入场券。',
    'zh-tw': '已購買聯賽入場券。',
    'es': 'Pase de liga recargado.'
  },
  'ui.league.010': {
    'ja': '今シーズンの試合をすべて終えました。',
    'zh-cn': '本赛季的所有比赛均已完成。',
    'zh-tw': '本賽季的所有比賽均已完成。',
    'es': 'Se han completado todos los partidos de esta temporada.'
  },
  'ui.league.011': {
    'ja': 'リーグ進行券が不足しています。',
    'zh-cn': '联赛入场券不足。',
    'zh-tw': '聯賽入場券不足。',
    'es': 'No hay suficientes pases de liga.'
  },
  'ui.league.012': {
    'ja': '進行券をチャージしています。',
    'zh-cn': '正在购买入场券。',
    'zh-tw': '正在購買入場券。',
    'es': 'Recargando pase de liga.'
  },
  'ui.league.020': { 'ja': 'リーグ出陣編成', 'zh-cn': '联赛出战阵容', 'zh-tw': '聯賽出戰陣容', 'es': 'Alineación para la liga' },
  'ui.league.021': {
    'ja': 'リーグ情報を読み込んでいます。',
    'zh-cn': '正在加载联赛信息。',
    'zh-tw': '正在載入聯賽資訊。',
    'es': 'Cargando información de la liga.'
  },
  'ui.league.022': { 'ja': '編成準備完了', 'zh-cn': '阵容准备就绪', 'zh-tw': '陣容準備就緒', 'es': 'Alineación lista' },
  'ui.league.023': {
    'ja': '出陣を準備しています。',
    'zh-cn': '正在准备出战。',
    'zh-tw': '正在準備出戰。',
    'es': 'Preparando la entrada al combate.'
  },
  'ui.league.024': {
    'ja': 'リクエストを処理できませんでした。',
    'zh-cn': '未能处理请求。',
    'zh-tw': '未能處理請求。',
    'es': 'No se pudo procesar la solicitud.'
  },
  'ui.league.025': {
    'ja': '現在出陣できない隊員です。',
    'zh-cn': '该队员目前无法出战。',
    'zh-tw': '該隊員目前無法出戰。',
    'es': 'Este miembro no puede luchar ahora mismo.'
  },
  'ui.league.026': {
    'ja': '隊員3名を選択してください。',
    'zh-cn': '必须选择3名队员。',
    'zh-tw': '必須選擇3名隊員。',
    'es': 'Debes seleccionar exactamente 3 miembros.'
  },
  'ui.league.027': { 'ja': '空きスロット', 'zh-cn': '空栏位', 'zh-tw': '空欄位', 'es': 'Ranura vacía' },
  'ui.league.028': { 'ja': '隊員リスト', 'zh-cn': '队员列表', 'zh-tw': '隊員清單', 'es': 'Lista de miembros' },
  'ui.league.029': { 'ja': '編成戦闘力', 'zh-cn': '阵容战斗力', 'zh-tw': '陣容戰鬥力', 'es': 'Poder de combate de la alineación' },
  'ui.league.030': {
    'ja': '相手チーム情報がありません。',
    'zh-cn': '暂无对手队伍数据。',
    'zh-tw': '暫無對手隊伍數據。',
    'es': 'No hay datos del equipo rival.'
  },
  'ui.league.031': { 'ja': '勝点', 'zh-cn': '积分', 'zh-tw': '積分', 'es': 'Puntos' },
  'ui.league.032': { 'ja': 'ラウンド', 'zh-cn': '回合', 'zh-tw': '回合', 'es': 'Ronda' },
  'ui.league.033': { 'ja': '登場テーマ', 'zh-cn': '登场主题', 'zh-tw': '登場主題', 'es': 'Temáticas activas' },
  'ui.league.034': { 'ja': '進行券', 'zh-cn': '入场券', 'zh-tw': '入場券', 'es': 'Pases' },
  'ui.league.035': { 'ja': '位', 'zh-cn': '名', 'zh-tw': '名', 'es': '.º' },
  'ui.league.036': { 'ja': '自動進行', 'zh-cn': '自动进行', 'zh-tw': '自動進行', 'es': 'Progreso automático' },
  'ui.league.037': {
    'ja': '進行中の探検があります。その探検を終えてから出陣してください。',
    'zh-cn': '有正在进行的探险，请在完成后再出战。',
    'zh-tw': '有正在進行的探險，請在完成後再出戰。',
    'es': 'Hay una exploración en curso. Complétala antes de participar.'
  },
  'ui.league.038': {
    'ja': 'すでに開始したリーグ戦があります。その試合を終えてから出陣してください。',
    'zh-cn': '已有进行中的联赛比赛，请在完成后再出战。',
    'zh-tw': '已有進行中的聯賽比賽，請在完成後再出戰。',
    'es': 'Ya hay un partido de liga abierto. Termínalo antes de participar.'
  },
  'ui.league.039': { 'ja': '選択済み', 'zh-cn': '已选择', 'zh-tw': '已選擇', 'es': 'Seleccionado' },
  'ui.league.040': { 'ja': '出陣可能', 'zh-cn': '可出战', 'zh-tw': '可出戰', 'es': 'Disponible' },
  'ui.league.041': { 'ja': '出陣不可', 'zh-cn': '不可出战', 'zh-tw': '不可出戰', 'es': 'No disponible' },
  'ui.league.042': { 'ja': 'リーグ戦探検結果', 'zh-cn': '联赛探险结果', 'zh-tw': '聯賽探險結果', 'es': 'Resultados del partido de liga' },
  'ui.league.043': { 'ja': '全体順位変動', 'zh-cn': '总排名变动', 'zh-tw': '總排名變動', 'es': 'Actualización de clasificación' },
  'ui.league.044': { 'ja': '探検スコア', 'zh-cn': '探险得分', 'zh-tw': '探險得分', 'es': 'Puntuación de exploración' },
  'ui.league.045': { 'ja': '獲得勝点', 'zh-cn': '获得积分', 'zh-tw': '獲得積分', 'es': 'Puntos obtenidos' },
  'ui.league.046': { 'ja': '次へ', 'zh-cn': '下一步', 'zh-tw': '下一步', 'es': 'Siguiente' },
  'ui.league.047': { 'ja': '確認', 'zh-cn': '确认', 'zh-tw': '確認', 'es': 'Confirmar' },
  'ui.league.048': { 'ja': '順位変動', 'zh-cn': '排名变动', 'zh-tw': '排名變動', 'es': 'Cambio de puesto' },
  'ui.league.050': { 'ja': '昇格プレーオフ枠', 'zh-cn': '晋级附加赛区', 'zh-tw': '晉級附加賽區', 'es': 'Zona de playoff' },
  'ui.league.052': { 'ja': 'スキップ', 'zh-cn': '跳过', 'zh-tw': '跳過', 'es': 'Omitir' },
  'ui.league.055': { 'ja': '基本スコア', 'zh-cn': '基础得分', 'zh-tw': '基礎得分', 'es': 'Puntuación base' },
  'ui.league.056': { 'ja': '資源スコア', 'zh-cn': '资源得分', 'zh-tw': '資源得分', 'es': 'Puntuación de recursos' },
  'ui.league.057': { 'ja': 'トークンスコア', 'zh-cn': '代币得分', 'zh-tw': '代幣得分', 'es': 'Puntuación de fichas' },
  'ui.league.058': { 'ja': 'ライバル遠征隊撃破', 'zh-cn': '击败对手远征队', 'zh-tw': '擊敗對手遠征隊', 'es': 'Expediciones rivales derrotadas' },
  'ui.league.060': {
    'ja': '順位     遠征隊                                                試合             勝点                探検成果',
    'zh-cn': '排名     远征队                                                场次             积分                探险成果',
    'zh-tw': '排名     遠征隊                                                場次             積分                探險成果',
    'es': 'Puesto   Expedición                                            Partidos         Puntos              Rendimiento'
  },
  'ui.league.061': { 'ja': '報酬箱を開ける', 'zh-cn': '开启奖励宝箱', 'zh-tw': '開啟獎勵寶箱', 'es': 'Abrir cofre de recompensas' },
  'ui.league.062': { 'ja': '報酬箱', 'zh-cn': '奖励宝箱', 'zh-tw': '獎勵寶箱', 'es': 'Cofre de recompensas' },
  'ui.league.063': {
    'ja': '箱を1つ選んで開けてください。残りの箱の中身も後で公開されます。',
    'zh-cn': '请挑选并开启一个宝箱。其余宝箱中的内容随后也将揭晓。',
    'zh-tw': '請挑選並開啟一個寶箱。其餘寶箱中的內容隨後也將揭曉。',
    'es': 'Elige un cofre para abrir. El contenido de los demás cofres se revelará después.'
  },
  'ui.league.064': { 'ja': '獲得', 'zh-cn': '获得', 'zh-tw': '獲得', 'es': 'Obtenido' },
  'ui.league.065': { 'ja': '取り逃した報酬', 'zh-cn': '错过的奖励', 'zh-tw': '錯過的獎勵', 'es': 'No obtenido' },
  'ui.league.066': { 'ja': '箱を開けています...', 'zh-cn': '正在打开宝箱...', 'zh-tw': '正在打開寶箱...', 'es': 'Abriendo...' },
  'ui.league.067': {
    'ja': '箱を開けられませんでした。もう一度選んでください。',
    'zh-cn': '无法开启宝箱，请重新选择。',
    'zh-tw': '無法開啟寶箱，請重新選擇。',
    'es': 'No se pudo abrir el cofre. Por favor, elige de nuevo.'
  },
  'ui.league.068': { 'ja': '報酬を受け取りました。', 'zh-cn': '已领取奖励。', 'zh-tw': '已領取獎勵。', 'es': 'Recompensa recibida.' },
  'ui.league.069': {
    'ja': 'リーグシーズン報酬を受け取りました。',
    'zh-cn': '已领取联赛赛季奖励。',
    'zh-tw': '已領取聯賽賽季獎勵。',
    'es': 'Recompensa de la temporada de liga recibida.'
  },
  'ui.league.070': { 'ja': '報酬を受け取る', 'zh-cn': '领取奖励', 'zh-tw': '領取獎勵', 'es': 'Reclamar recompensa' },
  'ui.league.071': { 'ja': 'シーズン報酬', 'zh-cn': '赛季奖励', 'zh-tw': '賽季獎勵', 'es': 'Recompensa de la temporada' },
  'ui.league.072': { 'ja': 'シーズン報酬獲得', 'zh-cn': '获得赛季奖励', 'zh-tw': '獲得賽季獎勵', 'es': 'Recompensa de la temporada obtenida' },
  'ui.league.073': {
    'ja': '上位{n}チーム昇格',
    'zh-cn': '前{n}名队伍晋级',
    'zh-tw': '前{n}名隊伍晉級',
    'es': 'Los {n} mejores equipos ascienden'
  },
  'ui.league.074': { 'ja': '試合', 'zh-cn': '场次', 'zh-tw': '場次', 'es': 'Partidos' },
  'ui.league.075': { 'ja': '合計スコア', 'zh-cn': '总积分', 'zh-tw': '總積分', 'es': 'Puntuación total' },
  'ui.league.076': { 'ja': '進出', 'zh-cn': '晋级', 'zh-tw': '晉級', 'es': 'Clasificado' },
  'ui.league.077': { 'ja': 'プレーオフ昇格！', 'zh-cn': '附加赛晋级！', 'zh-tw': '附加賽晉級！', 'es': '¡Ascenso en el playoff!' },
  'ui.league.078': {
    'ja': 'プレーオフ終了 · 残留',
    'zh-cn': '附加赛结束 · 保留席位',
    'zh-tw': '附加賽結束 · 保留席位',
    'es': 'Playoff finalizado · Permanencia'
  },
  'ui.league.079': { 'ja': '進行券なしで参加', 'zh-cn': '无需入场券参赛', 'zh-tw': '無需入場券參賽', 'es': 'Entrada sin pase' },
  'ui.league.column_name': { 'ja': '遠征隊', 'zh-cn': '远征队', 'zh-tw': '遠征隊', 'es': 'Expedición' },
  'ui.league.column_played': { 'ja': '試合', 'zh-cn': '场次', 'zh-tw': '場次', 'es': 'Partidos' },
  'ui.league.column_points': { 'ja': '勝点', 'zh-cn': '积分', 'zh-tw': '積分', 'es': 'Puntos' },
  'ui.league.column_rank': { 'ja': '順位', 'zh-cn': '排名', 'zh-tw': '排名', 'es': 'Puesto' },
  'ui.league.column_score': { 'ja': '探検成果', 'zh-cn': '探险成果', 'zh-tw': '探險成果', 'es': 'Rendimiento' },
  'ui.league.diamond_roster_confirm': { 'ja': '主力メンバー登録', 'zh-cn': '登记主力队员', 'zh-tw': '登記主力隊員', 'es': 'Registrar plantilla principal' },
  'ui.league.diamond_roster_prompt': {
    'ja': 'リーグの主力メンバー3名を選んでください',
    'zh-cn': '请选出联赛的3名主力队员',
    'zh-tw': '請選出聯賽的3名主力隊員',
    'es': 'Selecciona tres miembros principales para tu equipo de la liga'
  },
  'ui.league.score_breakdown': { 'ja': '探検スコア内訳', 'zh-cn': '探险得分明细', 'zh-tw': '探險得分明細', 'es': 'Desglose de puntuación' },
  'ui.league.tier_change_detail': {
    'ja': '{tier} {rank}位でシーズン終了',
    'zh-cn': '{tier} 第{rank}名结束赛季',
    'zh-tw': '{tier} 第{rank}名結束賽季',
    'es': 'Temporada finalizada en el puesto #{rank} de {tier}'
  },
  'ui.league.tier_change_next': {
    'ja': '来シーズンは{tier}から始まります',
    'zh-cn': '下赛季将从{tier}开始',
    'zh-tw': '下賽季將從{tier}開始',
    'es': 'La próxima temporada comienza en {tier}'
  },
  'ui.league.tier_change_promoted': { 'ja': '昇格！', 'zh-cn': '晋级！', 'zh-tw': '晉級！', 'es': '¡Ascenso!' },
  'ui.league.tier_change_relegated': { 'ja': '降格', 'zh-cn': '降级', 'zh-tw': '降級', 'es': 'Descenso' },
  'ui.league.tier_change_stayed': { 'ja': '残留', 'zh-cn': '保级', 'zh-tw': '保級', 'es': 'Permanencia' },
  'ui.league.verdict_promoted': {
    'ja': 'シーズン終了 · {tier}昇格確定！',
    'zh-cn': '赛季结束 · 确定晋级至{tier}！',
    'zh-tw': '賽季結束 · 確定晉級至{tier}！',
    'es': 'Fin de temporada · ¡Ascenso a {tier} confirmado!'
  },
  'ui.league.verdict_relegated': {
    'ja': 'シーズン終了 · {tier}降格',
    'zh-cn': '赛季结束 · 降级至{tier}',
    'zh-tw': '賽季結束 · 降級至{tier}',
    'es': 'Fin de temporada · Descenso a {tier}'
  },
  'ui.league.verdict_stayed': {
    'ja': 'シーズン終了 · {tier}残留',
    'zh-cn': '赛季结束 · 保留在{tier}',
    'zh-tw': '賽季結束 · 保留在{tier}',
    'es': 'Fin de temporada · Permanencia en {tier}'
  },
  'ui.league.zone_promote': {
    'ja': '上位{n}位昇格',
    'zh-cn': '前{n}名晋级',
    'zh-tw': '前{n}名晉級',
    'es': 'Los {n} primeros ascienden'
  },
  'ui.league.zone_relegate': {
    'ja': '{n}位以下降格',
    'zh-cn': '第{n}名及以下降级',
    'zh-tw': '第{n}名及以下降級',
    'es': 'Puesto #{n} e inferiores descienden'
  }
}

with open('tools/msw/translations/batches/trans_b5.json', 'w', encoding='utf-8') as f:
    json.dump(trans5, f, ensure_ascii=False, indent=2)

print(f"Wrote trans_b5.json: {len(trans5)} items")

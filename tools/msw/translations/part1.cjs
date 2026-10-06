"use strict";

const part1 = {
  "ui.asset.002": {
    "ja": "自動探検の精算完了",
    "zh-cn": "自动探险结算完成",
    "zh-tw": "自動探險結算完成",
    "es": "Liquidación de exploración automática completada"
  },
  "ui.asset.003": {
    "ja": "選択方針: 安全優先",
    "zh-cn": "选择方针: 安全优先",
    "zh-tw": "選擇方針: 安全優先",
    "es": "Pauta de selección: Prioridad a la seguridad"
  },
  "ui.asset.004": {
    "ja": "派遣開始",
    "zh-cn": "派遣开始",
    "zh-tw": "派遣開始",
    "es": "Iniciar despacho"
  },
  "ui.asset.005": {
    "ja": "小隊の行動方針を選択してください",
    "zh-cn": "请选择小队的行动方针",
    "zh-tw": "請選擇小隊的行動方針",
    "es": "Elige la pauta de acción del escuadrón"
  },
  "ui.asset.006": {
    "ja": "選択した小隊は方針に従って自動で探検し、残り時間は小隊現況で確認できます。",
    "zh-cn": "所选小队将根据方针自动探险，剩余时间可在小队现状中确认。",
    "zh-tw": "所選小隊將根據方針自動探險，剩餘時間可在小隊現狀中確認。",
    "es": "El escuadrón seleccionado explorará automáticamente según las pautas, y el tiempo restante se puede consultar en el estado del escuadrón."
  },
  "ui.asset.007": {
    "ja": "次の行動",
    "zh-cn": "下一步行动",
    "zh-tw": "下一步行動",
    "es": "Siguiente acción"
  },
  "ui.asset.008": {
    "ja": "再生完了",
    "zh-cn": "播放完成",
    "zh-tw": "播放完成",
    "es": "Reproducción completada"
  },
  "ui.asset.009": {
    "ja": "1倍",
    "zh-cn": "1倍",
    "zh-tw": "1倍",
    "es": "1x"
  },
  "ui.asset.010": {
    "ja": "2倍",
    "zh-cn": "2倍",
    "zh-tw": "2倍",
    "es": "2x"
  },
  "ui.asset.011": {
    "ja": "4倍",
    "zh-cn": "4倍",
    "zh-tw": "4倍",
    "es": "4x"
  },
  "ui.asset.012": {
    "ja": "自動探検の再生準備中",
    "zh-cn": "正在准备播放自动探险",
    "zh-tw": "正在準備播放自動探險",
    "es": "Preparando reproducción de exploración automática"
  },
  "ui.asset.013": {
    "ja": "自動探検派遣",
    "zh-cn": "自动探险派遣",
    "zh-tw": "自動探險派遣",
    "es": "Despacho de exploración automática"
  },
  "ui.asset.014": {
    "ja": "自動探検キャンセル",
    "zh-cn": "取消自动探险",
    "zh-tw": "取消自動探險",
    "es": "Cancelar exploración automática"
  },
  "ui.asset.015": {
    "ja": "キャンセルすると探検を開始していない状態に戻ります。",
    "zh-cn": "取消后将返回未开始探险的状态。",
    "zh-tw": "取消後將返回未開始探險的狀態。",
    "es": "Si cancelas, volverás al estado anterior a iniciar la exploración."
  },
  "ui.asset.016": {
    "ja": "探検結果を受け取る",
    "zh-cn": "领取探险结果",
    "zh-tw": "領取探險結果",
    "es": "Reclamar resultados de exploración"
  },
  "ui.asset.017": {
    "ja": "他のメニューを利用しても自動探検は継続して進行します。",
    "zh-cn": "使用其他菜单时，自动探险仍会继续进行。",
    "zh-tw": "使用其他選單時，自動探險仍會繼續進行。",
    "es": "La exploración automática continúa aunque uses otros menús."
  },
  "ui.asset.018": {
    "ja": "状態の更新",
    "zh-cn": "刷新状态",
    "zh-tw": "重新整理狀態",
    "es": "Actualizar estado"
  },
  "ui.asset.019": {
    "ja": "派遣状態を確認中...",
    "zh-cn": "正在确认派遣状态...",
    "zh-tw": "正在確認派遣狀態...",
    "es": "Comprobando estado de despacho..."
  },
  "ui.asset.020": {
    "ja": "隊員記録",
    "zh-cn": "队员记录",
    "zh-tw": "隊員記錄",
    "es": "Registro de miembros"
  },
  "ui.asset.022": {
    "ja": "現役",
    "zh-cn": "现役",
    "zh-tw": "現役",
    "es": "En servicio activo"
  },
  "ui.asset.023": {
    "ja": "探検記録を読み込み中です。",
    "zh-cn": "正在加载探险记录。",
    "zh-tw": "正在載入探險記錄。",
    "es": "Cargando registros de exploración."
  },
  "ui.asset.024": {
    "ja": "引退",
    "zh-cn": "退役",
    "zh-tw": "退休",
    "es": "Retirado"
  },
  "ui.asset.026": {
    "ja": "サーバーから隊員情報を確認します。",
    "zh-cn": "正在从服务器确认队员信息。",
    "zh-tw": "正在從伺服器確認隊員資訊。",
    "es": "Comprobando información de miembros desde el servidor."
  },
  "ui.asset.027": {
    "ja": "Lv.1",
    "zh-cn": "Lv.1",
    "zh-tw": "Lv.1",
    "es": "Nv.1"
  },
  "ui.asset.028": {
    "ja": "次へ",
    "zh-cn": "下一步",
    "zh-tw": "下一步",
    "es": "Siguiente"
  },
  "ui.asset.029": {
    "ja": "前へ",
    "zh-cn": "上一步",
    "zh-tw": "上一步",
    "es": "Anterior"
  },
  "ui.asset.030": {
    "ja": "名前変更",
    "zh-cn": "改名",
    "zh-tw": "改名",
    "es": "Cambiar nombre"
  },
  "ui.asset.031": {
    "ja": "所持 0 / 15",
    "zh-cn": "持有 0 / 15",
    "zh-tw": "持有 0 / 15",
    "es": "En posesión 0 / 15"
  },
  "ui.asset.032": {
    "ja": "外見プレビュー",
    "zh-cn": "外观预览",
    "zh-tw": "外觀預覽",
    "es": "Vista previa de apariencia"
  },
  "ui.asset.033": {
    "ja": "顔 1 / 3",
    "zh-cn": "脸部 1 / 3",
    "zh-tw": "臉部 1 / 3",
    "es": "Rostro 1 / 3"
  },
  "ui.asset.034": {
    "ja": "ヘア 1 / 3",
    "zh-cn": "发型 1 / 3",
    "zh-tw": "髮型 1 / 3",
    "es": "Peinado 1 / 3"
  },
  "ui.asset.036": {
    "ja": "教官の性格確定",
    "zh-cn": "教官倾向确定",
    "zh-tw": "確定教官性格",
    "es": "Confirmar personalidad del instructor"
  },
  "ui.asset.037": {
    "ja": "教官の性格候補",
    "zh-cn": "教官倾向候选",
    "zh-tw": "教官性格候選",
    "es": "Candidatos a personalidad del instructor"
  },
  "ui.asset.038": {
    "ja": "衣装 1 / 3",
    "zh-cn": "服装 1 / 3",
    "zh-tw": "服裝 1 / 3",
    "es": "Atuendo 1 / 3"
  },
  "ui.asset.041": {
    "ja": "外見保存 · トークン 1",
    "zh-cn": "保存外观 · 代币 1",
    "zh-tw": "儲存外觀 · 代幣 1",
    "es": "Guardar apariencia · Ficha 1"
  },
  "ui.asset.042": {
    "ja": "翼 · なし",
    "zh-cn": "翅膀 · 无",
    "zh-tw": "翅膀 · 無",
    "es": "Alas · Ninguna"
  },
  "ui.asset.043": {
    "ja": "隊員記録 · 忠誠度 · 外見",
    "zh-cn": "队员记录 · 忠诚度 · 外观",
    "zh-tw": "隊員記錄 · 忠誠度 · 外觀",
    "es": "Registro de miembros · Lealtad · Apariencia"
  },
  "ui.asset.044": {
    "ja": "前の段階",
    "zh-cn": "上一步骤",
    "zh-tw": "上一步驟",
    "es": "Paso anterior"
  },
  "ui.asset.045": {
    "ja": "小隊の現況を読み込み中です。",
    "zh-cn": "正在加载小队现状。",
    "zh-tw": "正在載入小隊現狀。",
    "es": "Cargando el estado del escuadrón."
  },
  "ui.asset.049": {
    "ja": "ランクとダンジョンを選択してください",
    "zh-cn": "请选择阶级和副本",
    "zh-tw": "請選擇階級與地下城",
    "es": "Elige la división y la mazmorra"
  },
  "ui.asset.050": {
    "ja": "選択完了",
    "zh-cn": "选择完成",
    "zh-tw": "選擇完成",
    "es": "Selección completada"
  },
  "ui.asset.057": {
    "ja": "選択 0 / 3",
    "zh-cn": "选择 0 / 3",
    "zh-tw": "選擇 0 / 3",
    "es": "Seleccionar 0 / 3"
  },
  "ui.asset.068": {
    "ja": "サーバー接続中",
    "zh-cn": "正在连接服务器",
    "zh-tw": "正在連線伺服器",
    "es": "Conectando al servidor"
  },
  "ui.asset.069": {
    "ja": "1 / 3  小隊現況",
    "zh-cn": "1 / 3  小队现状",
    "zh-tw": "1 / 3  小隊現狀",
    "es": "1 / 3  Estado del escuadrón"
  },
  "ui.asset.070": {
    "ja": "ダンジョンを探検する",
    "zh-cn": "探险副本",
    "zh-tw": "探險地下城",
    "es": "Explorar mazmorra"
  },
  "ui.asset.073": {
    "ja": "所持隊員 · ドラッグして探索",
    "zh-cn": "持有队员 · 拖动进行探索",
    "zh-tw": "持有隊員 · 拖曳進行探索",
    "es": "Miembros en posesión · Arrastra para explorar"
  },
  "ui.asset.076": {
    "ja": "キャラクター",
    "zh-cn": "角色",
    "zh-tw": "角色",
    "es": "Personaje"
  },
  "ui.asset.077": {
    "ja": "能力値",
    "zh-cn": "能力值",
    "zh-tw": "能力值",
    "es": "Atributos"
  },
  "ui.asset.078": {
    "ja": "状態",
    "zh-cn": "状态",
    "zh-tw": "狀態",
    "es": "Estado"
  },
  "ui.asset.079": {
    "ja": "武器\n防具\n装飾品",
    "zh-cn": "武器\n防具\n饰品",
    "zh-tw": "武器\n防具\n飾品",
    "es": "Arma\nArmadura\nAccesorio"
  },
  "ui.asset.080": {
    "ja": "現在の装備",
    "zh-cn": "当前装备",
    "zh-tw": "當前裝備",
    "es": "Equipo actual"
  },
  "ui.asset.081": {
    "ja": "被ダメージ軽減の計算",
    "zh-cn": "伤害减免计算",
    "zh-tw": "傷害減免計算",
    "es": "Cálculo de reducción de daño"
  },
  "ui.asset.082": {
    "ja": "装備売却",
    "zh-cn": "出售装备",
    "zh-tw": "出售裝備",
    "es": "Vender equipo"
  },
  "ui.asset.083": {
    "ja": "装備",
    "zh-cn": "装备",
    "zh-tw": "裝備",
    "es": "Equipar"
  },
  "ui.asset.084": {
    "ja": "アイテム情報",
    "zh-cn": "道具信息",
    "zh-tw": "道具資訊",
    "es": "Información del objeto"
  },
  "ui.asset.085": {
    "ja": "所持なし",
    "zh-cn": "未持有",
    "zh-tw": "未持有",
    "es": "Vacío"
  },
  "ui.asset.086": {
    "ja": "所持なし",
    "zh-cn": "未持有",
    "zh-tw": "未持有",
    "es": "Vacío"
  },
  "ui.asset.088": {
    "ja": "所持なし",
    "zh-cn": "未持有",
    "zh-tw": "未持有",
    "es": "Vacío"
  },
  "ui.asset.089": {
    "ja": "スロット解除",
    "zh-cn": "卸下槽位",
    "zh-tw": "卸下欄位",
    "es": "Desequipar ranura"
  },
  "ui.asset.130": {
    "ja": "使用する",
    "zh-cn": "使用",
    "zh-tw": "使用",
    "es": "Usar"
  },
  "ui.asset.132": {
    "ja": "カスタム保存",
    "zh-cn": "自定义保存",
    "zh-tw": "自訂儲存",
    "es": "Guardado personalizado"
  },
  "ui.asset.133": {
    "ja": "成長方式の変更",
    "zh-cn": "更改养成方式",
    "zh-tw": "更改成長方式",
    "es": "Cambiar método de crecimiento"
  },
  "ui.asset.134": {
    "ja": "伝承補助剤",
    "zh-cn": "传承辅助剂",
    "zh-tw": "傳承補助劑",
    "es": "Potenciador de herencia"
  },
  "ui.asset.135": {
    "ja": "AGI · 補助",
    "zh-cn": "AGI · 辅助",
    "zh-tw": "AGI · 輔助",
    "es": "AGI · Secundario"
  },
  "ui.asset.136": {
    "ja": "現在の方針",
    "zh-cn": "当前方针",
    "zh-tw": "當前方針",
    "es": "Pauta actual"
  },
  "ui.asset.137": {
    "ja": "INT · その他",
    "zh-cn": "INT · 其他",
    "zh-tw": "INT · 其他",
    "es": "INT · Otro"
  },
  "ui.asset.138": {
    "ja": "LUCK · その他",
    "zh-cn": "LUCK · 其他",
    "zh-tw": "LUCK · 其他",
    "es": "LUCK · Otro"
  },
  "ui.asset.139": {
    "ja": "2回目の上昇確率",
    "zh-cn": "第二次提升概率",
    "zh-tw": "第二次提升機率",
    "es": "Probabilidad de segundo aumento"
  },
  "ui.asset.140": {
    "ja": "SENSE · 補助",
    "zh-cn": "SENSE · 辅助",
    "zh-tw": "SENSE · 輔助",
    "es": "SENSE · Secundario"
  },
  "ui.asset.141": {
    "ja": "STR · 主力",
    "zh-cn": "STR · 主力",
    "zh-tw": "STR · 主力",
    "es": "STR · Principal"
  },
  "ui.asset.142": {
    "ja": "成長方針の編集",
    "zh-cn": "编辑养成方针",
    "zh-tw": "編輯成長方針",
    "es": "Editar pauta de crecimiento"
  },
  "ui.asset.143": {
    "ja": "VIT · 主力",
    "zh-cn": "VIT · 主力",
    "zh-tw": "VIT · 主力",
    "es": "VIT · Principal"
  },
  "ui.asset.144": {
    "ja": "探検編成プリセット2 · 3人",
    "zh-cn": "探险编队预设2 · 3人",
    "zh-tw": "探險編隊預設2 · 3人",
    "es": "Preajuste de exploración 2 · 3 miembros"
  },
  "ui.asset.145": {
    "ja": "3人編成を保存",
    "zh-cn": "保存3人编队",
    "zh-tw": "儲存3人編隊",
    "es": "Guardar formación de 3 miembros"
  },
  "ui.asset.146": {
    "ja": "隊員選択",
    "zh-cn": "选择队员",
    "zh-tw": "選擇隊員",
    "es": "Seleccionar miembro"
  },
  "ui.asset.147": {
    "ja": "隊員選択",
    "zh-cn": "选择队员",
    "zh-tw": "選擇隊員",
    "es": "Seleccionar miembro"
  },
  "ui.asset.148": {
    "ja": "隊員選択",
    "zh-cn": "选择队员",
    "zh-tw": "選擇隊員",
    "es": "Seleccionar miembro"
  },
  "ui.asset.149": {
    "ja": "隊員選択",
    "zh-cn": "选择队员",
    "zh-tw": "選擇隊員",
    "es": "Seleccionar miembro"
  },
  "ui.asset.150": {
    "ja": "編成プリセット2",
    "zh-cn": "编队预设2",
    "zh-tw": "編隊預設2",
    "es": "Preajuste de formación 2"
  },
  "ui.asset.151": {
    "ja": "探検編成プリセット3 · 3人",
    "zh-cn": "探险编队预设3 · 3人",
    "zh-tw": "探險編隊預設3 · 3人",
    "es": "Preajuste de exploración 3 · 3 miembros"
  },
  "ui.asset.152": {
    "ja": "編成プリセット3",
    "zh-cn": "编队预设3",
    "zh-tw": "編隊預設3",
    "es": "Preajuste de formación 3"
  },
  "ui.asset.153": {
    "ja": "探検で素早く選択するための3人編成プリセットです。レイドやチャンピオンシップの事前編成ではありません。",
    "zh-cn": "这是在探险中快速选择的3人编队预设。并非团队副本和冠军联赛的预先编队。",
    "zh-tw": "這是在探險中快速選擇的3人編隊預設。並非團隊副本和冠軍聯賽的預先編隊。",
    "es": "Estos preajustes de 3 miembros son para elegir rápidamente al explorar. No son alineaciones de incursión ni de campeonato."
  },
  "ui.asset.154": {
    "ja": "探検編成プリセット1 · 3人",
    "zh-cn": "探险编队预设1 · 3人",
    "zh-tw": "探險編隊預設1 · 3人",
    "es": "Preajuste de exploración 1 · 3 miembros"
  },
  "ui.asset.156": {
    "ja": "編成",
    "zh-cn": "编队",
    "zh-tw": "編隊",
    "es": "Formación"
  },
  "ui.asset.158": {
    "ja": "エラー",
    "zh-cn": "错误",
    "zh-tw": "錯誤",
    "es": "Error"
  },
  "ui.asset.159": {
    "ja": "冒険者の情報を読み込み中…",
    "zh-cn": "正在加载冒险者信息…",
    "zh-tw": "正在載入冒險家資訊…",
    "es": "Cargando información del aventurero…"
  },
  "ui.asset.160": {
    "ja": "メル  0",
    "zh-cn": "金币  0",
    "zh-tw": "楓幣  0",
    "es": "Meso  0"
  },
  "ui.asset.161": {
    "ja": "リオン",
    "zh-cn": "里昂",
    "zh-tw": "里昂",
    "es": "Leone"
  },
  "ui.asset.162": {
    "ja": "ガーディアン",
    "zh-cn": "守护者",
    "zh-tw": "守護者",
    "es": "Guardián"
  },
  "ui.asset.163": {
    "ja": "ダンジョン探検隊",
    "zh-cn": "副本探险队",
    "zh-tw": "地下城探險隊",
    "es": "Expedición a la mazmorra"
  },
  "ui.asset.164": {
    "ja": "ルミ",
    "zh-cn": "露米",
    "zh-tw": "露米",
    "es": "Rumi"
  },
  "ui.asset.165": {
    "ja": "メイジ",
    "zh-cn": "法师",
    "zh-tw": "法師",
    "es": "Mago"
  },
  "ui.asset.166": {
    "ja": "ロビン",
    "zh-cn": "罗宾",
    "zh-tw": "羅賓",
    "es": "Robin"
  },
  "ui.asset.167": {
    "ja": "3人の冒険者とともに森のスライムを突破しましょう！",
    "zh-cn": "与三位冒险者一起突破森林史莱姆吧！",
    "zh-tw": "與三位冒險家一起突破森林史萊姆吧！",
    "es": "¡Supera a los slimes del bosque con tres aventureros!"
  },
  "ui.asset.168": {
    "ja": "運営メニュー",
    "zh-cn": "运营菜单",
    "zh-tw": "營運選單",
    "es": "Menú de operaciones"
  },
  "ui.asset.171": {
    "ja": "探検完了！",
    "zh-cn": "探险完成！",
    "zh-tw": "探險完成！",
    "es": "¡Exploración completada!"
  },
  "ui.asset.172": {
    "ja": "報酬を受け取って戻る",
    "zh-cn": "领取奖励并返回",
    "zh-tw": "領取獎勵並返回",
    "es": "Reclamar recompensa y volver"
  },
  "ui.asset.173": {
    "ja": "M",
    "zh-cn": "M",
    "zh-tw": "M",
    "es": "M"
  },
  "ui.asset.174": {
    "ja": "探検成功\nメル +100",
    "zh-cn": "探险成功\n金币 +100",
    "zh-tw": "探險成功\n楓幣 +100",
    "es": "Exploración exitosa\nMeso +100"
  },
  "ui.asset.184": {
    "ja": "サーバーで処理中…",
    "zh-cn": "服务器处理中…",
    "zh-tw": "伺服器處理中…",
    "es": "Procesando en el servidor…"
  }
};

module.exports = part1;

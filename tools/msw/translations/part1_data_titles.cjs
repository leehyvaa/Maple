"use strict";

const categoryTranslations = {
  "아이템 상세": {
    "en": "Item Details",
    "ja": "アイテム詳細",
    "zh-cn": "物品详情",
    "zh-tw": "物品詳情",
    "es": "Detalles del objeto"
  },
  "RecruitRevealUI": {
    "ja": "RecruitRevealUI",
    "zh-cn": "RecruitRevealUI",
    "zh-tw": "RecruitRevealUI",
    "es": "RecruitRevealUI"
  },
  "BackgroundShowcaseUI": {
    "ja": "BackgroundShowcaseUI",
    "zh-cn": "BackgroundShowcaseUI",
    "zh-tw": "BackgroundShowcaseUI",
    "es": "BackgroundShowcaseUI"
  },
  "MakerSystemOverlayUI": {
    "ja": "MakerSystemOverlayUI",
    "zh-cn": "MakerSystemOverlayUI",
    "zh-tw": "MakerSystemOverlayUI",
    "es": "MakerSystemOverlayUI"
  },
  "AccountResetOverlayUI": {
    "ja": "AccountResetOverlayUI",
    "zh-cn": "AccountResetOverlayUI",
    "zh-tw": "AccountResetOverlayUI",
    "es": "AccountResetOverlayUI"
  },
  "BossVictoryUI": {
    "ja": "BossVictoryUI",
    "zh-cn": "BossVictoryUI",
    "zh-tw": "BossVictoryUI",
    "es": "BossVictoryUI"
  },

  "AutoExplorationUI": {
    "ja": "AutoExplorationUI",
    "zh-cn": "AutoExplorationUI",
    "zh-tw": "AutoExplorationUI",
    "es": "AutoExplorationUI"
  },
  "탐험·전투·결과": {
    "ja": "探検・戦闘・結果",
    "zh-cn": "探险·战斗·结果",
    "zh-tw": "探險·戰鬥·結果",
    "es": "Exploración, combate y resultados"
  },
  "이적 시장": {
    "ja": "移籍市場",
    "zh-cn": "转会市场",
    "zh-tw": "轉會市場",
    "es": "Mercado de transferencias"
  },
  "정비·창고": {
    "ja": "整備・倉庫",
    "zh-cn": "整备·仓库",
    "zh-tw": "整備·倉庫",
    "es": "Mantenimiento y almacén"
  },
  "RewardSummaryUI": {
    "ja": "RewardSummaryUI",
    "zh-cn": "RewardSummaryUI",
    "zh-tw": "RewardSummaryUI",
    "es": "RewardSummaryUI"
  },
  "임무·업적": {
    "ja": "任務・実績",
    "zh-cn": "任务·成就",
    "zh-tw": "任務·成就",
    "es": "Misiones y logros"
  },
  "탐험 출발": {
    "ja": "探検出発",
    "zh-cn": "探险出发",
    "zh-tw": "探險出發",
    "es": "Iniciar exploración"
  },
  "마나 정제소": {
    "en": "Mana Refinery",
    "ja": "マナ精製所",
    "zh-cn": "魔力精炼所",
    "zh-tw": "魔力精煉所",
    "es": "Refinería de maná"
  },
  "제작소": {
    "en": "Workshop",
    "ja": "工房",
    "zh-cn": "制作所",
    "zh-tw": "製作所",
    "es": "Taller"
  },
  "마법 각인": {
    "ja": "魔法刻印",
    "zh-cn": "魔法铭刻",
    "zh-tw": "魔法銘刻",
    "es": "Grabado mágico"
  },
  "외형": {
    "ja": "外見",
    "zh-cn": "外观",
    "zh-tw": "外觀",
    "es": "Apariencia"
  },
  "치료소·스카우트": {
    "ja": "治療所・スカウト",
    "zh-cn": "治疗所·招募",
    "zh-tw": "治療所·招募",
    "es": "Clínica y reclutamiento"
  },
  "본부": {
    "ja": "本部",
    "zh-cn": "总部",
    "zh-tw": "總部",
    "es": "Cuartel general"
  },
  "전투 상태": {
    "ja": "戦闘状態",
    "zh-cn": "战斗状态",
    "zh-tw": "戰鬥狀態",
    "es": "Estado de combate"
  },
  "고유·전승 스킬 선택": {
    "ja": "固有・伝承スキル選択",
    "zh-cn": "固有·传承技能选择",
    "zh-tw": "固有·傳承技能選擇",
    "es": "Selección de habilidad única y heredada"
  },
  "수동 탐험·미니게임": {
    "ja": "手動探検・ミニゲーム",
    "zh-cn": "手动探险·小游戏",
    "zh-tw": "手動探險·小遊戲",
    "es": "Exploración manual y minijuegos"
  },
  "GMMessageBannerUI": {
    "ja": "GMMessageBannerUI",
    "zh-cn": "GMMessageBannerUI",
    "zh-tw": "GMMessageBannerUI",
    "es": "GMMessageBannerUI"
  },
  "획득·스킬 연출": {
    "ja": "獲得・スキル演出",
    "zh-cn": "获得·技能演出",
    "zh-tw": "獲得·技能演出",
    "es": "Efectos de obtención y habilidad"
  },
  "RewardAcquireUI": {
    "ja": "RewardAcquireUI",
    "zh-cn": "RewardAcquireUI",
    "zh-tw": "RewardAcquireUI",
    "es": "RewardAcquireUI"
  },
  "유저 문의": {
    "ja": "ユーザーサポート",
    "zh-cn": "玩家咨询",
    "zh-tw": "玩家諮詢",
    "es": "Consultas de usuario"
  },
  "LiveOpsEventBoardUI": {
    "ja": "LiveOpsEventBoardUI",
    "zh-cn": "LiveOpsEventBoardUI",
    "zh-tw": "LiveOpsEventBoardUI",
    "es": "LiveOpsEventBoardUI"
  },
  "리그 경기 결과": {
    "ja": "リーグ試合結果",
    "zh-cn": "联赛比赛结果",
    "zh-tw": "聯賽比賽結果",
    "es": "Resultados del combate de liga"
  },
  "ExpeditionProfileUI": {
    "ja": "ExpeditionProfileUI",
    "zh-cn": "ExpeditionProfileUI",
    "zh-tw": "ExpeditionProfileUI",
    "es": "ExpeditionProfileUI"
  },
  "CommonBackgroundUI": {
    "ja": "CommonBackgroundUI",
    "zh-cn": "CommonBackgroundUI",
    "zh-tw": "CommonBackgroundUI",
    "es": "CommonBackgroundUI"
  },
  "우편함": {
    "ja": "メールボックス",
    "zh-cn": "邮箱",
    "zh-tw": "信箱",
    "es": "Buzón"
  },
  "튜토리얼": {
    "ja": "チュートリアル",
    "zh-cn": "新手教程",
    "zh-tw": "新手教學",
    "es": "Tutorial"
  },
  "리그 참가": {
    "ja": "リーグ参加",
    "zh-cn": "参加联赛",
    "zh-tw": "參加聯賽",
    "es": "Participación en la liga"
  },
  "숙련도 투입": {
    "ja": "熟練度投入",
    "zh-cn": "投入熟练度",
    "zh-tw": "投入熟練度",
    "es": "Asignación de maestría"
  },
  "상점": {
    "ja": "商店",
    "zh-cn": "商店",
    "zh-tw": "商店",
    "es": "Tienda"
  },
  "FeatureIntroCardUI": {
    "ja": "FeatureIntroCardUI",
    "zh-cn": "FeatureIntroCardUI",
    "zh-tw": "FeatureIntroCardUI",
    "es": "FeatureIntroCardUI"
  },
  "RuleCodexUI": {
    "ja": "RuleCodexUI",
    "zh-cn": "RuleCodexUI",
    "zh-tw": "RuleCodexUI",
    "es": "RuleCodexUI"
  },
  "알림·거래 영수증": {
    "ja": "通知・取引領収書",
    "zh-cn": "通知·交易收据",
    "zh-tw": "通知·交易收據",
    "es": "Notificaciones y recibos de transacción"
  },
  "DialogUI": {
    "ja": "DialogUI",
    "zh-cn": "DialogUI",
    "zh-tw": "DialogUI",
    "es": "DialogUI"
  },
  "CombatReportUI": {
    "ja": "CombatReportUI",
    "zh-cn": "CombatReportUI",
    "zh-tw": "CombatReportUI",
    "es": "CombatReportUI"
  },
  "리그 순위·시즌 보상": {
    "ja": "リーグ順位・シーズン報酬",
    "zh-cn": "联赛排名·赛季奖励",
    "zh-tw": "聯賽排名·賽季獎勵",
    "es": "Clasificación de liga y recompensas de temporada"
  },
  "HelpOverlayUI": {
    "ja": "HelpOverlayUI",
    "zh-cn": "HelpOverlayUI",
    "zh-tw": "HelpOverlayUI",
    "es": "HelpOverlayUI"
  },
  "토스트": {
    "ja": "トースト",
    "zh-cn": "提示框",
    "zh-tw": "提示框",
    "es": "Notificación flotante"
  },
  "스킬 교체": {
    "ja": "スキル入替",
    "zh-cn": "技能替换",
    "zh-tw": "技能更換",
    "es": "Cambio de habilidad"
  },
  "MutationDifficultyEditUI": {
    "ja": "MutationDifficultyEditUI",
    "zh-cn": "MutationDifficultyEditUI",
    "zh-tw": "MutationDifficultyEditUI",
    "es": "MutationDifficultyEditUI"
  },
  "일러스트 로딩": {
    "ja": "イラストローディング",
    "zh-cn": "插画加载",
    "zh-tw": "插畫載入",
    "es": "Pantalla de carga ilustrada"
  }
};

const rightTranslations = {
  "기본 화면": {
    "ja": "メイン画面",
    "zh-cn": "主界面",
    "zh-tw": "主介面",
    "es": "Pantalla principal"
  }
};

function translateTitle(ko) {
  const parts = ko.split(" / ");
  const left = parts[0].trim();
  const right = parts.length > 1 ? parts.slice(1).join(" / ").trim() : "";

  const leftTrans = categoryTranslations[left];
  if (!leftTrans) {
    throw new Error("Missing category translation for left side: " + left);
  }

  const res = { "ja": "", "zh-cn": "", "zh-tw": "", "es": "" };
  for (const lang of ["ja", "zh-cn", "zh-tw", "es"]) {
    let r = right;
    if (rightTranslations[right] && rightTranslations[right][lang]) {
      r = rightTranslations[right][lang];
    }
    res[lang] = right ? `${leftTrans[lang]} / ${r}` : leftTrans[lang];
  }
  return res;
}

module.exports = {
  translateTitle,
  categoryTranslations
};

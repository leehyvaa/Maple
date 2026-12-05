"use strict";

const fs = require("node:fs");
const path = require("node:path");
const { readCsv } = require("./builders/dataset_generation_support.cjs");
const { validateRow, TARGET_LOCALES } = require("./_locale_merge_validate.cjs");

const translations = {
  // --- Entitlements ---
  "entitlement.appearance_token": {
    "ja": "外見トークン",
    "zh-cn": "外观代币",
    "zh-tw": "外觀代幣",
    "es": "Ficha de apariencia"
  },
  "entitlement.cosmetic_unlock": {
    "ja": "外見装飾解放",
    "zh-cn": "外观装饰解锁",
    "zh-tw": "外觀裝飾解鎖",
    "es": "Desbloqueo cosmético"
  },
  "entitlement.dimension_crystal": {
    "ja": "次元の結晶",
    "zh-cn": "次元结晶",
    "zh-tw": "次元結晶",
    "es": "Cristal dimensional"
  },
  "entitlement.expedition_emblem": {
    "ja": "イベント遠征隊マーク",
    "zh-cn": "活动远征队徽章",
    "zh-tw": "活動遠征隊徽章",
    "es": "Emblema de expedición de evento"
  },
  "entitlement.inheritance_booster": {
    "ja": "伝承補助剤",
    "zh-cn": "传承辅助剂",
    "zh-tw": "傳承補助劑",
    "es": "Potenciador de herencia"
  },
  "entitlement.inheritance_booster_free": {
    "ja": "伝承補助剤",
    "zh-cn": "传承辅助剂",
    "zh-tw": "傳承補助劑",
    "es": "Potenciador de herencia"
  },
  "entitlement.major_remedy": {
    "ja": "重傷回復薬",
    "zh-cn": "重伤恢复剂",
    "zh-tw": "重傷恢復劑",
    "es": "Remedio para heridas graves"
  },
  "entitlement.minor_remedy": {
    "ja": "軽傷回復薬",
    "zh-cn": "轻伤恢复剂",
    "zh-tw": "輕傷恢復劑",
    "es": "Remedio para heridas leves"
  },
  "entitlement.monthly_pass": {
    "ja": "遠征隊支援契約",
    "zh-cn": "远征队支援契约",
    "zh-tw": "遠征隊支援契約",
    "es": "Contrato de apoyo de expedición"
  },
  "entitlement.promotion_speed_ticket": {
    "ja": "時間加速器",
    "zh-cn": "时间加速器",
    "zh-tw": "時間加速器",
    "es": "Acelerador temporal"
  },
  "entitlement.rename_token": {
    "ja": "名前変更券",
    "zh-cn": "改名券",
    "zh-tw": "改名券",
    "es": "Boleto de cambio de nombre"
  },
  "entitlement.roster_slots": {
    "ja": "隊員定員拡張",
    "zh-cn": "队员上限扩展",
    "zh-tw": "隊員上限擴展",
    "es": "Expansión de capacidad de miembros"
  },
  "entitlement.scout_instant_ticket": {
    "ja": "時間加速器",
    "zh-cn": "时间加速器",
    "zh-tw": "時間加速器",
    "es": "Acelerador temporal"
  },
  "entitlement.scout_instant_ticket_free": {
    "ja": "時間加速器",
    "zh-cn": "时间加速器",
    "zh-tw": "時間加速器",
    "es": "Acelerador temporal"
  },
  "entitlement.scout_ticket": {
    "ja": "スカウト券",
    "zh-cn": "招募券",
    "zh-tw": "招募券",
    "es": "Boleto de reclutamiento"
  },
  "entitlement.scout_ticket_free": {
    "ja": "スカウト券",
    "zh-cn": "招募券",
    "zh-tw": "招募券",
    "es": "Boleto de reclutamiento"
  },

  // --- Shop Currencies ---
  "shop.currency.dimension_crystal": {
    "ja": "次元の結晶",
    "zh-cn": "次元结晶",
    "zh-tw": "次元結晶",
    "es": "Cristal dimensional"
  },
  "shop.currency.expedition_token": {
    "ja": "遠征隊トークン",
    "zh-cn": "远征队代币",
    "zh-tw": "遠征隊代幣",
    "es": "Ficha de expedición"
  },
  "shop.currency.paid_dimension_crystal": {
    "ja": "有料次元の結晶",
    "zh-cn": "付费次元结晶",
    "zh-tw": "有費次元結晶",
    "es": "Cristal dimensional de pago"
  },
  "shop.currency.world_coin": {
    "ja": "ワールドコイン",
    "zh-cn": "世界币",
    "zh-tw": "世界幣",
    "es": "Moneda mundial"
  },

  // --- Shop Products ---
  "shop.product.1bfmevq54.description": {
    "ja": "次元の結晶チャージ商品です。",
    "zh-cn": "次元结晶充值商品。",
    "zh-tw": "次元結晶儲值商品。",
    "es": "Paquete de recarga de Cristales dimensionales."
  },
  "shop.product.1bfmevq54.grant": {
    "ja": "次元の結晶2個",
    "zh-cn": "2个次元结晶",
    "zh-tw": "2個次元結晶",
    "es": "2 Cristales dimensionales"
  },
  "shop.product.1bfmevq54.name": {
    "ja": "次元の結晶2個",
    "zh-cn": "2个次元结晶",
    "zh-tw": "2個次元結晶",
    "es": "2 Cristales dimensionales"
  },
  "shop.product.3cxxh0i1h.description": {
    "ja": "次元の結晶チャージ商品です。",
    "zh-cn": "次元结晶充值商品。",
    "zh-tw": "次元結晶儲值商品。",
    "es": "Paquete de recarga de Cristales dimensionales."
  },
  "shop.product.3cxxh0i1h.grant": {
    "ja": "次元の結晶125個",
    "zh-cn": "125个次元结晶",
    "zh-tw": "125個次元結晶",
    "es": "125 Cristales dimensionales"
  },
  "shop.product.3cxxh0i1h.name": {
    "ja": "次元の結晶125個",
    "zh-cn": "125个次元结晶",
    "zh-tw": "125個次元結晶",
    "es": "125 Cristales dimensionales"
  },
  "shop.product.bga2uuq8n.description": {
    "ja": "次元の結晶チャージ商品です。",
    "zh-cn": "次元结晶充值商品。",
    "zh-tw": "次元結晶儲值商品。",
    "es": "Paquete de recarga de Cristales dimensionales."
  },
  "shop.product.bga2uuq8n.grant": {
    "ja": "次元の結晶82個",
    "zh-cn": "82个次元结晶",
    "zh-tw": "82個次元結晶",
    "es": "82 Cristales dimensionales"
  },
  "shop.product.bga2uuq8n.name": {
    "ja": "次元の結晶82個",
    "zh-cn": "82个次元结晶",
    "zh-tw": "82個次元結晶",
    "es": "82 Cristales dimensionales"
  },
  "shop.product.cash_appearance_token.description": {
    "ja": "隊員の外見を変更する利用券です。",
    "zh-cn": "变更队员外观的使用券。",
    "zh-tw": "變更隊員外觀的使用券。",
    "es": "Un boleto para cambiar la apariencia de un miembro."
  },
  "shop.product.cash_appearance_token.grant": {
    "ja": "外見トークン1個",
    "zh-cn": "1个外观代币",
    "zh-tw": "1個外觀代幣",
    "es": "1 ficha de apariencia"
  },
  "shop.product.cash_appearance_token.name": {
    "ja": "外見変更券",
    "zh-cn": "外观变更券",
    "zh-tw": "外觀變更券",
    "es": "Boleto de cambio de apariencia"
  },
  "shop.product.cash_engraving_chaos.description": {
    "ja": "選択した装備の刻印スロットにランダムなオプションを付与します。",
    "zh-cn": "为所选装备的铭刻槽位赋予随机属性。",
    "zh-tw: ": "為所選裝備的銘刻槽位賦予隨機屬性。",
    "zh-tw": "為所選裝備的銘刻槽位賦予隨機屬性。",
    "es": "Otorga una opción aleatoria a la ranura de grabado del equipo seleccionado."
  },
  "shop.product.cash_engraving_chaos.grant": {
    "ja": "混沌の魔法刻印の書1個",
    "zh-cn": "1个混沌魔法铭刻卷轴",
    "zh-tw": "1個混沌魔法銘刻卷軸",
    "es": "1 pergamino de grabado del caos"
  },
  "shop.product.cash_engraving_chaos.name": {
    "ja": "混沌の魔法刻印の書",
    "zh-cn": "混沌魔法铭刻卷轴",
    "zh-tw": "混沌魔法銘刻卷軸",
    "es": "Pergamino de grabado del caos"
  },
  "shop.product.cash_engraving_refine.description": {
    "ja": "選択した刻印ソケットのオプションを維持したまま数値を再抽選します。基本再設定には10,000メルが必要で、数値が低下する可能性があります。保護再設定には計50,000メルが必要で、数値の低下を防ぎます。",
    "zh-cn": "保留所选铭刻插槽的属性并重新抽取数值。基础重置需要10,000金币，数值可能会下降。保护重置共需50,000金币，可防止数值下降。",
    "zh-tw": "保留所選銘刻插槽的屬性並重新抽取數值。基礎重置需要10,000楓幣，數值可能會下降。保護重置共需50,000楓幣，可防止數值下降。",
    "es": "Mantiene la opción de la ranura de grabado seleccionada y vuelve a sortear su valor. El restablecimiento básico cuesta 10.000 Mesos y el valor puede disminuir. El restablecimiento protegido cuesta 50.000 Mesos en total y evita que el valor disminuya."
  },
  "shop.product.cash_engraving_refine.grant": {
    "ja": "魔法刻印精製石1個",
    "zh-cn": "1个魔法铭刻精炼石",
    "zh-tw": "1個魔法銘刻精煉石",
    "es": "1 piedra de refinamiento de grabado"
  },
  "shop.product.cash_engraving_refine.name": {
    "ja": "魔法刻印精製石",
    "zh-cn": "魔法铭刻精炼石",
    "zh-tw": "魔法銘刻精煉石",
    "es": "Piedra de refinamiento de grabado"
  },
  "shop.product.cash_inheritance_booster.description": {
    "ja": "次の教官伝承判定の成功率を上げます。",
    "zh-cn": "提高下一次教官传承判定的成功率。",
    "zh-tw": "提高下一次教官傳承判定的成功率。",
    "es": "Aumenta la probabilidad de éxito de la próxima prueba de herencia de instructor."
  },
  "shop.product.cash_inheritance_booster.grant": {
    "ja": "伝承補助剤1個",
    "zh-cn": "1个传承辅助剂",
    "zh-tw": "1個傳承補助劑",
    "es": "1 potenciador de herencia"
  },
  "shop.product.cash_inheritance_booster.name": {
    "ja": "伝承補助剤",
    "zh-cn": "传承辅助剂",
    "zh-tw": "傳承補助劑",
    "es": "Potenciador de herencia"
  },
  "shop.product.cash_major_remedy.description": {
    "ja": "重傷の隊員を直ちに正常状態に回復させます。",
    "zh-cn": "立即将重伤队员恢复至正常状态。",
    "zh-tw": "立即將重傷隊員恢復至正常狀態。",
    "es": "Restaura de inmediato a un miembro con heridas graves al estado normal."
  },
  "shop.product.cash_major_remedy.grant": {
    "ja": "重傷回復薬1個",
    "zh-cn": "1个重伤恢复剂",
    "zh-tw": "1個重傷恢復劑",
    "es": "1 remedio para heridas graves"
  },
  "shop.product.cash_major_remedy.name": {
    "ja": "重傷回復薬",
    "zh-cn": "重伤恢复剂",
    "zh-tw": "重傷恢復劑",
    "es": "Remedio para heridas graves"
  },
  "shop.product.cash_mastery_stone.description": {
    "ja": "スロットスキルの熟練度を上げる材料のセットです。",
    "zh-cn": "提升槽位技能熟练度的材料组合包。",
    "zh-tw": "提升槽位技能熟練度的材料組合包。",
    "es": "Un lote de materiales para aumentar la maestría de habilidades de ranura."
  },
  "shop.product.cash_mastery_stone.grant": {
    "ja": "熟練の石10個",
    "zh-cn": "10个熟练之石",
    "zh-tw": "10個熟練之石",
    "es": "10 piedras de maestría"
  },
  "shop.product.cash_mastery_stone.name": {
    "ja": "熟練の石セット",
    "zh-cn": "熟练之石组合包",
    "zh-tw": "熟練之石組合包",
    "es": "Lote de piedras de maestría"
  },
  "shop.product.cash_minor_remedy.description": {
    "ja": "軽傷の隊員を直ちに正常状態に回復させます。",
    "zh-cn": "立即将轻伤队员恢复至正常状态。",
    "zh-tw": "立即將輕傷隊員恢復至正常狀態。",
    "es": "Restaura de inmediato a un miembro con heridas leves al estado normal."
  },
  "shop.product.cash_minor_remedy.grant": {
    "ja": "軽傷回復薬1個",
    "zh-cn": "1个轻伤恢复剂",
    "zh-tw": "1個輕傷恢復劑",
    "es": "1 remedio para heridas leves"
  },
  "shop.product.cash_minor_remedy.name": {
    "ja": "軽傷回復薬",
    "zh-cn": "轻伤恢复剂",
    "zh-tw": "輕傷恢復劑",
    "es": "Remedio para heridas leves"
  },
  "shop.product.cash_monthly_pass.description": {
    "ja": "30日間、毎日のログイン時に無料次元の結晶2個支給・一般探検メル1.5倍。有料次元の結晶でのみ購入可能で、支給される次元の結晶は無料次元の結晶です。",
    "zh-cn": "30天内每日登录赠送2个免费次元结晶·普通探险金币1.5倍。仅限使用付费次元结晶购买，每日发放的次元结晶为免费次元结晶。",
    "zh-tw": "30天內每日登入贈送2個免費次元結晶·普通探險楓幣1.5倍。僅限使用有費次元結晶購買，每日發放的次元結晶為免費次元結晶。",
    "es": "Durante 30 días, recibe 2 Cristales dimensionales gratuitos por inicio de sesión diario y 1,5 veces más Mesos en exploraciones normales. Solo se puede comprar con Cristales dimensionales de pago; los Cristales dimensionales otorgados son gratuitos."
  },
  "shop.product.cash_monthly_pass.grant": {
    "ja": "遠征隊支援契約（30日）",
    "zh-cn": "远征队支援契约（30天）",
    "zh-tw": "遠征隊支援契約（30天）",
    "es": "Contrato de apoyo de expedición (30 días)"
  },
  "shop.product.cash_monthly_pass.name": {
    "ja": "遠征隊支援契約（30日）",
    "zh-cn": "远征队支援契约（30天）",
    "zh-tw": "遠征隊支援契約（30天）",
    "es": "Contrato de apoyo de expedición (30 días)"
  },
  "shop.product.cash_promotion_speed.description": {
    "ja": "進行中の昇格またはスカウト1件を直ちに完了します。使用時に1個消費します。",
    "zh-cn": "立即完成1项进行中的晋级或招募。使用时消耗1个。",
    "zh-tw": "立即完成1項進行中的晉級或招募。使用時消耗1個。",
    "es": "Completa al instante 1 ascenso o reclutamiento en curso. Consume 1 unidad al usarse."
  },
  "shop.product.cash_promotion_speed.grant": {
    "ja": "時間加速器1個",
    "zh-cn": "1个时间加速器",
    "zh-tw": "1個時間加速器",
    "es": "1 acelerador temporal"
  },
  "shop.product.cash_promotion_speed.name": {
    "ja": "時間加速器",
    "zh-cn": "时间加速器",
    "zh-tw": "時間加速器",
    "es": "Acelerador temporal"
  },
  "shop.product.cash_rename_token.description": {
    "ja": "隊員の名前を変更する利用券です。",
    "zh-cn": "变更队员名字的使用券。",
    "zh-tw": "變更隊員名稱的使用券。",
    "es": "Un boleto para cambiar el nombre de un miembro."
  },
  "shop.product.cash_rename_token.grant": {
    "ja": "名前変更券1個",
    "zh-cn": "1张改名券",
    "zh-tw": "1張改名券",
    "es": "1 boleto de cambio de nombre"
  },
  "shop.product.cash_rename_token.name": {
    "ja": "名前変更券",
    "zh-cn": "改名券",
    "zh-tw": "改名券",
    "es": "Boleto de cambio de nombre"
  },
  "shop.product.cash_roster_slot.description": {
    "ja": "所持可能な隊員の定員を1枠拡張します。",
    "zh-cn": "拥有的队员上限增加1个名额。",
    "zh-tw": "擁有的隊員上限增加1個名額。",
    "es": "Aumenta la capacidad máxima de miembros en 1 espacio."
  },
  "shop.product.cash_roster_slot.grant": {
    "ja": "隊員定員+1",
    "zh-cn": "队员上限+1",
    "zh-tw": "隊員上限+1",
    "es": "Capacidad de miembros +1"
  },
  "shop.product.cash_roster_slot.name": {
    "ja": "隊員定員拡張",
    "zh-cn": "队员上限扩展",
    "zh-tw": "隊員上限擴展",
    "es": "Expansión de capacidad de miembros"
  },
  "shop.product.cash_scout_instant.description": {
    "ja": "進行中の昇格またはスカウト1件を直ちに完了します。使用時に1個消費します。",
    "zh-cn": "立即完成1项进行中的晋级或招募。使用时消耗1个。",
    "zh-tw": "立即完成1項進行中的晉級或招募。使用時消耗1個。",
    "es": "Completa al instante 1 ascenso o reclutamiento en curso. Consume 1 unidad al usarse."
  },
  "shop.product.cash_scout_instant.grant": {
    "ja": "時間加速器1個",
    "zh-cn": "1个时间加速器",
    "zh-tw": "1個時間加速器",
    "es": "1 acelerador temporal"
  },
  "shop.product.cash_scout_instant.name": {
    "ja": "時間加速器",
    "zh-cn": "时间加速器",
    "zh-tw": "時間加速器",
    "es": "Acelerador temporal"
  },
  "shop.product.cash_scout_ticket.description": {
    "ja": "新しい隊員を探すために使用します。",
    "zh-cn": "用于寻找新队员。",
    "zh-tw": "用於尋找新隊員。",
    "es": "Se usa para buscar a un nuevo miembro."
  },
  "shop.product.cash_scout_ticket.grant": {
    "ja": "スカウト券1個",
    "zh-cn": "1张招募券",
    "zh-tw": "1張招募券",
    "es": "1 boleto de reclutamiento"
  },
  "shop.product.cash_scout_ticket.name": {
    "ja": "スカウト券",
    "zh-cn": "招募券",
    "zh-tw": "招募券",
    "es": "Boleto de reclutamiento"
  },
  "shop.product.cash_wing_aurora.description": {
    "ja": "キャラクター作成には含まれない専用の翼の装飾です。",
    "zh-cn": "不包含在角色创建中的专属翅膀装饰。",
    "zh-tw": "不包含在角色創建中的專屬翅膀裝飾。",
    "es": "Decoración exclusiva de alas no incluida en la creación de personajes."
  },
  "shop.product.cash_wing_aurora.grant": {
    "ja": "オーロラエンジェルの翼（永久所持）",
    "zh-cn": "永久拥有极光天使之翼",
    "zh-tw": "永久擁有極光天使之翼",
    "es": "Alas de ángel aurora permanentes"
  },
  "shop.product.cash_wing_aurora.name": {
    "ja": "オーロラエンジェルの翼",
    "zh-cn": "极光天使之翼",
    "zh-tw": "極光天使之翼",
    "es": "Alas de ángel aurora"
  },
  "shop.product.dcw2gcwb3.description": {
    "ja": "次元の結晶チャージ商品です。",
    "zh-cn": "次元结晶充值商品。",
    "zh-tw": "次元結晶儲值商品。",
    "es": "Paquete de recarga de Cristales dimensionales."
  },
  "shop.product.dcw2gcwb3.grant": {
    "ja": "次元の結晶8個",
    "zh-cn": "8个次元结晶",
    "zh-tw": "8個次元結晶",
    "es": "8 Cristales dimensionales"
  },
  "shop.product.dcw2gcwb3.name": {
    "ja": "次元の結晶8個",
    "zh-cn": "8个次元结晶",
    "zh-tw": "8個次元結晶",
    "es": "8 Cristales dimensionales"
  },
  "shop.product.gx06mgnn4.description": {
    "ja": "次元の結晶チャージ商品です。",
    "zh-cn": "次元结晶充值商品。",
    "zh-tw": "次元結晶儲值商品。",
    "es": "Paquete de recarga de Cristales dimensionales."
  },
  "shop.product.gx06mgnn4.grant": {
    "ja": "次元の結晶250個",
    "zh-cn": "250个次元结晶",
    "zh-tw": "250個次元結晶",
    "es": "250 Cristales dimensionales"
  },
  "shop.product.gx06mgnn4.name": {
    "ja": "次元の結晶250個",
    "zh-cn": "250个次元结晶",
    "zh-tw": "250個次元結晶",
    "es": "250 Cristales dimensionales"
  },
  "shop.product.rnvs9za2e.description": {
    "ja": "次元の結晶チャージ商品です。",
    "zh-cn": "次元结晶充值商品。",
    "zh-tw": "次元結晶儲值商品。",
    "es": "Paquete de recarga de Cristales dimensionales."
  },
  "shop.product.rnvs9za2e.grant": {
    "ja": "次元の結晶35個",
    "zh-cn": "35个次元结晶",
    "zh-tw": "35個次元結晶",
    "es": "35 Cristales dimensionales"
  },
  "shop.product.rnvs9za2e.name": {
    "ja": "次元の結晶35個",
    "zh-cn": "35个次元结晶",
    "zh-tw": "35個次元結晶",
    "es": "35 Cristales dimensionales"
  },
  "shop.product.supply_appearance_token.description": {
    "ja": "隊員の外見を変更する利用券です。",
    "zh-cn": "变更队员外观的使用券。",
    "zh-tw": "變更隊員外觀的使用券。",
    "es": "Un boleto para cambiar la apariencia de un miembro."
  },
  "shop.product.supply_appearance_token.grant": {
    "ja": "外見トークン1個",
    "zh-cn": "1个外观代币",
    "zh-tw": "1個外觀代幣",
    "es": "1 ficha de apariencia"
  },
  "shop.product.supply_appearance_token.name": {
    "ja": "外見変更券",
    "zh-cn": "外观变更券",
    "zh-tw": "外觀變更券",
    "es": "Boleto de cambio de apariencia"
  },
  "shop.product.supply_inheritance_booster.description": {
    "ja": "教官伝承判定にのみ適用される便利アイテムです。",
    "zh-cn": "仅适用于教官传承判定的便利道具。",
    "zh-tw": "僅適用於教官傳承判定的便利道具。",
    "es": "Objeto de conveniencia aplicado únicamente a las pruebas de herencia de instructor."
  },
  "shop.product.supply_inheritance_booster.grant": {
    "ja": "伝承補助剤1個",
    "zh-cn": "1个传承辅助剂",
    "zh-tw": "1個傳承補助劑",
    "es": "1 potenciador de herencia"
  },
  "shop.product.supply_inheritance_booster.name": {
    "ja": "伝承補助剤",
    "zh-cn": "传承辅助剂",
    "zh-tw": "傳承補助劑",
    "es": "Potenciador de herencia"
  },
  "shop.product.supply_major_remedy.description": {
    "ja": "重傷の隊員を直ちに正常状態に回復させます。",
    "zh-cn": "立即将重伤队员恢复至正常状态。",
    "zh-tw": "立即將重傷隊員恢復至正常狀態。",
    "es": "Restaura de inmediato a un miembro con heridas graves al estado normal."
  },
  "shop.product.supply_major_remedy.grant": {
    "ja": "重傷回復薬1個",
    "zh-cn": "1个重伤恢复剂",
    "zh-tw": "1個重傷恢復劑",
    "es": "1 remedio para heridas graves"
  },
  "shop.product.supply_major_remedy.name": {
    "ja": "重傷回復薬",
    "zh-cn": "重伤恢复剂",
    "zh-tw": "重傷恢復劑",
    "es": "Remedio para heridas graves"
  },
  "shop.product.supply_mastery_stone.description": {
    "ja": "スロットスキルの熟練度を上げる材料です。",
    "zh-cn": "提升槽位技能熟练度的材料。",
    "zh-tw": "提升槽位技能熟練度的材料。",
    "es": "Material para aumentar la maestría de habilidades de ranura."
  },
  "shop.product.supply_mastery_stone.grant": {
    "ja": "熟練の石1個",
    "zh-cn": "1个熟练之石",
    "zh-tw": "1個熟練之石",
    "es": "1 piedra de maestría"
  },
  "shop.product.supply_mastery_stone.name": {
    "ja": "熟練の石",
    "zh-cn": "熟练之石",
    "zh-tw": "熟練之石",
    "es": "Piedra de maestría"
  },
  "shop.product.supply_minor_remedy.description": {
    "ja": "軽傷の隊員を直ちに正常状態に回復させます。",
    "zh-cn": "立即将轻伤队员恢复至正常状态。",
    "zh-tw": "立即將輕傷隊員恢復至正常狀態。",
    "es": "Restaura de inmediato a un miembro con heridas leves al estado normal."
  },
  "shop.product.supply_minor_remedy.grant": {
    "ja": "軽傷回復薬1個",
    "zh-cn": "1个轻伤恢复剂",
    "zh-tw": "1個輕傷恢復劑",
    "es": "1 remedio para heridas leves"
  },
  "shop.product.supply_minor_remedy.name": {
    "ja": "軽傷回復薬",
    "zh-cn": "轻伤恢复剂",
    "zh-tw": "輕傷恢復劑",
    "es": "Remedio para heridas leves"
  },
  "shop.product.supply_promotion_speed.description": {
    "ja": "進行中の昇格またはスカウト1件を直ちに完了します。使用時に1個消費します。",
    "zh-cn": "立即完成1项进行中的晋级或招募。使用时消耗1个。",
    "zh-tw": "立即完成1項進行中的晉級或招募。使用時消耗1個。",
    "es": "Completa al instante 1 ascenso o reclutamiento en curso. Consume 1 unidad al usarse."
  },
  "shop.product.supply_promotion_speed.grant": {
    "ja": "時間加速器1個",
    "zh-cn": "1个时间加速器",
    "zh-tw": "1個時間加速器",
    "es": "1 acelerador temporal"
  },
  "shop.product.supply_promotion_speed.name": {
    "ja": "時間加速器",
    "zh-cn": "时间加速器",
    "zh-tw": "時間加速器",
    "es": "Acelerador temporal"
  },
  "shop.product.supply_rename_token.description": {
    "ja": "戦闘能力に影響を与えない隊員名変更トークンです。",
    "zh-cn": "不影响战斗能力的队员改名代币。",
    "zh-tw": "不影響戰鬥能力的隊員改名代幣。",
    "es": "Ficha de cambio de nombre de miembro que no afecta las estadísticas de combate."
  },
  "shop.product.supply_rename_token.grant": {
    "ja": "名前変更券1個",
    "zh-cn": "1张改名券",
    "zh-tw": "1張改名券",
    "es": "1 boleto de cambio de nombre"
  },
  "shop.product.supply_rename_token.name": {
    "ja": "名前変更券",
    "zh-cn": "改名券",
    "zh-tw": "改名券",
    "es": "Boleto de cambio de nombre"
  },
  "shop.product.supply_scout_instant.description": {
    "ja": "進行中の昇格またはスカウト1件を直ちに完了します。使用時に1個消費します。",
    "zh-cn": "立即完成1项进行中的晋级或招募。使用时消耗1个。",
    "zh-tw": "立即完成1項進行中的晉級或招募。使用時消耗1個。",
    "es": "Completa al instante 1 ascenso o reclutamiento en curso. Consume 1 unidad al usarse."
  },
  "shop.product.supply_scout_instant.grant": {
    "ja": "時間加速器1個",
    "zh-cn": "1个时间加速器",
    "zh-tw": "1個時間加速器",
    "es": "1 acelerador temporal"
  },
  "shop.product.supply_scout_instant.name": {
    "ja": "時間加速器",
    "zh-cn": "时间加速器",
    "zh-tw": "時間加速器",
    "es": "Acelerador temporal"
  },
  "shop.product.supply_scout_ticket.description": {
    "ja": "プレイで獲得した遠征隊トークンでスカウト券を購入します。",
    "zh-cn": "使用游戏中获得的远征队代币购买招募券。",
    "zh-tw": "使用遊戲中獲得的遠征隊代幣購買招募券。",
    "es": "Compra boletos de reclutamiento con fichas de expedición obtenidas jugando."
  },
  "shop.product.supply_scout_ticket.grant": {
    "ja": "スカウト券1個",
    "zh-cn": "1张招募券",
    "zh-tw": "1張招募券",
    "es": "1 boleto de reclutamiento"
  },
  "shop.product.supply_scout_ticket.name": {
    "ja": "スカウト券",
    "zh-cn": "招募券",
    "zh-tw": "招募券",
    "es": "Boleto de reclutamiento"
  },

  // --- Shop Wallets ---
  "shop.wallet.appearance_token": {
    "ja": "外見変更券",
    "zh-cn": "外观变更券",
    "zh-tw": "外觀變更券",
    "es": "Boletos de cambio de apariencia"
  },
  "shop.wallet.dimension_crystal": {
    "ja": "次元の結晶",
    "zh-cn": "次元结晶",
    "zh-tw": "次元結晶",
    "es": "Cristales dimensionales"
  },
  "shop.wallet.engraving_refine_stone": {
    "ja": "魔法刻印精製石",
    "zh-cn": "魔法铭刻精炼石",
    "zh-tw": "魔法銘刻精煉石",
    "es": "Piedra de refinamiento de grabado"
  },
  "shop.wallet.engraving_refine_stone_free": {
    "ja": "魔法刻印精製石",
    "zh-cn": "魔法铭刻精炼石",
    "zh-tw": "魔法銘刻精煉石",
    "es": "Piedra de refinamiento de grabado"
  },
  "shop.wallet.engraving_scroll_chaos": {
    "ja": "混沌の魔法刻印の書",
    "zh-cn": "混沌魔法铭刻卷轴",
    "zh-tw": "混沌魔法銘刻卷軸",
    "es": "Pergamino de grabado del caos"
  },
  "shop.wallet.engraving_scroll_chaos_free": {
    "ja": "混沌の魔法刻印の書",
    "zh-cn": "混沌魔法铭刻卷轴",
    "zh-tw": "混沌魔法銘刻卷軸",
    "es": "Pergamino de grabado del caos"
  },
  "shop.wallet.inheritance_booster": {
    "ja": "伝承補助剤",
    "zh-cn": "传承辅助剂",
    "zh-tw": "傳承補助劑",
    "es": "Potenciador de herencia"
  },
  "shop.wallet.inheritance_booster_free": {
    "ja": "伝承補助剤",
    "zh-cn": "传承辅助剂",
    "zh-tw": "傳承補助劑",
    "es": "Potenciador de herencia"
  },
  "shop.wallet.major_remedy": {
    "ja": "重傷回復薬",
    "zh-cn": "重伤恢复剂",
    "zh-tw": "重傷恢復劑",
    "es": "Remedios para heridas graves"
  },
  "shop.wallet.mastery_stone": {
    "ja": "熟練の石",
    "zh-cn": "熟练之石",
    "zh-tw": "熟練之石",
    "es": "Piedras de maestría"
  },
  "shop.wallet.minor_remedy": {
    "ja": "軽傷回復薬",
    "zh-cn": "轻伤恢复剂",
    "zh-tw": "輕傷恢復劑",
    "es": "Remedios para heridas leves"
  },
  "shop.wallet.promotion_speed_ticket": {
    "ja": "時間加速器",
    "zh-cn": "时间加速器",
    "zh-tw": "時間加速器",
    "es": "Acelerador temporal"
  },
  "shop.wallet.promotion_speed_ticket_free": {
    "ja": "時間加速器",
    "zh-cn": "时间加速器",
    "zh-tw": "時間加速器",
    "es": "Acelerador temporal"
  },
  "shop.wallet.rename_token": {
    "ja": "名前変更券",
    "zh-cn": "改名券",
    "zh-tw": "改名券",
    "es": "Boletos de cambio de nombre"
  },
  "shop.wallet.scout_instant_ticket": {
    "ja": "時間加速器",
    "zh-cn": "时间加速器",
    "zh-tw": "時間加速器",
    "es": "Acelerador temporal"
  },
  "shop.wallet.scout_instant_ticket_free": {
    "ja": "時間加速器",
    "zh-cn": "时间加速器",
    "zh-tw": "時間加速器",
    "es": "Acelerador temporal"
  },
  "shop.wallet.scout_ticket": {
    "ja": "スカウト券",
    "zh-cn": "招募券",
    "zh-tw": "招募券",
    "es": "Boleto de reclutamiento"
  },
  "shop.wallet.scout_ticket_free": {
    "ja": "スカウト券",
    "zh-cn": "招募券",
    "zh-tw": "招募券",
    "es": "Boleto de reclutamiento"
  },

  // --- Crystal Tooltips ---
  "ui.crystal.tooltip_free": {
    "ja": "無料次元の結晶  {n}個",
    "zh-cn": "免费次元结晶  {n}个",
    "zh-tw": "免費次元結晶  {n}個",
    "es": "Cristales dimensionales gratuitos  {n}"
  },
  "ui.crystal.tooltip_hint": {
    "ja": "使用時は無料次元の結晶から優先して消費されます。",
    "zh-cn": "使用时将优先消耗免费次元结晶。",
    "zh-tw": "使用時將優先消耗免費次元結晶。",
    "es": "Al usarlos, se consumen primero los Cristales dimensionales gratuitos."
  },
  "ui.crystal.tooltip_paid": {
    "ja": "有料次元の結晶  {n}個",
    "zh-cn": "付费次元结晶  {n}个",
    "zh-tw": "有費次元結晶  {n}個",
    "es": "Cristales dimensionales de pago  {n}"
  },

  // --- Mailbox UI ---
  "ui.mailbox.001": {
    "ja": "メールボックスを読み込み中...",
    "zh-cn": "正在加载邮箱...",
    "zh-tw": "正在載入信箱...",
    "es": "Cargando el buzón..."
  },
  "ui.mailbox.002": {
    "ja": "プレイヤーデータが見つかりませんでした。",
    "zh-cn": "未找到玩家数据。",
    "zh-tw": "未找到玩家資料。",
    "es": "No se encontraron datos del jugador."
  },
  "ui.mailbox.003": {
    "ja": "\"既読 · \"",
    "zh-cn": "\"已读 · \"",
    "zh-tw": "\"已讀 · \"",
    "es": "\"Leído · \""
  },
  "ui.mailbox.004": {
    "ja": "\"新着メール · \"",
    "zh-cn": "\"新邮件 · \"",
    "zh-tw": "\"新郵件 · \"",
    "es": "\"Correo nuevo · \""
  },
  "ui.mailbox.005": {
    "ja": "メールを選択してください。",
    "zh-cn": "请选择邮件。",
    "zh-tw": "請選擇郵件。",
    "es": "Selecciona un correo."
  },
  "ui.mailbox.007": {
    "ja": "\"リクエスト失敗: \"",
    "zh-cn": "\"请求失败: \"",
    "zh-tw": "\"請求失敗: \"",
    "es": "\"Error de solicitud: \""
  },
  "ui.mailbox.008": {
    "ja": "\"メール \"",
    "zh-cn": "\"邮件 \"",
    "zh-tw": "\"郵件 \"",
    "es": "\"Correo \""
  },
  "ui.mailbox.009": {
    "ja": "件",
    "zh-cn": "封",
    "zh-tw": "封",
    "es": "mensaje(s)"
  },
  "ui.mailbox.010": {
    "ja": "届いたメールはありません。",
    "zh-cn": "没有收到的邮件。",
    "zh-tw": "沒有收到的郵件。",
    "es": "No hay correo nuevo."
  },
  "ui.mailbox.011": {
    "ja": "\"送信者: \"",
    "zh-cn": "\"发件人: \"",
    "zh-tw": "\"寄件者: \"",
    "es": "\"De: \""
  },
  "ui.mailbox.012": {
    "ja": "\"残り時間: \"",
    "zh-cn": "\"剩余时间: \"",
    "zh-tw": "\"剩餘時間: \"",
    "es": "\"Tiempo restante: \""
  },
  "ui.mailbox.013": {
    "ja": "未読",
    "zh-cn": "未读",
    "zh-tw": "未讀",
    "es": "No leído"
  },
  "ui.mailbox.014": {
    "ja": "既読",
    "zh-cn": "已读",
    "zh-tw": "已讀",
    "es": "Leído"
  },
  "ui.mailbox.015": {
    "ja": "受取完了",
    "zh-cn": "已领取",
    "zh-tw": "已領取",
    "es": "Reclamado"
  },
  "ui.mailbox.016": {
    "ja": "添付なし",
    "zh-cn": "无附件",
    "zh-tw": "無附件",
    "es": "Sin adjunto"
  },
  "ui.mailbox.017": {
    "ja": "\"財貨: \"",
    "zh-cn": "\"货币: \"",
    "zh-tw": "\"貨幣: \"",
    "es": "\"Moneda: \""
  },
  "ui.mailbox.018": {
    "ja": "\"アイテム: \"",
    "zh-cn": "\"道具: \"",
    "zh-tw": "\"道具: \"",
    "es": "\"Objeto: \""
  },
  "ui.mailbox.019": {
    "ja": "\"装備: \"",
    "zh-cn": "\"装备: \"",
    "zh-tw": "\"裝備: \"",
    "es": "\"Equipo: \""
  },
  "ui.mailbox.020": {
    "ja": "\"報酬: \"",
    "zh-cn": "\"奖励: \"",
    "zh-tw": "\"獎勵: \"",
    "es": "\"Recompensa: \""
  },
  "ui.mailbox.021": {
    "ja": "添付アイテム",
    "zh-cn": "附件道具",
    "zh-tw": "附件道具",
    "es": "Objetos adjuntos"
  },
  "ui.mailbox.022": {
    "ja": "日残り",
    "zh-cn": "天剩余",
    "zh-tw": "天剩餘",
    "es": "días restantes"
  },
  "ui.mailbox.023": {
    "ja": "時間残り",
    "zh-cn": "小时剩余",
    "zh-tw": "小時剩餘",
    "es": "horas restantes"
  },
  "ui.mailbox.024": {
    "ja": "期限切れ",
    "zh-cn": "期限已过",
    "zh-tw": "期限已過",
    "es": "Expirado"
  },
  "ui.mailbox.025": {
    "ja": "回収済み",
    "zh-cn": "已回收",
    "zh-tw": "已回收",
    "es": "Recuperado"
  },
  "ui.mailbox.026": {
    "ja": "新しいメールが届くと、ここで内容と添付アイテムを確認できます。",
    "zh-cn": "新邮件到达后，可以在此处查看内容和附件道具。",
    "zh-tw": "新郵件送達後，可在此處查看內容與附件道具。",
    "es": "Cuando llegue correo nuevo, podrás revisar su contenido y los objetos adjuntos aquí."
  },

  // --- Transfer Market ---
  "ui.market.001": {
    "ja": "移籍市場のリストと締め切り状態を確認中...",
    "zh-cn": "正在确认转会市场名单与截止状态...",
    "zh-tw": "正在確認轉會市場名單與截止狀態...",
    "es": "Verificando la lista y el estado del cierre del mercado de transferencias..."
  },
  "ui.market.002": {
    "ja": "\"日 \"",
    "zh-cn": "\"天 \"",
    "zh-tw": "\"天 \"",
    "es": "\" d \""
  },
  "ui.market.003": {
    "ja": "時間",
    "zh-cn": "小时",
    "zh-tw": "小時",
    "es": "h"
  },
  "ui.market.004": {
    "ja": "\"時間 \"",
    "zh-cn": "\"小时 \"",
    "zh-tw": "\"小時 \"",
    "es": "\" h \""
  },
  "ui.market.005": {
    "ja": "分",
    "zh-cn": "分",
    "zh-tw": "分",
    "es": "min"
  },
  "ui.market.007": {
    "ja": "ユーザー放出",
    "zh-cn": "玩家解约",
    "zh-tw": "玩家解約",
    "es": "Liberación de jugador"
  },
  "ui.market.008": {
    "ja": "\"\n現在 \"",
    "zh-cn": "\"\n当前 \"",
    "zh-tw": "\"\n目前 \"",
    "es": "\"\nActual \""
  },
  "ui.market.009": {
    "ja": "\" メル · \"",
    "zh-cn": "\" 金币 · \"",
    "zh-tw": "\" 楓幣 · \"",
    "es": "\" Meso · \""
  },
  "ui.market.010": {
    "ja": "リストからキャラクターを選択してください。\n\n放出した側は固定放出報酬のみを受け取り、落札金はシステムに帰属します。",
    "zh-cn": "请从名单中选择角色。\n\n解约者仅获得固定的解约奖励，中标金额归系统所有。",
    "zh-tw": "請從名單中選擇角色。\n\n解約者僅獲得固定的解約獎勵，得標金額歸系統所有。",
    "es": "Selecciona un personaje de la lista.\n\nQuien lo libera solo recibe una recompensa fija y la puja ganadora queda en posesión del sistema."
  },
  "ui.market.011": {
    "ja": "入札額 -",
    "zh-cn": "出价 -",
    "zh-tw": "出價 -",
    "es": "Puja -"
  },
  "ui.market.012": {
    "ja": "システム毎日生成",
    "zh-cn": "系统每日生成",
    "zh-tw": "系統每日生成",
    "es": "Generación diaria del sistema"
  },
  "ui.market.013": {
    "ja": "未登録名のスキル",
    "zh-cn": "未登记名称技能",
    "zh-tw": "未登記名稱技能",
    "es": "Habilidad sin nombre registrado"
  },
  "ui.market.014": {
    "ja": "\"  昇格 \"",
    "zh-cn": "\"  晋级 \"",
    "zh-tw": "\"  晉級 \"",
    "es": "\"  Ascenso \""
  },
  "ui.market.015": {
    "ja": "\"  潜在 \"",
    "zh-cn": "\"  潜能 \"",
    "zh-tw": "\"  潛能 \"",
    "es": "\"  Potencial \""
  },
  "ui.market.016": {
    "ja": "\"  アビリティ \"",
    "zh-cn": "\"  能力 \"",
    "zh-tw": "\"  能力 \"",
    "es": "\"  Habilidad pasiva \""
  },
  "ui.market.019": {
    "ja": "\"\nスキル: \"",
    "zh-cn": "\"\n技能: \"",
    "zh-tw": "\"\n技能: \"",
    "es": "\"\nHabilidad: \""
  },
  "ui.market.020": {
    "ja": "なし",
    "zh-cn": "无",
    "zh-tw": "無",
    "es": "Ninguno"
  },
  "ui.market.021": {
    "ja": "\"\n装備: なし  ·  残り時間 \"",
    "zh-cn": "\"\n装备: 无  ·  剩余时间 \"",
    "zh-tw": "\"\n裝備: 無  ·  剩餘時間 \"",
    "es": "\"\nEquipo: Ninguno  ·  Tiempo restante \""
  },
  "ui.market.022": {
    "ja": "\n現在自分が最高入札者です。",
    "zh-cn": "\n当前我是最高出价者。",
    "zh-tw": "\n目前我是最高出價者。",
    "es": "\nActualmente soy el mejor postor."
  },
  "ui.market.025": {
    "ja": "入札金エスクローを確認中...",
    "zh-cn": "正在确认出价托管...",
    "zh-tw": "正在確認出價託管...",
    "es": "Verificando el depósito de la puja..."
  },
  "ui.market.026": {
    "ja": "プレイヤーデータが見つかりませんでした。",
    "zh-cn": "未找到玩家数据。",
    "zh-tw": "未找到玩家資料。",
    "es": "No se encontraron datos del jugador."
  },
  "ui.market.027": {
    "ja": "\"リクエスト失敗: \"",
    "zh-cn": "\"请求失败: \"",
    "zh-tw": "\"請求失敗: \"",
    "es": "\"Error de solicitud: \""
  },
  "ui.market.029": {
    "ja": "入札が反映されました。",
    "zh-cn": "出价已生效。",
    "zh-tw": "出價已生效。",
    "es": "Tu puja ha sido registrada."
  },
  "ui.market.030": {
    "ja": "サーバー名簿との同期完了",
    "zh-cn": "已完成与服务器名单同步",
    "zh-tw": "已完成與伺服器名單同步",
    "es": "Sincronización con la lista del servidor completada"
  },
  "ui.market.column_level": {
    "ja": "レベル",
    "zh-cn": "等级",
    "zh-tw": "等級",
    "es": "Nivel"
  },
  "ui.market.column_name": {
    "ja": "隊員",
    "zh-cn": "队员",
    "zh-tw": "隊員",
    "es": "Miembro"
  },
  "ui.market.column_power": {
    "ja": "戦闘力",
    "zh-cn": "战斗力",
    "zh-tw": "戰鬥力",
    "es": "Poder de combate"
  },
  "ui.market.column_price": {
    "ja": "現在価格",
    "zh-cn": "当前价",
    "zh-tw": "目前價",
    "es": "Precio actual"
  },
  "ui.market.column_remaining": {
    "ja": "残り時間",
    "zh-cn": "剩余时间",
    "zh-tw": "剩餘時間",
    "es": "Tiempo restante"
  },
  "ui.market.column_source": {
    "ja": "出身",
    "zh-cn": "来源",
    "zh-tw": "來源",
    "es": "Origen"
  },
  "ui.market.minimum_bid": {
    "ja": "最低入札額",
    "zh-cn": "最低出价",
    "zh-tw": "最低出價",
    "es": "Puja mínima"
  },
  "ui.market.pending_ack_hint": {
    "ja": "採用は反映されており、受取確認を待っています。更新すると再確認され、重複採用は行われません。",
    "zh-cn": "招募已生效，等待领取确认。刷新后将重新确认，不会重复招募。",
    "zh-tw": "招募已生效，等待領取確認。重新整理後將再次確認，不會重複招募。",
    "es": "El reclutamiento se ha aplicado y está esperando la confirmación de recepción. Actualiza para volver a comprobar sin reclutar por duplicado."
  },
  "ui.market.pending_capacity_hint": {
    "ja": "隊員の定員が上限に達しました。定員を確保した後に更新すると、採用が再処理されます。支給権は保持されます。",
    "zh-cn": "队员上限已满。空出名额后刷新即可重新处理招募。发放资格将予以保留。",
    "zh-tw": "隊員上限已滿。釋出名額後重新整理即可重新處理招募。發放資格將予以保留。",
    "es": "La capacidad de miembros está llena. Libera un espacio y actualiza para volver a procesar el reclutamiento. El derecho de adquisición se conserva."
  },
  "ui.market.pending_retry_hint": {
    "ja": "採用支給権が待機中です。更新すると再同期されます。メールは通知であり、受取条件ではありません。",
    "zh-cn": "招募发放资格正在等待中。刷新后将重新同步。邮件仅为通知，并非领取条件。",
    "zh-tw": "招募發放資格正在等待中。重新整理後將重新同步。郵件僅為通知，並非領取條件。",
    "es": "El derecho de reclutamiento está en espera. Actualiza para resincronizar. El correo es una notificación y no un requisito de recepción."
  },
  "ui.market.pending_summary": {
    "ja": "採用待機%d名 · 隊員%d/%d",
    "zh-cn": "待招募%d人 · 队员%d/%d",
    "zh-tw": "待招募%d人 · 隊員%d/%d",
    "es": "%d en espera · miembros %d/%d"
  },
  "ui.market.policy_compact": {
    "ja": "入札金は落札前まで保管\n放出した側は固定報酬のみ受取",
    "zh-cn": "竞拍金在截标前由系统保管\n解约者仅领取固定奖励",
    "zh-tw": "競標金在得標前由系統保管\n解約者僅領取固定獎勵",
    "es": "Las pujas se retienen hasta la adjudicación\nQuien libera solo recibe recompensa fija"
  },
  "ui.market.source_daily_short": {
    "ja": "毎日",
    "zh-cn": "每日",
    "zh-tw": "每日",
    "es": "Diario"
  },
  "ui.market.source_user_short": {
    "ja": "放出",
    "zh-cn": "解约",
    "zh-tw": "解約",
    "es": "Liberación"
  },

  // --- Mail UI P2 ---
  "ui.p2.mail.attachment": {
    "ja": "添付",
    "zh-cn": "附件",
    "zh-tw": "附件",
    "es": "Adjunto"
  },
  "ui.p2.mail.claim": {
    "ja": "添付を受け取る",
    "zh-cn": "领取附件",
    "zh-tw": "領取附件",
    "es": "Reclamar adjunto"
  },
  "ui.p2.mail.claim_all": {
    "ja": "すべて受け取る",
    "zh-cn": "全部领取",
    "zh-tw": "全部領取",
    "es": "Reclamar todo"
  },
  "ui.p2.mail.detail": {
    "ja": "メール内容",
    "zh-cn": "邮件内容",
    "zh-tw": "郵件內容",
    "es": "Contenido del correo"
  },
  "ui.p2.mail.general": {
    "ja": "一般メール",
    "zh-cn": "普通邮件",
    "zh-tw": "一般郵件",
    "es": "Correo general"
  },
  "ui.p2.mail.item": {
    "ja": "メール",
    "zh-cn": "邮件",
    "zh-tw": "郵件",
    "es": "Correo"
  },
  "ui.p2.mail.loading": {
    "ja": "メールを確認中...",
    "zh-cn": "正在查看邮件...",
    "zh-tw": "正在查看郵件...",
    "es": "Verificando el correo..."
  },
  "ui.p2.mail.market": {
    "ja": "取引メール",
    "zh-cn": "交易邮件",
    "zh-tw": "交易郵件",
    "es": "Correo de mercado"
  },
  "ui.p2.mail.read": {
    "ja": "既読にする",
    "zh-cn": "标记已读",
    "zh-tw": "標示已讀",
    "es": "Marcar como leído"
  },
  "ui.p2.mail.received": {
    "ja": "受信メール",
    "zh-cn": "收到的邮件",
    "zh-tw": "收到的郵件",
    "es": "Correo recibido"
  },
  "ui.p2.mail.select": {
    "ja": "メールを選択してください。",
    "zh-cn": "请选择邮件。",
    "zh-tw": "請選擇郵件。",
    "es": "Selecciona un correo."
  },
  "ui.p2.mail.title": {
    "ja": "メールボックス",
    "zh-cn": "邮箱",
    "zh-tw": "信箱",
    "es": "Buzón"
  },

  // --- Random Consumables ---
  "ui.random.consume_one": {
    "ja": "×1消費",
    "zh-cn": "消耗×1",
    "zh-tw": "消耗×1",
    "es": "Consume ×1"
  },
  "ui.random.counts": {
    "ja": "無料%d · 有料%d",
    "zh-cn": "免费%d · 付费%d",
    "zh-tw": "免費%d · 有費%d",
    "es": "Gratis %d · De pago %d"
  },
  "ui.random.engraving_refine_stone.free_name": {
    "ja": "魔法刻印精製石",
    "zh-cn": "魔法铭刻精炼石",
    "zh-tw": "魔法銘刻精煉石",
    "es": "Piedra de refinamiento de grabado"
  },
  "ui.random.engraving_refine_stone.name": {
    "ja": "魔法刻印精製石",
    "zh-cn": "魔法铭刻精炼石",
    "zh-tw": "魔法銘刻精煉石",
    "es": "Piedra de refinamiento de grabado"
  },
  "ui.random.engraving_scroll_chaos.free_name": {
    "ja": "混沌の魔法刻印の書",
    "zh-cn": "混沌魔法铭刻卷轴",
    "zh-tw": "混沌魔法銘刻卷軸",
    "es": "Pergamino de grabado del caos"
  },
  "ui.random.engraving_scroll_chaos.name": {
    "ja": "混沌の魔法刻印の書",
    "zh-cn": "混沌魔法铭刻卷轴",
    "zh-tw": "混沌魔法銘刻卷軸",
    "es": "Pergamino de grabado del caos"
  },
  "ui.random.free_description": {
    "ja": "隊員の探索・育成または装備強化に使用する消耗品です。",
    "zh-cn": "用于寻找与培养队员，或强化装备的消耗品。",
    "zh-tw": "用於尋找與培養隊員，或強化裝備的消耗品。",
    "es": "Consumible usado para la búsqueda y desarrollo de miembros, o la mejora de equipos."
  },
  "ui.random.free_required": {
    "ja": "使用可能な無料消耗品が不足しています。地域ポリシーにより有料分は使用できません。",
    "zh-cn": "可用的免费消耗品不足。根据地区政策，无法使用付费部分。",
    "zh-tw": "可用的免費消耗品不足。依據地區政策，無法使用有費部分。",
    "es": "No hay suficientes consumibles gratuitos disponibles. Según la política regional, no se pueden usar las existencias de pago."
  },
  "ui.random.inheritance_booster.free_name": {
    "ja": "伝承補助剤",
    "zh-cn": "传承辅助剂",
    "zh-tw": "傳承補助劑",
    "es": "Potenciador de herencia"
  },
  "ui.random.inheritance_booster.name": {
    "ja": "伝承補助剤",
    "zh-cn": "传承辅助剂",
    "zh-tw": "傳承補助劑",
    "es": "Potenciador de herencia"
  },
  "ui.random.policy_unavailable": {
    "ja": "地域ポリシーを確認できないため、有料の確率型コンテンツを一時的に利用できません。無料の消耗品は使用できます。しばらくしてからもう一度お試しください。",
    "zh-cn": "因未能确认地区政策，暂时无法使用付费概率型内容。可以使用免费消耗品。请稍后再试。",
    "zh-tw": "因未能確認地區政策，暫時無法使用有費機率型內容。可以使用免費消耗品。請稍後再試。",
    "es": "No se puede acceder temporalmente al contenido aleatorio de pago porque no se pudo verificar la política regional. Puedes usar consumibles gratuitos. Inténtalo de nuevo más tarde."
  },
  "ui.random.promotion_speed_ticket.free_name": {
    "ja": "時間加速器",
    "zh-cn": "时间加速器",
    "zh-tw": "時間加速器",
    "es": "Acelerador temporal"
  },
  "ui.random.restricted": {
    "ja": "地域ポリシーにより有料の確率型コンテンツを利用できません。無料で獲得した消耗品は使用できます。",
    "zh-cn": "根据地区政策，无法使用付费概率型内容。可以使用免费获得的消耗品。",
    "zh-tw": "依據地區政策，無法使用有費機率型內容。可以使用免費獲得的消耗品。",
    "es": "El contenido aleatorio de pago no está disponible según la política regional. Puedes usar los consumibles obtenidos de forma gratuita."
  },
  "ui.random.scout_instant_ticket.free_name": {
    "ja": "時間加速器",
    "zh-cn": "时间加速器",
    "zh-tw": "時間加速器",
    "es": "Acelerador temporal"
  },
  "ui.random.scout_instant_ticket.name": {
    "ja": "時間加速器",
    "zh-cn": "时间加速器",
    "zh-tw": "時間加速器",
    "es": "Acelerador temporal"
  },
  "ui.random.scout_ticket.free_name": {
    "ja": "スカウト券",
    "zh-cn": "招募券",
    "zh-tw": "招募券",
    "es": "Boleto de reclutamiento"
  },
  "ui.random.scout_ticket.name": {
    "ja": "スカウト券",
    "zh-cn": "招募券",
    "zh-tw": "招募券",
    "es": "Boleto de reclutamiento"
  },
  "ui.random.tooltip_free": {
    "ja": "無料{n}個",
    "zh-cn": "免费{n}个",
    "zh-tw": "免費{n}個",
    "es": "Gratis: {n}"
  },
  "ui.random.tooltip_paid": {
    "ja": "有料{n}個",
    "zh-cn": "付费{n}个",
    "zh-tw": "有費{n}個",
    "es": "De pago: {n}"
  },
  "ui.random.total_count": {
    "ja": "所持%d個",
    "zh-cn": "拥有%d个",
    "zh-tw": "擁有%d個",
    "es": "En posesión: %d"
  },

  // --- Scout UI ---
  "ui.scout.cancel_refund": {
    "ja": "キャンセルして利用券を払い戻す",
    "zh-cn": "取消并退还招募券",
    "zh-tw": "取消並退還招募券",
    "es": "Cancelar y reembolsar boleto"
  },
  "ui.scout.confirm.cost": {
    "ja": "1枚消費されます。",
    "zh-cn": "将消耗1张。",
    "zh-tw": "將消耗1張。",
    "es": "Se consumirá 1 boleto."
  },
  "ui.scout.confirm.instant": {
    "ja": "隊員探索を直ちに完了しますか？",
    "zh-cn": "要立即完成队员探索吗？",
    "zh-tw": "要立即完成隊員探索嗎？",
    "es": "¿Deseas completar la búsqueda de miembros al instante?"
  },
  "ui.scout.confirm.instant_cost": {
    "ja": "1個消費されます。",
    "zh-cn": "将消耗1个。",
    "zh-tw": "將消耗1個。",
    "es": "Se consumirá 1 unidad."
  },
  "ui.scout.confirm.instant_ticket": {
    "ja": "時間加速器",
    "zh-cn": "时间加速器",
    "zh-tw": "時間加速器",
    "es": "Acelerador temporal"
  },
  "ui.scout.confirm.no": {
    "ja": "いいえ",
    "zh-cn": "否",
    "zh-tw": "否",
    "es": "No"
  },
  "ui.scout.confirm.start": {
    "ja": "スカウトを開始しますか？",
    "zh-cn": "要派遣招募吗？",
    "zh-tw": "要派遣招募嗎？",
    "es": "¿Deseas enviar un reclutamiento?"
  },
  "ui.scout.confirm.ticket": {
    "ja": "スカウト券",
    "zh-cn": "招募券",
    "zh-tw": "招募券",
    "es": "Boleto de reclutamiento"
  },
  "ui.scout.confirm.yes": {
    "ja": "はい",
    "zh-cn": "是",
    "zh-tw": "是",
    "es": "Sí"
  },
  "ui.scout.free_first": {
    "ja": "無料券を優先して使用します。次元の結晶で購入した利用券はすべて有料券です。",
    "zh-cn": "优先使用免费券。使用次元结晶购买的招募券均为付费券。",
    "zh-tw": "優先使用免費券。使用次元結晶購買的招募券均為有費券。",
    "es": "Se usan primero los boletos gratuitos. Todos los boletos comprados con Cristales dimensionales son de pago."
  },
  "ui.scout.free_only": {
    "ja": "地域ポリシーにより無料スカウト券のみ使用できます。",
    "zh-cn": "根据地区政策，只能使用免费招募券。",
    "zh-tw": "依據地區政策，只能使用免費招募券。",
    "es": "Según la política regional, solo se pueden usar boletos de reclutamiento gratuitos."
  },
  "ui.scout.free_required": {
    "ja": "無料スカウト券が必要です。トークン商店で獲得できます。",
    "zh-cn": "需要免费招募券。可在代币商店中获取。",
    "zh-tw": "需要免費招募券。可在代幣商店中獲取。",
    "es": "Se requiere un boleto de reclutamiento gratuito. Puedes obtenerlo en la tienda de fichas."
  },
  "ui.scout.instant_action": {
    "ja": "直ちに完了する",
    "zh-cn": "立即完成",
    "zh-tw": "立即完成",
    "es": "Completar al instante"
  },
  "ui.scout.paid_job_blocked": {
    "ja": "有料券作業の利用制限 · キャンセル時に使用した券を払い戻し",
    "zh-cn": "付费券任务限制使用·取消时退还所使用的券",
    "zh-tw": "有費券任務限制使用·取消時退還所使用的券",
    "es": "Tarea con boletos de pago restringida · Cancela para reembolsar el boleto utilizado"
  },
  "ui.scout.policy_unavailable": {
    "ja": "地域ポリシーを確認できませんでした。無料スカウト券のみ使用できます。しばらくしてから更新してください。",
    "zh-cn": "未能确认地区政策。只能使用免费招募券。请稍后刷新。",
    "zh-tw": "未能確認地區政策。只能使用免費招募券。請稍後重新整理。",
    "es": "No se pudo verificar la política regional. Solo se pueden usar boletos de reclutamiento gratuitos. Actualiza dentro de un momento."
  },
  "ui.scout.purchase_blocked": {
    "ja": "地域ポリシーによる利用制限",
    "zh-cn": "地区政策限制使用",
    "zh-tw": "地區政策限制使用",
    "es": "Restringido por política regional"
  },
  "ui.scout.ticket_counts": {
    "ja": "無料%d · 有料%d",
    "zh-cn": "免费%d · 付费%d",
    "zh-tw": "免費%d · 有費%d",
    "es": "Gratis %d · De pago %d"
  },
  "ui.scout.ticket_required": {
    "ja": "スカウト券が必要です。",
    "zh-cn": "需要招募券。",
    "zh-tw": "需要招募券。",
    "es": "Se requiere un boleto de reclutamiento."
  },

  // --- Shop UI Messages ---
  "ui.shop.001": {
    "ja": "商品と所持財貨をサーバーで確認しています。",
    "zh-cn": "正在向服务器确认商品与持有货币。",
    "zh-tw": "正在向伺服器確認商品與持有貨幣。",
    "es": "Verificando productos y monedas en posesión en el servidor."
  },
  "ui.shop.002": {
    "ja": "プレイヤーデータが見つかりません。",
    "zh-cn": "未找到玩家数据。",
    "zh-tw": "未找到玩家資料。",
    "es": "No se pudieron encontrar los datos del jugador."
  },
  "ui.shop.003": {
    "ja": "商店更新中",
    "zh-cn": "商店刷新中",
    "zh-tw": "商店重新整理中",
    "es": "Actualizando la tienda"
  },
  "ui.shop.005": {
    "ja": "前回の購入を処理しています。",
    "zh-cn": "正在处理上一笔购买。",
    "zh-tw": "正在處理上一筆購買。",
    "es": "Procesando la compra anterior."
  },
  "ui.shop.006": {
    "ja": "先に商品を選択してください。",
    "zh-cn": "请先选择商品。",
    "zh-tw": "請先選擇商品。",
    "es": "Por favor, selecciona primero un producto."
  },
  "ui.shop.007": {
    "ja": "購入に必要な財貨または定員が不足しています。",
    "zh-cn": "购买所需的货币或名额不足。",
    "zh-tw": "購買所需的貨幣或名額不足。",
    "es": "No hay suficientes monedas o espacio para la compra."
  },
  "ui.shop.008": {
    "ja": "件の注文を処理しています。",
    "zh-cn": "个订单正在处理中。",
    "zh-tw": "個訂單正在處理中。",
    "es": "pedidos están siendo procesados."
  },
  "ui.shop.009": {
    "ja": "が不足しています。",
    "zh-cn": "不足。",
    "zh-tw": "不足。",
    "es": "no es suficiente."
  },
  "ui.shop.010": {
    "ja": "すでに所持している商品です。",
    "zh-cn": "已拥有该商品。",
    "zh-tw": "已擁有該商品。",
    "es": "Ya posees este producto."
  },
  "ui.shop.011": {
    "ja": "隊員の定員がすでに最大です。",
    "zh-cn": "队员上限已达最大值。",
    "zh-tw": "隊員上限已達最大值。",
    "es": "La capacidad de miembros ya está al máximo."
  },
  "ui.shop.012": {
    "ja": "販売が終了したか、存在しない商品です。",
    "zh-cn": "商品已停售或不存在。",
    "zh-tw": "商品已停售或不存在。",
    "es": "La venta ha finalizado o el producto no existe."
  },
  "ui.shop.013": {
    "ja": "一度に購入可能な数量を超過しました。",
    "zh-cn": "超过单次可购买的数量上限。",
    "zh-tw": "超過單次可購買的數量上限。",
    "es": "Has superado la cantidad que se puede comprar a la vez."
  },
  "ui.shop.014": {
    "ja": "すでに処理された購入リクエストです。商店を更新してください。",
    "zh-cn": "该购买请求已处理。请刷新商店。",
    "zh-tw": "該購買請求已處理。請重新整理商店。",
    "es": "Esta solicitud de compra ya ha sido procesada. Por favor, actualiza la tienda."
  },
  "ui.shop.015": {
    "ja": "保存に失敗しました。しばらくしてからもう一度お試しください。",
    "zh-cn": "保存失败。请稍后再试。",
    "zh-tw": "儲存失敗。請稍後再試。",
    "es": "Error al guardar. Por favor, inténtalo de nuevo más tarde."
  },
  "ui.shop.016": {
    "ja": "\"リクエスト失敗: \"",
    "zh-cn": "\"请求失败: \"",
    "zh-tw": "\"請求失敗: \"",
    "es": "\"Error de solicitud: \""
  },
  "ui.shop.019": {
    "ja": "✓ 次元商店",
    "zh-cn": "✓ 次元商店",
    "zh-tw": "✓ 次元商店",
    "es": "✓ Tienda dimensional"
  },
  "ui.shop.020": {
    "ja": "次元商店",
    "zh-cn": "次元商店",
    "zh-tw": "次元商店",
    "es": "Tienda dimensional"
  },
  "ui.shop.022": {
    "ja": "遠征隊トークン商店",
    "zh-cn": "远征队代币商店",
    "zh-tw": "遠征隊代幣商店",
    "es": "Tienda de fichas de expedición"
  },
  "ui.shop.023": {
    "ja": "\"\n支給: \"",
    "zh-cn": "\"\n发放: \"",
    "zh-tw": "\"\n發放: \"",
    "es": "\"\nEntrega: \""
  },
  "ui.shop.033": {
    "ja": "\"購入完了 · \"",
    "zh-cn": "\"购买完成 · \"",
    "zh-tw": "\"購買完成 · \"",
    "es": "\"Compra completada · \""
  },
  "ui.shop.034": {
    "ja": "商品",
    "zh-cn": "商品",
    "zh-tw": "商品",
    "es": "Producto"
  },
  "ui.shop.035": {
    "ja": "\" / 注文数量 \"",
    "zh-cn": "\" / 订单数量 \"",
    "zh-tw": "\" / 訂單數量 \"",
    "es": "\" / Cantidad del pedido \""
  },
  "ui.shop.036": {
    "ja": "Makerテストキャッシュの準備が完了しました。",
    "zh-cn": "Maker测试缓存已就绪。",
    "zh-tw": "Maker測試快取已就緒。",
    "es": "La caché de prueba de Maker está lista."
  },
  "ui.shop.037": {
    "ja": "サーバー確定商品リスト",
    "zh-cn": "服务器确认商品列表",
    "zh-tw": "伺服器確認商品清單",
    "es": "Lista de productos confirmados por el servidor"
  },
  "ui.shop.039": {
    "ja": "次元の結晶チャージ",
    "zh-cn": "充值次元结晶",
    "zh-tw": "儲值次元結晶",
    "es": "Recargar Cristales dimensionales"
  },
  "ui.shop.040": {
    "ja": "2倍",
    "zh-cn": "2倍",
    "zh-tw": "2倍",
    "es": "2x"
  },
  "ui.shop.041": {
    "ja": "1回限定",
    "zh-cn": "仅限1次",
    "zh-tw": "僅限1次",
    "es": "Solo 1 vez"
  },
  "ui.shop.043": {
    "ja": "次元の結晶チャージ完了:",
    "zh-cn": "次元结晶充值完成:",
    "zh-tw": "次元結晶儲值完成:",
    "es": "Recarga de Cristales dimensionales completada:"
  },
  "ui.shop.044": {
    "ja": "購入しますか？",
    "zh-cn": "确定要购买吗？",
    "zh-tw": "確定要購買嗎？",
    "es": "¿Deseas realizar la compra?"
  },
  "ui.shop.045": {
    "ja": "はい",
    "zh-cn": "是",
    "zh-tw": "是",
    "es": "Sí"
  },
  "ui.shop.046": {
    "ja": "いいえ",
    "zh-cn": "否",
    "zh-tw": "否",
    "es": "No"
  },
  "ui.shop.047": {
    "ja": "\"所持 \"",
    "zh-cn": "\"持有 \"",
    "zh-tw": "\"持有 \"",
    "es": "\"En posesión \""
  },
  "ui.shop.048": {
    "ja": "商品をタップすると購入確認画面が開きます。",
    "zh-cn": "点击商品将打开购买确认窗口。",
    "zh-tw": "點擊商品將開啟購買確認視窗。",
    "es": "Toca un producto para abrir la confirmación de compra."
  },

  // --- Shop Monthly & Starter ---
  "ui.shop.monthly_pending": {
    "ja": "販売準備中 · ワールドコイン商品の登録後に購入できます。",
    "zh-cn": "准备发售中·世界币商品注册后即可购买。",
    "zh-tw": "準備發售中·世界幣商品註冊後即可購買。",
    "es": "Preparando venta · Disponible tras registrar el producto con Moneda mundial."
  },
  "ui.shop.monthly_pending_short": {
    "ja": "販売準備中",
    "zh-cn": "准备发售中",
    "zh-tw": "準備發售中",
    "es": "Próximamente"
  },
  "ui.shop.monthly_purchased": {
    "ja": "遠征隊支援契約が30日間適用されました。",
    "zh-cn": "远征队支援契约已生效30天。",
    "zh-tw": "遠征隊支援契約已生效30天。",
    "es": "El Contrato de apoyo de expedición ha sido activado durante 30 días."
  },
  "ui.shop.monthly_remaining": {
    "ja": "\"残り日数: \"",
    "zh-cn": "\"剩余天数: \"",
    "zh-tw": "\"剩餘天數: \"",
    "es": "\"Días restantes: \""
  },
  "ui.shop.package": {
    "ja": "パッケージ",
    "zh-cn": "礼包",
    "zh-tw": "禮包",
    "es": "Paquete"
  },
  "ui.shop.starter.claimed": {
    "ja": "選択したレベル7武器を倉庫に支給しました。",
    "zh-cn": "已将所选的7级武器发放到仓库。",
    "zh-tw": "已將所選的7級武器發放到倉庫。",
    "es": "El arma de nivel 7 seleccionada se ha enviado al almacén."
  },
  "ui.shop.starter.confirm_available": {
    "ja": "有料次元の結晶でのみ購入可能 · 武器は購入後に1個選択",
    "zh-cn": "仅限付费次元结晶购买·购买后选择1件武器",
    "zh-tw": "僅限有費次元結晶購買·購買後選擇1件武器",
    "es": "Solo con Cristales dimensionales de pago · Elige 1 arma tras la compra"
  },
  "ui.shop.starter.confirm_purchased": {
    "ja": "購入完了 · 未受取の武器は商店で選択して受け取ってください。",
    "zh-cn": "购买完成·未领取的武器请在商店中选择领取。",
    "zh-tw": "購買完成·未領取的武器請在商店中選擇領取。",
    "es": "Compra completada · Elige y reclama cualquier arma pendiente en la tienda."
  },
  "ui.shop.starter.description_available": {
    "ja": "アカウントにつき1回 · 武器は購入後に選択",
    "zh-cn": "每账号限购1次·购买后选择武器",
    "zh-tw": "每帳號限購1次·購買後選擇武器",
    "es": "1 vez por cuenta · Elige el arma tras la compra"
  },
  "ui.shop.starter.description_purchased": {
    "ja": "アカウントにつき1回 · 購入完了",
    "zh-cn": "每账号限购1次·购买完成",
    "zh-tw": "每帳號限購1次·購買完成",
    "es": "1 vez por cuenta · Compra completada"
  },
  "ui.shop.starter.error_already_claimed": {
    "ja": "すでに武器を受け取りました。",
    "zh-cn": "已领取该武器。",
    "zh-tw": "已領取該武器。",
    "es": "El arma ya ha sido reclamada."
  },
  "ui.shop.starter.error_already_purchased": {
    "ja": "アカウントにつき1回のみ購入できます。",
    "zh-cn": "每个账号只能购买一次。",
    "zh-tw": "每個帳號只能購買一次。",
    "es": "Solo se puede comprar una vez por cuenta."
  },
  "ui.shop.starter.error_inventory_full": {
    "ja": "倉庫がいっぱいです。空きを作ってからもう一度お受け取りください。",
    "zh-cn": "仓库已满。请清理出空位后重试。",
    "zh-tw": "倉庫已滿。請清理出空位後重試。",
    "es": "El almacén está lleno. Libera espacio e inténtalo de nuevo."
  },
  "ui.shop.starter.error_not_purchased": {
    "ja": "パッケージ購入後に武器を選択できます。",
    "zh-cn": "购买礼包后方可选择武器。",
    "zh-tw": "購買禮包後方可選擇武器。",
    "es": "Puedes elegir un arma después de comprar el paquete."
  },
  "ui.shop.starter.error_weapon_invalid": {
    "ja": "選択可能なレベル7武器を選んでください。",
    "zh-cn": "请选择可选的7级武器。",
    "zh-tw": "請選擇可選的7級武器。",
    "es": "Elige un arma de nivel 7 elegible."
  },
  "ui.shop.starter.grant": {
    "ja": "Lv.7武器選択券1個",
    "zh-cn": "1张Lv.7武器自选券",
    "zh-tw": "1張Lv.7武器自選券",
    "es": "1 boleto de selección de arma de nv. 7"
  },
  "ui.shop.starter.name": {
    "ja": "遠征隊開拓パッケージ",
    "zh-cn": "远征队开拓礼包",
    "zh-tw": "遠征隊開拓禮包",
    "es": "Paquete pionero de expedición"
  },
  "ui.shop.starter.no_weapon_choices": {
    "ja": "選択可能な武器がありません",
    "zh-cn": "没有可选的武器",
    "zh-tw": "沒有可選的武器",
    "es": "No hay armas disponibles para elegir"
  },
  "ui.shop.starter.owned_available": {
    "ja": "アカウントにつき1回購入可能",
    "zh-cn": "每账号限购1次",
    "zh-tw": "每帳號限購1次",
    "es": "Disponible 1 vez por cuenta"
  },
  "ui.shop.starter.owned_purchased": {
    "ja": "アカウントにつき1回 · 購入完了",
    "zh-cn": "每账号限购1次·购买完成",
    "zh-tw": "每帳號限購1次·購買完成",
    "es": "1 vez por cuenta · Compra completada"
  },
  "ui.shop.starter.weapon_confirm_armed": {
    "ja": "この武器に確定して受け取る",
    "zh-cn": "确定并领取此武器",
    "zh-tw": "確定並領取此武器",
    "es": "Confirmar y reclamar esta arma"
  },
  "ui.shop.starter.weapon_confirm_review": {
    "ja": "選択内容の確認",
    "zh-cn": "确认选择内容",
    "zh-tw": "確認選擇內容",
    "es": "Revisar selección"
  },
  "ui.shop.starter.weapon_detail": {
    "ja": "%s\n装備レベル7 · アカウント帰属\n刻印3枠は空いています",
    "zh-cn": "%s\n装备等级 7 · 账号绑定\n3个铭刻槽位为空",
    "zh-tw": "%s\n裝備等級 7 · 帳號綁定\n3個銘刻槽位為空",
    "es": "%s\nNivel de equipo 7 · Vinculado a la cuenta\nLas 3 ranuras de grabado están vacías"
  },
  "ui.shop.starter.weapon_notice": {
    "ja": "全%s種のうち1個選択 · 受取後の変更不可\n次元の結晶170個はパッケージ購入時に支給されます。",
    "zh-cn": "从全%s种中选择1件 · 领取后不可更改\n购买礼包时发放170个次元结晶。",
    "zh-tw": "從全%s種中選擇1件 · 領取後不可更改\n購買禮包時發放170個次元結晶。",
    "es": "Elige 1 de %s tipos en total · No se puede cambiar tras reclamar\nSe otorgan 170 Cristales dimensionales al comprar el paquete."
  }
};

// Check completeness
const csvPath = path.resolve(__dirname, "../../RootDesk/MyDesk/Data/Catalogs/LocaleEconomyData.csv");
const table = readCsv(csvPath);

console.log("CSV row count:", table.rows.length);
console.log("Translations defined count:", Object.keys(translations).length);

const missingKeys = [];
for (const row of table.rows) {
  if (!translations[row.Key]) {
    missingKeys.push(row.Key);
  }
}

if (missingKeys.length > 0) {
  console.error("Missing translations for keys:", missingKeys);
  process.exit(1);
}

// Write out JSON
const outDir = path.resolve(__dirname, "translations");
if (!fs.existsSync(outDir)) {
  fs.mkdirSync(outDir, { recursive: true });
}
const outPath = path.join(outDir, "LocaleEconomyData.json");
fs.writeFileSync(outPath, JSON.stringify(translations, null, 2), "utf8");
console.log("Successfully wrote translations to:", outPath);

"use strict";

const fs = require("fs");
const path = require("path");
const inputData = require("../Adventure_input_part1.json");

const eventDict = {
  // event.altar.*
  "event.altar.awakened": {
    ja: "祭壇から眩い光が溢れ出し、古代のモンスターが姿を現します！",
    "zh-cn": "祭坛迸发出耀眼的光芒，古代怪物现身了！",
    "zh-tw": "祭壇迸發出耀眼的光芒，古代怪物現身了！",
    es: "¡Un destello cegador brota del altar mientras un monstruo ancestral se manifiesta!"
  },
  "event.altar.body": {
    ja: "古い祭壇の溝に沿って微かな光が流れています。香り高い花一輪、あるいは怨嗟の結晶5個があれば、この下に眠る存在を目覚めさせられそうです。",
    "zh-cn": "古老祭坛的凹槽中流淌着微弱的光芒。一朵芳香的花朵，或是五颗怨念结晶，似乎能唤醒沉睡于此的存在。",
    "zh-tw": "古老祭壇的凹槽中流淌著微弱的光芒。一朵芳香的花朵，或是五顆怨念結晶，似乎能喚醒沉睡於此的存在。",
    es: "Una tenue luz recorre las ranuras del antiguo altar. Una flor fragante o cinco cristales de resentimiento podrían despertar al ser que duerme debajo."
  },
  "event.altar.crystal": {
    ja: "怨嗟の結晶を祭壇の上に捧げる",
    "zh-cn": "将怨念结晶供奉于祭坛上",
    "zh-tw": "將怨念結晶供奉於祭壇上",
    es: "Colocar los cristales de resentimiento en el altar"
  },
  "event.altar.flower": {
    ja: "{0}を祭壇の上に捧げる",
    "zh-cn": "将{0}供奉于祭坛上",
    "zh-tw": "將{0}供奉於祭壇上",
    es: "Colocar {0} en el altar"
  },
  "event.altar.pass": {
    ja: "通り過ぎる",
    "zh-cn": "路过",
    "zh-tw": "路過",
    es: "Pasar de largo"
  },
  "event.altar.summoning": {
    ja: "大地が激しく揺れ、祭壇の底から身の毛もよだつ咆哮が響き渡ります！",
    "zh-cn": "大地剧烈震颤，祭坛底部回荡起令人毛骨悚然的咆哮！",
    "zh-tw": "大地劇烈震顫，祭壇底部回盪起令人毛骨悚然的咆哮！",
    es: "¡La tierra tiembla violentamente y un rugido escalofriante resuena desde el fondo del altar!"
  },
  "event.altar.title": {
    ja: "古代の祭壇",
    "zh-cn": "古代祭坛",
    "zh-tw": "古代祭壇",
    es: "Altar ancestral"
  },

  // event.empowered_boss.*
  "event.empowered_boss.prompt": {
    ja: "光り輝く花が見えます。採取するとダンジョンの支配者が怒るかもしれません。採取しますか？",
    "zh-cn": "看到了一朵发光的花。如果采集，可能会激怒副本的支配者。要采集吗？",
    "zh-tw": "看到了一朵發光的花。如果採集，可能會激怒地下城的支配者。要採集嗎？",
    es: "Se ve una flor brillante. Recolectarla podría enfurecer al soberano de la mazmorra. ¿Deseas recolectarla?"
  },
  "event.empowered_boss.roar": {
    ja: "ダンジョンの深層から支配者の怒りに満ちた咆哮が響き渡ります。",
    "zh-cn": "副本深处回荡起支配者充满愤怒的咆哮。",
    "zh-tw": "地下城深處回盪起支配者充滿憤怒的咆哮。",
    es: "El rugido furioso del soberano resuena desde las profundidades de la mazmorra."
  },

  // event.fairy_dialogue.*
  "event.fairy_dialogue.result.failure": {
    ja: "言葉が通じません。妖精たちが怒り出しました！\n50ティックの間、与えるダメージが12%減少します。",
    "zh-cn": "沟通毫无结果。妖精们发怒了！\n在50嘀嗒内造成的伤害减少12%。",
    "zh-tw": "溝通毫無結果。妖精們發怒了！\n在50嘀嗒內造成的傷害減少12%。",
    es: "La conversación no lleva a ninguna parte. ¡Las hadas se enfadaron!\nEl daño infligido se reduce en un 12% durante 50 pulsos."
  },
  "event.fairy_dialogue.result.pass": {
    ja: "妖精たちの邪魔をせず静かに通り過ぎました。",
    "zh-cn": "未打扰妖精们，悄悄走了过去。",
    "zh-tw": "未打擾妖精們，悄悄走了過去。",
    es: "Pasaste en silencio sin molestar a las hadas."
  },

  // event.life_spring.*
  "event.life_spring.prompt": {
    ja: "暗闇の中で神秘的な光を放つ泉を発見した。澄んだ水面を見つめていると、傷や疲労が洗い流されるようだ。ここで少し休んでいこうか？\n\n70%の確率でパーティ全員の軽傷・重傷とHPを完全に回復する。30%の確率でパーティ全員が最大HPの30%のダメージを受け、50ティックの間受けるダメージが20%増加する。",
    "zh-cn": "在黑暗中发现了一处散发着神秘光芒的泉水。凝视清澈的水波，伤痛与疲惫仿佛都将被洗涤一空。要在这里稍作休息吗？\n\n70%概率完全恢复全队队员的轻伤、重伤和生命值。30%概率全队队员受到相当于最大生命值30%的伤害，并在50嘀嗒内受到的伤害增加20%。",
    "zh-tw": "在黑暗中發現了一處散發著神秘光芒的泉水。凝視清澈的水波，傷痛與疲憊彷彿都將被洗滌一空。要在這裡稍作休息嗎？\n\n70%機率完全恢復全隊隊員的輕傷、重傷和生命值。30%機率全隊隊員受到相當於最大生命值30%的傷害，並在50嘀嗒內受到的傷害增加20%。",
    es: "Descubriste un manantial que emite una luz mística en la oscuridad. Al contemplar sus aguas cristalinas, parece que las heridas y el cansancio se desvanecerán. ¿Descansamos un momento aquí?\n\n70% de probabilidad de curar completamente las heridas leves y graves y los PS de todo el grupo. 30% de probabilidad de que todos los miembros del grupo reciban un daño equivalente al 30% de sus PS máximos y sufran un 20% más de daño durante 50 pulsos."
  },
  "event.life_spring.result.failure": {
    ja: "水に触れた瞬間、冷たい呪いが体を貫いた。汚染された泉だった！パーティ全員が最大HPの30%のダメージを受けた。これから50ティックの間、受けるダメージが20%増加する。",
    "zh-cn": "触碰到泉水的瞬间，刺骨的诅咒侵入了体内。这是一口被污染的泉水！全队队员受到了相当于最大生命值30%的伤害。接下来的50嘀嗒内，受到的伤害增加20%。",
    "zh-tw": "觸碰到泉水的瞬間，刺骨的詛咒侵入了體內。這是一口被污染的泉水！全隊隊員受到了相當於最大生命值30%的傷害。接下來的50嘀嗒內，受到的傷害增加20%。",
    es: "En el instante en que tocaron el agua, una gélida maldición penetró en sus cuerpos. ¡Era un manantial contaminado! Todos los miembros del grupo recibieron un daño equivalente al 30% de sus PS máximos. Sufrirán un 20% más de daño durante los próximos 50 pulsos."
  },
  "event.life_spring.result.pass": {
    ja: "泉の気配がどこか怪しい。水に手を触れず、道を急いだ。",
    "zh-cn": "泉水的气息隐约有些可疑。没有触碰泉水，匆匆赶路。",
    "zh-tw": "泉水的氣息隱約有些可疑。沒有觸碰泉水，匆匆趕路。",
    es: "El aura del manantial resulta sospechosa. Sin tocar el agua, el grupo apresuró el paso."
  },
  "event.life_spring.result.success": {
    ja: "温かい光が体を包み込み、傷がすっかり癒えた。ここは生命の泉だった！パーティ全員の軽傷・重傷とHPを完全に回復した。",
    "zh-cn": "温暖的光芒笼罩全身，伤口完全愈合。这里是生命之泉！完全恢复了全队队员的轻伤、重伤和生命值。",
    "zh-tw": "溫暖的光芒籠罩全身，傷口完全癒合。這裡是生命之泉！完全恢復了全隊隊員的輕傷、重傷和生命值。",
    es: "Una cálida luz envolvió los cuerpos y las heridas sanaron por completo. ¡Este era un Manantial de Vida! Se recuperaron por completo las heridas leves y graves y los PS de todos los miembros del grupo."
  },

  // event.evt_*
  "event.evt_abandoned_cart": {
    ja: "見捨てられた補給車",
    "zh-cn": "被遗弃的补给车",
    "zh-tw": "被遺棄的補給車",
    es: "Carro de suministros abandonado"
  },
  "event.evt_air_pocket": {
    ja: "風よけの野営地",
    "zh-cn": "避风营地",
    "zh-tw": "避風營地",
    es: "Campamento resguardado"
  },
  "event.evt_ancient_shrine": {
    ja: "古びた祭壇",
    "zh-cn": "陈旧祭坛",
    "zh-tw": "陳舊祭壇",
    es: "Santuario antiguo"
  },
  "event.evt_clockwork_vault": {
    ja: "ぜんまい金庫",
    "zh-cn": "发条金库",
    "zh-tw": "發條金庫",
    es: "Cámara de relojería"
  },
  "event.evt_collapsed_mine": {
    ja: "崩落した坑道",
    "zh-cn": "坍塌的坑道",
    "zh-tw": "坍塌的坑道",
    es: "Mina derrumbada"
  },
  "event.evt_cooling_vent": {
    ja: "冷却噴出口",
    "zh-cn": "冷却喷气口",
    "zh-tw": "冷卻噴氣口",
    es: "Conducto de refrigeración"
  },
  "event.evt_cracking_ice": {
    ja: "割れる氷板",
    "zh-cn": "开裂的冰面",
    "zh-tw": "開裂的冰面",
    es: "Hielo agrietado"
  },
  "event.evt_dungeon_earthquake": {
    ja: "ダンジョン地震",
    "zh-cn": "副本震动",
    "zh-tw": "地下城震動",
    es: "Terremoto en la mazmorra"
  },
  "event.evt_echo_merchant": {
    ja: "残響の商人",
    "zh-cn": "残响商人",
    "zh-tw": "殘響商人",
    es: "Comerciante del eco"
  },
  "event.evt_fairy_ring": {
    ja: "妖精との出会い",
    "zh-cn": "邂逅妖精",
    "zh-tw": "邂逅妖精",
    es: "Encuentro con las hadas"
  },
  "event.evt_forgotten_camp": {
    ja: "忘れられた野営地",
    "zh-cn": "被遗忘的营地",
    "zh-tw": "被遺忘的營地",
    es: "Campamento olvidado"
  },
  "event.evt_frozen_survivor": {
    ja: "雪原の案内人",
    "zh-cn": "雪原向导",
    "zh-tw": "雪原嚮導",
    es: "Guía de las nieves"
  },
  "event.evt_life_spring": {
    ja: "生命の泉",
    "zh-cn": "生命之泉",
    "zh-tw": "生命之泉",
    es: "Manantial de vida"
  },
  "event.evt_lucky_fountain": {
    ja: "幸運の泉",
    "zh-cn": "幸运之泉",
    "zh-tw": "幸運之泉",
    es: "Fuente de la fortuna"
  },
  "event.evt_luminous_bloom_forest": {
    ja: "輝く花",
    "zh-cn": "发光的花",
    "zh-tw": "發光的花",
    es: "Flor luminosa"
  },
  "event.evt_luminous_bloom_lava": {
    ja: "輝く花",
    "zh-cn": "发光的花",
    "zh-tw": "發光的花",
    es: "Flor luminosa"
  },
  "event.evt_luminous_bloom_ruins": {
    ja: "輝く花",
    "zh-cn": "发光的花",
    "zh-tw": "發光的花",
    es: "Flor luminosa"
  },
  "event.evt_luminous_bloom_snow": {
    ja: "輝く花",
    "zh-cn": "发光的花",
    "zh-tw": "發光的花",
    es: "Flor luminosa"
  },
  "event.evt_luminous_bloom_underwater": {
    ja: "輝く花",
    "zh-cn": "发光的花",
    "zh-tw": "發光的花",
    es: "Flor luminosa"
  },
  "event.evt_magma_vein": {
    ja: "マグマ鉱脈",
    "zh-cn": "岩浆矿脉",
    "zh-tw": "岩漿礦脈",
    es: "Veta de magma"
  },
  "event.evt_predator_tracks": {
    ja: "巨大捕食者の痕跡",
    "zh-cn": "巨型捕食者痕迹",
    "zh-tw": "巨型捕食者痕跡",
    es: "Rastros de depredador gigante"
  },
  "event.evt_rune_console": {
    ja: "ルーン制御盤",
    "zh-cn": "符文控制台",
    "zh-tw": "符文控制台",
    es: "Consola rúnica"
  },
  "event.evt_sealed_chest": {
    ja: "封印された宝箱",
    "zh-cn": "被封印的宝箱",
    "zh-tw": "被封印的寶箱",
    es: "Cofre sellado"
  },
  "event.evt_sunken_altar": {
    ja: "断崖の上の祭壇",
    "zh-cn": "绝壁之上的祭坛",
    "zh-tw": "絕壁之上的祭壇",
    es: "Altar sobre el acantilado"
  },
  "event.evt_treasure_key_cache": {
    ja: "錆びた鍵の保管箱",
    "zh-cn": "生锈钥匙保管盒",
    "zh-tw": "生鏽鑰匙保管盒",
    es: "Caja de llaves oxidadas"
  },
  "event.evt_wounded_scout": {
    ja: "負傷した偵察隊員",
    "zh-cn": "负伤的侦察队员",
    "zh-tw": "負傷的偵察隊員",
    es: "Explorador herido"
  },

  // event.choice.*
  "event.choice.evt_abandoned_cart.recover": {
    ja: "補給品回収",
    "zh-cn": "回收补给品",
    "zh-tw": "回收補給品",
    es: "Recuperar suministros"
  },
  "event.choice.evt_abandoned_cart.search": {
    ja: "捜索",
    "zh-cn": "搜寻",
    "zh-tw": "搜尋",
    es: "Registrar"
  },
  "event.choice.evt_air_pocket.maintain": {
    ja: "登山装備整備",
    "zh-cn": "整备登山装备",
    "zh-tw": "整備登山裝備",
    es: "Mantenimiento del equipo de escalada"
  },
  "event.choice.evt_ancient_shrine.interpret": {
    ja: "解読",
    "zh-cn": "解读",
    "zh-tw": "解讀",
    es: "Interpretar"
  },
  "event.choice.evt_clockwork_vault.synchronize": {
    ja: "同期化",
    "zh-cn": "同步",
    "zh-tw": "同步",
    es: "Sincronizar"
  },
  "event.choice.evt_collapsed_mine.detour": {
    ja: "迂回",
    "zh-cn": "绕行",
    "zh-tw": "繞行",
    es: "Desviar"
  },
  "event.choice.evt_collapsed_mine.force_mine": {
    ja: "強制作掘",
    "zh-cn": "强行开采",
    "zh-tw": "強行開採",
    es: "Minería forzada"
  },
  "event.choice.evt_cooling_vent.rest": {
    ja: "休息",
    "zh-cn": "休息",
    "zh-tw": "休息",
    es: "Descansar"
  },
  "event.choice.evt_cracking_ice.sprint": {
    ja: "全力疾走",
    "zh-cn": "全力冲刺",
    "zh-tw": "全力衝刺",
    es: "Correr a toda velocidad"
  },
  "event.choice.evt_dungeon_earthquake.brace": {
    ja: "揺れに耐える",
    "zh-cn": "稳住身形",
    "zh-tw": "穩住身形",
    es: "Resistir el temblor"
  },
  "event.choice.evt_echo_merchant.medical_supply": {
    ja: "医薬品購入",
    "zh-cn": "购买医药品",
    "zh-tw": "購買醫藥品",
    es: "Comprar suministros médicos"
  },
  "event.choice.evt_echo_merchant.ore_trade": {
    ja: "鉱石取引",
    "zh-cn": "交易矿石",
    "zh-tw": "交易礦石",
    es: "Comerciar minerales"
  },
  "event.choice.evt_fairy_ring.guard_ring": {
    ja: "対話を試みる",
    "zh-cn": "尝试沟通",
    "zh-tw": "嘗試溝通",
    es: "Intentar hablar"
  },
  "event.choice.evt_forgotten_camp.search": {
    ja: "捜索",
    "zh-cn": "搜寻",
    "zh-tw": "搜尋",
    es: "Registrar"
  },
  "event.choice.evt_frozen_survivor.rescue": {
    ja: "案内人に従う",
    "zh-cn": "跟随向导",
    "zh-tw": "跟隨嚮導",
    es: "Seguir al guía"
  },
  "event.choice.evt_life_spring.pass": {
    ja: "通り過ぎる",
    "zh-cn": "路过",
    "zh-tw": "路過",
    es: "Pasar de largo"
  },
  "event.choice.evt_life_spring.rest": {
    ja: "休んでいく",
    "zh-cn": "休息片刻",
    "zh-tw": "休息片刻",
    es: "Descansar"
  },
  "event.choice.evt_lucky_fountain.offer": {
    ja: "供物を捧げる",
    "zh-cn": "献上供品",
    "zh-tw": "獻上供品",
    es: "Ofrecer ofrenda"
  },
  "event.choice.evt_luminous_bloom_forest.gather": {
    ja: "採取する",
    "zh-cn": "采集",
    "zh-tw": "採集",
    es: "Recolectar"
  },
  "event.choice.evt_luminous_bloom_lava.gather": {
    ja: "採取する",
    "zh-cn": "采集",
    "zh-tw": "採集",
    es: "Recolectar"
  },
  "event.choice.evt_luminous_bloom_ruins.gather": {
    ja: "採取する",
    "zh-cn": "采集",
    "zh-tw": "採集",
    es: "Recolectar"
  },
  "event.choice.evt_luminous_bloom_snow.gather": {
    ja: "採取する",
    "zh-cn": "采集",
    "zh-tw": "採集",
    es: "Recolectar"
  },
  "event.choice.evt_luminous_bloom_underwater.gather": {
    ja: "採取する",
    "zh-cn": "采集",
    "zh-tw": "採集",
    es: "Recolectar"
  },
  "event.choice.evt_magma_vein.mine": {
    ja: "採掘",
    "zh-cn": "开采",
    "zh-tw": "開採",
    es: "Minar"
  },
  "event.choice.evt_predator_tracks.track": {
    ja: "追跡",
    "zh-cn": "追踪",
    "zh-tw": "追蹤",
    es: "Rastrear"
  },
  "event.choice.evt_rune_console.restart": {
    ja: "再稼働",
    "zh-cn": "重启",
    "zh-tw": "重啟",
    es: "Reiniciar"
  },
  "event.choice.evt_sealed_chest.unlock": {
    ja: "封印解除",
    "zh-cn": "解除封印",
    "zh-tw": "解除封印",
    es: "Desbloquear sello"
  },
  "event.choice.evt_sunken_altar.offer": {
    ja: "供物を捧げる",
    "zh-cn": "献上供品",
    "zh-tw": "獻上供品",
    es: "Ofrecer ofrenda"
  },
  "event.choice.evt_treasure_key_cache.pry": {
    ja: "保管箱を開ける",
    "zh-cn": "撬开保管盒",
    "zh-tw": "撬開保管盒",
    es: "Forzar caja"
  },
  "event.choice.evt_wounded_scout.pass": {
    ja: "通り過ぎる",
    "zh-cn": "路过",
    "zh-tw": "路過",
    es: "Pasar de largo"
  },
  "event.choice.evt_wounded_scout.share_supply": {
    ja: "補給品を分ける",
    "zh-cn": "分享补给品",
    "zh-tw": "分享補給品",
    es: "Compartir suministros"
  },
  "event.choice.hidden_seal.observe": {
    ja: "兆しをうかがう",
    "zh-cn": "观察征兆",
    "zh-tw": "觀察徵兆",
    es: "Examinar el augurio"
  },

  // event.hidden_seal.*
  "event.hidden_seal.canyon.a": {
    ja: "絶壁に突き刺さった封印石を抜くと風が止み、雲の彼方から巨大な翼が広がります。",
    "zh-cn": "拔出嵌在绝壁上的封印石后，风停歇了，云层深处展开了一对巨大的双翼。",
    "zh-tw": "拔出嵌在絕壁上的封印石後，風停歇了，雲層深處展開了一對巨大的雙翼。",
    es: "Al retirar la piedra sellada clavada en el acantilado, el viento cesa y unas enormes alas se despliegan más allá de las nubes."
  },
  "event.hidden_seal.canyon.b": {
    ja: "渓谷を横切る封印の鎖を断ち切ると、岩の尖峰が揺れ、低い咆哮が響き渡ります。",
    "zh-cn": "斩断横贯峡谷的封印锁链后，岩石尖峰开始震颤，低沉的咆哮回荡开来。",
    "zh-tw": "斬斷橫貫峽谷的封印鎖鏈後，岩石尖峰開始震顫，低沉的咆哮回盪開來。",
    es: "Al cortar la cadena de sellado que cruza el cañón, las cúspides de roca tiemblan y resuena un rugido grave."
  },
  "event.hidden_seal.distant_omen.default": {
    ja: "ダンジョンの深層から巨大な何かが目覚めるような鳴き声と振動が広がってきます。",
    "zh-cn": "从副本深处传来了某种庞然巨物觉醒般的咆哮与震颤。",
    "zh-tw": "從地下城深處傳來了某種龐然巨物覺醒般的咆哮與震顫。",
    es: "Desde las profundidades de la mazmorra resuenan alaridos y vibraciones, como si algo colosal estuviera despertando."
  },
  "event.hidden_seal.distant_omen.forest": {
    ja: "森の深層から巨大な獣が目覚めるような鳴き声がこだまします。",
    "zh-cn": "森林深处回荡起巨兽苏醒般的咆哮。",
    "zh-tw": "森林深處回盪起巨獸甦醒般的咆哮。",
    es: "Desde lo profundo del bosque resuena un rugido, como si una bestia colosal estuviera despertando."
  },
  "event.hidden_seal.distant_omen.lava": {
    ja: "洞窟の深層から巨大な鼓動とともに地脈が揺れ動き、鳴き声が広がります。",
    "zh-cn": "洞穴深处伴随着巨大的搏动，地脉剧烈震荡，咆哮声弥漫开来。",
    "zh-tw": "洞穴深處伴隨著巨大的搏動，地脈劇烈震盪，咆哮聲彌漫開來。",
    es: "Desde las profundidades de la caverna, las venas de la tierra convulsionan con un latido colosal mientras se propaga un rugido."
  },
  "event.hidden_seal.distant_omen.ruins": {
    ja: "遺跡の深層から巨大な歯車が回り、不吉な響きが広がっていきます。",
    "zh-cn": "遗迹深处巨大的齿轮开始转动，不祥的轰鸣扩散开来。",
    "zh-tw": "遺跡深處巨大的齒輪開始轉動，不祥的轟鳴擴散開來。",
    es: "En lo profundo de las ruinas, un colosal engranaje gira y una resonancia siniestra se extiende."
  },
  "event.hidden_seal.distant_omen.snow": {
    ja: "遥かな雪原の彼方から巨大な獣の鳴き声が地吹雪に乗ってこだまします。",
    "zh-cn": "在遥远的雪原深处，巨兽的咆哮随风雪回荡而来。",
    "zh-tw": "在遙遠的雪原深處，巨獸的咆哮隨風雪回盪而來。",
    es: "Más allá de las remotas llanuras nevadas, el aullido de una bestia gigantesca resuena transportado por la ventisca."
  },
  "event.hidden_seal.distant_omen.underwater": {
    ja: "渓谷の彼方から巨大な羽ばたきが巻き起こした突風と、低い鳴き声が押し寄せてきます。",
    "zh-cn": "峡谷彼端传来了巨大双翼拍打卷起的狂风与低沉的咆哮。",
    "zh-tw": "峽谷彼端傳來了巨大雙翼拍打捲起的狂風與低沉的咆哮。",
    es: "Desde el otro lado del cañón llegan ráfagas de viento provocadas por el batir de alas colosales, acompañadas de un grave rugido."
  },
  "event.hidden_seal.dun_low_forest.a": {
    ja: "苔に半ば埋もれた石碑を起こすと、森の奥深くから永き眠りについた獣の鳴き声が響き渡ります。",
    "zh-cn": "立起半埋在青苔中的石碑后，森林深处传来了沉睡已久的巨兽咆哮。",
    "zh-tw": "立起半埋在青苔中的石碑後，森林深處傳來了沉睡已久的巨獸咆哮。",
    es: "Al levantar la estela semienterrada en el musgo, el alarido de una bestia largamente dormida se propaga desde lo profundo del bosque."
  },
  "event.hidden_seal.dun_low_forest.b": {
    ja: "焚き木に選んだ空洞の古木を切り倒した瞬間、根の下で巨大な何かが身をよじり大地を揺るがします。",
    "zh-cn": "砍倒选作柴火的中空枯木的瞬间，根须下方某种庞然巨物翻动身躯，撼动了大地。",
    "zh-tw": "砍倒選作柴火的中空枯木的瞬間，根鬚下方某種龐然巨物翻動身軀，撼動了大地。",
    es: "En el instante en que talan un árbol viejo y hueco para leña, algo inmenso se remueve bajo las raíces y sacude la tierra."
  },
  "event.hidden_seal.dun_low_lava.a": {
    ja: "溶岩の裂け目を塞いでいた黒曜石の楔を抜くと、洞窟の下から溶鉱炉のような吐息が漏れ出してきます。",
    "zh-cn": "拔出堵在熔岩缝隙中的黑曜石楔子后，洞穴下方传来了犹如熔炉般的呼气声。",
    "zh-tw": "拔出堵在熔岩縫隙中的黑曜石楔子後，洞穴下方傳來了猶如熔爐般的呼氣聲。",
    es: "Al retirar la cuña de obsidiana que tapaba la fisura de lava, una respiración similar a la de un horno se escapa desde el fondo de la cueva."
  },
  "event.hidden_seal.dun_low_lava.b": {
    ja: "消えかけた火口に火種を投げ込むと、赤い亀裂が四方に広がり地脈が大きく揺れ動きます。",
    "zh-cn": "将火种扔进即将熄灭的火山口后，红色的裂痕向四方蔓延，地脉剧烈震荡。",
    "zh-tw": "將火種扔進即將熄滅的火山口後，紅色的裂痕向四方蔓延，地脈劇烈震盪。",
    es: "Al arrojar una brasa al cráter moribundo, grietas carmesíes se extienden en todas direcciones y las fallas terrestres se convulsionan violentamente."
  },
  "event.hidden_seal.dun_low_ruins.a": {
    ja: "石門のそばに欠けていたルーンの破片をはめ込むと、閉ざされた回廊の中で巨大な歯車が一つ回ります。",
    "zh-cn": "嵌上石门旁脱落的符文碎片后，封闭的回廊内传来了巨大齿轮转动一格的轰鸣。",
    "zh-tw": "嵌上石門旁脫落的符文碎片後，封閉的迴廊內傳來了巨大齒輪轉動一格的轟鳴。",
    es: "Al encajar el fragmento de runa faltante junto al portal de piedra, un engranaje colosal gira una muesca dentro del corredor cerrado."
  },
  "event.hidden_seal.dun_low_ruins.b": {
    ja: "埃をかぶった守護像に手を触れると、すべての石像の視線が一斉に地下へ向きます。",
    "zh-cn": "触碰落满灰尘的守护像后，所有石像的视线同时转向了地下。",
    "zh-tw": "觸碰落滿灰塵的守護像後，所有石像的視線同時轉向了地下。",
    es: "Al tocar la estatua guardiana cubierta de polvo, la mirada de todas las estatuas se dirige al unísono hacia las profundidades."
  },
  "event.hidden_seal.dun_low_snow.a": {
    ja: "雪だまりの中の氷の鐘を鳴らすと木霊は戻らず、遥かな雪原から飢えた遠吠えが答えます。",
    "zh-cn": "敲响雪堆中的冰钟后没有回音，唯有远方雪原传来了饥饿的嚎叫作为回应。",
    "zh-tw": "敲響雪堆中的冰鐘後沒有回音，唯有遠方雪原傳來了飢餓的嚎叫作為回應。",
    es: "Al tocar la campana de hielo entre los montículos de nieve, no regresa ningún eco, sino que un aullido hambriento responde desde la remota nieve."
  },
  "event.hidden_seal.dun_low_snow.b": {
    ja: "凍りついた鹿の角を祭壇から外すと、足元の氷板に巨大な足跡が広がっていきます。",
    "zh-cn": "从祭坛上取下冻结的鹿角后，脚下的冰面上逐渐蔓延开巨大的脚印。",
    "zh-tw": "從祭壇上取下凍結的鹿角後，腳下的冰面上逐漸蔓延開巨大的腳印。",
    es: "Al retirar la cornamenta congelada del altar, enormes huellas comienzan a extenderse por la capa de hielo bajo los pies."
  },
  "event.hidden_seal.dun_low_underwater.a": {
    ja: "絶壁に突き刺さった封印石を抜くと風が止み、雲の彼方から巨大な翼が広がります。",
    "zh-cn": "拔出嵌在绝壁上的封印石后，风停歇了，云层深处展开了一对巨大的双翼。",
    "zh-tw": "拔出嵌在絕壁上的封印石後，風停歇了，雲層深處展開了一對巨大的雙翼。",
    es: "Al retirar la piedra sellada clavada en el acantilado, el viento cesa y unas enormes alas se despliegan más allá de las nubes."
  },
  "event.hidden_seal.dun_low_underwater.b": {
    ja: "渓谷を横切る封印の鎖を断ち切ると、岩の尖峰が揺れ、低い咆哮が響き渡ります。",
    "zh-cn": "斩断横贯峡谷的封印锁链后，岩石尖峰开始震颤，低沉的咆哮回荡开来。",
    "zh-tw": "斬斷橫貫峽谷的封印鎖鏈後，岩石尖峰開始震顫，低沉的咆哮回盪開來。",
    es: "Al cortar la cadena de sellado que cruza el cañón, las cúspides de roca tiemblan y resuena un rugido grave."
  },
  "event.hidden_seal.dun_mid_forest.a": {
    ja: "毒キノコの群落を取り除くと封印の文様が刻まれた石が現れ、樹冠全体が低く呻きます。",
    "zh-cn": "清理掉毒蘑菇聚落后露出了刻有封印纹样的巨石，整片树冠发出了低沉的呻吟。",
    "zh-tw": "清理掉毒蘑菇聚落後露出了刻有封印紋樣的巨石，整片樹冠發出了低沉的呻吟。",
    es: "Al retirar la colonia de hongos venenosos queda al descubierto una piedra con glifos de sellado, y todo el dosel arbóreo gime débilmente."
  },
  "event.hidden_seal.dun_mid_forest.b": {
    ja: "黒く枯れ果てた蔓を燃やすと、煙の向こうの巨大な影が首を向けます。",
    "zh-cn": "焚烧枯黑的藤蔓后，烟雾彼端的巨大黑影转过了头。",
    "zh-tw": "焚燒枯黑的藤蔓後，煙霧彼端的巨大黑影轉過了頭。",
    es: "Al quemar las lianas ennegrecidas y secas, una inmensa sombra gira la cabeza detrás del humo."
  },
  "event.hidden_seal.dun_mid_lava.a": {
    ja: "溶岩断層に突き刺さったルーンの鎖を断ち切ると、岩壁の向こうから鉄の軋み混じりの咆哮が轟きます。",
    "zh-cn": "斩断嵌在熔岩断层上的符文锁链后，岩壁彼端迸发出夹杂着金属摩擦声的咆哮。",
    "zh-tw": "斬斷嵌在熔岩斷層上的符文鎖鏈後，岩壁彼端迸發出夾雜著金屬摩擦聲的咆哮。",
    es: "Al quebrar las cadenas rúnicas incrustadas en la falla de lava, ruge más allá de la pared de roca un alarido con resonancia metálica."
  },
  "event.hidden_seal.dun_mid_lava.b": {
    ja: "詰まっていた熱気排出口を開けると火柱が噴き上がり、マグマ深層の巨大な鼓動が速まります。",
    "zh-cn": "打开堵塞的热气排出口后冲起火柱，岩浆深处传来的巨大搏动随之加快。",
    "zh-tw": "打開堵塞的熱氣排出口後衝起火柱，岩漿深處傳來的巨大搏動隨之加快。",
    es: "Al abrir el respiradero de calor obstruido se alza un pilar de fuego, y el latido gigantesco en las profundidades del magma se acelera."
  },
  "event.hidden_seal.dun_mid_ruins.a": {
    ja: "止まっていたルーン機械に動力を送ると封印数値が一つ消え、回廊の端から鉄の蹄が響きます。",
    "zh-cn": "为停止运转的符文机械注入动力后，封印数值消退了一处，回廊尽头响起了铁蹄声。",
    "zh-tw": "為停止運轉的符文機械注入動力後，封印數值消退了一處，迴廊盡頭響起了鐵蹄聲。",
    es: "Al reactivar la máquina rúnica detenida se desvanece un glifo de sellado, y al final del corredor resuena el eco de pezuñas de hierro."
  },
  "event.hidden_seal.dun_mid_ruins.b": {
    ja: "回転罠の軸を逆回転させると、壁の奥深くから錠が解かれる音が響き渡ります。",
    "zh-cn": "反向转动旋转陷阱的中轴后，墙壁深处接连响起了锁扣解开的声响。",
    "zh-tw": "反向轉動旋轉陷阱的中軸後，牆壁深處接連響起了鎖扣解開的聲響。",
    es: "Al girar en sentido inverso el eje de la trampa rotatoria, el sonido de pestillos liberándose resuena desde lo profundo del muro."
  },
  "event.hidden_seal.dun_mid_snow.a": {
    ja: "氷結要塞の封印旗を降ろすと、城壁の向こうから吹雪が一点に集まり始めます。",
    "zh-cn": "降下冰结要塞的封印旗帜后，城墙彼端的暴风雪汇聚成了一处风暴核心。",
    "zh-tw": "降下冰結要塞的封印旗幟後，城牆彼端的暴風雪匯聚成了一處風暴核心。",
    es: "Al arriar el estandarte de sellado de la fortaleza congelada, la ventisca más allá de las murallas converge en un único punto."
  },
  "event.hidden_seal.dun_mid_snow.b": {
    ja: "霜の張った牢獄の扉を溶かすと中はもぬけの殻で、天井の上から重い爪の音が動き出します。",
    "zh-cn": "融化结霜的牢门后发现内部空空如也，天花板上方传来了沉重的利爪爬动声。",
    "zh-tw": "融化結霜的牢門後發現內部空空如也，天花板上方傳來了沉重的利爪爬動聲。",
    es: "Al fundir la puerta helada de la celda se descubre que está vacía, mientras el sonido de pesadas garras se mueve sobre el techo."
  },
  "event.hidden_seal.dun_mid_underwater.a": {
    ja: "絶壁に突き刺さった封印石を抜くと風が止み、雲の彼方から巨大な翼が広がります。",
    "zh-cn": "拔出嵌在绝壁上的封印石后，风停歇了，云层深处展开了一对巨大的双翼。",
    "zh-tw": "拔出嵌在絕壁上的封印石後，風停歇了，雲層深處展開了一對巨大的雙翼。",
    es: "Al retirar la piedra sellada clavada en el acantilado, el viento cesa y unas enormes alas se despliegan más allá de las nubes."
  },
  "event.hidden_seal.dun_mid_underwater.b": {
    ja: "渓谷を横切る封印の鎖を断ち切ると、岩の尖峰が揺れ、低い咆哮が響き渡ります。",
    "zh-cn": "斩断横贯峡谷的封印锁链后，岩石尖峰开始震颤，低沉的咆哮回荡开来。",
    "zh-tw": "斬斷橫貫峽谷的封印鎖鏈後，岩石尖峰開始震顫，低沉的咆哮回盪開來。",
    es: "Al cortar la cadena de sellado que cruza el cañón, las cúspides de roca tiemblan y resuena un rugido grave."
  },
  "event.hidden_seal.dun_top_forest.a": {
    ja: "世界樹の根を締め付けていた鉄鎖を一本解くと、深淵の下から樹皮を引っ掻く音が湧き上がります。",
    "zh-cn": "解开一条束缚世界树根系的铁链后，深渊下方传来了抓挠树皮的刺耳声响。",
    "zh-tw": "解開一條束縛世界樹根系的鐵鏈後，深淵下方傳來了抓撓樹皮的刺耳聲響。",
    es: "Al soltar una de las cadenas que atenazaba las raíces del Árbol del Mundo, el sonido de garras arañando la corteza sube desde el abismo."
  },
  "event.hidden_seal.dun_top_forest.b": {
    ja: "祭壇の黒い種を砕くと大樹全体が歪み、封印の地の息遣いが荒くなります。",
    "zh-cn": "捏碎祭坛上的黑种子后整棵巨树扭曲起来，封印之地的呼吸变得粗重急促。",
    "zh-tw": "捏碎祭壇上的黑種子後整棵巨樹扭曲起來，封印之地的呼吸變得粗重急促。",
    es: "Al quebrar la semilla negra del altar, el gran árbol entero se retuerce y la respiración del lugar del sello se vuelve jadeante."
  },
  "event.hidden_seal.dun_top_lava.a": {
    ja: "バルログの溶鉱炉を封じていた釘を抜くと溶鉄が黒く冷え固まり、炎の背後から鎖がちぎれる音が響きます。",
    "zh-cn": "拔出封住巴洛古熔炉的铆钉后铁水发黑冷却，烈焰后方传来了锁链断裂的声音。",
    "zh-tw": "拔出封住巴洛古熔爐的鉚釘後鐵水發黑冷卻，烈焰後方傳來了鎖鏈斷裂的聲音。",
    es: "Al extraer el clavo que sellaba el horno de Balrog, el hierro fundido se apaga y se vuelve negro, seguido del chasquido de cadenas rompiéndose tras el fuego."
  },
  "event.hidden_seal.dun_top_lava.b": {
    ja: "消えぬ火炎で封印文を焼き払うと溶鉱炉の床が割れ、巨大な蹄の音が鳴り響きます。",
    "zh-cn": "以不灭之焰焚毁封印文字后熔炉地面裂开，传来了雷鸣般的巨大蹄声。",
    "zh-tw": "以不滅之焰焚毀封印文字後熔爐地面裂開，傳來了雷鳴般的巨大蹄聲。",
    es: "Al quemar los glifos del sello en las llamas inextinguibles, el suelo del horno se resquebraja y retumban pezuñas gigantescas."
  },
  "event.hidden_seal.dun_top_ruins.a": {
    ja: "次元の扉から最後の封印文字を消すと、隙間の向こうの何者かが内側から扉を叩きます。",
    "zh-cn": "抹去次元之门上的最后一个封印文字后，裂隙彼端的某种存在从内侧敲击起大门。",
    "zh-tw": "抹去次元之門上的最後一個封印文字後，裂隙彼端的某種存在從內側敲擊起大門。",
    es: "Al borrar el último glifo de sellado de la puerta dimensional, algo al otro lado de la hendidura golpea la puerta desde el interior."
  },
  "event.hidden_seal.dun_top_ruins.b": {
    ja: "深層部の逆回転装置を作動させると空間が折り畳まれ、見えざる巨体が通路を引っ掻きます。",
    "zh-cn": "启动深层部的反转装置后空间发生折叠，看不见的庞大身躯开始抓挠通道。",
    "zh-tw": "啟動深層部的反轉裝置後空間發生折疊，看不見的龐大身軀開始抓撓通道。",
    es: "Al activar el mecanismo de inversión en las profundidades, el espacio se pliega y una masa gigantesca invisible rasca el pasaje."
  },
  "event.hidden_seal.dun_top_snow.a": {
    ja: "白竜雪峰の鱗の紋章を裏返すと空の雲が渦巻き、山頂が揺れ動きます。",
    "zh-cn": "翻转白龙雪峰上的龙鳞徽记后天空云层涡旋激荡，山巅为之震颤。",
    "zh-tw": "翻轉白龍雪峰上的龍鱗徽記後天空雲層渦旋激盪，山巔為之震顫。",
    es: "Al voltear el blasón de escamas en el Pico del Dragón Blanco, las nubes del cielo forman un torbellino y la cumbre tiembla."
  },
  "event.hidden_seal.dun_top_snow.b": {
    ja: "氷の玉座に突き刺さった剣を抜くと、山の下で眠れる羽ばたきが雪崩のように押し寄せてきます。",
    "zh-cn": "拔出插在冰王座上的剑后，沉睡在山脚下的羽翼扇动声如雪崩般奔涌而至。",
    "zh-tw": "拔出插在冰王座上的劍後，沉睡在山腳下的羽翼扇動聲如雪崩般奔湧而至。",
    es: "Al desenvainar la espada clavada en el trono de hielo, el aleteo dormido bajo la montaña se precipita como una avalancha."
  },
  "event.hidden_seal.dun_top_underwater.a": {
    ja: "絶壁に突き刺さった封印石を抜くと風が止み、雲の彼方から巨大な翼が広がります。",
    "zh-cn": "拔出嵌在绝壁上的封印石后，风停歇了，云层深处展开了一对巨大的双翼。",
    "zh-tw": "拔出嵌在絕壁上的封印石後，風停歇了，雲層深處展開了一對巨大的雙翼。",
    es: "Al retirar la piedra sellada clavada en el acantilado, el viento cesa y unas enormes alas se despliegan más allá de las nubes."
  },
  "event.hidden_seal.dun_top_underwater.b": {
    ja: "渓谷を横切る封印の鎖を断ち切ると、岩の尖峰が揺れ、低い咆哮が響き渡ります。",
    "zh-cn": "斩断横贯峡谷的封印锁链后，岩石尖峰开始震颤，低沉的咆哮回荡开来。",
    "zh-tw": "斬斷橫貫峽谷的封印鎖鏈後，岩石尖峰開始震顫，低沉的咆哮回盪開來。",
    es: "Al cortar la cadena de sellado que cruza el cañón, las cúspides de roca tiemblan y resuena un rugido grave."
  },
  "event.hidden_seal.dun_up_forest.a": {
    ja: "割れた精霊像の目を嵌め直すと鳥の鳴き声が一瞬で途絶え、森の中から角笛のような咆哮が轟きます。",
    "zh-cn": "装回破损精灵像的眼珠后鸟鸣骤停，森林深处随之迸发出如号角般的咆哮。",
    "zh-tw": "裝回破損精靈像的眼珠後鳥鳴驟停，森林深處隨之迸發出如號角般的咆哮。",
    es: "Al encajar el ojo roto en la estatua espiritual, el canto de las aves cesa en un instante y resuena desde el bosque un rugido semejante a un cuerno."
  },
  "event.hidden_seal.dun_up_forest.b": {
    ja: "樹液で固まった祭壇を拭い去ると世界樹の根が心臓のように鼓動し始めます。",
    "zh-cn": "擦净被树汁凝固的祭坛后，世界树的根系如心脏般开始跳动。",
    "zh-tw": "擦淨被樹汁凝固的祭壇後，世界樹的根系如心臟般開始跳動。",
    es: "Al limpiar el altar endurecido por la savia, las raíces del Árbol del Mundo comienzan a latir como un corazón."
  },
  "event.hidden_seal.dun_up_lava.a": {
    ja: "火山心臓部の冷却石を取り除くと溶岩が逆流し、炎の中に瞳が一つ浮かび上がります。",
    "zh-cn": "移走火山核心处的冷却石后熔岩逆流，烈焰中浮现出一只巨瞳。",
    "zh-tw": "移走火山核心處的冷卻石後熔岩逆流，烈焰中浮現出一隻巨瞳。",
    es: "Al retirar la piedra refrigerante del corazón volcánico, la lava fluye en sentido inverso y un ojo se revela dentro de las llamas."
  },
  "event.hidden_seal.dun_up_lava.b": {
    ja: "灰に覆われた祭壇に火を灯すと、山全体が息を吸い込むように収縮します。",
    "zh-cn": "点燃覆满灰烬的祭坛后，整座山峰宛如深吸了一口气般收缩。",
    "zh-tw": "點燃覆滿灰燼的祭壇後，整座山峰宛如深吸了一口氣般收縮。",
    es: "Al encender el altar cubierto de cenizas, la montaña entera se contrae como si contuviera el aliento."
  },
  "event.hidden_seal.dun_up_ruins.a": {
    ja: "古代記録板の消された名前を復元すると、書庫のすべての文書が一斉に震え始めます。",
    "zh-cn": "复原古代记录板上被抹去的名字后，藏书阁内的所有典籍一同震颤起来。",
    "zh-tw": "復原古代記錄板上被抹去的名字後，藏書閣內的所有典籍一同震顫起來。",
    es: "Al restaurar el nombre borrado en la tablilla ancestral, todos los manuscritos del archivo tiemblan a la vez."
  },
  "event.hidden_seal.dun_up_ruins.b": {
    ja: "封印装置の赤いレンズを取り外すと記録保管所の下から巨大な石棺が開きます。",
    "zh-cn": "取下封印装置上的红色透镜后，档案室下方开启了一座巨大的石棺。",
    "zh-tw": "取下封印裝置上的紅色透鏡後，檔案室下方開啟了一座巨大的石棺。",
    es: "Al retirar la lente roja del mecanismo del sello, un enorme sarcófago se abre bajo el archivo."
  },
  "event.hidden_seal.dun_up_snow.a": {
    ja: "吹雪の中の石像の口から氷の栓を抜くと、渓谷全体に低い咆哮が木霊します。",
    "zh-cn": "拔掉暴风雪中石像嘴里的冰塞后，整片峡谷回荡起低沉的咆哮。",
    "zh-tw": "拔掉暴風雪中石像嘴裡的冰塞後，整片峽谷回盪起低沉的咆哮。",
    es: "Al quitar el tapón de hielo de la boca de la estatua en la ventisca, un rugido grave hace eco en todo el desfiladero."
  },
  "event.hidden_seal.dun_up_snow.b": {
    ja: "万年雪の下の青い残り火を消すと氷壁が裂け、巨大な影が身を起こします。",
    "zh-cn": "熄灭万年雪下微弱的蓝火苗后冰壁崩裂，巨大的暗影站起了身姿。",
    "zh-tw": "熄滅萬年雪下微弱的藍火苗後冰壁崩裂，巨大的暗影站起了身姿。",
    es: "Al extinguir la brasa azul bajo la nieve perpetua, el muro de hielo se fractura y una sombra inmensa se alza."
  },
  "event.hidden_seal.dun_up_underwater.a": {
    ja: "絶壁に突き刺さった封印石を抜くと風が止み、雲の彼方から巨大な翼が広がります。",
    "zh-cn": "拔出嵌在绝壁上的封印石后，风停歇了，云层深处展开了一对巨大的双翼。",
    "zh-tw": "拔出嵌在絕壁上的封印石後，風停歇了，雲層深處展開了一對巨大的雙翼。",
    es: "Al retirar la piedra sellada clavada en el acantilado, el viento cesa y unas enormes alas se despliegan más allá de las nubes."
  },
  "event.hidden_seal.dun_up_underwater.b": {
    ja: "渓谷を横切る封印の鎖を断ち切ると、岩の尖峰が揺れ、低い咆哮が響き渡ります。",
    "zh-cn": "斩断横贯峡谷的封印锁链后，岩石尖峰开始震颤，低沉的咆哮回荡开来。",
    "zh-tw": "斬斷橫貫峽谷的封印鎖鏈後，岩石尖峰開始震顫，低沉的咆哮回盪開來。",
    es: "Al cortar la cadena de sellado que cruza el cañón, las cúspides de roca tiemblan y resuena un rugido grave."
  },
  "event.hidden_seal.forest.a": {
    ja: "苔に半ば埋もれた石碑を起こすと、森の奥深くから永き眠りについた獣の鳴き声が響き渡ります。",
    "zh-cn": "立起半埋在青苔中的石碑后，森林深处传来了沉睡已久的巨兽咆哮。",
    "zh-tw": "立起半埋在青苔中的石碑後，森林深處傳來了沉睡已久的巨獸咆哮。",
    es: "Al levantar la estela semienterrada en el musgo, el alarido de una bestia largamente dormida se propaga desde lo profundo del bosque."
  },
  "event.hidden_seal.forest.b": {
    ja: "焚き木に選んだ空洞の古木を切り倒した瞬間、根の下で巨大な何かが身をよじり大地を揺るがします。",
    "zh-cn": "砍倒选作柴火的中空枯木的瞬间，根须下方某种庞然巨物翻动身躯，撼动了大地。",
    "zh-tw": "砍倒選作柴火的中空枯木的瞬間，根鬚下方某種龐然巨物翻動身軀，撼動了大地。",
    es: "En el instante en que talan un árbol viejo y hueco para leña, algo inmenso se remueve bajo las raíces y sacude la tierra."
  },
  "event.hidden_seal.lava.a": {
    ja: "溶岩の裂け目を塞いでいた黒曜石の楔を抜くと、洞窟の下から溶鉱炉のような吐息が漏れ出してきます。",
    "zh-cn": "拔出堵在熔岩缝隙中的黑曜石楔子后，洞穴下方传来了犹如熔炉般的呼气声。",
    "zh-tw": "拔出堵在熔岩縫隙中的黑曜石楔子後，洞穴下方傳來了猶如熔爐般的呼氣聲。",
    es: "Al retirar la cuña de obsidiana que tapaba la fisura de lava, una respiración similar a la de un horno se escapa desde el fondo de la cueva."
  },
  "event.hidden_seal.lava.b": {
    ja: "消えかけた火口に火種を投げ込むと、赤い亀裂が四方に広がり地脈が大きく揺れ動きます。",
    "zh-cn": "将火种扔进即将熄灭的火山口后，红色的裂痕向四方蔓延，地脉剧烈震荡。",
    "zh-tw": "將火種扔進即將熄滅的火山口後，紅色的裂痕向四方蔓延，地脈劇烈震盪。",
    es: "Al arrojar una brasa al cráter moribundo, grietas carmesíes se extienden en todas direcciones y las fallas terrestres se convulsionan violentamente."
  },
  "event.hidden_seal.ruins.a": {
    ja: "石門のそばに欠けていたルーンの破片をはめ込むと、閉ざされた回廊の中で巨大な歯車が一つ回ります。",
    "zh-cn": "嵌上石门旁脱落的符文碎片后，封闭的回廊内传来了巨大齿轮转动一格的轰鸣。",
    "zh-tw": "嵌上石門旁脫落的符文碎片後，封閉的迴廊內傳來了巨大齒輪轉動一格的轟鳴。",
    es: "Al encajar el fragmento de runa faltante junto al portal de piedra, un engranaje colosal gira una muesca dentro del corredor cerrado."
  },
  "event.hidden_seal.ruins.b": {
    ja: "埃をかぶった守護像に手を触れると、すべての石像の視線が一斉に地下へ向きます。",
    "zh-cn": "触碰落满灰尘的守护像后，所有石像的视线同时转向了地下。",
    "zh-tw": "觸碰落滿灰塵的守護像後，所有石像的視線同時轉向了地下。",
    es: "Al tocar la estatua guardiana cubierta de polvo, la mirada de todas las estatuas se dirige al unísono hacia las profundidades."
  },
  "event.hidden_seal.snow.a": {
    ja: "雪だまりの中の氷の鐘を鳴らすと木霊は戻らず、遥かな雪原から飢えた遠吠えが答えます。",
    "zh-cn": "敲响雪堆中的冰钟后没有回音，唯有远方雪原传来了饥饿的嚎叫作为回应。",
    "zh-tw": "敲響雪堆中的冰鐘後沒有回音，唯有遠方雪原傳來了飢餓的嚎叫作為回應。",
    es: "Al tocar la campana de hielo entre los montículos de nieve, no regresa ningún eco, sino que un aullido hambriento responde desde la remota nieve."
  },
  "event.hidden_seal.snow.b": {
    ja: "凍りついた鹿の角を祭壇から外すと、足元の氷板に巨大な足跡が広がっていきます。",
    "zh-cn": "从祭坛上取下冻结的鹿角后，脚下的冰面上逐渐蔓延开巨大的脚印。",
    "zh-tw": "從祭壇上取下凍結的鹿角後，腳下的冰面上逐漸蔓延開巨大的腳印。",
    es: "Al retirar la cornamenta congelada del altar, enormes huellas comienzan a extenderse por la capa de hielo bajo los pies."
  },
  "event.hidden_seal.trigger": {
    ja: "封印の前兆",
    "zh-cn": "封印前兆",
    "zh-tw": "封印前兆",
    es: "Presagio del sello roto"
  }
};

const events = {};
const unmapped = [];

for (const item of inputData) {
  if (!item.Key.startsWith("event.")) continue;
  const trans = eventDict[item.Key];
  if (!trans) {
    unmapped.push(item);
  } else {
    events[item.Key] = {
      ja: trans.ja,
      "zh-cn": trans["zh-cn"],
      "zh-tw": trans["zh-tw"],
      es: trans.es
    };
  }
}

if (unmapped.length > 0) {
  console.error("Unmapped events:", unmapped);
  process.exit(1);
}

const outPath = path.join(__dirname, "events.js");
const content = `"use strict";\n\nmodule.exports = ${JSON.stringify(events, null, 2)};\n`;
fs.writeFileSync(outPath, content, "utf8");
console.log(`Successfully generated events.js with ${Object.keys(events).length} items.`);

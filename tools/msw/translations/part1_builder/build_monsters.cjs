"use strict";

const fs = require("fs");
const path = require("path");
const inputData = require("../Adventure_input_part1.json");

const monsterDict = {
  "블루머쉬맘": {
    ja: "ブルーマシュマム",
    "zh-cn": "蓝蘑菇妈妈",
    "zh-tw": "藍蘑菇媽媽",
    es: "Mamá Champiñón azul"
  },
  "블루 와이번": {
    ja: "ブルーワイバーン",
    "zh-cn": "蓝翼龙",
    "zh-tw": "藍翼龍",
    es: "Wyvern azul"
  },
  "키메라": {
    ja: "キメラ",
    "zh-cn": "奇美拉",
    "zh-tw": "奇美拉",
    es: "Quimera"
  },
  "크림슨발록": {
    ja: "クリムゾンバルログ",
    "zh-cn": "地狱巴洛古",
    "zh-tw": "地獄巴洛古",
    es: "Balrog carmesí"
  },
  "크림슨 발록": {
    ja: "クリムゾンバルログ",
    "zh-cn": "地狱巴洛古",
    "zh-tw": "地獄巴洛古",
    es: "Balrog carmesí"
  },
  "다크 와이번": {
    ja: "ダークワイバーン",
    "zh-cn": "黑翼龙",
    "zh-tw": "黑翼龍",
    es: "Wyvern oscuro"
  },
  "데우": {
    ja: "デウ",
    "zh-cn": "仙人掌爸爸",
    "zh-tw": "仙人長老",
    es: "Deo"
  },
  "스우": {
    ja: "スウ",
    "zh-cn": "斯乌",
    "zh-tw": "史烏",
    es: "Lotus"
  },
  "루시드": {
    ja: "ルシード",
    "zh-cn": "露希妲",
    "zh-tw": "露希妲",
    es: "Lucid"
  },
  "윌": {
    ja: "ウィル",
    "zh-cn": "威尔",
    "zh-tw": "威爾",
    es: "Will"
  },
  "데미안": {
    ja: "デミアン",
    "zh-cn": "戴米安",
    "zh-tw": "戴米安",
    es: "Damien"
  },
  "차원 침략자 · 하급": {
    ja: "次元侵略者・下級",
    "zh-cn": "次元入侵者·下级",
    "zh-tw": "次元入侵者·下級",
    es: "Invasor dimensional (inferior)"
  },
  "다일": {
    ja: "ダイル",
    "zh-cn": "沼泽巨鳄",
    "zh-tw": "巨鱷",
    es: "Dyle"
  },
  "파우스트": {
    ja: "ファウスト",
    "zh-cn": "浮斯特",
    "zh-tw": "浮斯特",
    es: "Fausto"
  },
  "그리프": {
    ja: "グリフ",
    "zh-cn": "格里芬",
    "zh-tw": "格里芬",
    es: "Grifo"
  },
  "마뇽": {
    ja: "マノン",
    "zh-cn": "喷火龙",
    "zh-tw": "噴火龍",
    es: "Manon"
  },
  "설산의 마녀": {
    ja: "雪山の魔女",
    "zh-cn": "雪山魔女",
    "zh-tw": "雪山魔女",
    es: "Bruja de la montaña nevada"
  },
  "스텀피": {
    ja: "スタンピー",
    "zh-cn": "树妖王",
    "zh-tw": "樹妖王",
    es: "Stumpy"
  },
  "혼테일": {
    ja: "ホーンテイル",
    "zh-cn": "暗黑龙王",
    "zh-tw": "闇黑龍王",
    es: "Horntail"
  },
  "카이린": {
    ja: "カイリン",
    "zh-cn": "凯琳",
    "zh-tw": "卡伊琳",
    es: "Kyrin"
  },
  "주니어발록": {
    ja: "ジュニアバルログ",
    "zh-cn": "小巴洛古",
    "zh-tw": "巴洛古",
    es: "Balrog Jr."
  },
  "주니어 발록": {
    ja: "ジュニアバルログ",
    "zh-cn": "小巴洛古",
    "zh-tw": "巴洛古",
    es: "Balrog Jr."
  },
  "킹크랑": {
    ja: "キングクラン",
    "zh-cn": "巨型寄居蟹",
    "zh-tw": "巨型寄居蟹",
    es: "Rey Clang"
  },
  "레비아탄": {
    ja: "レヴィアタン",
    "zh-cn": "利维坦",
    "zh-tw": "利維坦",
    es: "Leviatán"
  },
  "마노": {
    ja: "マノ",
    "zh-cn": "巨蜗牛",
    "zh-tw": "瑪諾",
    es: "Mano"
  },
  "믹스골렘": {
    ja: "ミックスゴーレム",
    "zh-cn": "混合石巨人",
    "zh-tw": "混合石巨人",
    es: "Golem mixto"
  },
  "머쉬맘": {
    ja: "マシュマム",
    "zh-cn": "蘑菇妈妈",
    "zh-tw": "蘑菇媽媽",
    es: "Mamá Champiñón"
  },
  "구미호": {
    ja: "九尾狐",
    "zh-cn": "九尾狐",
    "zh-tw": "九尾狐",
    es: "Zorro de nueve colas"
  },
  "오파츠": {
    ja: "オーパーツ",
    "zh-cn": "欧帕兹",
    "zh-tw": "歐帕茲",
    es: "Opachu"
  },
  "파츠": {
    ja: "パーツ",
    "zh-cn": "帕奇",
    "zh-tw": "帕奇",
    es: "Pachu"
  },
  "레드 와이번": {
    ja: "レッドワイバーン",
    "zh-cn": "红翼龙",
    "zh-tw": "紅翼龍",
    es: "Wyvern rojo"
  },
  "레드와이번": {
    ja: "レッドワイバーン",
    "zh-cn": "红翼龙",
    "zh-tw": "紅翼龍",
    es: "Wyvern rojo"
  },
  "리치": {
    ja: "リッチ",
    "zh-cn": "巫妖",
    "zh-tw": "巫妖",
    es: "Riche"
  },
  "세르프": {
    ja: "セルフ",
    "zh-cn": "巨型贝壳",
    "zh-tw": "巨型海星",
    es: "Seruf"
  },
  "타이머": {
    ja: "タイマー",
    "zh-cn": "闹钟",
    "zh-tw": "提莫",
    es: "Timer"
  },
  "좀비 머쉬맘": {
    ja: "ゾンビマシュマム",
    "zh-cn": "僵尸蘑菇妈妈",
    "zh-tw": "殭屍蘑菇媽媽",
    es: "Mamá Champiñón zombi"
  },
  "파풀라투스": {
    ja: "パプラディス",
    "zh-cn": "帕普拉图斯",
    "zh-tw": "帕普拉圖斯",
    es: "Papulatus"
  },
  "스켈레곤": {
    ja: "スケレゴン",
    "zh-cn": "骨龙",
    "zh-tw": "骨龍",
    es: "Skelegon"
  },
  "스노우맨": {
    ja: "スノーマン",
    "zh-cn": "雪人巨怪",
    "zh-tw": "雪人巨怪",
    es: "Hombre de nieve"
  },
  "물의정령": {
    ja: "水の精霊",
    "zh-cn": "水之精灵",
    "zh-tw": "水之精靈",
    es: "Espíritu del agua"
  },
  "자쿰": {
    ja: "ジャクム",
    "zh-cn": "扎昆",
    "zh-tw": "殘暴炎魔",
    es: "Zakum"
  },
  "균열 집행자": {
    ja: "亀裂の執行者",
    "zh-cn": "裂隙执行者",
    "zh-tw": "裂隙執行者",
    es: "Ejecutor de la fisura"
  },
  "균열 약탈자": {
    ja: "亀裂の略奪者",
    "zh-cn": "裂隙掠夺者",
    "zh-tw": "裂隙掠奪者",
    es: "Saqueador de la fisura"
  },
  "균열 정찰자": {
    ja: "亀裂の偵察者",
    "zh-cn": "裂隙侦察兵",
    "zh-tw": "裂隙偵察兵",
    es: "Explorador de la fisura"
  },
  "공허 지휘관": {
    ja: "虚空の指揮官",
    "zh-cn": "虚空指挥官",
    "zh-tw": "虛空指揮官",
    es: "Comandante del vacío"
  },
  "공허 사수": {
    ja: "虚空の射手",
    "zh-cn": "虚空射手",
    "zh-tw": "虛空射手",
    es: "Tirador del vacío"
  },
  "공허 추적자": {
    ja: "虚空の追跡者",
    "zh-cn": "虚空追猎者",
    "zh-tw": "虛空追獵者",
    es: "Rastreador del vacío"
  },
  "침식 감독관": {
    ja: "侵食の監督官",
    "zh-cn": "侵蚀督军",
    "zh-tw": "侵蝕督軍",
    es: "Supervisor de la erosión"
  },
  "침식 파괴병": {
    ja: "侵食の破壊兵",
    "zh-cn": "侵蚀破坏兵",
    "zh-tw": "侵蝕破壞兵",
    es: "Destructor de la erosión"
  },
  "침식 감시자": {
    ja: "侵食の監視者",
    "zh-cn": "侵蚀监视者",
    "zh-tw": "侵蝕監視者",
    es: "Vigía de la erosión"
  },
  "심연 기사": {
    ja: "深淵の騎士",
    "zh-cn": "深渊骑士",
    "zh-tw": "深淵騎士",
    es: "Caballero del abismo"
  },
  "심연 비룡": {
    ja: "深淵の飛竜",
    "zh-cn": "深渊飞龙",
    "zh-tw": "深淵飛龍",
    es: "Dracón del abismo"
  },
  "심연 포식자": {
    ja: "深淵の捕食者",
    "zh-cn": "深渊捕食者",
    "zh-tw": "深淵捕食者",
    es: "Depredador del abismo"
  },
  "블러드하프": {
    ja: "ブラッドハープ",
    "zh-cn": "血腥哈维",
    "zh-tw": "血腥哈維",
    es: "Arpía sangrienta"
  },
  "푸른켄타우로스": {
    ja: "青ケンタウロス",
    "zh-cn": "蓝色半人马",
    "zh-tw": "藍色半人馬",
    es: "Centauro azul"
  },
  "본피쉬": {
    ja: "ボーンフィッシュ",
    "zh-cn": "骨鱼",
    "zh-tw": "骨魚",
    es: "Pez hueso"
  },
  "버블피쉬": {
    ja: "バブルフィッシュ",
    "zh-cn": "泡泡鱼",
    "zh-tw": "泡泡魚",
    es: "Pez burbuja"
  },
  "처프": {
    ja: "チャーピー",
    "zh-cn": "巧菲",
    "zh-tw": "巧菲",
    es: "Chirppy"
  },
  "플라이아이": {
    ja: "フライアイ",
    "zh-cn": "飞眼兽",
    "zh-tw": "飛眼獸",
    es: "Ojo volador"
  },
  "망둥이": {
    ja: "マンドゥン",
    "zh-cn": "弹涂鱼",
    "zh-tw": "彈塗魚",
    es: "Gobio"
  },
  "치크세이버": {
    ja: "チークセーバー",
    "zh-cn": "奇克塞巴",
    "zh-tw": "奇克塞巴",
    es: "Helly"
  },
  "미니빈": {
    ja: "ミニビーン",
    "zh-cn": "迷你品克缤",
    "zh-tw": "迷你皮卡啾",
    es: "Mini Bean"
  },
  "스카이세이버": {
    ja: "スカイセーバー",
    "zh-cn": "斯凯塞巴",
    "zh-tw": "斯凱塞巴",
    es: "Planey"
  },
  "푸퍼": {
    ja: "プーパー",
    "zh-cn": "刺豚",
    "zh-tw": "刺豚",
    es: "Poopa"
  },
  "씨클": {
    ja: "シークル",
    "zh-cn": "海马",
    "zh-tw": "海馬",
    es: "Cickle"
  },
  "콜드아이": {
    ja: "コールドアイ",
    "zh-cn": "冰独眼兽",
    "zh-tw": "冰獨眼獸",
    es: "Ojo frío"
  },
  "쿨리좀비": {
    ja: "クーリゾンビ",
    "zh-cn": "矿工僵尸",
    "zh-tw": "殭屍",
    es: "Zombi culí"
  },
  "쿨리 좀비": {
    ja: "クーリゾンビ",
    "zh-cn": "矿工僵尸",
    "zh-tw": "殭屍",
    es: "Zombi culí"
  },
  "커즈아이": {
    ja: "カースアイ",
    "zh-cn": "诅咒之眼",
    "zh-tw": "詛咒之眼",
    es: "Ojo maldito"
  },
  "사이티": {
    ja: "サイティ",
    "zh-cn": "赛伊提",
    "zh-tw": "賽伊提",
    es: "Cyti"
  },
  "다크드레이크": {
    ja: "ダークドレイク",
    "zh-cn": "暗黑龙",
    "zh-tw": "黑幼龍",
    es: "Draco oscuro"
  },
  "다크페페": {
    ja: "ダークペペ",
    "zh-cn": "黑暗企鹅",
    "zh-tw": "黑暗企鵝",
    es: "Pepe oscuro"
  },
  "다크스톤골렘": {
    ja: "ダークストーンゴーレム",
    "zh-cn": "黑暗石巨人",
    "zh-tw": "黑暗石巨人",
    es: "Golem de piedra oscura"
  },
  "다크스텀프": {
    ja: "ダークスタンプ",
    "zh-cn": "黑木妖",
    "zh-tw": "黑木妖",
    es: "Tocón oscuro"
  },
  "다크예티": {
    ja: "ダークイエティ",
    "zh-cn": "黑暗雪吉拉",
    "zh-tw": "黑暗雪吉拉",
    es: "Yeti oscuro"
  },
  "드레이크": {
    ja: "ドレイク",
    "zh-cn": "青龙",
    "zh-tw": "幼龍",
    es: "Draco"
  },
  "이블아이": {
    ja: "イービルアイ",
    "zh-cn": "独眼兽",
    "zh-tw": "獨眼獸",
    es: "Ojo maligno"
  },
  "타락임프": {
    ja: "堕落したインプ",
    "zh-cn": "堕落小鬼",
    "zh-tw": "墮落小鬼",
    es: "Diablillo caído"
  },
  "파이어보어": {
    ja: "ファイアボア",
    "zh-cn": "火猪",
    "zh-tw": "火爆地怪",
    es: "Jabalí de fuego"
  },
  "파이어파이로프": {
    ja: "ファイアパイロープ",
    "zh-cn": "火焰石",
    "zh-tw": "火焰石",
    es: "Píropo de fuego"
  },
  "비틀": {
    ja: "ビートル",
    "zh-cn": "甲虫",
    "zh-tw": "甲蟲",
    es: "Escarabajo"
  },
  "카파 드레이크": {
    ja: "カッパードレイク",
    "zh-cn": "铜龙",
    "zh-tw": "銅幼龍",
    es: "Draco de cobre"
  },
  "듀얼 비틀": {
    ja: "デュアルビートル",
    "zh-cn": "双角甲虫",
    "zh-tw": "雙角甲蟲",
    es: "Escarabajo dual"
  },
  "와일드 카고": {
    ja: "ワイルドカーゴ",
    "zh-cn": "恶魔之子",
    "zh-tw": "瓦斯特",
    es: "Kargo salvaje"
  },
  "초록버섯": {
    ja: "緑キノコ",
    "zh-cn": "绿蘑菇",
    "zh-tw": "綠水蕈",
    es: "Champiñón verde"
  },
  "헥터": {
    ja: "ヘクタ",
    "zh-cn": "贝贝",
    "zh-tw": "貝貝",
    es: "Héctor"
  },
  "뿔버섯": {
    ja: "ツノキノコ",
    "zh-cn": "刺蘑菇",
    "zh-tw": "刺菇菇",
    es: "Champiñón cornudo"
  },
  "아이스드레이크": {
    ja: "アイスドレイク",
    "zh-cn": "冰龙",
    "zh-tw": "冰龍",
    es: "Draco de hielo"
  },
  "아이언뮤테": {
    ja: "アイアンミュテ",
    "zh-cn": "钢铁穆太",
    "zh-tw": "鋼鐵穆太",
    es: "Mutt de hierro"
  },
  "주니어레이스": {
    ja: "ジュニアレイス",
    "zh-cn": "小幽灵",
    "zh-tw": "小幽靈",
    es: "Espectro Jr."
  },
  "주니어예티": {
    ja: "ジュニアイエティ",
    "zh-cn": "小雪吉拉",
    "zh-tw": "小雪吉拉",
    es: "Yeti Jr."
  },
  "캇파": {
    ja: "カッパ",
    "zh-cn": "河童",
    "zh-tw": "河童",
    es: "Kappa"
  },
  "크라피": {
    ja: "クラッピー",
    "zh-cn": "克拉比",
    "zh-tw": "克拉比",
    es: "Krapi"
  },
  "크릴라": {
    ja: "クリラ",
    "zh-cn": "克里拉",
    "zh-tw": "克里拉",
    es: "Krilla"
  },
  "딥 버푼": {
    ja: "ディープバプン",
    "zh-cn": "幽灵小丑",
    "zh-tw": "深層小丑",
    es: "Bufón profundo"
  },
  "파이어봄": {
    ja: "ファイアボム",
    "zh-cn": "火焰炸弹",
    "zh-tw": "火焰炸彈",
    es: "Bomba de fuego"
  },
  "파이어독": {
    ja: "ファイアドッグ",
    "zh-cn": "火狗",
    "zh-tw": "地獄獵犬",
    es: "Perro de fuego"
  },
  "파이어스톤볼": {
    ja: "ファイアストーンボール",
    "zh-cn": "火石球",
    "zh-tw": "火焰石球",
    es: "Bola de piedra de fuego"
  },
  "피아누스": {
    ja: "ピアヌス",
    "zh-cn": "皮亚努斯",
    "zh-tw": "皮亞努斯",
    es: "Pianus"
  },
  "파이렛": {
    ja: "パイレート",
    "zh-cn": "幽灵海盗",
    "zh-tw": "幽靈海盜",
    es: "Pirata fantasma"
  },
  "레드 드레이크": {
    ja: "レッドドレイク",
    "zh-cn": "赤龙",
    "zh-tw": "赤龍",
    es: "Draco rojo"
  },
  "레드드레이크": {
    ja: "レッドドレイク",
    "zh-cn": "赤龙",
    "zh-tw": "赤龍",
    es: "Draco rojo"
  },
  "루팡": {
    ja: "ルパン",
    "zh-cn": "鲁胖",
    "zh-tw": "猴子",
    es: "Lupin"
  },
  "마티안": {
    ja: "マーティアン",
    "zh-cn": "外星人",
    "zh-tw": "馬提安",
    es: "Marciano"
  },
  "옥토퍼스": {
    ja: "オクトパス",
    "zh-cn": "章鱼怪",
    "zh-tw": "章魚怪",
    es: "Pulpo"
  },
  "주황버섯": {
    ja: "オレンジキノコ",
    "zh-cn": "橙蘑菇",
    "zh-tw": "橘子菇菇",
    es: "Champiñón naranja"
  },
  "붉은켄타우로스": {
    ja: "赤ケンタウロス",
    "zh-cn": "红色半人马",
    "zh-tw": "紅色半人馬",
    es: "Centauro rojo"
  },
  "깨비": {
    ja: "トッケビ",
    "zh-cn": "鬼怪",
    "zh-tw": "鬼怪",
    es: "Duende"
  },
  "다크 코니언": {
    ja: "ダークコーニアン",
    "zh-cn": "暗黑双角龙",
    "zh-tw": "黑暗雙角龍",
    es: "Cornian oscuro"
  },
  "다크 리티": {
    ja: "ダークリティ",
    "zh-cn": "黑暗利提",
    "zh-tw": "黑暗利提",
    es: "Leatty oscuro"
  },
  "엘리쟈": {
    ja: "エリジャー",
    "zh-cn": "艾利杰",
    "zh-tw": "艾利傑",
    es: "Eliza"
  },
  "게이트키퍼": {
    ja: "ゲートキーパー",
    "zh-cn": "门卫",
    "zh-tw": "守門人",
    es: "Guardián de la puerta"
  },
  "삼미호": {
    ja: "三尾狐",
    "zh-cn": "三尾狐",
    "zh-tw": "三尾狐",
    es: "Zorro de tres colas"
  },
  "스켈로스": {
    ja: "スケロス",
    "zh-cn": "骨骸龙",
    "zh-tw": "化石龍",
    es: "Skelosaurus"
  },
  "스톤볼": {
    ja: "ストーンボール",
    "zh-cn": "石球",
    "zh-tw": "石球",
    es: "Bola de piedra"
  },
  "타나토스": {
    ja: "タナトス",
    "zh-cn": "塔纳托斯",
    "zh-tw": "塔納托斯",
    es: "Tánatos"
  },
  "샤크": {
    ja: "シャーク",
    "zh-cn": "鲨鱼",
    "zh-tw": "鯊魚",
    es: "Tiburón"
  },
  "슬라임": {
    ja: "スライム",
    "zh-cn": "绿水灵",
    "zh-tw": "綠水靈",
    es: "Slime"
  },
  "라이칸스로프": {
    ja: "ライカンスロープ",
    "zh-cn": "狼人",
    "zh-tw": "狼人",
    es: "Licántropo"
  },
  "스티지": {
    ja: "スティジ",
    "zh-cn": "小蝙蝠",
    "zh-tw": "蝙蝠",
    es: "Estigio"
  },
  "스톤골렘": {
    ja: "ストーンゴーレム",
    "zh-cn": "石巨人",
    "zh-tw": "石巨人",
    es: "Golem de piedra"
  },
  "스텀프": {
    ja: "スタンプ",
    "zh-cn": "木妖",
    "zh-tw": "木妖",
    es: "Tocón"
  },
  "화이트팽": {
    ja: "ホワイトパン",
    "zh-cn": "白狼",
    "zh-tw": "白狼",
    es: "Colmillo Blanco"
  },
  "와일드보어": {
    ja: "ワイルドボア",
    "zh-cn": "野猪",
    "zh-tw": "野豬",
    es: "Jabalí salvaje"
  },
  "예티": {
    ja: "イエティ",
    "zh-cn": "雪吉拉",
    "zh-tw": "雪吉拉",
    es: "Yeti"
  },
  "예티와페페": {
    ja: "イエティとペペ",
    "zh-cn": "雪吉拉与企鹅",
    "zh-tw": "雪吉拉與企鵝",
    es: "Yeti y Pepe"
  },
  "좀비루팡": {
    ja: "ゾンビルパン",
    "zh-cn": "僵尸猴",
    "zh-tw": "殭屍猴",
    es: "Lupin zombi"
  }
};

const monsters = {};
const unmapped = [];

for (const item of inputData) {
  if (!item.Key.startsWith("monster.")) continue;
  const trans = monsterDict[item.ko];
  if (!trans) {
    unmapped.push(item);
  } else {
    monsters[item.Key] = {
      ja: trans.ja,
      "zh-cn": trans["zh-cn"],
      "zh-tw": trans["zh-tw"],
      es: trans.es
    };
  }
}

if (unmapped.length > 0) {
  console.error("Unmapped monsters:", unmapped);
  process.exit(1);
}

const outPath = path.join(__dirname, "monsters.js");
const content = `"use strict";\n\nmodule.exports = ${JSON.stringify(monsters, null, 2)};\n`;
fs.writeFileSync(outPath, content, "utf8");
console.log(`Successfully generated monsters.js with ${Object.keys(monsters).length} items.`);

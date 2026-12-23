"""Reviewed Mandarin phrases for chinese_romanizer.py.

Each key is a run of Han characters (simplified or traditional). Its value is
the Pinyin exactly as it goes into the sort key, so one table covers names,
words the segmenter splits wrongly, and readings pypinyin gets wrong.

Spelling: a person's family and given names are two words (Boli Lingmeng), a
generic place suffix stands apart (Minglian Si), everything else is one word
unless the phrase really is several.

The segmenter treats each key as a word it knows, so a longer everyday word
can still win where the two overlap. If an entry does not take effect, list
the longer phrase (东方红魔乡, because 东方红 is a word of its own).
"""

_PHRASES: dict[str, str] = {
    # --- Touhou characters ---
    "博丽": "Boli", "灵梦": "Lingmeng",
    "雾雨": "Wuyu", "魔理沙": "Molisha",
    "露米娅": "Lumiya", "琪露诺": "Qilunuo", "红美铃": "Hong Meiling",
    "帕秋莉": "Paqiuli", "帕琪": "Paqi", "诺蕾姬": "Nuoleiji",
    "十六夜": "Shiliuye", "咲夜": "Xiaoye",
    "蕾米莉亚": "Leimiliya", "斯卡蕾特": "Sikaleite",
    "芙兰朵露": "Fulanduolu", "芙兰": "Fulan",
    "露娜萨": "Lunasa", "梅露兰": "Meilulan", "莉莉卡": "Lilika",
    "妖梦": "Yaomeng", "西行寺": "Xixingsi", "幽幽子": "Youyouzi",
    "八云": "Bayun", "八云紫": "Bayun Zi", "八云蓝": "Bayun Lan",
    "伊吹": "Yichui", "萃香": "Cuixiang", "米斯蒂娅": "Misidiya",
    "上白泽": "Shangbaize", "慧音": "Huiyin",
    "铃仙": "Lingxian", "优昙华院": "Youtanhuayuan", "因幡": "Yinfan",
    "八意": "Bayi", "永琳": "Yonglin",
    "蓬莱山": "Penglaishan", "辉夜": "Huiye", "妹红": "Meihong",
    "射命丸": "Shemingwan", "射命丸文": "Shemingwan Wen",
    "风见幽香": "Fengjian Youxiang", "四季映姬": "Siji Yingji",
    "小野塚": "Xiaoyezhong", "河城": "Hecheng", "荷取": "Hequ",
    "东风谷": "Dongfenggu", "早苗": "Zaomiao",
    "八坂": "Baban", "神奈子": "Shennaizi",
    "洩矢": "Xieshi", "诹访": "Zoufang", "诹访子": "Zoufangzi",
    "比那名居": "Binamingju", "永江衣玖": "Yongjiang Yijiu",
    "帕露西": "Paluxi", "星熊勇仪": "Xingxiong Yongyi",
    "古明地": "Gumingdi", "火焰猫燐": "Huoyanmao Lin",
    "灵乌路空": "Lingwulu Kong", "娜兹玲": "Naziling",
    "多多良小伞": "Duoduoliang Xiaosan", "云居一轮": "Yunju Yilun",
    "村纱水蜜": "Cunsha Shuimi", "寅丸星": "Yinwan Xing",
    "幽谷响子": "Yougu Xiangzi",
    "宫古芳香": "Gonggu Fangxiang", "霍青娥": "Huo Qing'e",
    "苏我屠自古": "Suwo Tuzigu", "物部布都": "Wubu Budu",
    "丰聪耳神子": "Fengcong'er Shenzi",
    "今泉影狼": "Jinquan Yinglang", "鬼人正邪": "Guiren Zhengxie",
    "少名针妙丸": "Shaoming Zhenmiaowan", "堀川雷鼓": "Kuchuan Leigu",
    "稀神探女": "Xishen Tannü", "克劳恩皮丝": "Kelao'enpisi",
    "摩多罗隐岐奈": "Moduoluo Yinqinai",
    "宇佐见": "Yuzuojian", "稗田阿求": "Baitian Aqiu",

    # --- Touhou places, titles and terms ---
    "东方红魔乡": "Dongfang Hongmo Xiang",
    "妖妖梦": "Yaoyaomeng", "妖妖妖妖梦": "Yao Yao Yao Yao Meng",
    "永夜抄": "Yongye Chao",
    "花映塚": "Huaying Zhong", "星莲船": "Xinglian Chuan",
    "辉针城": "Huizhen Cheng", "绀珠传": "Ganzhu Zhuan",
    "鬼形兽": "Guixing Shou", "虹龙洞": "Honglong Dong",
    "绯想天": "Feixiang Tian", "非想天则": "Feixiang Tianze",
    "心绮楼": "Xinqi Lou", "深秘录": "Shenmi Lu",
    "命莲寺": "Minglian Si", "香霖堂": "Xianglin Tang",
    "铃奈庵": "Lingnai An", "三途河": "Santu He", "花田": "Huatian",
    "天鸟船": "Tianniao Chuan", "浅间": "Qianjian",
    "樱华院": "Yinghua Yuan",
    "秘封": "Mifeng", "神隐": "Shenyin", "常世": "Changshi",
    "逢魔": "Fengmo", "竹取": "Zhuqu", "华胥": "Huaxu",
    "无何有": "Wuheyou", "现人神": "Xianrenshen", "桥姬": "Qiaoji",
    "白狼": "Bailang", "埴轮": "Zhilun",

    # --- Other names and loanwords ---
    "潘地漫尼克": "Pandimannike", "克鲁苏": "Kelusu",
    "厄里倪厄斯": "Elini'esi", "爱尔斯特": "Ai'ersite",
    "赛博": "Saibo", "净琉璃": "Jingliuli",
    "曼珠沙华": "Manzhushahua", "八咫乌": "Bazhiwu",

    # --- Reviewed Mandarin title fragments ---
    "月下花见急行": "Yuexia Huajian Jixing",
    "幻花风宴": "Huanhua Fengyan",
    "潺流的春径演映": "Chanliu De Chunjing Yanying",
    "古瓷的妖兽祭": "Guci De Yaoshou Ji",
    "曾所未见的沆漭星幕": "Ceng Suo Wei Jian De Hangmang Xingmu",
    "天官风角秘盘": "Tianguan Fengjiao Mipan",

    # --- Readings ---
    "长相思": "Chang Xiangsi", "长明": "Changming", "长留": "Changliu",
    "月都": "Yue Du", "雾都": "Wu Du", "之都": "Zhi Du",
    "古佛": "Gu Fo", "连弹": "Liantan", "神话传": "Shenhua Zhuan",
    "西洋乐": "Xiyang Yue", "室内乐": "Shinei Yue", "薄醉": "Bo Zui",
    "幽雅地": "Youya De", "热烈地": "Relie De",

    # --- Word breaks ---
    "化鸟之诗": "Huaniao Zhi Shi", "之恋色": "Zhi Lianse",
    "瓿中游龙": "Bu Zhong Youlong", "初见方园": "Chujian Fangyuan",
    "无缘由": "Wu Yuanyou", "吾令": "Wu Ling", "得闲趣话": "Dexian Quhua",
    "寄梦华歌": "Jimeng Huage", "往生": "Wangsheng",
}

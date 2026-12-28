# -*- coding: utf-8 -*-
"""P13 地理目录：白俄罗斯 6 州 + 明斯克市（州为大体，城市为具体）与城市→州映射。

用于：前端按活动所在城市/州上报浏览量；归档按 region/city 读取并保留；看板按州汇总、下钻到城市。
unknown city → id/region `other`（其他/未归类）。
"""
from __future__ import annotations

REGIONS = [
    {"id": "minsk-city", "zh": "明斯克市", "ru": "Минск", "en": "Minsk City"},
    {"id": "minsk", "zh": "明斯克州", "ru": "Минская область", "en": "Minsk Region"},
    {"id": "brest", "zh": "布列斯特州", "ru": "Брестская область", "en": "Brest Region"},
    {"id": "vitebsk", "zh": "维捷布斯克州", "ru": "Витебская область", "en": "Vitebsk Region"},
    {"id": "gomel", "zh": "戈梅利州", "ru": "Гомельская область", "en": "Gomel Region"},
    {"id": "grodno", "zh": "格罗德诺州", "ru": "Гродненская область", "en": "Grodno Region"},
    {"id": "mogilev", "zh": "莫吉廖夫州", "ru": "Могилёвская область", "en": "Mogilev Region"},
    {"id": "other", "zh": "其他/未归类", "ru": "Другое", "en": "Other"},
]

# (ru name as in events.city, id, zh name)
_CITY_GROUPS = {
    "minsk-city": [
        ("Минск", "minsk", "明斯克"),
    ],
    "minsk": [
        ("Борисов", "borisov", "鲍里索夫"), ("Дзержинск", "dzerzhinsk", "捷尔任斯克"),
        ("Молодечно", "molodechno", "莫洛杰奇诺"), ("Слуцк", "slutsk", "斯卢茨克"),
        ("Солигорск", "soligorsk", "索利戈尔斯克"), ("Жодино", "zhodino", "若季诺"),
        ("Смолевичи", "smolevichi", "斯莫列维奇"), ("Вилейка", "vileyka", "维列伊卡"),
        ("Логойск", "logoysk", "洛戈伊斯克"), ("Марьина Горка", "maryina-gorka", "马里纳戈尔卡"),
        ("Столбцы", "stolbtsy", "斯托尔布齐"), ("Несвиж", "nesvizh", "涅斯维日"),
        ("Березино", "berezino", "别列津诺"), ("Крупки", "krupki", "克鲁普基"),
        ("Червень", "cherven", "切尔文"), ("Узда", "uzda", "乌兹达"),
        ("Воложин", "volozhin", "沃洛任"), ("Мядель", "myadel", "米亚德尔"),
        ("Старые Дороги", "starye-dorogi", "旧多罗吉"), ("Любань", "lyuban", "柳班"),
        ("Копыль", "kopyl", "科佩尔"), ("Клецк", "kletsk", "克列茨克"),
    ],
    "brest": [
        ("Брест", "brest", "布列斯特"), ("Барановичи", "baranovichi", "巴拉诺维奇"),
        ("Пинск", "pinsk", "平斯克"), ("Кобрин", "kobrin", "科布林"),
        ("Ивацевичи", "ivatsevichi", "伊瓦采维奇"), ("Берёза", "bereza", "别廖扎"),
        ("Дрогичин", "drogichin", "德罗吉钦"), ("Иваново", "ivanovo", "伊万诺沃"),
        ("Каменец", "kamenets", "卡梅涅茨"), ("Лунинец", "luninets", "卢尼涅茨"),
        ("Малорита", "malorita", "马洛里塔"), ("Столин", "stolin", "斯托林"),
        ("Жабинка", "zhabinka", "扎宾卡"), ("Ганцевичи", "gantsevichi", "甘采维奇"),
        ("Ляховичи", "lyakhovichi", "利亚霍维奇"), ("Микашевичи", "mikashevichi", "米卡谢维奇"),
        ("Телеханы", "telekhany", "捷列哈内"), ("Белоозёрск", "beloozersk", "别洛奥焦尔斯克"),
    ],
    "vitebsk": [
        ("Витебск", "vitebsk", "维捷布斯克"), ("Орша", "orsha", "奥尔沙"),
        ("Полоцк", "polotsk", "波洛茨克"), ("Новополоцк", "novopolotsk", "新波洛茨克"),
        ("Браслав", "braslav", "布拉斯拉夫"), ("Городок", "gorodok", "戈罗多克"),
        ("Миоры", "miory", "米奥里"), ("Глубокое", "glubokoe", "格卢博科耶"),
        ("Лепель", "lepel", "列佩利"), ("Поставы", "postavy", "波斯塔维"),
        ("Россоны", "rossony", "罗索内"), ("Сенно", "senno", "先诺"),
        ("Толочин", "tolochin", "托洛钦"), ("Ушачи", "ushachi", "乌沙奇"),
        ("Чашники", "chashniki", "恰什尼基"), ("Шумилино", "shumilino", "舒米利诺"),
        ("Докшицы", "dokshitsy", "多克希齐"), ("Бешенковичи", "beshenkovichi", "别申科维奇"),
        ("Верхнедвинск", "verhnedvinsk", "上德温斯克"), ("Дубровно", "dubrovno", "杜布罗夫诺"),
        ("Лиозно", "liozno", "利奥兹诺"),
    ],
    "gomel": [
        ("Гомель", "gomel", "戈梅利"), ("Мозырь", "mozyr", "莫济里"),
        ("Жлобин", "zhlobin", "日洛宾"), ("Калинковичи", "kalinkovichi", "卡林科维奇"),
        ("Речица", "rechitsa", "列奇察"), ("Рогачёв", "rogachev", "罗加乔夫"),
        ("Светлогорск", "svetlogorsk", "斯韦特洛戈尔斯克"), ("Добруш", "dobrush", "多布鲁什"),
        ("Ельск", "elsk", "叶利斯克"), ("Лельчицы", "lelchitsy", "列利奇齐"),
        ("Лоев", "loev", "洛耶夫"), ("Наровля", "narovlya", "纳罗夫利亚"),
        ("Октябрьский", "oktyabrsky", "十月镇"), ("Петриков", "petrikov", "彼得里科夫"),
        ("Чечерск", "chechersk", "切切尔斯克"), ("Ветка", "vetka", "韦特卡"),
        ("Буда-Кошелёво", "buda-koshelevo", "布达-科舍廖沃"), ("Хойники", "khoiniki", "霍伊尼基"),
        ("Брагин", "bragin", "布拉金"), ("Корма", "korma", "科尔马"),
        ("Красный Берег", "krasny-bereg", "克拉斯内别列格"),
    ],
    "grodno": [
        ("Гродно", "grodno", "格罗德诺"), ("Лида", "lida", "利达"),
        ("Слоним", "slonim", "斯洛尼姆"), ("Волковыск", "volkovysk", "沃尔科维斯克"),
        ("Сморгонь", "smorgon", "斯莫尔贡"), ("Новогрудок", "novogrudok", "新格鲁多克"),
        ("Ошмяны", "oshmyany", "奥什米亚内"), ("Щучин", "shchuchin", "休钦"),
        ("Мосты", "mosty", "莫斯蒂"), ("Дятлово", "dyatlovo", "佳特洛沃"),
        ("Ивье", "ivye", "伊维耶"), ("Кореличи", "korelichi", "科列利奇"),
        ("Вороново", "voronovo", "沃罗诺沃"), ("Зельва", "zelva", "泽利瓦"),
        ("Свислочь", "svisloch", "斯维斯洛奇"), ("Берестовица", "berestovitsa", "别列斯托维察"),
        ("Островец", "ostrovets", "奥斯特罗韦茨"),
    ],
    "mogilev": [
        ("Могилёв", "mogilev", "莫吉廖夫"), ("Бобруйск", "bobruisk", "博布鲁伊斯克"),
        ("Горецкий", "gorki", "戈尔基"), ("Горки", "gorki", "戈尔基"),
        ("Костюковичи", "kostyukovichi", "科斯秋科维奇"), ("Кричев", "krichev", "克里切夫"),
        ("Осиповичи", "osipovichi", "奥西波维奇"), ("Климовичи", "klimovichi", "克利莫维奇"),
        ("Чаусы", "chausy", "恰乌西"), ("Чериков", "cherikov", "切里科夫"),
        ("Славгород", "slavgorod", "斯拉夫戈罗德"), ("Краснополье", "krasnopolye", "克拉斯诺波列"),
        ("Круглое", "krugloe", "克鲁格洛耶"), ("Белыничи", "belynichi", "贝雷尼奇"),
        ("Быхов", "bykhov", "贝霍夫"), ("Дрибин", "dribin", "德里宾"),
        ("Кировск", "kirovsk", "基洛夫斯克"), ("Мстиславль", "mstislavl", "姆斯季斯拉夫尔"),
        ("Хотимск", "khotimsk", "霍季姆斯克"), ("Шклов", "shklov", "什克洛夫"),
        ("Глуск", "glusk", "格卢斯克"),
    ],
}

CITIES: dict[str, dict] = {}
for _region, _items in _CITY_GROUPS.items():
    for _ru, _id, _zh in _items:
        CITIES[_ru] = {"id": _id, "zh": _zh, "ru": _ru, "region": _region}

REGION_BY_ID = {r["id"]: r for r in REGIONS}
OTHER_CITY = {"id": "other", "zh": "其他/未归类", "ru": "Другое", "region": "other"}


def city_info(name: str) -> dict:
    """Return catalog city info for an event city name; unknown → other."""
    n = (name or "").strip()
    if n in CITIES:
        return CITIES[n]
    # tolerate "г. Минск" / trailing spaces etc.
    n2 = n.replace("г.", "").replace("г ", "").strip()
    if n2 in CITIES:
        return CITIES[n2]
    return {"id": "other", "zh": n or "其他/未归类", "ru": n or "Другое", "region": "other"}


def geo_payload() -> dict:
    """Payload embedded into the page: city name → {id, zh, region}; regions metadata."""
    return {
        "regions": {r["id"]: {"zh": r["zh"], "ru": r["ru"], "en": r["en"]} for r in REGIONS},
        "cities": {name: {"id": c["id"], "zh": c["zh"], "region": c["region"]} for name, c in CITIES.items()},
    }

# -*- coding: utf-8 -*-
"""价格判定回归测试：防止"收费活动被标免费"的问题复发。

运行：python tests/test_price.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.extract import classify_price  # noqa: E402

CASES = [
    # (文本, 期望结果)
    ("Цены на гостевые сервисы: Поляна Camp – 79,95 Br, Лесной Camp – 134,95 Br. "
     "Свободный вход в VIVA CLUB для проживающих", 0),
    ("Кемпинги на 4 дня: Поляна Camp – 79,95 Br; Просто Camp – 44,95 Br", 0),
    ("Вход: всего 5 рублей", 0),
    ("Билеты можно приобрести в кассе", 0),
    ("Билеты от 25 BYN на сайте", 0),
    ("Стоимость участия 25 BYN", 0),
    ("Цены на проживание: 79,95 Br", 0),
    ("Продажа билетов открыта", 0),
    ("Концерт пройдет 5 декабря в филармонии", None),
    # 免费场景
    ("Вход свободный, приходите!", 1),
    ("Вход бесплатный для всех", 1),
    ("Вход свободный, участие в мастер-классах — 5 рублей", 1),
    ("Бесплатное посещение выставки", 1),
    ("Торжественное открытие завтра. Вход в этот день будет свободным с 16:30 до 17:30", 1),
]


def main():
    failed = 0
    for text, expected in CASES:
        got = classify_price(None, text)
        if got != expected:
            failed += 1
            print(f"FAIL: {got} != {expected} | {text[:80]}")
    if failed:
        print(f"{failed} 个用例失败")
        raise SystemExit(1)
    print(f"价格测试通过：{len(CASES)} 个用例")


if __name__ == "__main__":
    main()

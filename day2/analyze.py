"""Расчёты по двум CSV из папки скрипта. Python 3.9+, без внешних библиотек."""
import csv
from collections import defaultdict
from datetime import datetime
from pathlib import Path
from statistics import mean, median

ROOT = Path(__file__).resolve().parent


def read_rows(filename):
    with (ROOT / filename).open(encoding="utf-8-sig", newline="") as stream:
        rows = list(csv.DictReader(stream))
    if not rows or len({r["id"] for r in rows}) != len(rows):
        raise ValueError(f"{filename}: нет строк или повторяется ID")
    return rows


def minutes(value):
    stamp = datetime.strptime(value, "%H:%M")
    return stamp.hour * 60 + stamp.minute


def share(count, total):
    return f"{count}/{total} ({100 * count / total:.1f}%)" if total else "нет данных"


def main():
    observations = read_rows("observations.csv")
    answers = read_rows("survey.csv")
    waits = {}
    by_length = defaultdict(list)
    by_time = defaultdict(list)
    ids = {r["id"] for r in observations}
    for row in observations:
        if not row["начало_обслуживания"]:
            continue  # Не подменяем неизвестное время нулём.
        delay = minutes(row["начало_обслуживания"]) - minutes(row["встал"])
        if delay < 0:
            raise ValueError(f"{row['id']}: нарушен порядок отметок")
        waits[row["id"]] = delay
        by_length[int(row["впереди_чел"])].append(delay)
        by_time[row["встал"]].append(delay)

    if not waits:
        raise ValueError("Нет завершённых замеров")
    print("Полные замеры:", share(len(waits), len(observations)))
    print("Среднее, медиана, минимум, максимум (мин):",
          round(mean(waits.values()), 2), median(waits.values()),
          min(waits.values()), max(waits.values()))
    for time, values in sorted(by_time.items()):
        print(time, "замеров:", len(values), "среднее:", round(mean(values), 2))
    for length, values in sorted(by_length.items()):
        if len(values) > 1:
            print("Впереди:", length, "ожидание (мин):", values)

    for row in answers:
        if row["замер"] not in ids:
            raise ValueError(f"{row['id']}: неизвестный замер")
    left = [r for r in answers if r["решение"] == "ушёл"]
    unsure = [r for r in left if r["код_причины"] == "неопределённость"]
    print("Все отказы:", share(len(left), len(answers)))
    print("Отказы из-за неопределённости:", share(len(unsure), len(answers)))
    for known in ("нет", "да"):
        group = [r for r in answers if r["знал_время"] == known]
        print("Знал время:", known, "отказы:",
              share(sum(r["решение"] == "ушёл" for r in group), len(group)))
    print("Пошли бы при 5 мин из отказавшихся из-за неопределённости:",
          sum(r["пошёл_бы_при_5_мин"] == "да" for r in unsure))
    print("Уложились бы в свой предел по параллельному замеру:",
          [r["id"] for r in unsure if r["замер"] in waits
           and waits[r["замер"]] <= int(r["предел_мин"])])
    errors = {r["id"]: int(r["оценка_мин"]) - waits[r["замер"]]
              for r in answers if r["замер"] in waits and r["оценка_мин"]}
    print("Ошибки оценки (мин):", errors)
    print("В пределах двух минут:", share(sum(abs(e) <= 2 for e in errors.values()),
                                          len(errors)))
    if errors:
        print("Средняя абсолютная ошибка:", round(mean(map(abs, errors.values())), 2))


if __name__ == "__main__":
    main()

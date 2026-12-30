"""Save Python's answers to many what-ifs. A web test checks that the JavaScript gives the same ones.

    python -m src.export_answers
"""
import json

from config import settings
from src.analytics import commodity as com
from src.analytics import cross, scenario
from src.analytics import indicators as ind
from src.export_web import FUELS, number, pick

OUT = settings.ROOT / "web" / "src" / "scenario" / "python-answers.json"

# (sells less by %, share replaced %, price rise %)
SETTINGS = [(100, 100, 0), (50, 100, 20), (25, 60, 0), (100, 0, 0), (5, 35, 100)]


def answer(imports, window, supplier: str, fall: float, replaced: float, price_rise: float) -> dict:
    r = scenario.cut(imports, window, supplier, fall, replaced, price_rise)
    return {"supplier": supplier, "fall": fall, "replaced": replaced, "priceRise": price_rise,
            "lost": number(r.lost, 3), "replacedTonnes": number(r.replaced, 3), "days": number(r.days, 6), "rise": number(r.rise, 6),
            "covered": number(r.covered, 6), "bill": number(r.bill, 4), "newBill": number(r.new_bill, 4),
            "extra": {c: number(t, 3) for c, t in r.others.extra.items()}}


def build() -> dict[str, list]:
    """Fuel id -> an answer for every supplier in every setting."""
    records, window = cross.traded(com.load("imports_monthly")), cross.every_month()[-12:]
    answers = {}
    for fuel in FUELS:
        imports = pick(records, fuel)
        names = com.by_supplier(imports[~imports.suspect], window, "quantity").drop(ind.NO_ORIGIN, errors="ignore").index
        answers[fuel] = [answer(imports, window, name, *s) for name in names for s in SETTINGS]
    return answers


if __name__ == "__main__":
    answers = build()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(answers, ensure_ascii=False, allow_nan=False, separators=(",", ":")) + "\n", encoding="utf-8", newline="\n")
    print(f"{sum(map(len, answers.values()))} answers, {OUT.stat().st_size / 1024:.0f} KB")

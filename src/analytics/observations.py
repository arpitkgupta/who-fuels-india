"""Plain sentences computed from the figures on a page. They describe; they do not explain causes."""
import pandas as pd

from src.analytics import indicators as ind


def _moved(change: float) -> str:
    return "were unchanged" if abs(change) < 0.05 else f"{'rose' if change > 0 else 'fell'} {abs(change):.1f}%"


def volume_and_value(quantity: float, value: float, price: float) -> str | None:
    if pd.isna(quantity) or pd.isna(value) or pd.isna(price):
        return None
    text = f"Import volumes {_moved(quantity)} and the US$ bill {'was unchanged' if abs(value) < 0.05 else _moved(value)} on the same months a year earlier"
    return f"{text}. The average price paid {'was about the same' if abs(price) < 0.5 else _moved(price)}."


def dependency(now: float, before: float) -> str | None:
    if pd.isna(now):
        return None
    text = f"Imports met {now:.1f}% of national supply"
    return f"{text}." if pd.isna(before) else f"{text}, against {before:.1f}% a year earlier."


def suppliers(now: pd.Series, before: pd.Series, top: int = 3) -> list[str]:
    if now.sum() <= 0:
        return []
    share, old = ind.shares(now).drop(ind.NO_ORIGIN, errors="ignore"), ind.shares(before)
    first = ind.leaders(now)
    if not first:
        return []
    largest = f"{first[0]} was the largest supplier with" if len(first) == 1 else f"{', '.join(first[:-1])} and {first[-1]} were joint largest suppliers, each with"
    out = [f"{largest} {share.iloc[0]:.1f}% of the total; "
           f"the top {min(top, len(share))} supplied {share.iloc[:top].sum():.1f}%."]
    if before.sum() > 0:
        shift = share.subtract(old, fill_value=0).drop(ind.NO_ORIGIN, errors="ignore")
        up, down = shift.idxmax(), shift.idxmin()
        if shift[up] > 0 and shift[down] < 0:
            out.append(f"The largest gain in share was {up} ({shift[up]:+.1f} points) and the largest loss {down} ({shift[down]:+.1f} points).")
        a, b = ind.hhi(now), ind.hhi(before)
        out.append(f"Supplier concentration (HHI) {'increased' if a > b else 'decreased'} from {b:,.0f} to {a:,.0f}.")
    return out


def combined_bill(now: pd.Series, before: pd.Series) -> list[str]:
    """The three fuels' US$ bills (US$ million, indexed by fuel) and which fuel moved the total most."""
    if now.isna().any() or now.sum() <= 0:
        return []
    top = now.idxmax()
    out = [f"{top} made up {now[top] / now.sum() * 100:.1f}% of the combined US$ {now.sum() / 1e3:,.1f} billion bill."]
    if not before.isna().any() and before.sum() > 0:
        moved = now - before
        total, most = moved.sum(), moved.abs().idxmax()
        out.insert(0, f"The combined bill {_moved(total / before.sum() * 100)}, or US$ {abs(total) / 1e3:,.1f} billion. "
                      f"{most} moved it most (US$ {moved[most] / 1e3:+,.1f} billion).")
    return out


def dependency_by_fuel(values: dict[str, list[float]]) -> str | None:
    known = [f"{name} {now:.1f}%" + ("" if pd.isna(old) else f" ({now - old:+.1f} points)") for name, (now, old) in values.items() if not pd.isna(now)]
    return f"Import dependency: {', '.join(known)}." if known else None


def most_concentrated(markets: pd.DataFrame) -> str | None:
    """`markets` is indexed by fuel, with columns hhi, largest and largest_share."""
    m = markets[markets.hhi.notna()]
    if len(m) < 2:
        return None
    top, low = pd.to_numeric(m.hhi).idxmax(), pd.to_numeric(m.hhi).idxmin()
    return (f"{top} has the most concentrated suppliers (HHI {m.hhi[top]:,.0f}; {m.largest[top]} supplied {m.largest_share[top]:.1f}% of the quantity) "
            f"and {low[0].lower() + low[1:] if low != 'LNG' else low} the least ({m.hhi[low]:,.0f}).")


def yearly_dependency(by_fuel: pd.DataFrame) -> str | None:
    """First and last financial year for which every fuel has a figure."""
    d = by_fuel.dropna()
    if len(d) < 2:
        return None
    parts = [f"{name} {d[name].iloc[0]:.1f}% to {d[name].iloc[-1]:.1f}%" for name in d]
    return f"Import dependency from {d.index[0]} to {d.index[-1]}: {', '.join(parts)}."

"""Short management insights generated from the numbers."""


def money(value):
    sign = "-" if value < 0 else ""
    value = abs(value)
    if value >= 1_000_000:
        return f"{sign}£{value / 1_000_000:.2f}M"
    if value >= 10_000:
        return f"{sign}£{value / 1_000:.0f}K"
    return f"{sign}£{value:,.0f}"


def executive_insights(k, growth, comparison, products):
    """Return a list of (colour, icon, sentence)."""
    result = []
    if growth is None:
        result.append(("blue", "trend",
                       "No comparable period last year for this selection."))
    else:
        period = "Jan–Nov sales" if "Jan" in comparison[2] else "Net revenue"
        word = "grew" if growth >= 0 else "fell"
        result.append(("green" if growth >= 0 else "coral", "trend",
                       f"{period} {word} {abs(growth):.1f}% year on year."))
    if not products.empty:
        top = products.iloc[0]
        result.append(("blue", "trophy",
                       f"{top['description'].title()} led with "
                       f"{money(top['revenue'])}."))
    if k["returns"] > 0 and k["gross"] > 0:
        share = k["returns"] / k["gross"] * 100
        result.append(("coral", "alert",
                       f"Returns reduced revenue by {money(k['returns'])} "
                       f"({share:.1f}% of gross)."))
    return result
"""Location intelligence feature helpers."""

from __future__ import annotations


def minmax_score(series, inverse: bool = False):
    """Return 0-1 min-max normalized values with stable handling for constants."""

    import pandas as pd

    values = pd.to_numeric(series, errors="coerce").fillna(0)
    minimum = values.min()
    maximum = values.max()
    if maximum == minimum:
        scored = values * 0 + 0.5
    else:
        scored = (values - minimum) / (maximum - minimum)
    return 1 - scored if inverse else scored

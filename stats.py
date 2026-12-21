"""Calculated stats. Plain functions, no Streamlit."""


def normalise_time(hours, minutes):
    """Move minutes over 59 into hours: (0, 90) -> (1, 30)."""
    return divmod(hours * 60 + minutes, 60)


def duration(total_minutes):
    hours, minutes = divmod(total_minutes, 60)
    return f"{hours}h {minutes:02d}m" if hours else f"{minutes}m"


def pace(pages, total_minutes):
    return round(pages / (total_minutes / 60))


def progress(current, total):
    """(% complete, pages left), or None if unknown or inconsistent."""
    if not current or not total or current > total:
        return None
    return round(100 * current / total), total - current


def session_title(hour):
    if 5 <= hour < 12:
        return "Morning Read"
    if 12 <= hour < 14:
        return "Lunchtime Read"
    if 14 <= hour < 17:
        return "Afternoon Read"
    if 17 <= hour < 21:
        return "Evening Read"
    return "Late Night Read"


def caption(title, pages, total_minutes, book="", author="", percent=None):
    text = f"{title}: {pages} pages"
    if book:
        text += f" of {book}"
        if author:
            text += f" by {author}"
    else:
        text += f" in {duration(total_minutes)}"
    if percent is not None:
        text += f" ({percent}% done)"
    return text + " #reading #booksky"


MINUTES_PER_GLASS = 40  # a rough figure: one lifestyle site says 35-45 minutes, no study found


def wine_glasses(minutes):
    """How many glasses of wine the time equals, to one decimal (at least 0.1)."""
    return max(0.1, round(minutes / MINUTES_PER_GLASS, 1))

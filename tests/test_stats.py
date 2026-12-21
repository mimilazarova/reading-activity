import pytest

from stats import caption, duration, normalise_time, pace, progress, session_title


@pytest.mark.parametrize("given, expected", [((0, 90), (1, 30)), ((1, 60), (2, 0)), ((0, 0), (0, 0))])
def test_normalise_time(given, expected):
    assert normalise_time(*given) == expected


def test_duration_and_pace():
    assert duration(45) == "45m"
    assert duration(65) == "1h 05m"
    assert pace(42, 65) == 39


def test_progress():
    assert progress(None, 300) is None
    assert progress(10, None) is None
    assert progress(301, 300) is None
    assert progress(300, 300) == (100, 0)
    assert progress(1, 1000) == (0, 999)


@pytest.mark.parametrize(
    "hour, title",
    [(4, "Late Night Read"), (5, "Morning Read"), (11, "Morning Read"), (12, "Lunchtime Read"),
     (13, "Lunchtime Read"), (14, "Afternoon Read"), (16, "Afternoon Read"), (17, "Evening Read"),
     (20, "Evening Read"), (21, "Late Night Read")],
)
def test_session_title(hour, title):
    assert session_title(hour) == title


def test_caption():
    assert caption("Evening Read", 42, 65) == "Evening Read: 42 pages in 1h 05m #reading #booksky"
    assert caption("Evening Read", 42, 65, "The Hobbit", "Tolkien", 68) == (
        "Evening Read: 42 pages of The Hobbit by Tolkien (68% done) #reading #booksky"
    )


def test_wine_glasses():
    from stats import wine_glasses
    assert wine_glasses(40) == 1.0
    assert wine_glasses(100) == 2.5
    assert wine_glasses(1) == 0.1  # never shows 0

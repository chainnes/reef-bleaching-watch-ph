from rbw.alerts import (
    accumulate_dhw_daily,
    accumulate_dhw_weekly,
    assess,
    classify_alert,
    compute_hotspot,
    max_alert,
)


def test_hotspot_is_sst_minus_mmm():
    assert compute_hotspot(30.5, 29.4) == 1.1
    assert compute_hotspot(29.1, 29.4) == -0.3


def test_weekly_dhw_accumulates_only_threshold_hotspots():
    series = [0.4, 0.9, 1.0, 1.2, 0.8, 1.5]
    assert accumulate_dhw_weekly(series) == 3.7


def test_weekly_dhw_uses_trailing_twelve_weeks():
    series = [2.0] * 13
    assert accumulate_dhw_weekly(series) == 24.0


def test_daily_dhw_divides_by_seven():
    series = [1.4] * 7
    assert accumulate_dhw_daily(series) == 1.4


def test_no_stress_when_hotspot_not_positive_even_if_dhw_high():
    assert classify_alert(0.0, 9.0) == "no_stress"
    assert classify_alert(-0.2, 12.0) == "no_stress"


def test_watch_ignores_residual_dhw():
    assert classify_alert(0.6, 10.0) == "bleaching_watch"


def test_warning_and_alert_levels():
    assert classify_alert(1.0, 0.0) == "bleaching_warning"
    assert classify_alert(1.2, 3.9) == "bleaching_warning"
    assert classify_alert(1.2, 4.0) == "alert_level_1"
    assert classify_alert(1.2, 8.0) == "alert_level_2"
    assert classify_alert(1.2, 12.0) == "alert_level_3"
    assert classify_alert(1.2, 16.0) == "alert_level_4"
    assert classify_alert(1.2, 20.0) == "alert_level_5"


def test_assess_includes_label_and_color():
    result = assess(1.4, 5.2)
    assert result.alert_level == "alert_level_1"
    assert result.alert_label == "Bleaching Alert Level 1"
    assert result.bleaching_threshold_exceeded is True
    assert result.color.startswith("#")


def test_max_alert_picks_highest_severity():
    assert max_alert(["bleaching_watch", "alert_level_2", "no_stress"]) == "alert_level_2"

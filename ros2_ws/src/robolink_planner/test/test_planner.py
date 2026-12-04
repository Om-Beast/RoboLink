import pytest

from services.gateway.planner import parse_mission


@pytest.mark.parametrize(
    "text,target",
    [
        ("go to loading", "loading"),
        ("deliver to Dock B", "dock_b"),
        ("return to charging", "charging"),
    ],
)
def test_allowlisted_missions(text, target):
    mission = parse_mission(text)
    assert mission.target == target
    assert mission.approval_required


def test_ambiguous_mission_rejected():
    with pytest.raises(ValueError):
        parse_mission("loading and charging")

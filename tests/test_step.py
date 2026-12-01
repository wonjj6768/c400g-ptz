import logging
from unittest.mock import Mock

import pytest

from c400g_ptz import C400GPTZ


@pytest.fixture
def camera():
    camera = C400GPTZ.__new__(C400GPTZ)
    camera.default_step_time = 0.3
    camera._profile_token = "synthetic"
    camera._log = logging.getLogger(__name__)
    camera._ptz = Mock()
    return camera


@pytest.mark.parametrize("failure", [KeyboardInterrupt, RuntimeError])
def test_interrupted_step_stops_before_propagating(camera, monkeypatch, failure):
    monkeypatch.setattr("c400g_ptz.ptz.time.sleep", Mock(side_effect=failure))
    with pytest.raises(failure):
        camera.step("up")
    camera._ptz.ContinuousMove.assert_called_once()
    camera._ptz.Stop.assert_called_once_with({"ProfileToken": "synthetic"})


def test_failed_move_still_attempts_stop(camera):
    camera._ptz.ContinuousMove.side_effect = RuntimeError("transport failed")
    with pytest.raises(RuntimeError, match="transport failed"):
        camera.step("left")
    camera._ptz.Stop.assert_called_once_with({"ProfileToken": "synthetic"})


def test_successful_step_stops_after_requested_duration(camera, monkeypatch):
    sleep = Mock()
    monkeypatch.setattr("c400g_ptz.ptz.time.sleep", sleep)
    camera.step("right", duration=0.4)
    sleep.assert_called_once_with(0.4)
    camera._ptz.Stop.assert_called_once_with({"ProfileToken": "synthetic"})


@pytest.mark.parametrize("duration", [0, -1, float("nan"), float("inf"), -float("inf")])
def test_invalid_duration_never_moves(camera, duration):
    with pytest.raises(ValueError, match="finite and > 0"):
        camera.step("up", duration=duration)
    camera._ptz.ContinuousMove.assert_not_called()
    camera._ptz.Stop.assert_not_called()

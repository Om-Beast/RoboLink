import asyncio
from concurrent.futures import Future

import pytest
from fastapi import HTTPException
from robolink_bridge.node import await_ros


def test_ros_future_result_is_preserved():
    future = Future()
    future.set_result({"accepted": True})
    assert asyncio.run(await_ros(future)) == {"accepted": True}


def test_ros_future_timeout_is_bounded():
    with pytest.raises(HTTPException) as error:
        asyncio.run(await_ros(Future(), timeout=0.02))
    assert error.value.status_code == 504

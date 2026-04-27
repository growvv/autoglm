import phone_agent.hdc.device as hdc_device


def _capture_swipe_command(monkeypatch):
    calls = []

    def fake_run_hdc_command(command, **kwargs):
        calls.append((command, kwargs))

    monkeypatch.setattr(hdc_device, "_run_hdc_command", fake_run_hdc_command)
    monkeypatch.setattr(hdc_device.time, "sleep", lambda _delay: None)
    return calls


def test_hdc_swipe_converts_auto_duration_to_velocity(monkeypatch):
    calls = _capture_swipe_command(monkeypatch)

    hdc_device.swipe(0, 0, 300, 400, device_id="device-1", delay=0)

    command, kwargs = calls[0]
    assert command == [
        "hdc",
        "-t",
        "device-1",
        "shell",
        "uitest",
        "uiInput",
        "swipe",
        "0",
        "0",
        "300",
        "400",
        "1000",
    ]
    assert kwargs == {"capture_output": True}


def test_hdc_swipe_clamps_velocity_for_explicit_duration(monkeypatch):
    calls = _capture_swipe_command(monkeypatch)

    hdc_device.swipe(0, 0, 10, 0, duration_ms=1000, delay=0)
    hdc_device.swipe(0, 0, 100000, 0, duration_ms=500, delay=0)

    assert calls[0][0][-1] == "500"
    assert calls[1][0][-1] == "40000"

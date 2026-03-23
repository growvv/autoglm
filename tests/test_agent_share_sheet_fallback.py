from types import SimpleNamespace

import phone_agent.agent as agent_module


class FakeDeviceFactory:
    def __init__(self) -> None:
        self.back_calls = 0
        self.screenshot_calls = 0
        self.current_app_calls = 0

    def get_screenshot(self, _device_id):
        self.screenshot_calls += 1
        return SimpleNamespace(
            base64_data=f"image-{self.screenshot_calls}",
            width=1080,
            height=2400,
        )

    def get_current_app(self, _device_id):
        self.current_app_calls += 1
        return "System Home"

    def back(self, _device_id):
        self.back_calls += 1


class FakeModelClient:
    def __init__(self, _config) -> None:
        pass

    def request(self, _context):
        return SimpleNamespace(thinking="ok", action='{"_metadata":"do","action":"Tap","element":[1,1]}')


class FakeActionHandler:
    def __init__(self, **_kwargs) -> None:
        pass

    def execute(self, _action, _width, _height):
        return SimpleNamespace(success=True, should_finish=False, message=None)


def patch_agent_dependencies(monkeypatch, device_factory: FakeDeviceFactory) -> None:
    monkeypatch.setattr(agent_module, "get_device_factory", lambda: device_factory)
    monkeypatch.setattr(agent_module, "ModelClient", FakeModelClient)
    monkeypatch.setattr(agent_module, "ActionHandler", FakeActionHandler)
    monkeypatch.setattr(
        agent_module,
        "parse_action",
        lambda _raw: {"_metadata": "do", "action": "Tap", "element": [1, 1]},
    )
    monkeypatch.setattr(
        agent_module,
        "MessageBuilder",
        SimpleNamespace(
            create_system_message=lambda text: {"role": "system", "content": text},
            create_user_message=lambda text, image_base64: {
                "role": "user",
                "content": text,
                "image": image_base64,
            },
            remove_images_from_message=lambda message: message,
            create_assistant_message=lambda text: {"role": "assistant", "content": text},
            build_screen_info=lambda current_app: current_app,
        ),
    )
    monkeypatch.setattr(
        agent_module,
        "get_messages",
        lambda _lang: {"thinking": "thinking", "action": "action", "task_completed": "done", "done": "done"},
    )


def test_phone_agent_recaptures_and_dismisses_share_sheet_for_tmall(monkeypatch):
    device_factory = FakeDeviceFactory()
    patch_agent_dependencies(monkeypatch, device_factory)

    agent = agent_module.PhoneAgent(
        model_config=agent_module.ModelConfig(),
        agent_config=agent_module.AgentConfig(
            device_id="device-1",
            lang="cn",
            verbose=False,
            back_dismiss_system_share_sheet_after_screenshot=True,
            share_sheet_back_fallback_targets=("天猫", "com.tmall.tmall4hmos"),
        ),
    )

    result = agent.step("test task")

    assert result.screenshot_base64 == "image-2"
    assert device_factory.screenshot_calls == 2
    assert device_factory.current_app_calls == 2
    assert device_factory.back_calls == 2


def test_phone_agent_does_not_run_share_sheet_fallback_for_non_target(monkeypatch):
    device_factory = FakeDeviceFactory()
    patch_agent_dependencies(monkeypatch, device_factory)

    agent = agent_module.PhoneAgent(
        model_config=agent_module.ModelConfig(),
        agent_config=agent_module.AgentConfig(
            device_id="device-1",
            lang="cn",
            verbose=False,
            back_dismiss_system_share_sheet_after_screenshot=True,
            share_sheet_back_fallback_targets=("京东",),
        ),
    )

    result = agent.step("test task")

    assert result.screenshot_base64 == "image-1"
    assert device_factory.screenshot_calls == 1
    assert device_factory.current_app_calls == 1
    assert device_factory.back_calls == 0

import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock, call as mock_call

import pytest
from homeassistant.config_entries import ConfigEntryState
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError, Unauthorized
import voluptuous as vol
from custom_components.wohome import services
from custom_components.wohome import async_setup


def camera_action(monkeypatch):
    hass = Mock()
    hass.services.has_service.return_value = False
    entry = Mock(domain="wohome", state=ConfigEntryState.LOADED)
    entry.unique_id = "station"
    entry.runtime_data.api.open_camera = AsyncMock()
    entry.runtime_data.coordinator.info = {"camera_control": True}
    hass.config_entries.async_get_entry.return_value = entry
    hass.states.get.return_value = SimpleNamespace(attributes={"friendly_name": "Door"})
    registry = Mock()
    registry.async_get.return_value = SimpleNamespace(config_entry_id="station-entry")
    monkeypatch.setattr(services.dr, "async_get", lambda _: registry)
    entities = Mock()
    entities.async_get_entity_id.return_value = "switch.station_display"
    monkeypatch.setattr(services.er, "async_get", lambda _: entities)
    resolve = AsyncMock(return_value="/api/hls/temporary/master.m3u8")
    monkeypatch.setattr(services, "async_request_stream", resolve)
    camera = SimpleNamespace(camera_capabilities=SimpleNamespace(frontend_stream_types={"hls"}))
    monkeypatch.setattr(services, "get_camera_from_entity_id", lambda *_: camera)
    monkeypatch.setattr(services, "dashboard_url", lambda _, path: "http://ha.example" + path)
    services.async_setup_services(hass)
    handler = hass.services.async_register.call_args_list[0].args[2]
    call = SimpleNamespace(context=SimpleNamespace(user_id=None), data=services.OPEN_CAMERA_SCHEMA({
        "device_id": "station", "camera_entity_id": "camera.door",
    }))
    return hass, entry, registry, resolve, handler, call


def test_open_camera_resolves_entity_and_sends_temporary_url(monkeypatch):
    hass, entry, _, resolve, handler, call = camera_action(monkeypatch)
    asyncio.run(handler(call))
    resolve.assert_awaited_once_with(hass, "camera.door", "hls")
    entry.runtime_data.api.open_camera.assert_awaited_once_with(
        "http://ha.example/api/hls/temporary/master.m3u8", "Door", 30
    )


def test_unknown_station_cannot_receive_camera(monkeypatch):
    _, entry, registry, resolve, handler, call = camera_action(monkeypatch)
    registry.async_get.return_value = None
    with pytest.raises(ServiceValidationError):
        asyncio.run(handler(call))
    resolve.assert_not_awaited()
    entry.runtime_data.api.open_camera.assert_not_awaited()


@pytest.mark.parametrize("stream_types", [{"web_rtc"}, {"hls", "web_rtc"}])
def test_webrtc_is_preferred_without_starting_hls(monkeypatch, stream_types):
    hass, entry, _, resolve, handler, call = camera_action(monkeypatch)
    entry.runtime_data.coordinator.info["camera_webrtc"] = True
    camera = SimpleNamespace(camera_capabilities=SimpleNamespace(frontend_stream_types=stream_types))
    monkeypatch.setattr(services, "get_camera_from_entity_id", lambda *_: camera)
    monkeypatch.setattr(services, "async_sign_path", lambda *a, **k: "/api/wohome/camera/camera.door/webrtc?authSig=example")
    asyncio.run(handler(call))
    resolve.assert_not_awaited()
    entry.runtime_data.api.open_camera.assert_awaited_once_with(
        "", "Door", 30, webrtc_url="http://ha.example/api/wohome/camera/camera.door/webrtc?authSig=example"
    )


def test_snapshot_camera_uses_signed_mjpeg_for_capable_station(monkeypatch):
    hass, entry, _, resolve, handler, call = camera_action(monkeypatch)
    entry.runtime_data.coordinator.info["camera_mjpeg"] = True
    camera = SimpleNamespace(camera_capabilities=SimpleNamespace(frontend_stream_types=set()))
    monkeypatch.setattr(services, "get_camera_from_entity_id", lambda *_: camera)
    path = "/api/camera_proxy_stream/camera.door?interval=1"
    sign_path = Mock(return_value=path + "&authSig=example")
    monkeypatch.setattr(services, "async_sign_path", sign_path)

    asyncio.run(handler(call))

    resolve.assert_not_awaited()
    sign_path.assert_called_once_with(hass, path, services.timedelta(seconds=50), use_content_user=True)
    entry.runtime_data.api.open_camera.assert_awaited_once_with(
        "", "Door", 30, mjpeg_url="http://ha.example" + path + "&authSig=example"
    )


@pytest.mark.parametrize("event,available,accepted", [
    ("pressed", True, True), ("pressed", False, False), ("closed", True, None),
])
def test_camera_button_runs_only_the_saved_script_after_a_valid_press(monkeypatch, event, available, accepted):
    hass, entry, _, _, handler, call = camera_action(monkeypatch)
    call.data.update(action_script="script.entry_light", action_label="Entry light")
    call.context.user_id = "viewer"
    user = Mock(is_admin=False, is_active=True)
    user.permissions.check_entity.return_value = True
    hass.auth.async_get_user = AsyncMock(return_value=user)
    camera = hass.states.get.return_value
    script = SimpleNamespace(state="off")
    hass.states.get.side_effect = lambda entity_id: script if entity_id == "script.entry_light" else camera
    hass.services.async_call = AsyncMock()
    entry.runtime_data.coordinator.info["camera_action"] = True
    api = entry.runtime_data.api

    async def poll(_):
        script.state = "off" if available else "unavailable"
        return event

    api.poll_camera_action = AsyncMock(side_effect=poll)
    api.finish_camera_action = AsyncMock()

    async def exercise():
        await handler(call)
        action = api.open_camera.await_args.kwargs["action"]
        assert action["label"] == "Entry light"
        assert set(action) == {"id", "label"}
        hass.services.async_call.assert_not_awaited()
        await entry.async_create_background_task.call_args.args[1]
        if accepted:
            hass.services.async_call.assert_awaited_once_with(
                "script", "turn_on", {"entity_id": "script.entry_light"}, blocking=True, context=call.context,
            )
        else:
            hass.services.async_call.assert_not_awaited()
        if accepted is None:
            api.finish_camera_action.assert_not_awaited()
        else:
            api.finish_camera_action.assert_awaited_once_with(action["id"], accepted)

    asyncio.run(exercise())


def test_camera_button_is_omitted_for_older_stations(monkeypatch):
    _, entry, _, _, handler, call = camera_action(monkeypatch)
    call.data.update(action_script="script.entry_light", action_label="Entry light")
    asyncio.run(handler(call))
    assert "action" not in entry.runtime_data.api.open_camera.await_args.kwargs
    entry.async_create_background_task.assert_not_called()


@pytest.mark.parametrize("supports_second,only_second,expected", [
    (True, False, ("Entry light", "Open door")),
    (False, False, ("Entry light",)),
    (False, True, ("Open door",)),
])
def test_camera_actions_match_station_support_and_dispatch_to_their_own_script(
    monkeypatch, supports_second, only_second, expected,
):
    hass, entry, _, _, handler, call = camera_action(monkeypatch)
    info = entry.runtime_data.coordinator.info
    info.update(camera_action=True, camera_second_action=supports_second)
    scripts = {"Entry light": "script.entry_light", "Open door": "script.open_door"}
    if not only_second:
        call.data.update(action_script=scripts["Entry light"], action_label="Entry light")
    call.data.update(second_action_script=scripts["Open door"], second_action_label="Open door")
    hass.states.get.return_value.state = "off"
    hass.services.async_call = AsyncMock()
    api = entry.runtime_data.api
    api.finish_camera_action = AsyncMock()

    async def exercise():
        await handler(call)
        options = api.open_camera.await_args.kwargs
        actions = [options[key] for key in ("action", "second_action") if key in options]
        assert tuple(action["label"] for action in actions) == expected
        assert len({action["id"] for action in actions}) == len(expected)
        api.poll_camera_action = AsyncMock(side_effect=lambda action_id: (
            "pressed" if action_id == actions[-1]["id"] else "closed"
        ))
        workers = [args.args[1] for args in entry.async_create_background_task.call_args_list]
        assert len(workers) == len(expected)
        await asyncio.gather(*workers)
        hass.services.async_call.assert_awaited_once_with(
            "script", "turn_on", {"entity_id": scripts[expected[-1]]}, blocking=True, context=call.context,
        )
        api.poll_camera_action.assert_has_awaits([mock_call(action["id"]) for action in actions], any_order=True)
        api.finish_camera_action.assert_awaited_once_with(actions[-1]["id"], True)

    asyncio.run(exercise())


def test_camera_second_button_requires_both_script_and_label(monkeypatch):
    _, entry, _, _, handler, call = camera_action(monkeypatch)
    call.data["second_action_script"] = "script.open_door"
    with pytest.raises(ServiceValidationError) as error:
        asyncio.run(handler(call))
    assert error.value.translation_key == "camera_action_incomplete"
    entry.runtime_data.api.open_camera.assert_not_awaited()


def test_camera_button_requires_script_control_permission(monkeypatch):
    hass, entry, _, _, handler, call = camera_action(monkeypatch)
    call.data.update(action_script="script.entry_light", action_label="Entry light")
    call.context.user_id = "viewer"
    user = Mock(is_admin=False, is_active=True)
    user.permissions.check_entity.side_effect = lambda entity_id, _: entity_id != "script.entry_light"
    hass.auth.async_get_user = AsyncMock(return_value=user)
    entry.runtime_data.coordinator.info["camera_action"] = True
    with pytest.raises(Unauthorized):
        asyncio.run(handler(call))
    entry.runtime_data.api.open_camera.assert_not_awaited()


def test_legacy_device_registry_is_supported(monkeypatch):
    _, entry, registry, _, handler, call = camera_action(monkeypatch)
    registry.async_get.return_value = SimpleNamespace(config_entries={"station-entry"})
    asyncio.run(handler(call))
    entry.runtime_data.api.open_camera.assert_awaited_once()


def test_camera_read_permission_is_required(monkeypatch):
    hass, entry, _, resolve, handler, call = camera_action(monkeypatch)
    call.context.user_id = "viewer"
    user = Mock()
    user.permissions.check_entity.return_value = False
    hass.auth.async_get_user = AsyncMock(return_value=user)
    with pytest.raises(Unauthorized):
        asyncio.run(handler(call))
    resolve.assert_not_awaited()
    entry.runtime_data.api.open_camera.assert_not_awaited()


@pytest.mark.parametrize("can_control", [True, False])
def test_station_control_permission_is_required(monkeypatch, can_control):
    hass, entry, _, resolve, handler, call = camera_action(monkeypatch)
    call.context.user_id = "viewer"
    user = Mock(is_admin=False)
    user.permissions.check_entity.side_effect = lambda entity_id, _: entity_id == "camera.door" or can_control
    hass.auth.async_get_user = AsyncMock(return_value=user)
    if can_control:
        asyncio.run(handler(call))
        entry.runtime_data.api.open_camera.assert_awaited_once()
    else:
        with pytest.raises(Unauthorized):
            asyncio.run(handler(call))
        resolve.assert_not_awaited()
        entry.runtime_data.api.open_camera.assert_not_awaited()


def test_stream_failure_does_not_expose_sensitive_url(monkeypatch):
    _, entry, _, resolve, handler, call = camera_action(monkeypatch)
    resolve.side_effect = HomeAssistantError("rtsp://user:secret@camera.example/stream")
    with pytest.raises(HomeAssistantError) as error:
        asyncio.run(handler(call))
    assert error.value.translation_key == "camera_failed"
    assert "secret" not in repr(error.value.args)
    assert error.value.translation_placeholders is None
    assert error.value.__suppress_context__
    entry.runtime_data.api.open_camera.assert_not_awaited()


@pytest.mark.parametrize("duration", [0, -1, 301])
def test_duration_is_bounded(duration):
    with pytest.raises(vol.Invalid):
        services.OPEN_CAMERA_SCHEMA({
            "device_id": "station", "camera_entity_id": "camera.door", "duration": duration,
        })


def test_service_is_registered_once():
    hass = Mock()
    hass.services.has_service.return_value = True
    services.async_setup_services(hass)
    hass.services.async_register.assert_not_called()


def test_station_actions_are_available_before_a_station_connects():
    hass = Mock()
    hass.services.has_service.return_value = False
    assert asyncio.run(async_setup(hass, {}))
    hass.http.register_view.assert_called_once()
    assert {args.args[1] for args in hass.services.async_register.call_args_list} == {
        "open_camera", "open_camera_on_target", "show_message", "show_reminder", "clear_reminder",
    }
    hass.config_entries.async_get_entry.assert_not_called()


def test_target_all_without_exclude_on_older_home_assistant(monkeypatch):
    hass, entry, _, _, _, _ = camera_action(monkeypatch)
    entry.entry_id = "station-entry"
    entities = services.er.async_get(hass)
    entities.async_get.return_value = SimpleNamespace(
        entity_id="switch.station_display", platform="wohome",
        config_entry_id="station-entry", device_id="station",
    )
    hass.states.async_entity_ids.return_value = ["switch.station_display"]
    hass.services.async_call = AsyncMock()
    monkeypatch.delattr(services.target, "async_extract_excluded_entity_ids", raising=False)
    handler = hass.services.async_register.call_args_list[1].args[2]
    call = SimpleNamespace(
        context=SimpleNamespace(user_id=None),
        data=services.OPEN_CAMERA_TARGET_SCHEMA({
            "entity_id": "all", "camera_entity_id": "camera.door",
        }),
    )
    asyncio.run(handler(call))
    hass.services.async_call.assert_awaited_once_with(
        "wohome", "open_camera",
        {"device_id": "station", "camera_entity_id": "camera.door", "duration": 30},
        blocking=True, context=call.context,
    )


@pytest.mark.skipif(hasattr(services.cv, "TARGET_EXCLUDE_SCHEMA"), reason="Home Assistant supports exclusions")
def test_older_home_assistant_rejects_exclude():
    with pytest.raises(vol.Invalid):
        services.OPEN_CAMERA_TARGET_SCHEMA({
            "entity_id": "all", "camera_entity_id": "camera.door",
            "exclude": {"entity_id": "switch.station_display"},
        })

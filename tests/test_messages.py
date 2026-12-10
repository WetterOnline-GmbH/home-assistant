import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

from aiohttp import ClientResponseError
from homeassistant.exceptions import ServiceValidationError, Unauthorized
import pytest
import voluptuous as vol

from custom_components.wohome import services


def message_handlers(monkeypatch, *, replace_supported=False):
    hass = Mock()
    hass.services.has_service.return_value = False
    api = SimpleNamespace(show_message=AsyncMock(), clear_message=AsyncMock())
    entry = SimpleNamespace(
        unique_id="station", runtime_data=SimpleNamespace(
            api=api, coordinator=SimpleNamespace(info={"messages": True, "message_replace": replace_supported}),
        ),
    )
    monkeypatch.setattr(services, "_station_entry", lambda *_: entry)
    services.async_setup_services(hass)
    handlers = {args.args[1]: args.args[2] for args in hass.services.async_register.call_args_list}
    return hass, api, handlers


def test_message_and_reminder_actions_have_separate_fields(monkeypatch):
    _, api, handlers = message_handlers(monkeypatch)
    call = SimpleNamespace(context=SimpleNamespace(user_id=None))

    async def exercise():
        call.data = services.SHOW_MESSAGE_SCHEMA({
            "device_id": "station", "text": " Washing ", "highlight": True,
        })
        await handlers["show_message"](call)
        api.show_message.assert_awaited_once_with("Washing", duration=20, message_id=None, highlight=True, replace=False)
        call.data = services.SHOW_REMINDER_SCHEMA({
            "device_id": "station", "text": "Bins", "message_id": "bins",
        })
        api.show_message.side_effect = ClientResponseError(Mock(), (), status=409)
        with pytest.raises(ServiceValidationError) as error:
            await handlers["show_reminder"](call)
        assert error.value.translation_key == "reminder_active"
        api.show_message.assert_awaited_with("Bins", duration=None, message_id="bins", highlight=False, replace=False)
        call.data = services.CLEAR_REMINDER_SCHEMA({"device_id": "station", "message_id": "bins"})
        await handlers["clear_reminder"](call)
        api.clear_message.assert_awaited_once_with("bins")

    asyncio.run(exercise())

    with pytest.raises(vol.Invalid):
        services.SHOW_MESSAGE_SCHEMA({"device_id": "station", "text": "Bins", "message_id": "bins"})
    with pytest.raises(vol.Invalid):
        services.SHOW_REMINDER_SCHEMA({"device_id": "station", "text": "Bins", "message_id": "bins", "duration": 20})


@pytest.mark.parametrize("supported", [False, True])
def test_replace_requires_station_support(monkeypatch, supported):
    _, api, handlers = message_handlers(monkeypatch, replace_supported=supported)
    call = SimpleNamespace(context=SimpleNamespace(user_id=None), data=services.SHOW_REMINDER_SCHEMA({
        "device_id": "station", "text": "Bins:\nPaper", "message_id": "bins", "replace": True,
    }))
    if supported:
        asyncio.run(handlers["show_reminder"](call))
        api.show_message.assert_awaited_once_with(
            "Bins:\nPaper", duration=None, message_id="bins", highlight=False, replace=True,
        )
    else:
        with pytest.raises(ServiceValidationError) as error:
            asyncio.run(handlers["show_reminder"](call))
        assert error.value.translation_key == "message_replace_unsupported"
        api.show_message.assert_not_awaited()


def test_invalid_message_id_gets_a_translatable_error(monkeypatch):
    _, api, handlers = message_handlers(monkeypatch)
    call = SimpleNamespace(context=SimpleNamespace(user_id=None), data=services.SHOW_REMINDER_SCHEMA({
        "device_id": "station", "text": "Bins", "message_id": "müll",
    }))
    with pytest.raises(ServiceValidationError) as error:
        asyncio.run(handlers["show_reminder"](call))
    assert error.value.translation_key == "message_id_invalid"
    api.show_message.assert_not_awaited()


def test_message_rejects_more_than_one_line_break(monkeypatch):
    _, api, handlers = message_handlers(monkeypatch)
    call = SimpleNamespace(context=SimpleNamespace(user_id=None), data=services.SHOW_MESSAGE_SCHEMA({
        "device_id": "station", "text": "First\nSecond\nThird",
    }))
    with pytest.raises(ServiceValidationError) as error:
        asyncio.run(handlers["show_message"](call))
    assert error.value.translation_key == "message_too_many_lines"
    api.show_message.assert_not_awaited()


def test_message_action_requires_station_control_permission(monkeypatch):
    hass, api, handlers = message_handlers(monkeypatch)
    user = Mock(is_active=True, is_admin=False)
    user.permissions.check_entity.return_value = False
    hass.auth.async_get_user = AsyncMock(return_value=user)
    registry = Mock()
    registry.async_get_entity_id.return_value = "switch.station_display"
    monkeypatch.setattr(services.er, "async_get", lambda _: registry)
    call = SimpleNamespace(context=SimpleNamespace(user_id="viewer"), data={
        "device_id": "station", "text": "Washing", "duration": 20,
    })
    with pytest.raises(Unauthorized):
        asyncio.run(handlers["show_message"](call))
    api.show_message.assert_not_awaited()

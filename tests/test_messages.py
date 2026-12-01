import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

from aiohttp import ClientResponseError
from homeassistant.exceptions import ServiceValidationError, Unauthorized
import pytest

from custom_components.wohome import services


def message_handlers(monkeypatch):
    hass = Mock()
    hass.services.has_service.return_value = False
    api = SimpleNamespace(show_message=AsyncMock(), clear_message=AsyncMock())
    entry = SimpleNamespace(
        unique_id="station", runtime_data=SimpleNamespace(api=api, coordinator=SimpleNamespace(info={"messages": True})),
    )
    monkeypatch.setattr(services, "_station_entry", lambda *_: entry)
    services.async_setup_services(hass)
    handlers = {args.args[1]: args.args[2] for args in hass.services.async_register.call_args_list}
    return hass, api, handlers


@pytest.mark.parametrize("blank", [None, ""])
def test_message_actions_use_a_timeout_or_a_reminder_id(monkeypatch, blank):
    _, api, handlers = message_handlers(monkeypatch)
    call = SimpleNamespace(context=SimpleNamespace(user_id=None))

    async def exercise():
        call.data = services.SHOW_MESSAGE_SCHEMA({
            "device_id": "station", "text": " Washing ", "duration": 20, "message_id": blank, "highlight": True,
        })
        await handlers["show_message"](call)
        api.show_message.assert_awaited_once_with("Washing", duration=20, message_id=None, highlight=True)
        call.data = services.SHOW_MESSAGE_SCHEMA({
            "device_id": "station", "text": "Bins", "message_id": "bins", "duration": blank,
        })
        api.show_message.side_effect = ClientResponseError(Mock(), (), status=409)
        with pytest.raises(ServiceValidationError) as error:
            await handlers["show_message"](call)
        assert error.value.translation_key == "reminder_active"
        api.show_message.assert_awaited_with("Bins", duration=None, message_id="bins", highlight=False)
        call.data = services.CLEAR_MESSAGE_SCHEMA({"device_id": "station", "message_id": "bins"})
        await handlers["clear_message"](call)
        api.clear_message.assert_awaited_once_with("bins")

    asyncio.run(exercise())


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

"""Stable MPEG-TS input for external recorders."""

from aiohttp import web
from homeassistant.auth.permissions.const import POLICY_READ
from homeassistant.components.http import KEY_HASS, KEY_HASS_USER, HomeAssistantView
from homeassistant.config_entries import ConfigEntryState
from homeassistant.helpers import entity_registry as er

from .const import DOMAIN


class XiaomiCameraStreamView(HomeAssistantView):
    """Serve the configured video stream to authorized Home Assistant users."""

    url = "/api/xiaomi_camera_native/stream/{entity_id}.ts"
    name = "api:xiaomi_camera_native:stream"
    requires_auth = True

    async def get(self, request: web.Request, entity_id: str) -> web.StreamResponse:
        """Open a subscriber on the camera's shared stream."""
        if not request[KEY_HASS_USER].permissions.check_entity(entity_id, POLICY_READ):
            raise web.HTTPForbidden()

        hass = request.app[KEY_HASS]
        entity = er.async_get(hass).async_get(entity_id)
        if (
            entity is None
            or entity.domain != "camera"
            or entity.platform != DOMAIN
            or entity.disabled_by is not None
            or entity.config_entry_id is None
        ):
            raise web.HTTPNotFound()

        entry = hass.config_entries.async_get_entry(entity.config_entry_id)
        if entry is None or entry.state is not ConfigEntryState.LOADED:
            raise web.HTTPServiceUnavailable()
        return await entry.runtime_data.server.async_stream(request, entity.unique_id)

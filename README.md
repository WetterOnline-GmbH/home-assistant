# weather & radar home — Home Assistant integration

[Deutsch](README.de.md) · English

Connect your weather & radar home (4th generation or later) to Home Assistant over your local network.
The 4th-generation model is called WOH4. Earlier generations are not compatible.
Read the station's temperature, humidity and brightness sensors, control its display,
and open a Home Assistant dashboard or camera on the station.

## Before you start

- Update the station app and enable **Home Assistant** in the station's developer settings.
- Use **Home Assistant 2026.3 or later** for station controls. The camera action was tested with **2026.11.1**; use that version or later, and a station app that supports the camera dialog and, if needed, its optional button.
- Check the [release notes](https://github.com/WetterOnline-GmbH/home-assistant/releases) for the integration version that matches your station app.

## Install and pair

1. In Home Assistant 2026.11 or later, open **Settings → Marketplace → Add from link**. On older versions, use [HACS → Custom repositories](https://www.hacs.xyz/docs/faq/custom_repositories/).
2. Add `https://github.com/WetterOnline-GmbH/home-assistant` as an **Integration**. Install the matching release; if it is not shown as the default, use **Install another version** in Marketplace or the HACS version picker. To also receive beta updates, [enable pre-releases for the repository in Marketplace](https://www.home-assistant.io/integrations/marketplace/#keeping-installations-up-to-date). Restart Home Assistant when prompted after installing or updating.
3. Go to **Settings → Devices & services** and select the discovered station. If it does not appear, choose **Add integration → wetteronline home** and enter its reachable network address. If you need to pair again after updating, choose **Reconfigure** on the existing entry to keep your entities and automations.
4. Compare the code in Home Assistant with the code on the station. **Only if they match, confirm on the station first, then in Home Assistant.** Cancel if they differ.

## Try it

- **Dashboard:** On the station's device page in Home Assistant, choose a dashboard in **Dashboard**. If the installed version lists tabs, you can select one directly. **No dashboard** hides the button on the station.
- **Camera:** In an automation or under **Tools → Actions**, use **wetteronline home: Show camera (select station)** and choose a station and a `camera.*` entity. The default display time is 30 seconds. On compatible stations, playback uses WebRTC or HLS, with an MJPEG snapshot fallback for cameras without either stream type. Camera capabilities vary by integration.
- **Optional camera button:** Choose an existing **Button script** and enter a **Button label**, for example *Turn on entry light*. Leave both fields empty to show only video. Anyone at the station can start that script once while the dialog is open. If the script unlocks a door, it can do so directly; add any confirmation you want to the script itself.

## Security and troubleshooting

- **Keep the device API local.** Home Assistant controls the station over paired HTTPS and verifies the stored certificate fingerprint. Do not forward the station's port `8080` to the Internet.
- **Use HTTPS for the Home Assistant URL, too.** For dashboards and cameras, set an address the station can reach under **Settings → System → Network**. The protected station connection does not encrypt separate dashboard or stream requests made over HTTP. Do not share pairing credentials or camera stream URLs, or put them in automations or logs.
- **If discovery or playback fails:** Check that the station and Home Assistant can reach each other. Use manual setup if discovery fails. For video, verify the camera works in Home Assistant and that the station can reach the configured Home Assistant URL. After updating the station, reload the integration to detect new capabilities.
- **To disconnect or pair again:** Choose **Disconnect** in the station's Home Assistant settings to revoke access, even if the old Home Assistant instance is offline. To reconnect, follow the reauthentication prompt if available, or choose **Reconfigure** on the existing Home Assistant entry. To uninstall, disconnect the station, remove its entry under **Settings → Devices & services**, then uninstall the repository from Marketplace or HACS.

Licensed under the [Apache License 2.0](LICENSE).

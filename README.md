# weather & radar home — Home Assistant integration

English · [Deutsch](#deutsch)

Connect your weather & radar home (4th generation or later) to Home Assistant over your local network.
The 4th-generation model is called WOH4. Earlier generations are not compatible.
Read the station's temperature, humidity and brightness sensors, control its display,
and open a Home Assistant dashboard or camera on the station. You can connect multiple stations.

## Compatibility

| Feature / Funktion | Home Assistant |
| --- | --- |
| Station controls / Stationssteuerung | ≥ 2026.3 |
| Camera / Kamera | ≥ 2026.11.1 recommended / empfohlen |
| Installation | Marketplace from / ab 2026.11, [HACS][hacs] on older versions / bei älteren Versionen |

See the [release notes][releases] for the integration version that matches your station app. Camera playback and the optional button require a station app that supports them.

## Install and pair

1. Open **Settings → Marketplace → Add from link** or [**HACS → Custom repositories**][hacs] on older versions.
2. Add the [repository URL][repo] as an **Integration**. Install the matching release; if it is not shown as the default, use **Install another version** in Marketplace or the HACS version picker. To also receive beta updates, [enable pre-releases for the repository in Marketplace][prereleases]. Restart Home Assistant when prompted after installing or updating.
3. Go to **Settings → Devices & services** and select the discovered station. If it does not appear, choose **Add integration → wetteronline home** and enter its reachable network address. If you need to pair again after updating, choose **Reconfigure** on the existing entry to keep your entities and automations.
4. Compare the code in Home Assistant with the code on the station. **Only if they match, confirm on the station first, then in Home Assistant.** Cancel if they differ.

## Try it

- **Dashboard:** On the station's device page in Home Assistant, choose a dashboard in **Dashboard**. If the installed version lists tabs, you can select one directly. **No dashboard** hides the button on the station.
- **Camera:** In an automation or under **Tools → Actions**, use **wetteronline home: Show camera (select station)** and choose a station and a `camera.*` entity. The default display time is 30 seconds. On compatible stations, playback uses WebRTC or HLS, with an MJPEG snapshot fallback for cameras without either stream type. Camera capabilities vary by integration.
- **Optional camera buttons:** Choose a **Button script** and a **Button label**, for example *Turn on entry light*. On compatible stations you can configure a second script and label. Older stations with button support show only one. Leave the button fields empty to show only video. Anyone at the station can press each button once per dialog. If a script unlocks a door, it can do so directly; add any confirmation you want to the script itself.
- **Brightness:** Setting **Display brightness**, including in an automation, saves a manual setting and turns off automatic adjustment. Turn on **Automatically adjust screen brightness** to use the light sensor again. Setting brightness to 0% does not turn the display off.
- **Messages and reminders:** Use **Show message** for a short notice (20 seconds by default). Use **Show reminder** with a message ID to keep it until dismissed. Use the same ID to update it or remove it with **Clear reminder**. **Replace active reminder** also allows replacing a reminder with a different ID. Neither action wakes the display.

## Camera details

Use **Show camera** to show the same camera on several stations. Select the stations or an area as targets. If a station is missing from the target list, check that its **Screen** switch is enabled and visible in Home Assistant. The screen can be off.

For a single station, use **Show camera (select station)** (`wohome.open_camera`):

```yaml
action: wohome.open_camera
data:
  device_id: YOUR_STATION_DEVICE_ID
  camera_entity_id: camera.front_door
  duration: 30
```

The station wakes up, plays video without audio, and returns to standby when the dialog closes if the display was initially off. A new request replaces the current video and resets the timer. The station only starts playback on request and releases its player when the dialog closes or goes into the background. The action does not stop other viewers' streams.

WebRTC is preferred; HLS is the fallback if WebRTC is unavailable or fails and the camera supports HLS. MJPEG uses updated snapshots for cameras without either stream type. A working dashboard or WebRTC signaling connection does not guarantee that WebRTC media can reach the station. For WebRTC across networks, check ICE connectivity, firewall rules and the camera provider's network settings.

## Security and troubleshooting

- **Keep the device API local.** Home Assistant controls the station over paired HTTPS and verifies the stored certificate fingerprint. Do not forward the station's port `8080` to the Internet.
- **Use HTTPS for the Home Assistant URL, too.** For dashboards and cameras, set an address the station can reach under **Settings → System → Network**. The protected station connection does not encrypt separate dashboard or stream requests. Plain HTTP can expose stream tokens or dashboard login data to anyone able to observe the traffic.
- **Keep pairing credentials and stream URLs private.** Do not put them in automations or logs. Home Assistant supplies the playback URL; the camera player does not use the dashboard login. WebRTC signaling uses an expiring URL scoped to one camera. An HLS stream token does not share that expiry.
- **If discovery or playback fails:** Check that the station and Home Assistant can reach each other. Use manual setup if discovery fails. For video, verify the camera works in Home Assistant and that the station can reach the configured Home Assistant URL. After updating the station, reload the integration to detect new capabilities.
- **To disconnect or pair again:** Choose **Disconnect** in the station's Home Assistant settings to revoke access, even if the old Home Assistant instance is offline. To reconnect, follow the reauthentication prompt if available, or choose **Reconfigure** on the existing Home Assistant entry. To uninstall, disconnect the station, remove its entry under **Settings → Devices & services**, then uninstall the repository from Marketplace or HACS.

## Deutsch

Die Integration unterstützt **wetteronline home ab der 4. Generation**. Das Modell der 4. Generation heißt **wetteronline home 4 (WOH4)**. Ältere Geräte sind nicht kompatibel. Die Tabelle [Kompatibilität](#compatibility) nennt die Home-Assistant-Versionen; die [Release-Hinweise][releases] helfen bei der Auswahl der passenden Integration zur Stations-App.

1. Füge das [GitHub-Repository][repo] als **Integration** hinzu: über **Einstellungen → Marketplace → Über Link hinzufügen** oder bei älteren Versionen über [**HACS → Benutzerdefinierte Repositories**][hacs]. Wähle bei Bedarf **Andere Version installieren**; für [Beta-Updates][prereleases] aktiviere Vorabversionen. Starte Home Assistant neu, wenn du dazu aufgefordert wirst.
2. Wähle unter **Einstellungen → Geräte & Dienste** die erkannte Station. Falls sie fehlt, füge **wetteronline home** manuell über ihre Netzwerkadresse hinzu. **Vergleiche den Kopplungscode auf beiden Geräten und bestätige nur bei Übereinstimmung zuerst am Display, dann in Home Assistant.** Wenn du nach einem Update neu koppeln musst, wähle **Neu konfigurieren** am bestehenden Eintrag, damit Entitäten und Automationen erhalten bleiben.

**Ausprobieren:** Wähle auf der Geräteseite unter **Dashboard** ein Dashboard oder einen verfügbaren Tab. Für ein Kamerabild nutze in einer Automation **Kamera anzeigen (Station auswählen)** und wähle Station und Kamera. Gib für einen optionalen Button **Button-Skript** und **Button-Beschriftung** an, z. B. für ein Lichtskript. Auf kompatiblen Stationen kannst du einen zweiten Button ergänzen. Jede Person am Display kann jeden Button einmal pro Dialog antippen.

**Gut zu wissen:** Manuelle Displayhelligkeit schaltet die automatische Anpassung aus. Für mehrere Stationen nutze **Kamera anzeigen**. Fehlt dabei eine Station in der Zielauswahl, prüfe, ob ihr Schalter **Bildschirm** in Home Assistant aktiviert und sichtbar ist. Das [Kamera-Beispiel](#camera-details) steht oben.

**Nachrichten und Erinnerungen:** Mit **Nachricht anzeigen** zeigst du einen kurzen Hinweis (standardmäßig 20 Sekunden). Mit **Erinnerung anzeigen** und einer Kennung bleibt der Hinweis bis zum Schließen sichtbar. Mit derselben Kennung kannst du ihn aktualisieren oder über **Erinnerung entfernen** löschen. **Aktive Erinnerung ersetzen** erlaubt auch das Ersetzen bei einer anderen Kennung. Beide Aktionen wecken das Display nicht auf.

**Sicherheit:** Die Verbindung zur Station ist per Kopplung und HTTPS geschützt. **Leite Port `8080` nicht ins Internet weiter.** Trage für Dashboard und Kamera unter **Einstellungen → System → Netzwerk** eine von der Station erreichbare **HTTPS-Adresse** für Home Assistant ein; diese Verbindungen sind von der Geräte-Kopplung getrennt. Teile keine Kopplungsdaten oder Stream-Links. Mit **Trennen** in den Home-Assistant-Einstellungen der Station widerrufst du den Zugriff. Zum Deinstallieren entferne danach den Geräteeintrag und deinstalliere das Repository im Marketplace oder in HACS.

## Development checks / Prüfungen

Check Python syntax in the repository / Python-Syntax im Repository prüfen:

```shell
python3 -m compileall -q custom_components/wohome
```

Check the configuration from a Home Assistant terminal with the `ha` CLI / Konfiguration im Home-Assistant-Terminal mit `ha`-CLI prüfen:

```shell
ha core check
```

License / Lizenz: [Apache License 2.0](LICENSE).

[repo]: https://github.com/WetterOnline-GmbH/home-assistant
[releases]: https://github.com/WetterOnline-GmbH/home-assistant/releases
[hacs]: https://www.hacs.xyz/docs/faq/custom_repositories/
[prereleases]: https://www.home-assistant.io/integrations/marketplace/#keeping-installations-up-to-date

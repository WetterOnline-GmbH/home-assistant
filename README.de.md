# wetteronline home — Home-Assistant-Integration

Deutsch · [English](README.md)

Verbinde dein wetteronline home ab der 4. Generation im lokalen Netzwerk mit Home Assistant.
Das Modell der 4. Generation heißt wetteronline home 4 (WOH4). Ältere Generationen sind nicht kompatibel.
Lies Temperatur, Luftfeuchtigkeit und Helligkeit aus, steuere das Display
und zeige ein Home-Assistant-Dashboard oder eine Kamera auf der Station an.

## Voraussetzungen

- Aktualisiere die Stations-App und aktiviere **Home Assistant** in den Entwicklereinstellungen der Station.
- Für die Stationssteuerung brauchst du **Home Assistant ab 2026.3**. Die Kamera-Aktion wurde mit **2026.11.1** getestet. Verwende dafür diese oder eine neuere Version und eine Stations-App, die den Kameradialog und bei Bedarf den optionalen Button unterstützt.
- Prüfe in den [Release-Hinweisen](https://github.com/WetterOnline-GmbH/home-assistant/releases), welche Version der Integration zu deiner Stations-App passt.

## Installieren und koppeln

1. Öffne in Home Assistant ab 2026.11 **Einstellungen → Marketplace → Über Link hinzufügen**. Nutze bei älteren Versionen [HACS → Benutzerdefinierte Repositories](https://www.hacs.xyz/docs/faq/custom_repositories/).
2. Füge `https://github.com/WetterOnline-GmbH/home-assistant` als **Integration** hinzu. Installiere das passende Release. Falls es nicht vorausgewählt ist, nutze **Andere Version installieren** im Marketplace oder die Versionsauswahl in HACS. Um auch Beta-Updates zu erhalten, [aktiviere Vorabversionen für das Repository im Marketplace](https://www.home-assistant.io/integrations/marketplace/#keeping-installations-up-to-date). Starte Home Assistant neu, wenn dich die Installation oder das Update dazu auffordert.
3. Öffne **Einstellungen → Geräte & Dienste** und wähle die erkannte Station. Falls sie nicht angezeigt wird, wähle **Integration hinzufügen → wetteronline home** und gib ihre erreichbare Netzwerkadresse ein. Falls du nach einem Update neu koppeln musst, wähle am bestehenden Eintrag **Neu konfigurieren**, damit Entitäten und Automationen erhalten bleiben.
4. Vergleiche den Code in Home Assistant mit dem Code auf der Station. **Nur wenn sie übereinstimmen, bestätige zuerst auf der Station, dann in Home Assistant.** Brich bei unterschiedlichen Codes ab.

## Ausprobieren

- **Dashboard:** Wähle auf der Geräteseite der Station in Home Assistant unter **Dashboard** ein Dashboard. Wenn die installierte Version Tabs auflistet, kannst du einen davon direkt auswählen. **Kein Dashboard** blendet den Button auf der Station aus.
- **Kamera:** Wähle in einer Automation oder unter **Werkzeuge → Aktionen** die Aktion **wetteronline home: Kamera anzeigen (Station auswählen)**, anschließend die Station und eine `camera.*`-Entität. Die Standarddauer beträgt 30 Sekunden. Auf kompatiblen Stationen läuft das Bild über WebRTC oder HLS; für Kameras ohne diese Stream-Typen gibt es MJPEG aus Einzelbildern als Ausweichoption. Die Kamerafunktionen hängen von der jeweiligen Integration ab.
- **Optionaler Kamera-Button:** Wähle ein vorhandenes **Button-Skript** und gib eine **Button-Beschriftung** ein, zum Beispiel *Eingangslicht einschalten*. Lass beide Felder leer, wenn nur das Bild angezeigt werden soll. Jede Person am Display kann das Skript einmal pro geöffnetem Dialog starten. Entriegelt das Skript eine Tür, kann es das direkt tun; eine gewünschte Bestätigung richtest du im Skript selbst ein.

## Sicherheit und Hilfe

- **Geräte-API im lokalen Netz lassen.** Home Assistant steuert die Station über gekoppeltes HTTPS und prüft den gespeicherten Zertifikatsfingerabdruck. Leite Port `8080` der Station nicht ins Internet weiter.
- **Auch für die Home-Assistant-URL HTTPS verwenden.** Für Dashboard und Kamera hinterlege unter **Einstellungen → System → Netzwerk** eine Adresse, die die Station erreichen kann. Die geschützte Geräteverbindung verschlüsselt separate Dashboard- oder Stream-Aufrufe über HTTP nicht. Teile keine Kopplungsdaten oder Kamera-Stream-URLs und speichere sie nicht in Automationen oder Logs.
- **Wenn Erkennung oder Wiedergabe scheitern:** Prüfe, ob Station und Home Assistant einander erreichen. Wenn die automatische Erkennung scheitert, füge die Station manuell hinzu. Bei Problemen mit dem Kamerabild prüfe die Kamera in Home Assistant und ob die Station dessen konfigurierte URL erreicht. Lade die Integration nach einem Stations-Update neu, damit neue Funktionen erkannt werden.
- **Kopplung trennen oder erneuern:** Wähle in den Home-Assistant-Einstellungen der Station **Trennen**, um den Zugriff zu widerrufen, auch wenn die alte Home-Assistant-Instanz offline ist. Folge für eine neue Kopplung der Aufforderung zur erneuten Authentifizierung, falls vorhanden, oder wähle **Neu konfigurieren** am bestehenden Eintrag. Zum Deinstallieren trenne die Station, lösche ihren Eintrag unter **Einstellungen → Geräte & Dienste** und deinstalliere danach das Repository im Marketplace oder in HACS.

Lizenziert unter der [Apache License 2.0](LICENSE).

# Changelog – Bluetooth Audio Manager (Chrischan)

Gepatchter Build von scyto's Add-on, Zweig `chrischan`. Neueste Version oben.

## 2.1.0-cc.43 – 25.12.2026
- Entfernt: alles, was Radiosender am Laufen hält. Wiederholen von Live-Streams, Neustart nach einem Stream-Fehler, Neuöffnen hängender Streams und Fortsetzen des Senders nach einem Neustart oder Verbindungsabriss macht jetzt die eigene App [BT Audio Extras](https://github.com/chrisch4n/ha-bt-audio-extras). **Sie muss ab 0.4.0 laufen**, sonst bleibt eine Box nach einem Neustart still, bis Home Assistant sie startet.
- Beim Neuverbinden wegen niedriger Bitrate oder 48 kHz beendet das Add-on den MPD der Box, statt ihn zu stoppen. So erkennt BT Audio Extras, dass der Sender danach weiterspielen soll.

## 2.1.0-cc.42 – 25.12.2026
- Entfernt: der Gap-Monitor (`/api/diagnostics/gap-monitor`) und der Stille-Wächter (`silent_speakers` und `silence_watch` in `/api/diagnostics/pulse-bluetooth`). Beide liegen jetzt in der eigenen App [BT Audio Extras](https://github.com/chrisch4n/ha-bt-audio-extras), damit dieser Build weniger von scytos Code abweicht. Ohne diese App (ab 0.2.0) öffnet niemand mehr eine Box neu, die laut MPD spielt, aber nur Stille ausgibt.

## 2.1.0-cc.41 – 24.12.2026
- Wiederholen gilt nur noch für Live-Streams: Das Add-on schaltet es ein, wenn ein Stream ohne bekannte Länge 30 s gespielt hat, und sofort wieder aus, wenn etwas anderes in die Warteschlange kommt. Vorher war es immer an, und eine Ansage oder ein Klingelton über den MPD-Player begann von vorn, bis etwas sie stoppte. Ein selbst eingestelltes Wiederholen bleibt unberührt.
- Endet ein neu gewählter Sender schon in den ersten 30 s, öffnet das Add-on ihn nicht selbst neu; das übernimmt dann wie bisher Home Assistant.

## 2.1.0-cc.40 – 23.12.2026
- Hängende Radio-Streams öffnet das Add-on selbst neu: MPD meldet „spielt“, aber die Position steht 3 s still. Im Test war es rund 5 s still statt 20–40 s. Ein Stream, der noch nicht angelaufen ist, bekommt 15 s Zeit. Anlass: RADIO BOB! trennt die Streams nachts, und manche Verbindung bleibt offen, ohne Daten zu liefern.
- Neuverbinden rund 4 s schneller: Die Suche nach dem AVRCP-Player entfällt, wenn AVRCP für die Box aus ist, und läuft sonst nebenher. Stattdessen wartet das Add-on auf die Soundkarte der Box (höchstens 5 s).
- Stick-Reset: Kommt ein Stick nicht wieder hoch oder meldet er einen Fehler, verbindet das Add-on die Boxen trotzdem weiter. Vorher startete danach niemand die Versuche neu.
- Stille-Wächter pausiert nach einem Eingriff 2 statt 10 Minuten und greift auch dann ein, wenn die Stille in dieser Pause begann. Eine gestoppte Box gilt nicht mehr als stumm.
- Unveränderte Einstellungen werden nicht mehr gespeichert, angewendet oder protokolliert. Home Assistant überträgt die Lautstärke-Sperre bei jedem Start; das füllte etwa das halbe Log.
- Die Bitratenprüfung ruft `pactl` nur noch einmal statt zweimal auf.
- MPD 0.24.20 und BlueZ aus Alpine 3.24 statt aus dem Entwicklungszweig, der sich nicht mehr installieren ließ. Tests und Probe-Build laufen jetzt bei jeder Änderung auf GitHub.

## 2.1.0-cc.39 – 15.12.2026
- Scheitert das Neuverbinden nach 5 Minuten niedrigster Bitrate, setzt das Add-on den Stick dieser Box sofort zurück, statt lange neu zu versuchen. Andere Boxen am selben Stick werden danach nicht zusätzlich getrennt. Anlass: 105.9 war am 11.12. 15 Minuten still, bis die Automation den Stick nach 4 Minuten zurücksetzte.

## 2.1.0-cc.38 – 10.12.2026
- Stille-Wächter misst alle 15 s statt alle 20 s: Ein stummer Stream wird etwa 25 % früher neu geöffnet. Anlass: Stille-Aussetzer dauerten bisher jeweils etwa 47 s.

## 2.1.0-cc.37 – 01.12.2026
- Stille-Wächter greift schneller: Zwei stille Messungen in Folge (etwa 30 s) statt drei (etwa 46 s) öffnen den MPD-Stream neu. Anlass: 97.0 war am 30.11. etwa 70 s stumm.

## 2.1.0-cc.36 – 25.11.2026
- Stille-Wächter wertet leises Rauschen als Stille (kein Wert über etwa −54 dBFS); eine „stumme“ MP3 wurde vorher als Ton gezählt.
- `/api/diagnostics/pulse-bluetooth` zeigt unter `silence_watch` Schwelle und letzten Pegel je Box.

## 2.1.0-cc.35 – 25.11.2026
- Korrektur zu cc.34: `parec` kennt kein `--no-move`, der Gap-Monitor nahm nichts auf.

## 2.1.0-cc.34 – 25.11.2026
- Ein MPD-Stream, der nach einem Box-Ausfall auf einer fremden Senke landet, wird stummgeschaltet, bis seine Box zurück ist.
- Nach einem PulseAudio-Neustart setzt das Add-on die Sender selbst fort (3 s versetzt).
- Neuer Stille-Wächter: öffnet einen stummen Stream einmal neu und meldet die Box in `silent_speakers`.
- Gap-Monitor startet abgebrochene Aufnahmen neu.

## 2.1.0-cc.33 – 25.11.2026
- Ein abgezogener Adapter wird gemeldet, statt dass sein Reset fehlschlägt.

## 2.1.0-cc.32 – 24.11.2026
- Neuverbinden versucht es nach jedem Fehler weiter und beginnt neu, sobald ein Adapter wieder auftaucht.

## 2.1.0-cc.31 – 23.11.2026
- Nach einem Box-Abriss setzt das Add-on den Sender selbst fort.
- MPD-Streams werden fest an ihre Senke gebunden (kein Springen auf die Standard-Senke).
- Trennungsgrund (Timeout, Box, dieser Rechner) steht im Log.

## 2.1.0-cc.30 – 21.11.2026
- Eine spielende Box, die 5 Minuten auf der untersten SBC-Bitrate hängt, wird neu verbunden (höchstens alle 30 Min).

## 2.1.0-cc.29 – 18.11.2026
- Sender bleibt erhalten, wenn das Neuverbinden für 44,1 kHz nicht sofort klappt.

## 2.1.0-cc.28 – 18.11.2026
- Der laufende Sender wird alle 30 s notiert, damit ein Neustart ihn fortsetzen kann.

## 2.1.0-cc.27 – 18.11.2026
- Fußzeile nennt alle Adapter, die das Add-on nutzt.

## 2.1.0-cc.26 – 18.11.2026
- Keine Link-Quality-Abfragen ohne Host-Netzwerk mehr; Doku zu cc.25.

## 2.1.0-cc.25 – 18.11.2026
- 48-kHz-Box wird komplett neu verbunden (sauber 44,1 kHz).
- Nach einem „page timeout“ höchstens alle 120 s ein neuer Versuch, solange am selben Stick gestreamt wird.
- Link-Quality-Abfrage; Sender nach Neustart fortsetzen.

## 2.1.0-cc.24 – 18.11.2026
- Schutz gegen versehentliches Entkoppeln beim Wechsel des Hauptadapters.

## 2.1.0-cc.23 – 15.11.2026
- Adapter im eigenen Dialog umbenennen statt im Browser-Fenster.

## 2.1.0-cc.22 – 15.11.2026
- Eigene Namen für Bluetooth-Adapter.

## 2.1.0-cc.21 – 14.11.2026
- Mehrere Bluetooth-Adapter in einer Instanz, Adapter je Box wählbar.

## 2.1.0-cc.20 – 14.11.2026
- Anzeige, wie weit PulseAudio die SBC-Bitrate je Box gesenkt hat.

## 2.1.0-cc.19 – 13.11.2026
- Gestaffeltes Neuverbinden beim Start; Stream nach dem Zurückschieben neu öffnen.

## 2.1.0-cc.18 – 13.11.2026
- Hängenden Bluetooth-Adapter aus Home Assistant zurücksetzen (aus/an, bei Bedarf USB-Reset).

## 2.1.0-cc.17 – 10.11.2026
- Härtung: PulseAudio-Watchdog, Warten auf den Adapter, Timeout für `pactl`, robustere MPD-Steuerung.

## 2.1.0-cc.16 – 07.11.2026
- Lautstärke-Sperre auf frei wählbarem Pegel, nicht nur 100 %.

## 2.1.0-cc.15 – 07.11.2026
- Eigene Namen für Boxen.

## 2.1.0-cc.14 – 06.11.2026
- Karte nach dem Neuöffnen eines 48-kHz-Streams wieder auf A2DP.

## 2.1.0-cc.13 – 06.11.2026
- 44,1 kHz bevorzugt; von der Box gewählte 48-kHz-Streams werden neu geöffnet.

## 2.1.0-cc.12 – 03.11.2026
- Kein Neuladen von PulseAudio-Modulen zur Laufzeit mehr; Bitrate-Erholung nur noch angezeigt.

## 2.1.0-cc.11 – 03.11.2026
- Einstellung für die Bitrate-Erholung von PulseAudio.

## 2.1.0-cc.10 – 02.11.2026
- Gap-Monitor erkennt auch Stockungen am Bluetooth-Ausgang.

## 2.1.0-cc.9 – 02.11.2026
- Gap-Monitor für Aussetzer vor Bluetooth.

## 2.1.0-cc.8 – 02.11.2026
- Kein zeitgesteuertes Neueinlesen über `pactl`; PulseAudio-Log in der Diagnose.

## 2.1.0-cc.7 – 02.11.2026
- Lautstärke-Sperre für alle Boxen in den App-Einstellungen.

## 2.1.0-cc.6 – 02.11.2026
- Lautstärke-Sperre auf 100 % je Box.

## 2.1.0-cc.5 – 02.11.2026
- Senken-Zustände running/idle werden erkannt; keine minütliche Gerätesuche mehr.

## 2.1.0-cc.4 – 01.11.2026
- Wiedergabe nach einem Stream-Fehler (Internetausfall) erneut starten.

## 2.1.0-cc.3 – 01.11.2026
- Wiederholmodus; schmalere D-Bus-Abonnements.

## 2.1.0-cc.2 – 01.11.2026
- Doku der Fixes für #315–#319.

## 2.1.0-cc.1 – 31.10.2026
- Zweig als lokal gebautes Store-Repository installierbar.

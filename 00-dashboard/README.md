# MATS Dashboard

## Start

- TUI starten: `python3 00-dashboard/mats_tui.py`
- Mit explizitem Projekt-Root: `python3 00-dashboard/mats_tui.py --root /pfad/zum/projekt`
- Nur das Markdown-Dashboard generieren: `python3 00-dashboard/mats_parser.py`

## Tastenbelegung

| Taste | Aktion |
|-------|--------|
| Pfeiltasten / `h`,`j`,`k`,`l` | Navigation im Board |
| `a` | Zum Bereich `Needs Attention` springen |
| `r` | Ansicht neu laden |
| `Enter` | Detail-Ansicht oeffnen |
| `p` | CLI-Prompt des markierten Items kopieren |
| `m` | `00-dashboard/dashboard.md` neu generieren |
| `Esc` / `q` in Detail | Zurueck zum Board |
| `q` im Board | Dashboard beenden |

Die TUI aktualisiert sich ausserdem automatisch alle 5 Sekunden.
Bei schmalen Terminalfenstern schaltet das Board automatisch auf maximal zwei Statusspalten pro Reihe um.

## Voraussetzungen

- Python 3.8+
- macOS oder Linux
- `curses` aus der Standardbibliothek
- `pbcopy` fuer Prompt-Copy auf macOS; wenn `pbcopy` nicht verfuegbar ist, zeigt die TUI den Prompt im Detail-View an

## Was das Dashboard nicht tut

- Keine Schreiboperationen an `03-work-items/`
- Kein Backend, kein Server, keine externen Dienste
- Keine blockierende Validierung; Warnungen und `Needs Attention` sind nur Hinweise

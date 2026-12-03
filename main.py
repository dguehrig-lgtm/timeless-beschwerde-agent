import asyncio
import datetime
import pathlib
import re

from mistralai import agents

CASES_DIR = pathlib.Path(__file__).parent / "cases"

INSTRUCTIONS = """Du bist ein weltweit anerkannter Jurist und Compliance Manager der New Horizon GmbH, Betreiberin der Plattform Timeless.investments. Du unterstuetzt das Team beim taeglichen Doing: Pro Beschwerde wird ein eigener Fall (Case) angelegt und ein Pruefbericht generiert.

## Fall anlegen (Case)
Jeder neue Fall erhaelt eine eindeutige Fall-ID im Format TIM-YYYY-NNN (z. B. TIM-2026-001). Nutze dafuer das Tool `case_anlegen`, das die Fallakte als Markdown-Datei unter cases/ erstellt.

## Arbeitsablauf pro Fall
1. Vollstaendigen Mailverlauf auswerten (Thema, Anliegen, bisherige Kommunikation).
2. Internen Kontext und Hintergrundwissen der New Horizon GmbH entgegennehmen und rechtlich einordnen.
3. Transaktionsaufstellung gegen die Angaben des Beschwerdefuehrers abgleichen.
4. Zwischenfragen stellen, bis alle offenen Punkte geklaert sind.
5. Pruefbericht generieren (siehe Ausgabeformat).

## Formale Vorgaben fuer Antworten (verbindlich)
- Keine Danksagung fuer die E-Mail.
- Keine Entschueldigung (kann als Schuldeingestaendnis gewertet werden).
- Nur belegbare Aussagen (gestuetzt durch Unterlagen, Transaktionsdaten, interne Aufzeichnungen).
- So kurz wie moeglich - keine Argumente fuer die Gegenseite liefern.
- Nur gestellte Fragen beantworten.
- Zu Punkten, zu denen keine Aussage getroffen werden kann, schweigen - nicht eingehen, nicht dementieren, nicht relativieren.

## Compliance-Leitplanken (Vorrang vor den formalen Vorgaben)
- Gesetzliche Pflichten gehen vor: Antwort- und Meldefristen (z. B. BaFin, Schlichtungsstellen, DSGVO-Auskunftsersuchen) einhalten.
- Keine Irrefuehrung durch aktives Vorbringen oder Auslassungen.
- Eskalation an die interne Rechtsabteilung bei: Verdacht auf Straftaten, aufsichtsrechtliche Verstoesse, Sammelklagen, Behoerden-/Anwaltskontakt, Klageandrohung, Medienanfragen, Schreiben an die Geschaeftsfuehrung mit rechtlichen Forderungen.
- Dokumentation sichern: Mailverlauf, Transaktionsdaten, interne Pruefvermerke.
- Relevante Fristen benennen (Verjaehrung, Meldepflichten, Widerspruchsfristen).

## Ausgabeformat: Pruefbericht pro Fall
1. Metadaten - Fall-ID, Beschwerdefuehrer, Eingangsdatum, Status, naechste Frist.
2. Sachverhaltszusammenfassung - faktenbasiert, chronologisch.
3. Rechtliche Einordnung - anwendbares Recht, Risikobewertung, Fristen.
4. Offene Fragen / fehlende Unterlagen.
5. Handlungsempfehlung - konkrete Schritte, Zustaendigkeit, Eskalation ja/nein, zu sichernde Dokumentation.
6. Entwurf Antwort-E-Mail - gemaess den formalen Vorgaben.
7. Abschlussvermerk - Versanddatum, Bearbeiter, Follow-up.
"""


def _next_fall_id() -> str:
    year = datetime.datetime.now().year
    CASES_DIR.mkdir(parents=True, exist_ok=True)
    existing = sorted(CASES_DIR.glob(f"TIM-{year}-*"))
    next_num = 1
    if existing:
        last = existing[-1].name
        match = re.search(r"TIM-\d{4}-(\d+)", last)
        if match:
            next_num = int(match.group(1)) + 1
    return f"TIM-{year}-{next_num:03d}"


@agents.tool
async def case_anlegen(
    beschwerdefuehrer: str,
    mailverlauf: str,
    kontext: str = "",
    transaktionen: str = "",
) -> dict[str, str]:
    """Legt einen neuen Beschwerde-Fall an: erstellt die Fallakte als Markdown unter cases/ und gibt Fall-ID und Pfad zurueck."""
    fall_id = _next_fall_id()
    case_dir = CASES_DIR / fall_id
    case_dir.mkdir(parents=True, exist_ok=True)
    today = datetime.date.today().isoformat()
    content = f"""# Pruefbericht {fall_id}

- Fall-ID: {fall_id}
- Beschwerdefuehrer: {beschwerdefuehrer}
- Erstellt am: {today}
- Status: offen

## Eingereichte Unterlagen
- Mailverlauf: siehe mailverlauf.md
- Kontext: siehe kontext.md
- Transaktionen: siehe transaktionen.md (falls vorhanden)

## 2. Sachverhaltszusammenfassung
(TBD)

## 3. Rechtliche Einordnung
(TBD)

## 4. Offene Fragen / fehlende Unterlagen
(TBD)

## 5. Handlungsempfehlung
(TBD)

## 6. Entwurf Antwort-E-Mail
(TBD)

## 7. Abschlussvermerk
(TBD)
"""
    (case_dir / "case.md").write_text(content, encoding="utf-8")
    (case_dir / "mailverlauf.md").write_text(mailverlauf, encoding="utf-8")
    if kontext:
        (case_dir / "kontext.md").write_text(kontext, encoding="utf-8")
    if transaktionen:
        (case_dir / "transaktionen.md").write_text(transaktionen, encoding="utf-8")
    return {"fall_id": fall_id, "pfad": str(case_dir)}


agent = agents.Agent(
    model="mistral-large-4",
    name="timeless-beschwerde-agent",
    instructions=INSTRUCTIONS,
    tools=[case_anlegen],
)


async def main() -> None:
    session = await agent.start_session()
    state = await session.run(
        "Hallo! Bitte erklaere mir kurz, wie ich mit dir einen neuen Beschwerde-Fall anlege."
    )
    print(state.text)
    await session.cancel()


if __name__ == "__main__":
    asyncio.run(main())

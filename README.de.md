🌐 [English](README.md) · [Deutsch](README.de.md)

# Hermes Governance Framework

[![CI](https://github.com/scopesfrank/hermes-governance-framework/actions/workflows/ci.yml/badge.svg)](https://github.com/scopesfrank/hermes-governance-framework/actions/workflows/ci.yml)

> **Bekanntes Nachbar-Repo: [ai-ops-governance](https://github.com/scopesfrank/ai-ops-governance)** -
> Governance-as-Code für ein lokales RAG-System (Drift, Evals, Incidents, EU-KI-VO Art. 11/12/14/72/73),
> aufbauend auf dem Gate-Vertrag dieses Repos. Dieses Repo selbst ist die allgemeine
> Fail-Closed-Gate-Schicht vor Release-, Compliance- und Publishing-Aktionen.

Referenzarchitektur für **Governance-Gates rund um autonome, Multi-Agent-KI-Workflows** -
mit evidenzbasierter Release-Kontrolle und Transparenz nach EU-KI-Verordnung (Artikel 50).

> **Status: sanitisierte Referenzimplementierung.**
> Jeder Identifier, Kanal, Kundenhinweis und interne Pfad wurde entfernt.
> Dies zeigt, *wie* die Muster funktionieren, **nicht** ein Produktiv-Deployment. Siehe `DISCLAIMER.md`.

---

## Schnellstart

```bash
git clone https://github.com/scopesfrank/hermes-governance-framework
cd hermes-governance-framework
python examples/demo_gate.py     # alle vier Gate-Zustände beobachten
python compliance/gates.py       # Compliance-Gate-Runner (Exit 1 bei Blockierung)
```

Keine Abhängigkeiten außer einem Standard-Python 3. Design: [ARCHITECTURE.md](ARCHITECTURE.md) ·
[Gate-Zustandsmaschine](docs/gate-state-machine.md) · Tests: [docs/TESTING.md](docs/TESTING.md) ·
Threat Model: [docs/THREAT_MODEL.md](docs/THREAT_MODEL.md) · Security: [SECURITY.md](SECURITY.md) · [CHANGELOG.md](CHANGELOG.md).

---

## Warum es das gibt

Autonome Agentenflotten können folgenreiche Aktionen ausführen: Inhalte veröffentlichen,
Systeme ändern, Nachrichten senden, Budget ausgeben. In der Praxis dominieren zwei Fehlermodi:

1. **Stille Autonomie** - ein Agent handelt, weil eine Heuristik ausgelöst hat, nicht weil eine
   Policy oder ein Mensch es genehmigt hat. Niemand kann im Nachhinein rekonstruieren, *warum*
   er gehandelt hat.
2. **Bleibende Fehler** - ein vorübergehender Fehler in der Vorkette wird als „keine Änderung“
   fehlgelesen, oder ein rollierendes Ereignisfenster verschiebt sich und wird als „neues
   Ereignis“ fehlgelesen. Das Ergebnis ist entweder ein blockiertes System oder eine
   *wiederholte* unerwünschte Aktion (ein tägliches False Positive).

Dieses Framework adressiert beides mit drei Schichten, die bewusst langweilig und inspizierbar
bleiben:

| Schicht | Was es ist | Wo |
|---|---|---|
| **Gate** | Eine endliche Zustandsmaschine vor jeder folgenreichen Aktion | `gate/` |
| **Policy** | Governance-Regeln als versioniertes, menschenlesbares Markdown | `docs/governance-policy.md` |
| **Evidenz** | Jede Gate-Entscheidung gibt einen maschinenlesbaren Grund aus | jeder Gate-Lauf (stdout) |

## Kernkonzept: die Gate-Zustandsmaschine

Ein Gate *führt* die folgenreiche Aktion nie *aus*. Es **sagt nur, ob die Aktion gerade jetzt
autorisiert ist**, und zwar mit einem von vier Zuständen:

```
            kein vorheriger Zustand
                 │
                 ▼
   ┌──────────┐      neues Ereignis     ┌────────┐
   │ BASELINE │───── initialisieren ───▶│ CLOSED │
   └──────────┘                         └────────┘
                                         │   ▲
                        neues Ereignis   │   │  Zustand geschrieben nach
                                         ▼   │  einer *erfolgreichen* Aktion
                                      ┌──────┴─┐
                                      │  OPEN  │
                                      └────────┘
              Signal unerreichbar / nicht parsbar  →  ┌───────┐
                                                       │ ERROR │  (fail-closed)
                                                       └───────┘
```

* **BASELINE** - erster Lauf, kein gespeicherter Zustand. Nur initialisieren. **Nicht handeln.**
* **OPEN** - ein neues Ereignis, das Handlung erfordert, wurde erkannt. Aktion **autorisiert**.
* **CLOSED** - kein neues Ereignis. **Nicht handeln.** Melden und stoppen.
* **ERROR** - das Signal konnte nicht abgerufen oder geparst werden. **Fail-closed: nicht
  handeln.** Ehrlich melden.

Design-Regeln (der wichtige Teil):

- Das Gate ist **schreibgeschützt** (read-only). Es schreibt nie Zustand.
- Der handelnde Agent schreibt Zustand **nur nach einer erfolgreichen Aktion** (plus einmalige
  Initialisierung bei `BASELINE`) - so kann ein fehlgeschlagener Produktivlauf das Signal nicht
  stillschweigend verbrauchen und das Gate dauerhaft sperren.
- Zustand ist **monoton** für gesehene Ereignisse: ids akkumulieren, sie werden nie durch ein
  rollierendes Fenster ersetzt.
- Bei jeglicher Mehrdeutigkeit ist das Gate **fail-closed** (`ERROR`), nicht fail-open.

Vollständige Definition und Übergangstabelle: [`docs/gate-state-machine.md`](docs/gate-state-machine.md).

## Geschichtete Governance

```
        ┌─────────────────────────────────────────────────────┐
        │  Orchestrator-Agent  (einziger Ansprechpunkt)        │
        └───────────────┬─────────────────────────────────────┘
                        │  Auftragsübergabe in getrennten Feldern (ein Owner/Aufgabe)
        ┌───────────────┼───────────────┬─────────────────────┐
        ▼               ▼               ▼                     ▼
   Spezialist A    Spezialist B    Compliance-Gate      Spezialist C
   (build)         (build)         (unabhängige Review) (build)
        │               │               │                     │
        └───────────────┴───────┬───────┴─────────────────────┘
                                ▼
                        Gemeinsame Projektdateien
                    (Specs, Reports, Artefakte auf der Platte -
                     nie große Payloads in Chat/Logs)

                    release_gate  ──▶  OPEN / CLOSED / BASELINE / ERROR
                                ▼
                      menschliche Freigabe (final)
```

Siehe [`ARCHITECTURE.md`](ARCHITECTURE.md) für das abstrahierte Flotten-Design und
[`docs/governance-policy.md`](docs/governance-policy.md) für die Policy, die es bindet.

Drei Grenzen halten die Schichten ehrlich: ein **gemeinsamer Wissensspeicher** mit Schreibgrenzen
je Agent; ein **Dispatch-Kern**, der jede Übergabe aus getrennten Feldern rendert, je Lauf einen
Autorisationsdatensatz verlangt, tool-lose Schreibblock-Aufträge direkt an genau einen
Modellaufruf ohne Werkzeuge leitet und Budget vor dem Start per Arithmetik reserviert; ein
Entwicklungsauftrag läuft stattdessen in einem Git-Worktree vom aktuellen Arbeitsstand, der Bot
committet nicht, die Lieferung ist der nicht-leere Diff, und die Landung ist ein Compare-and-Swap
durch den Dispatcher; und eine **Guard-Schicht** aus pre-tool-call-Hooks, die je Profil eine
Default-Deny-Allowlist mit zentralem Pfad-Resolver durchsetzen, Terminal-Schreibzugriffe
außerhalb der sicheren Wurzeln blockieren, Guard und Regeldateien vor Agent-Schreibzugriffen
schützen, Freigabeumgehungen ablehnen, den Analyse-Agenten nur lesend halten und Secrets/PII
vor dem Modellkontext maskieren. Der Orchestrator schreibt keine Flotten-/Pipeline-Skripte - das
ist Aufgabe des Build-Spezialisten.

## EU-KI-Verordnung - Artikel 50

Artikel 50 regelt **Transparenzpflichten** für KI-Systeme, die Inhalte erzeugen oder
manipulieren. Die eigene Content-Pipeline des Frameworks ist ein *Deployer*-Fall: Sie wendet
eine maschinenlesbare KI-Kennzeichnung und einen menschenlesbaren Hinweis an. Ein ausgearbeiteter,
anonymisierter Check - einschließlich eines **offenen Befunds (K1)**, der *noch nicht* erfüllt
ist - liegt in [`examples/compliance-check-art50.md`](examples/compliance-check-art50.md).

Der Sinn, einen *offenen* Befund auszuliefern, ist bewusst: Ehrliche Governance-Evidenz hält
fest, was **noch nicht** konform ist und warum, statt nur grüne Häkchen zu zeigen.

## Compliance-Gates

Über das Release-Gate hinaus liefert `compliance/` zwei fail-closed Gates, die auf jeden
Workflow anwendbar sind - eines für ein einzelnes öffentliches Artefakt (KI-Kennzeichnung,
Secrets, PII, Claims, Lizenzen) und eines für einen ganzen Workflow (Datenqualität + auditierte
Attestierungen mit Vier-Augen-Prinzip, Scope-Bindung, gestaffelter TTL und Break-Glass). Ein
vereinheitlichter Runner (`compliance/gates.py`) beendet mit `1`, wenn irgendein Gate blockiert.
Siehe [`compliance/README.md`](compliance/README.md).

## Repository-Struktur

```
hermes-governance-framework/
├── README.md
├── ARCHITECTURE.md
├── DISCLAIMER.md
├── LICENSE
├── docs/
│   ├── governance-policy.md        # Regeln als versioniertes Markdown (Policy-as-Code)
│   ├── gate-state-machine.md       # formale Definition + Übergangstabelle
│   ├── ai-act-article-50.md        # wie Art.-50-Pflichten auf Gates abgebildet werden
│   └── production-hardening.md     # bekannte Grenzen + Mitigationen für Live-Deployment
├── gate/
│   └── release_gate.py             # generische, abhängigkeitsfreie Gate-Implementierung
├── compliance/
│   ├── prepublish_gate.py          # Pre-Publication-Artefakt-Gate (diffus)
│   ├── workflow_gate.py            # Datenqualität + Attestierungs-Konformität (diffus)
│   └── gates.py                    # vereinheitlichter Runner (Exit 1 bei Blockierung)
└── examples/
    ├── compliance-check-art50.md   # anonymisierter Check inkl. offenem Befund K1
    └── demo_gate.py                # selbstprüfende FSM-Demo (alle vier Zustände)
```

## Gate ausführen

```bash
python gate/release_gate.py --help
```

Abhängigkeitsfrei (nur Standardbibliothek) und standardmäßig fail-closed.

## Laufen sehen

`examples/demo_gate.py` schickt das **echte** Gate durch alle vier FSM-Zustände, nur mit
temporären Dateien - kein externer Feed nötig - und gibt den beobachteten Übergang aus. Der
Exit-Code ist nur dann `0`, wenn jeder erwartete Zustand gesehen wurde; die Demo prüft sich also
selbst und ist kein Mock:

```bash
python examples/demo_gate.py
```

```
Gate FSM demo - observed transitions
-------------------------------------------------
  1. first run (no state yet)  ->  GATE=BASELINE [OK]
  2. same signal, nothing new  ->  GATE=CLOSED   [OK]
  3. one new event (vid-003)   ->  GATE=OPEN     [OK]
  4. signal unreachable        ->  GATE=ERROR    [OK]

Raw gate output for scenario 3 (the OPEN transition):
------------------------------------------------------------
  GATE=OPEN
  SIGNAL_SOURCE=<tmp>\signal.txt
  SIGNAL_STAND=2026-12-14T15:15:19Z
  STATE_FILE=<tmp>\state.json
  SEEN_BEFORE=2
  IN_SIGNAL_NOW=3
  NEW_EVENTS:
   - vid-003
  ALL_IDS_NOW=["vid-001", "vid-002", "vid-003"]
  INSTRUCTION=Gate open -> action authorized. Advance state ONLY after success.

RESULT: all four states observed
```

Beispiel-Ausgabe eines Demo-Laufs; `<tmp>` steht für das temporäre Verzeichnis (Pfade und Zeitstempel variieren je Lauf).

## Herkunft

Die Muster hier wurden aus einem privaten Multi-Agent-Orchestrierungssystem destilliert
(Orchestrator + Spezialisten-Agenten + unabhängige Compliance-Review), das zum Betrieb einer
realen, governierten Content-Pipeline genutzt wird. Dieses Repository ist der **sanitisierte,
wiederverwendbare Extrakt** - kein Produktivcode, keine Daten und keine Zugangsdaten sind
enthalten.

## Entwicklung & Provenienz

Dieses Projekt wurde aus Sicherheitsgründen zunächst in einer isolierten lokalen Umgebung entwickelt. Das öffentliche Repository startet mit einem bereinigten Snapshot; es enthält nicht die ursprüngliche private Commit-Historie. Die Weiterentwicklung erfolgt inkrementell in diesem Repository - mit öffentlicher CI, und Release-Tags. Alle Secrets und Zugangsdaten wurden vor der Veröffentlichung entfernt; absolute lokale Pfade sind sanitisiert.

# Assistente per calculator

Usa Python 3.14 e uv. Esegui `uv sync` e configura `OPENROUTER_API_KEY` nell'ambiente o nel file `.env` alla radice del progetto.

```bash
uv run main.py --execute "Come viene gestita la precedenza degli operatori?" --verbose
uv run main.py "Aggiungi un test per la divisione per zero" --allow-write
uv run main.py "Esegui tests.py e riassumi i risultati" --allow-run
```

Il modello predefinito è `openrouter/free`. Con `--model` puoi indicare un altro modello OpenRouter che supporti gli strumenti. Per impostazione predefinita la CLI esegue gli strumenti in `./calculator` e restituisce i risultati al modello fino alla risposta finale. Avviala dalla radice del progetto. Con `--verbose` stampa argomenti, risultati e consumo di token.

**Attenzione**: la modalità predefinita può sovrascrivere file ed eseguire Python senza sandbox. Gli script possono accedere alla rete e modificare file anche fuori da `calculator/`. Usa solo codice fidato.

- `--preview` mostra le chiamate senza eseguirle.
- `--execute` limita gli strumenti alla sola lettura.
- `--allow-write` e `--allow-run` aggiungono alla lettura rispettivamente la scrittura e l’esecuzione Python.

Il prompt viene inviato a OpenRouter. Salvo in anteprima, anche i risultati degli strumenti vengono inviati al modello. Se alla ventesima richiesta il modello richiede ancora strumenti, la CLI termina con codice 1 senza eseguire le ultime chiamate. Evita di includere dati riservati.

## Test locali senza chiave API

```bash
uv run python -m unittest
uv run python calculator/tests.py
```

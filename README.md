# Trading Bot

Un bot di trading crypto per mercati spot Binance, pensato per tre usi diversi:

1. **fare pratica in paper trading** senza rischiare denaro reale  
2. **testare strategie su dati storici**  
3. **andare live solo quando sei davvero pronto**

La modalità sicura di default è **paper**. Il bot può anche fare trading reale, ma non va
considerato "pronto per la produzione" solo perché il codice gira: servono validazione,
giorni di osservazione e decisioni operative consapevoli.

## In breve

Il bot oggi sa:

- leggere candele OHLCV reali da Binance
- simulare ordini in paper trading
- eseguire ordini reali su Binance spot in live mode
- usare strategie MA crossover, mean reversion, ensemble e LLM signal
- fare backtest veloci e backtest più realistici con fee e slippage
- salvare trade e stato portfolio
- inviare notifiche Telegram opzionali
- offrire una dashboard locale per controllo operativo

## La via più semplice per iniziare

### 1. Installa le dipendenze

```bash
pip install -r requirements.txt
pip install -r requirements-dev.txt
```

### 2. Parti in modalità paper

`config.yaml` è già impostato in modo sicuro:

```yaml
mode: paper
```

Poi esegui:

```bash
python main.py
```

Il bot userà dati reali Binance, ma gli ordini resteranno simulati.

### 3. Oppure apri la dashboard

```bash
python dashboard_server.py
```

Poi apri:

```text
http://127.0.0.1:8765
```

Dalla dashboard puoi:

- vedere portfolio, rischio, segnali e trade
- cambiare simbolo, timeframe e strategia
- avviare o fermare il bot
- eseguire un singolo ciclo manuale
- lanciare backtest standard, research backtest e grid search MA

## Configurazione

La configurazione principale vive in `config.yaml`.

Le impostazioni più importanti sono:

```yaml
exchange:
  symbol: BTC/USDT
  timeframe: 1h

paper_trading:
  initial_balance_usdt: 10000.0

strategy:
  name: ma_crossover
  params:
    fast_period: 12
    slow_period: 20
```

### Variabili ambiente attualmente lette dal codice

Per la versione attuale del progetto, i nomi che il loader riconosce davvero sono:

```env
MODE=paper
EXCHANGE__API_KEY=
EXCHANGE__API_SECRET=
LIVE_TRADING__TESTNET=true
TELEGRAM__ENABLED=false
TELEGRAM__TOKEN=
TELEGRAM__CHAT_ID=
```

Nota importante: alcuni documenti interni più vecchi citano nomi più leggibili come
`BINANCE_API_KEY` e `TELEGRAM_BOT_TOKEN`, ma **oggi il codice non li usa ancora**.

## Strategie disponibili

### `ma_crossover`

Compra quando una EMA veloce supera una EMA lenta; vende sul crossover opposto.  
È la strategia più semplice da capire e il miglior punto di partenza.

### `mean_reversion`

Usa Bollinger Bands e RSI per cercare eccessi di prezzo e possibili rimbalzi.

### `ensemble`

Combina più strategie e prende una decisione solo quando abbastanza strategie concordano.

### `llm_signal`

Chiede un parere a un modello locale Ollama. È sperimentale, non deterministico e non
andrebbe usato in live senza una validazione seria.

## Cose utili da fare

### Scaricare dati storici

```bash
python scripts/download_history.py --symbol BTC/USDT --timeframe 1h --since 2024-01-01 --out data/btcusdt_1h.csv
```

### Fare un backtest da CSV

```bash
python scripts/backtest.py --csv data/btcusdt_1h.csv --strategy ma_crossover
```

### Esportare il risultato di un backtest

```bash
python scripts/backtest.py --csv data/btcusdt_1h.csv --strategy ma_crossover --export-json reports/ma.json
```

### Fare un backtest rapido usando candele Binance recenti

```bash
python scripts/backtest_run.py --symbol BTC/USDT --timeframe 1h --limit 500 --strategy ma
```

### Cercare parametri MA migliori

```bash
python scripts/optimize_ma.py --symbol BTC/USDT --timeframe 1h --limit 500
```

### Controllare che il progetto sia sano

```bash
python scripts/validate.py
```

Questo comando esegue:

- test automatici
- lint
- type-check

## File che il bot crea durante l'uso

| File | A cosa serve |
|---|---|
| `trades.db` | storico dei trade |
| `portfolio_state.json` | stato del portfolio paper tra un avvio e l'altro |
| `app.stdout.log` / `app.stderr.log` | log applicativi |
| `dashboard.stdout.log` / `dashboard.stderr.log` | log della dashboard locale |

Questi file sono locali e non vanno committati.

## Live trading: leggere prima di toccare

La modalità live esiste, ma va trattata come un interruttore rosso.

Prima di usarla dovresti almeno:

1. validare la strategia con backtest seri
2. fare almeno 30 giorni di paper trading
3. verificare che il risk manager sia attivo
4. avere deploy, log e procedure operative chiari
5. registrare una decisione umana esplicita prima dell'avvio

Le istruzioni operative complete sono in `docs/deploy.md`.

## Limiti importanti da sapere

- Il bot lavora su **un solo simbolo alla volta**
- Non fa arbitraggio multi-exchange
- Non ribilancia portafogli multi-asset
- I risultati di paper trading e backtest non garantiscono performance live
- La dashboard è locale e pensata per uso dell'operatore, non come prodotto pubblico
- La strategia LLM è interessante, ma non è ancora una base affidabile per il live

## Dove guardare se vuoi capire meglio il progetto

- `docs/setup.md` -> installazione e uso tecnico
- `docs/architecture.md` -> come sono collegati i pezzi
- `docs/deploy.md` -> deploy e gestione operativa
- `feature.md` -> specifica funzionale completa

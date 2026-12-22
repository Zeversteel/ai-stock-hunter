# AI Stock Hunter V1

Een eerste, lokaal uitvoerbare aandelen-scanner voor een kleine voorbeeldlijst met Amerikaanse en Europese tickers.

## Wat V1 doet
- Haalt maximaal twee jaar dagelijkse, aangepast koersdata en volume op via `yfinance`.
- Berekent 3- en 6-maands momentum, SMA50/SMA200-trend, relatief volume en gerealiseerde volatiliteit.
- Maakt een cross-sectionele score van 0–100 en exporteert CSV.
- Biedt een eenvoudig Streamlit-dashboard.

**Belangrijk:** V1 is alleen een technische scanner. Het bevat nog geen waardering, omzet-/winstgroei, schuldanalyse, nieuws of AI-gegenereerde bedrijfsanalyse. Scores zijn relatieve rangschikkingen en geen voorspellingen of koopadviezen.

## Installatie

Vereist Python 3.10 of nieuwer.

```bash
python -m venv .venv
```

Windows:
```bash
.venv\Scripts\activate
```

macOS/Linux:
```bash
source .venv/bin/activate
```

Installeer afhankelijkheden:
```bash
pip install -r requirements.txt
```

## Scanner starten

```bash
python scanner.py
```

Of een beperkte test:
```bash
python scanner.py --tickers MSFT NVDA ASML.AS SAP.DE
```

## Dashboard starten

```bash
streamlit run app.py
```

De CSV-bestanden komen in `output/`.

## V1 beperkingen / V2 werk
1. Vervang de voorbeeldlijst door een gevalideerd universum met historische indexlidmaatschappen.
2. Voeg point-in-time fundamentals toe (waardering, omzet/winstgroei, ROIC, schuld en kasstroom).
3. Voeg nieuws- en earningskalender toe met bronverwijzingen en publicatietijden.
4. Bouw een point-in-time backtest met transactiekosten, spreads, delistings en benchmark.
5. Voeg paper trading toe voordat echt kapitaal wordt overwogen.

Gebruik databronnen volgens hun voorwaarden; Yahoo Finance/yfinance is hier alleen bedoeld voor een prototype en niet automatisch geschikt voor commercieel hergebruik.

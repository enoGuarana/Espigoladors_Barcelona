# 🍎 Espigoladors Barcelona: food-rescue data platform (prototype)

![Python](https://img.shields.io/badge/python-3670A0?style=flat&logo=python&logoColor=ffdd54)
![Streamlit](https://img.shields.io/badge/Streamlit-FF4B4B?style=flat&logo=streamlit&logoColor=white)
![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)

Prototype built as a volunteer for **Espigoladors**, an organisation in Barcelona that fights food waste through *espigolament* (gleaning: recovering surplus food that would otherwise be thrown away).

The idea: replace paper control sheets with one tablet-friendly app that records each collection and turns the records into a management dashboard.

> **Scope:** this is a demo prototype. The CSV holds a few sample rows, and the "scan the clipboard" step returns **mocked** data: the vision-model call is not wired in yet (see *Next steps*).

## What it does

| Tab | Description |
|---|---|
| 📝 Manual entry | Register a collection: school, food type, weight (kg) and date. Saved to `dados_espigoladors.csv`. |
| 📸 Scan clipboard | Upload a photo of the handwritten control sheet. The extraction is currently simulated to show the intended flow. |
| 📊 Dashboard | Total kg rescued, average per collection, number of records, waste per school, trend over time and the raw table. |

## Run locally

```bash
git clone https://github.com/enoGuarana/Espigoladors_Barcelona
cd Espigoladors_Barcelona
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```

## Stack

Python · Streamlit · Pandas · Plotly

## Next steps

- Replace the mocked extraction with a real vision-model call and a human confirmation step.
- Move storage from a local CSV to a database.
- Replace the hard-coded "+15% vs last week" indicator with a computed value.

## License

MIT

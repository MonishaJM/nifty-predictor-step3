# NIFTY 50 Stock Market Predictor

A full-stack machine learning web application that forecasts next-trading-day NIFTY 50 closing prices and market direction using historical NSE daily OHLCV records and market holiday calendars.

**University:** BMS College of Engineering (BMSCE) — 2026  
**Team:** Monish Gowda (Team Leader), Mohammed Afnan, Mohammed Ashiq, Monisha MJ, Mythri M  
**Industry Mentor:** Bhargav

---

## Project Structure

```text
nifty-predictor/
├── frontend/
│   ├── index.html          # Landing page
│   ├── dashboard.html      # Next-day forecast & analytics view
│   ├── history.html        # Historical NIFTY 50 trends view
│   ├── css/style.css       # Application styling
│   └── js/
│       ├── landing.js      # Landing page interactions
│       └── app.js          # Dashboard API calls & chart rendering
├── backend/
│   ├── main.py             # API entry point
│   ├── services.py         # Data preprocessing, holiday logic & inference
│   ├── train.py            # Chronological model training & evaluation script
│   ├── requirements.txt    # Python dependencies
│   ├── data/
│   │   ├── history.csv     # Historical NIFTY 50 daily OHLCV dataset
│   │   ├── holidays.json   # NSE non-trading holiday calendar
│   │   ├── summary.json    # Cached market summary & model metrics
│   │   └── nifty_model.joblib # Serialized Scikit-Learn regression model
│   └── tests/
│       └── test_services.py # Automated unit tests
├── .gitignore
└── README.md
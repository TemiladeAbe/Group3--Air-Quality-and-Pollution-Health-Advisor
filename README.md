# Group3-Air Quality & Pollution Health Advisor
Collaborative python project by our group

# Air Quality & Pollution Health Advisor

A Python desktop app (Tkinter) that shows air quality for any location and explains in plain language what it means for your health.

## Features
- Enter a location and see current and forecast air quality (PM2.5, PM10, ozone, nitrogen dioxide)
- Health verdict: is it safe to go outside?
- Cleanest time of day and protective advice (mask, windows, indoor air)
- AI explanation (Gemini API) with extra care for children, the elderly and people with asthma
- Compare two locations with a chart
- Save favourite locations and past readings (JSON/CSV) and view Trends

## Tech Stack
Python, Tkinter, Requests, JSON/CSV, Date/Time, Open-Meteo Air Quality API, Gemini API

## Python Concepts Used
- **OOP:** AirQualityClient, AirReading, HealthRiskAnalyzer, GeminiAdvisor, LocationHistoryStore
- **File handling:** saving favourites and readings in JSON/CSV
- **Exception handling:** invalid locations, missing data, network and API errors
- **Regex:** validating coordinates, location, numeric values and dates

## Project Structure
```
Group3-Python-Project/
├── app.py          # main app
├── modules/        # logic (analyzer, advisor, compare, storage)
├── components/     # Tkinter UI tabs
├── utils/          # helpers and validators
└── tests/          # unit tests
```

## Setup
1. Clone the repo:
   `git clone <repo-url>`
2. Install requirements:
   `pip install requests`
3. Set your Gemini API key (see the code for the variable name).
4. Run the app:
   `python app.py`

## Run Tests
`python -m unittest`  (or `pytest`, whichever your tests use)

## Team
Group 3, split into five pairs:
- Pair 1: data and input
- Pair 2: readings and display
- Pair 3: health analysis
- Pair 4: AI explanation and Compare tab
- Pair 5: saving history and Trends tab

Add the member names here.
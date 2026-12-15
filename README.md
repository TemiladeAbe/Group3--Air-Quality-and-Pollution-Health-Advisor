🌍 Air Quality & Pollution Health Advisor

A Python Desktop Application for Air Quality Monitoring and Health Awareness

📌 About the Project

The Air Quality & Pollution Health Advisor is a collaborative Python project developed by Group 3 as part of the Python Advanced Class.

The application provides users with air quality information for different locations and explains what the readings mean for their health. It is designed to promote environmental awareness by helping users understand pollution levels, assess potential health risks, and make informed decisions about their outdoor activities.

Built with Python and Tkinter, the application combines air quality data, health risk analysis, and AI-powered explanations in a user-friendly desktop interface.

✨ Key Features

- Air Quality Monitoring: Enter a location to view current and forecast air quality readings, including PM2.5, PM10, ozone, and nitrogen dioxide.
- Health Risk Assessment: Provides health verdicts to help users understand whether outdoor conditions may be suitable.
- Protective Recommendations: Offers advice on protective measures, including mask use, ventilation, and indoor air quality.
- AI-Powered Explanations: Uses the Gemini API to provide easy-to-understand explanations of air quality readings, with additional consideration for children, older adults, and people with asthma.
- Location Comparison: Allows users to compare air quality between two locations using charts.
- History and Favourites: Saves favourite locations and previous readings using JSON/CSV file storage.
- Trends Analysis: Allows users to review historical air quality readings and observe trends.

🛠️ Technology Stack

The project uses the following technologies and tools:

- Python: Core programming language.
- Tkinter: Desktop graphical user interface.
- Requests: API communication and data retrieval.
- JSON/CSV: Data storage and file handling.
- Open-Meteo Air Quality API: Air quality data source.
- Gemini API: AI-powered explanations and recommendations.
- Date and Time: Date and time management.

💻 Python Concepts Applied

This project demonstrates the practical application of several Python programming concepts:

1. Object-Oriented Programming (OOP)

Classes and objects are used to organise application components and responsibilities, including:

- AirQualityClient
- AirReading
- HealthRiskAnalyzer
- GeminiAdvisor
- LocationHistoryStore

2. File Handling

JSON and CSV are used to save favourite locations, previous readings, and historical information.

3. Exception Handling

The application handles potential errors such as invalid locations, missing data, network problems, and API errors.

4. Regular Expressions (Regex)

Regex is used for validating coordinates, locations, numerical values, and dates.

📁 Project Structure

Group3-Python-Project/
│
├── app.py
├── modules/
│   ├── analyzer
│   ├── advisor
│   ├── compare
│   └── storage
│
├── components/
│   └── Tkinter UI tabs
│
├── utils/
│   └── Helpers and validators
│
└── tests/
    └── Unit tests

⚙️ Installation and Setup

Follow these steps to set up the project locally.

1. Clone the repository

git clone <repository-url>

2. Navigate to the project directory

cd Group3-Python-Project

3. Install the required dependency

pip install requests

4. Configure the Gemini API key

Set up your Gemini API key using the variable specified in the application code. Keep your API key private and do not upload it to GitHub.

5. Run the application

python app.py

🧪 Running Tests

To run the project's unit tests, use:

python -m unittest

👥 Project Team

This project was developed collaboratively by Group 3, organised into five pairs with the following responsibilities:

- Pair 1: Data and Input
- Pair 2: Readings and Display
- Pair 3: Health Analysis
- Pair 4: AI Explanation and Compare Tab
- Pair 5: Saving History and Trends Tab

Team Members

Aderonke
Richard
Samuel
Divine
Oma

🎯 Project Objective

The main objective of this project is to demonstrate the practical application of advanced Python programming concepts in developing a desktop application that provides accessible air quality information and health-related guidance.

---

Developed by Group 3 | Python Advanced Class
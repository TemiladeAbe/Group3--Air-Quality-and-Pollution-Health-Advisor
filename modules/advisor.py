import os
from dotenv import load_dotenv
load_dotenv()
import requests
from modules.air_quality import AirQualityError 
class AdvisorError(AirQualityError):
    """Raised when the AI explanation cannot be produced"""

GEMINI_URL =(
    "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
)    

class GeminiAdvisor:
    def __init__(self, api_key=None, model="gemini-flash-lite-latest", timeout=60):
        #Argument wins: otherwise read the environment variable.
        self.api_key= (api_key or os.environ.get("GEMINI_API_KEY", "")).strip()
        self.model = model
        self.timeout = timeout

    @property
    def available(self):
        """True when a key is set, so the UI can decide whether to try the AI."""
        return bool(self.api_key)

    
    #------------------------------------------------------------- prompt
    def build_prompt(self, reading, group, verdict_text, cleanest_text):
        def show(value, unit=" µg/m³"):
            return "not available" if value is None else f"{value}{unit}"
        return(
            f"You are an air quality health assistant, Explain the reading below "
            f"for this group: {group}.\n\n"
            f"Location: {reading.location}\n"
            f"Time: {reading.timestamp}\n"
            f"US AQI: {show(reading.aqi, '')}\n"
            f"PM2.5: {show(reading.pm2_5)}\n"
            f"PM10: {show(reading.pm10)}\n"
            f"Ozone: {show(reading.ozone)}\n"
            f"NO2: {show(reading.no2)}\n"
            f"Rule-based verdict for {group}: {verdict_text}\n"
            f"Cleanest time today: {cleanest_text}\n\n"
            "Write in plain, friendly language, under about 220 words, in four "
            "short sections with these headings:\n"
            "1. What the numbers mean\n"
            "2. Is it safe outside?\n"
            "3. Best time to go out\n"
            "4. What to do\n\n"
            "Rules: do not guess or invent any value marked 'not available'. "
            "Do not give medical diagnoses. Suggest seeing a doctor only if "
            "symptoms appear."
        )   
    
    #--------------------------------------------------------------- request
    def explain(self, reading, group, verdict_text, cleanest_text):
        """Return the AI explanation text, or raise AdvisorError."""
        if not self.available:
            raise AdvisorError("No Gemini API key set. Showing the built-in explanation.")
        
        url = GEMINI_URL.format(model=self.model)
        headers = {"x-goog-api-key": self.api_key, "Content-Type": "application/json"}
        body = {
            "contents": [
                {"parts": [{"text": self.build_prompt(reading, group, verdict_text, cleanest_text)}]}
            ]
        }    
        try:
            response = requests.post(url, headers=headers, json=body, timeout=self.timeout)
        except requests.Timeout as exc: # must come before RequestException 
            raise AdvisorError("The AI took too long to answer.") from exc
        except requests.RequestException as exc:
            raise AdvisorError("Could not reach the AI service.") from exc
        
        status = response.status_code
        if status in (400, 401, 403):
            raise AdvisorError("The Gemini API key was rejected. Check that it is valid.")
        if status == 429:
            raise AdvisorError("Too many AI requests right now. Try again in a minute.")
        if status != 200:
            raise AdvisorError(f"The AI service returned an error (status {status}).")
        try:
            data = response.json()
        except ValueError as exc:
            raise AdvisorError("The AI reply was not valid JSON.") from exc
        try:
            text = data["candidates"][0]["content"]["parts"][0]["text"]
        except (KeyError, IndexError, TypeError) as exc:
            # Blocked or empty answers have no candidates / parts.
            raise AdvisorError("The AI gave no answer (it may have been blocked).") from exc
        text = text.strip()
        if not text:
            raise AdvisorError("The AI gave an empty answer.")
        return text           
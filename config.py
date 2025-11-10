"""
Configuration file for Resume Matching System
Store all constants and credentials here
"""

import google.generativeai as genai

# MongoDB Configuration
MONGO_URI = "mongodb+srv://rukeshsahayarajan_db_user:Rukesh1405@test.slusmul.mongodb.net/?retryWrites=true&w=majority&appName=test"
DATABASE_NAME = "resume_match_db"

# Collections
COLLECTION_JD = "job_descriptions"
COLLECTION_RESUMES = "resumes"
COLLECTION_RESULTS = "evaluation_results"
COLLECTION_RUBRICS = "rubrics_config"

# Gemini AI Configuration
GEMINI_API_KEY = "AIzaSyAZpRUX3vcqj9gH1Egsdqfnhnmth50rK4I"

# Function to get working model
def get_working_model():
    """Find and return a working Gemini model"""
    genai.configure(api_key=GEMINI_API_KEY)

    # Try models in order of preference
    models_to_try = [
        "gemini-1.5-flash",
        "gemini-1.5-pro",
        "gemini-pro",
        "models/gemini-1.5-flash",
        "models/gemini-1.5-pro",
        "models/gemini-pro",
        "models/gemini-2.5-flash-preview-09-2025",
    ]

    # Get available models
    available = []
    try:
        for m in genai.list_models():
            if 'generateContent' in m.supported_generation_methods:
                available.append(m.name)
    except:
        pass

    # Try to find working model
    for model_name in models_to_try:
        try:
            # Check if model exists in available list
            if any(model_name in avail for avail in available):
                return model_name
        except:
            continue

    # If nothing found, return first available
    if available:
        return available[0].replace('models/', '')

    # Fallback
    return "gemini-pro"

GEMINI_MODEL = get_working_model()

# Supported File Formats
SUPPORTED_EXTENSIONS = ['pdf', 'docx', 'doc', 'png', 'jpg', 'jpeg', 'bmp']

# Default Rubrics Weights (Base template - AI will adjust)
DEFAULT_RUBRICS_WEIGHTS = {
    "skills": 40,
    "experience": 25,
    "education": 10,
    "projects": 10,
    "certifications": 5,
    "profile_quality": 3,  # LinkedIn/GitHub
    "role_and_tools": 7
}

# Scoring Parameters
MAX_SCORE = 100
MIN_SCORE = 0

# Rate Limiting
REQUESTS_PER_MINUTE = 2  # Free tier limit
DELAY_BETWEEN_REQUESTS = 35  # seconds (60/2 + buffer)
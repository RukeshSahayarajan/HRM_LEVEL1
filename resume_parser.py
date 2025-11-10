"""
Resume Parser Module
Parses resumes and extracts structured information using Gemini AI
"""

import json
import time
import google.generativeai as genai
from config import GEMINI_API_KEY, GEMINI_MODEL, DELAY_BETWEEN_REQUESTS

# Initialize Gemini
genai.configure(api_key=GEMINI_API_KEY)

# Global variable to track last API call time
_last_api_call_time = 0

def _wait_for_rate_limit():
    """Wait if needed to respect rate limits"""
    global _last_api_call_time
    current_time = time.time()
    time_since_last_call = current_time - _last_api_call_time

    if time_since_last_call < DELAY_BETWEEN_REQUESTS:
        wait_time = DELAY_BETWEEN_REQUESTS - time_since_last_call
        print(f"⏳ Rate limit protection: Waiting {wait_time:.1f} seconds...")
        time.sleep(wait_time)

    _last_api_call_time = time.time()

def parse_resume(text):
    """
    Parse Resume using Gemini AI

    Args:
        text: Raw text extracted from resume

    Returns:
        dict: Parsed resume data with structured information
    """
    try:
        # Wait for rate limit before making API call
        _wait_for_rate_limit()

        model = genai.GenerativeModel(GEMINI_MODEL)

        prompt = f"""You are an expert resume parser. Extract ALL information comprehensively and return ONLY valid JSON (no markdown, no code blocks):

{{
    "name": "Full name of candidate",
    
    "contact_details": {{
        "email": "Email address",
        "phone": "Phone number with country code if present",
        "linkedin": "LinkedIn profile URL if found",
        "github": "GitHub profile URL if found",
        "portfolio": "Portfolio/website URL if found",
        "location": "City, State/Country"
    }},
    
    "skills": {{
        "technical_skills": ["ALL programming languages, frameworks, technologies found ANYWHERE"],
        "tools": ["ALL tools, software, platforms mentioned"],
        "soft_skills": ["Communication, leadership, teamwork, etc."],
        "all_skills_combined": ["Flat list of ALL skills for easy matching"]
    }},
    
    "experience": {{
        "total_experience": "Calculate total years and months from ALL jobs (e.g., '3 years 6 months', '6 months', 'Fresher')",
        "companies": [
            {{
                "company": "Company name",
                "location": "Company location",
                "role": "Job title/position",
                "duration": "Start date - End date (e.g., 'Jan 2022 - Present')",
                "duration_months": <number of months worked here>,
                "responsibilities": ["Key responsibilities and achievements"],
                "skills_used": ["Technologies/tools used in this role"]
            }}
        ]
    }},
    
    "education": [
        {{
            "college": "Institution/University name",
            "degree": "Degree name (PhD/Masters/Bachelors/Diploma)",
            "specialization": "Field of study (e.g., 'Computer Science')",
            "score": "CGPA/GPA/Percentage with scale (e.g., '8.5/10' or '85%')",
            "year_of_passing": "Graduation year",
            "location": "College location if mentioned"
        }}
    ],"
    
    "projects": [
        {{
            "name": "Project title",
            "duration": "Project timeline (e.g., '01/2023 - 03/2023')",
            "description": "Clear 2-3 line summary",
            "technologies": ["Technologies, frameworks, tools used"],
            "highlights": ["Key achievements or features"],
            "domain": "Project domain (e.g., 'E-commerce', 'Healthcare', 'Finance')"
        }}
    ],
    
    "certifications": [
        {{
            "name": "Certification name",
            "issuer": "Issuing organization",
            "date": "Completion date if mentioned",
            "credential_id": "Credential ID if mentioned"
        }}
    ],
    
    "achievements": ["Awards, recognitions, publications, etc."],
    
    "profile_quality": {{
        "has_linkedin": true/false,
        "has_github": true/false,
        "has_portfolio": true/false,
        "profile_completeness": "Estimate 0-100 based on information richness"
    }}
}}

Resume Text:
{text}"""

        response = model.generate_content(prompt)
        response_text = response.text.strip()

        # Clean markdown formatting
        if response_text.startswith('```'):
            response_text = response_text.replace('```json', '').replace('```', '').strip()

        parsed_data = json.loads(response_text)
        print(f"✅ Resume parsed successfully")
        return parsed_data

    except json.JSONDecodeError as e:
        print(f"❌ JSON Parse Error: {e}")
        return None
    except Exception as e:
        error_msg = str(e)
        if "429" in error_msg or "quota" in error_msg.lower():
            print(f"⚠️ Rate limit hit. Waiting 60 seconds before retry...")
            time.sleep(60)
            try:
                # Retry once after waiting
                model = genai.GenerativeModel(GEMINI_MODEL)
                response = model.generate_content(prompt)
                response_text = response.text.strip()
                if response_text.startswith('```'):
                    response_text = response_text.replace('```json', '').replace('```', '').strip()
                print(f"✅ Resume parsed successfully (after retry)")
                return json.loads(response_text)
            except Exception as retry_error:
                print(f"❌ Resume parsing failed after retry: {retry_error}")
                return None
        else:
            print(f"❌ Resume Parsing Error: {e}")
            return None


def get_resume_summary(resume_data):
    """
    Generate a human-readable summary of parsed resume

    Args:
        resume_data: Parsed resume dictionary

    Returns:
        str: Summary text
    """
    summary = f"""
👤 RESUME SUMMARY
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Name: {resume_data.get('name', 'N/A')}
Email: {resume_data.get('contact_details', {}).get('email', 'N/A')}
Phone: {resume_data.get('contact_details', {}).get('phone', 'N/A')}
Location: {resume_data.get('contact_details', {}).get('location', 'N/A')}

EXPERIENCE:
  Total: {resume_data.get('experience', {}).get('total_experience', 'N/A')}
  Companies: {len(resume_data.get('experience', {}).get('companies', []))}

EDUCATION:
  Degrees: {len(resume_data.get('education', []))}
  Highest: {resume_data.get('education', [{}])[0].get('degree', 'N/A') if resume_data.get('education') else 'N/A'}

SKILLS:
  Technical: {len(resume_data.get('skills', {}).get('technical_skills', []))}
  Tools: {len(resume_data.get('skills', {}).get('tools', []))}

PROJECTS: {len(resume_data.get('projects', []))}
CERTIFICATIONS: {len(resume_data.get('certifications', []))}

PROFILES:
  LinkedIn: {'✓' if resume_data.get('contact_details', {}).get('linkedin') else '✗'}
  GitHub: {'✓' if resume_data.get('contact_details', {}).get('github') else '✗'}
  Portfolio: {'✓' if resume_data.get('contact_details', {}).get('portfolio') else '✗'}

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
"""
    return summary
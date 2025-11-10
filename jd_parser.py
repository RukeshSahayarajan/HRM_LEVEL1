"""
Job Description Parser Module
Parses JD and extracts structured information using Gemini AI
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


def parse_jd(text):
    """
    Parse Job Description using Gemini AI

    Args:
        text: Raw text extracted from JD

    Returns:
        dict: Parsed JD data with structured information
    """
    try:
        # Wait for rate limit before making API call
        _wait_for_rate_limit()

        model = genai.GenerativeModel(GEMINI_MODEL)

        prompt = f"""You are an expert job description analyzer. Analyze this JD carefully and extract ALL relevant information.

Return ONLY valid JSON (no markdown, no code blocks, no explanations):

{{
    "job_title": "Exact job title/position",
    "company": "Company name if mentioned",
    "department": "Department if mentioned",
    "job_type": "Full-time/Part-time/Contract/Internship",
    "location": "Job location",
    "work_mode": "Remote/Hybrid/On-site",
    "salary_range": "Salary range if mentioned",
    
    "required_skills": {{
        "technical_skills": ["List ALL technical skills, programming languages, frameworks mentioned"],
        "tools": ["List ALL tools, software, platforms mentioned"],
        "soft_skills": ["List soft skills like communication, leadership, etc."]
    }},
    
    "experience": {{
        "required_years": "Extract required years (e.g., '3-5 years', '2+ years', 'Fresher')",
        "required_roles": ["Previous role titles that are preferred/required"],
        "domain_experience": ["Specific domain/industry experience if mentioned"]
    }},
    
    "education": {{
        "required_degree": "Required degree (e.g., 'Bachelor's in CS', 'Master's', 'Any degree')",
        "preferred_degree": "Preferred degree if different from required",
        "specialization": "Specific specialization if mentioned",
        "is_mandatory": true or false based on whether education is strictly required
    }},
    
    "projects": {{
        "required": true or false,
        "description": "Type of projects experience needed",
        "domains": ["Specific project domains if mentioned"]
    }},
    
    "certifications": {{
        "required": true or false,
        "list": ["Specific certifications mentioned"],
        "is_mandatory": true or false
    }},
    
    "profile_requirements": {{
        "linkedin_required": true or false,
        "github_required": true or false,
        "portfolio_required": true or false
    }},
    
    "responsibilities": ["Key job responsibilities"],
    "benefits": ["Benefits mentioned if any"],
    "notice_period": "Required notice period if mentioned"
}}

Job Description Text:
{text}"""

        response = model.generate_content(prompt)
        response_text = response.text.strip()

        # Clean markdown formatting
        if response_text.startswith('```'):
            response_text = response_text.replace('```json', '').replace('```', '').strip()

        parsed_data = json.loads(response_text)
        return parsed_data

    except json.JSONDecodeError as e:
        print(f"JSON Parse Error: {e}")
        print(f"Response: {response_text[:500]}")
        return None
    except Exception as e:
        print(f"JD Parsing Error: {e}")
        return None


def get_jd_summary(jd_data):
    """
    Generate a human-readable summary of parsed JD

    Args:
        jd_data: Parsed JD dictionary

    Returns:
        str: Summary text
    """
    summary = f"""
📋 JOB DESCRIPTION SUMMARY
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Position: {jd_data.get('job_title', 'N/A')}
Company: {jd_data.get('company', 'N/A')}
Location: {jd_data.get('location', 'N/A')} | {jd_data.get('work_mode', 'N/A')}

EXPERIENCE REQUIRED:
  Years: {jd_data.get('experience', {}).get('required_years', 'N/A')}
  Roles: {', '.join(jd_data.get('experience', {}).get('required_roles', ['N/A']))}

EDUCATION:
  Required: {jd_data.get('education', {}).get('required_degree', 'N/A')}
  Mandatory: {jd_data.get('education', {}).get('is_mandatory', 'N/A')}

SKILLS:
  Technical: {len(jd_data.get('required_skills', {}).get('technical_skills', []))} skills
  Tools: {len(jd_data.get('required_skills', {}).get('tools', []))} tools

PROJECTS: {'Required' if jd_data.get('projects', {}).get('required') else 'Not Required'}
CERTIFICATIONS: {'Required' if jd_data.get('certifications', {}).get('required') else 'Not Required'}

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
"""
    return summary
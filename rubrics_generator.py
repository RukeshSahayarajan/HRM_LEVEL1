"""
AI-Powered Rubrics Generator Module
Automatically generates rubrics configuration based on JD analysis
"""

import json
import google.generativeai as genai
from config import GEMINI_API_KEY, GEMINI_MODEL, DEFAULT_RUBRICS_WEIGHTS

# Initialize Gemini
genai.configure(api_key=GEMINI_API_KEY)
model = genai.GenerativeModel(GEMINI_MODEL)


def generate_rubrics_from_jd(jd_data):
    """
    AI-powered rubrics generation based on JD requirements

    Args:
        jd_data: Parsed JD dictionary

    Returns:
        dict: Rubrics configuration with weights and scoring criteria
    """
    try:
        # Remove MongoDB ObjectId if present
        jd_data_clean = {k: v for k, v in jd_data.items() if k != '_id'}

        # Create detailed prompt for AI
        prompt = f"""You are an expert HR analyst. Based on this job description, create a custom evaluation rubrics configuration.

BASE WEIGHTS (adjust intelligently based on JD):
- Skills: 40%
- Experience: 25%
- Education: 10%
- Projects: 10%
- Certifications: 5%
- Profile Quality (LinkedIn/GitHub): 3%
- Role & Tools: 7%

RULES FOR ADJUSTMENT:
1. If education is NOT mandatory or not mentioned → reduce education weight to 0-5% and redistribute
2. If certifications are required → increase certification weight
3. If JD is for freshers → increase education & projects weight, decrease experience weight
4. If JD requires senior role → increase experience weight significantly
5. If projects are explicitly required → increase projects weight
6. If specific tools are critical → increase role_and_tools weight
7. ALL weights MUST sum to 100%

JOB DESCRIPTION DATA:
{json.dumps(jd_data, indent=2)}

Return ONLY valid JSON (no markdown, no explanations):
{{
    "rubrics_name": "Auto-generated rubrics for [Job Title]",
    "job_title": "{jd_data.get('job_title', 'N/A')}",
    "jd_analysis": {{
        "education_importance": "high/medium/low/none",
        "experience_level": "fresher/junior/mid/senior",
        "skills_criticality": "high/medium/low",
        "certifications_required": true/false,
        "projects_importance": "high/medium/low"
    }},
    
    "weights": {{
        "skills": <number 0-100>,
        "experience": <number 0-100>,
        "education": <number 0-100>,
        "projects": <number 0-100>,
        "certifications": <number 0-100>,
        "profile_quality": <number 0-100>,
        "role_and_tools": <number 0-100>
    }},
    
    "skills_criteria": {{
        "required_skills": {json.dumps(jd_data.get('required_skills', {}).get('technical_skills', []))},
        "required_tools": {json.dumps(jd_data.get('required_skills', {}).get('tools', []))},
        "minimum_match_percentage": <number 0-100>,
        "scoring_notes": "Explanation of how skills will be scored"
    }},
    
    "experience_criteria": {{
        "required_years": "{jd_data.get('experience', {}).get('required_years', 'N/A')}",
        "required_roles": {json.dumps(jd_data.get('experience', {}).get('required_roles', []))},
        "scoring_method": "Description of experience scoring",
        "years_scoring": {{
            "perfect_match": ">=X years gets 100%",
            "partial_match": "How to score less experience",
            "no_experience": "0% if fresher allowed, else 0-20%"
        }}
    }},
    
    "education_criteria": {{
        "is_mandatory": {json.dumps(jd_data.get('education', {}).get('is_mandatory', False))},
        "required_degree": "{jd_data.get('education', {}).get('required_degree', 'N/A')}",
        "scoring": {{
            "phd": <score 0-100>,
            "masters": <score 0-100>,
            "bachelors": <score 0-100>,
            "diploma": <score 0-100>,
            "other": <score 0-100>
        }},
        "scoring_notes": "Explanation"
    }},
    
    "projects_criteria": {{
        "required": {json.dumps(jd_data.get('projects', {}).get('required', False))},
        "expected_domains": {json.dumps(jd_data.get('projects', {}).get('domains', []))},
        "scoring_method": "How projects will be evaluated",
        "minimum_projects": <number>,
        "scoring_notes": "1-2 projects: X%, 3-4: Y%, 5+: 100%"
    }},
    
    "certifications_criteria": {{
        "required": {json.dumps(jd_data.get('certifications', {}).get('required', False))},
        "preferred_certifications": {json.dumps(jd_data.get('certifications', {}).get('list', []))},
        "scoring_method": "Each relevant cert: X points, max 100%"
    }},
    
    "profile_criteria": {{
        "linkedin_required": {json.dumps(jd_data.get('profile_requirements', {}).get('linkedin_required', False))},
        "github_required": {json.dumps(jd_data.get('profile_requirements', {}).get('github_required', False))},
        "portfolio_required": {json.dumps(jd_data.get('profile_requirements', {}).get('portfolio_required', False))},
        "scoring_method": "LinkedIn: X%, GitHub: Y%, Portfolio: Z%"
    }},
    
    "role_and_tools_criteria": {{
        "required_roles": {json.dumps(jd_data.get('experience', {}).get('required_roles', []))},
        "required_tools": {json.dumps(jd_data.get('required_skills', {}).get('tools', []))},
        "scoring_method": "Role match: 50%, Tools match: 50%"
    }},
    
    "reasoning": "Brief explanation of why weights were adjusted this way"
}}

IMPORTANT: 
- Weights MUST sum to exactly 100
- Be intelligent: if education not important in JD, give it 0-3%
- Adjust based on job level (fresher vs senior)
"""

        response = model.generate_content(prompt)
        response_text = response.text.strip()

        # Clean markdown
        if response_text.startswith('```'):
            response_text = response_text.replace('```json', '').replace('```', '').strip()

        rubrics = json.loads(response_text)

        # Validate weights sum to 100
        total_weight = sum(rubrics['weights'].values())
        if abs(total_weight - 100) > 0.1:  # Allow small floating point errors
            print(f"⚠️ Warning: Weights sum to {total_weight}%, normalizing to 100%")
            rubrics['weights'] = normalize_weights(rubrics['weights'])

        return rubrics

    except json.JSONDecodeError as e:
        print(f"JSON Parse Error in rubrics generation: {e}")
        print(f"Response: {response_text[:500]}")
        return create_fallback_rubrics(jd_data)
    except Exception as e:
        print(f"Rubrics Generation Error: {e}")
        return create_fallback_rubrics(jd_data)


def normalize_weights(weights):
    """
    Normalize weights to sum to 100

    Args:
        weights: Dictionary of weights

    Returns:
        dict: Normalized weights
    """
    total = sum(weights.values())
    if total == 0:
        return DEFAULT_RUBRICS_WEIGHTS.copy()

    normalized = {}
    for key, value in weights.items():
        normalized[key] = round((value / total) * 100, 2)

    # Adjust for rounding errors
    diff = 100 - sum(normalized.values())
    if diff != 0:
        max_key = max(normalized, key=normalized.get)
        normalized[max_key] += diff

    return normalized


def create_fallback_rubrics(jd_data):
    """
    Create fallback rubrics if AI generation fails

    Args:
        jd_data: Parsed JD dictionary

    Returns:
        dict: Basic rubrics configuration
    """
    return {
        "rubrics_name": f"Fallback rubrics for {jd_data.get('job_title', 'Unknown')}",
        "job_title": jd_data.get('job_title', 'Unknown'),
        "jd_analysis": {
            "education_importance": "medium",
            "experience_level": "mid",
            "skills_criticality": "high",
            "certifications_required": False,
            "projects_importance": "medium"
        },
        "weights": DEFAULT_RUBRICS_WEIGHTS.copy(),
        "skills_criteria": {
            "required_skills": jd_data.get('required_skills', {}).get('technical_skills', []),
            "required_tools": jd_data.get('required_skills', {}).get('tools', []),
            "minimum_match_percentage": 60,
            "scoring_notes": "Match percentage based scoring"
        },
        "experience_criteria": {
            "required_years": jd_data.get('experience', {}).get('required_years', 'N/A'),
            "required_roles": jd_data.get('experience', {}).get('required_roles', []),
            "scoring_method": "Linear scoring based on years",
            "years_scoring": {
                "perfect_match": "Meets or exceeds required years",
                "partial_match": "Proportional scoring",
                "no_experience": "20% minimum"
            }
        },
        "education_criteria": {
            "is_mandatory": jd_data.get('education', {}).get('is_mandatory', False),
            "required_degree": jd_data.get('education', {}).get('required_degree', 'Bachelor'),
            "scoring": {
                "phd": 100,
                "masters": 90,
                "bachelors": 80,
                "diploma": 60,
                "other": 40
            },
            "scoring_notes": "Standard education scoring"
        },
        "projects_criteria": {
            "required": jd_data.get('projects', {}).get('required', False),
            "expected_domains": jd_data.get('projects', {}).get('domains', []),
            "scoring_method": "Count based",
            "minimum_projects": 2,
            "scoring_notes": "20% per project, max 100%"
        },
        "certifications_criteria": {
            "required": jd_data.get('certifications', {}).get('required', False),
            "preferred_certifications": jd_data.get('certifications', {}).get('list', []),
            "scoring_method": "25% per relevant certification"
        },
        "profile_criteria": {
            "linkedin_required": jd_data.get('profile_requirements', {}).get('linkedin_required', False),
            "github_required": jd_data.get('profile_requirements', {}).get('github_required', False),
            "portfolio_required": jd_data.get('profile_requirements', {}).get('portfolio_required', False),
            "scoring_method": "LinkedIn: 40%, GitHub: 40%, Portfolio: 20%"
        },
        "role_and_tools_criteria": {
            "required_roles": jd_data.get('experience', {}).get('required_roles', []),
            "required_tools": jd_data.get('required_skills', {}).get('tools', []),
            "scoring_method": "Role match: 50%, Tools match: 50%"
        },
        "reasoning": "Fallback rubrics with balanced default weights"
    }


def validate_rubrics(rubrics):
    """
    Validate rubrics configuration

    Args:
        rubrics: Rubrics dictionary

    Returns:
        tuple: (is_valid, error_message)
    """
    try:
        # Check weights exist
        if 'weights' not in rubrics:
            return False, "Missing 'weights' key"

        # Check all required weight keys
        required_keys = ['skills', 'experience', 'education', 'projects',
                        'certifications', 'profile_quality', 'role_and_tools']

        for key in required_keys:
            if key not in rubrics['weights']:
                return False, f"Missing weight key: {key}"

        # Check weights sum to 100
        total = sum(rubrics['weights'].values())
        if abs(total - 100) > 0.1:
            return False, f"Weights sum to {total}%, must be 100%"

        # Check weights are non-negative
        for key, value in rubrics['weights'].items():
            if value < 0:
                return False, f"Negative weight for {key}: {value}"

        return True, "Valid"

    except Exception as e:
        return False, str(e)


def format_rubrics_for_display(rubrics):
    """
    Format rubrics for human-readable display

    Args:
        rubrics: Rubrics dictionary

    Returns:
        str: Formatted string
    """
    weights = rubrics.get('weights', {})
    analysis = rubrics.get('jd_analysis', {})

    output = f"""
🎯 AI-GENERATED RUBRICS CONFIGURATION
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Job Title: {rubrics.get('job_title', 'N/A')}
Rubrics Name: {rubrics.get('rubrics_name', 'N/A')}

📊 JD ANALYSIS:
  Education Importance: {analysis.get('education_importance', 'N/A').upper()}
  Experience Level: {analysis.get('experience_level', 'N/A').upper()}
  Skills Criticality: {analysis.get('skills_criticality', 'N/A').upper()}
  Certifications Required: {'YES' if analysis.get('certifications_required') else 'NO'}
  Projects Importance: {analysis.get('projects_importance', 'N/A').upper()}

⚖️ EVALUATION WEIGHTS:
  Skills:              {weights.get('skills', 0)}%
  Experience:          {weights.get('experience', 0)}%
  Education:           {weights.get('education', 0)}%
  Projects:            {weights.get('projects', 0)}%
  Certifications:      {weights.get('certifications', 0)}%
  Profile Quality:     {weights.get('profile_quality', 0)}%
  Role & Tools:        {weights.get('role_and_tools', 0)}%
  ────────────────────────────
  TOTAL:               {sum(weights.values())}%

💡 AI REASONING:
{rubrics.get('reasoning', 'N/A')}

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
"""
    return output
"""
Evaluator Module
AI-powered candidate evaluation based on dynamic rubrics
"""

import re
import json
import google.generativeai as genai
from config import GEMINI_API_KEY, GEMINI_MODEL

# Initialize Gemini
genai.configure(api_key=GEMINI_API_KEY)
model = genai.GenerativeModel(GEMINI_MODEL)


def evaluate_candidate(jd_data, resume_data, rubrics_config):
    """
    Evaluate candidate using AI-powered scoring based on dynamic rubrics

    Args:
        jd_data: Parsed JD dictionary
        resume_data: Parsed resume dictionary
        rubrics_config: Rubrics configuration dictionary

    Returns:
        dict: Evaluation scores and details
    """
    scores = {}
    weights = rubrics_config.get('weights', {})

    # 1. Skills Evaluation (AI-powered)
    scores['skills'] = evaluate_skills(jd_data, resume_data, rubrics_config)

    # 2. Experience Evaluation
    scores['experience'] = evaluate_experience(jd_data, resume_data, rubrics_config)

    # 3. Education Evaluation
    scores['education'] = evaluate_education(jd_data, resume_data, rubrics_config)

    # 4. Projects Evaluation
    scores['projects'] = evaluate_projects(jd_data, resume_data, rubrics_config)

    # 5. Certifications Evaluation
    scores['certifications'] = evaluate_certifications(jd_data, resume_data, rubrics_config)

    # 6. Profile Quality Evaluation
    scores['profile_quality'] = evaluate_profile_quality(jd_data, resume_data, rubrics_config)

    # 7. Role and Tools Evaluation
    scores['role_and_tools'] = evaluate_role_and_tools(jd_data, resume_data, rubrics_config)

    # Calculate weighted overall score
    overall_score = sum(scores[key] * (weights.get(key, 0) / 100) for key in scores.keys())

    return {
        'individual_scores': scores,
        'overall_score': round(overall_score, 2),
        'weights_applied': weights,
        'breakdown': generate_score_breakdown(scores, weights)
    }


def evaluate_skills(jd_data, resume_data, rubrics_config):
    """Evaluate skills match using AI"""
    try:
        jd_skills = jd_data.get('required_skills', {}).get('technical_skills', [])
        jd_tools = jd_data.get('required_skills', {}).get('tools', [])

        resume_skills = resume_data.get('skills', {}).get('all_skills_combined', [])

        # Simple set-based matching
        all_jd_skills = set([s.lower().strip() for s in jd_skills + jd_tools])
        all_resume_skills = set([s.lower().strip() for s in resume_skills])

        if not all_jd_skills:
            return 50.0  # Default if no skills in JD

        matched_skills = all_jd_skills.intersection(all_resume_skills)
        match_percentage = (len(matched_skills) / len(all_jd_skills)) * 100

        return round(min(match_percentage, 100), 2)

    except Exception as e:
        print(f"Skills evaluation error: {e}")
        return 50.0


def evaluate_experience(jd_data, resume_data, rubrics_config):
    """Evaluate experience match"""
    try:
        criteria = rubrics_config.get('experience_criteria', {})
        jd_exp = jd_data.get('experience', {}).get('required_years', '0')
        resume_exp = resume_data.get('experience', {}).get('total_experience', '0')

        # Extract years
        jd_years = extract_years(jd_exp)
        resume_years = extract_years(resume_exp)

        if jd_years == 0:
            # Fresher position
            return 100.0 if resume_years <= 1 else 80.0

        if resume_years >= jd_years:
            return 100.0
        elif resume_years >= jd_years * 0.8:
            return 85.0
        elif resume_years >= jd_years * 0.6:
            return 70.0
        elif resume_years >= jd_years * 0.4:
            return 50.0
        else:
            return 30.0

    except Exception as e:
        print(f"Experience evaluation error: {e}")
        return 50.0


def evaluate_education(jd_data, resume_data, rubrics_config):
    """Evaluate education match"""
    try:
        criteria = rubrics_config.get('education_criteria', {})
        scoring = criteria.get('scoring', {})
        is_mandatory = criteria.get('is_mandatory', False)

        if not resume_data.get('education'):
            return 0.0 if is_mandatory else 30.0

        highest_degree = resume_data.get('education', [{}])[0].get('degree', '').lower()

        if 'phd' in highest_degree or 'doctorate' in highest_degree:
            return scoring.get('phd', 100)
        elif 'master' in highest_degree or 'mtech' in highest_degree or 'm.tech' in highest_degree:
            return scoring.get('masters', 90)
        elif 'bachelor' in highest_degree or 'btech' in highest_degree or 'b.tech' in highest_degree or 'b.e' in highest_degree:
            return scoring.get('bachelors', 80)
        elif 'diploma' in highest_degree:
            return scoring.get('diploma', 60)
        else:
            return scoring.get('other', 40)

    except Exception as e:
        print(f"Education evaluation error: {e}")
        return 50.0


def evaluate_projects(jd_data, resume_data, rubrics_config):
    """Evaluate projects"""
    try:
        criteria = rubrics_config.get('projects_criteria', {})
        projects = resume_data.get('projects', [])
        project_count = len(projects)

        min_projects = criteria.get('minimum_projects', 2)

        if project_count == 0:
            return 0.0
        elif project_count >= min_projects + 3:
            return 100.0
        elif project_count >= min_projects:
            return 80.0
        else:
            return (project_count / min_projects) * 60

    except Exception as e:
        print(f"Projects evaluation error: {e}")
        return 50.0


def evaluate_certifications(jd_data, resume_data, rubrics_config):
    """Evaluate certifications"""
    try:
        criteria = rubrics_config.get('certifications_criteria', {})
        is_required = criteria.get('required', False)

        certifications = resume_data.get('certifications', [])
        cert_count = len(certifications)

        if cert_count == 0:
            return 0.0 if is_required else 30.0
        elif cert_count >= 4:
            return 100.0
        elif cert_count >= 2:
            return 75.0
        else:
            return 50.0

    except Exception as e:
        print(f"Certifications evaluation error: {e}")
        return 50.0


def evaluate_profile_quality(jd_data, resume_data, rubrics_config):
    """Evaluate LinkedIn/GitHub/Portfolio presence"""
    try:
        criteria = rubrics_config.get('profile_criteria', {})
        profile_quality = resume_data.get('profile_quality', {})

        score = 0

        if profile_quality.get('has_linkedin'):
            score += 40
        if profile_quality.get('has_github'):
            score += 40
        if profile_quality.get('has_portfolio'):
            score += 20

        return min(score, 100.0)

    except Exception as e:
        print(f"Profile quality evaluation error: {e}")
        return 50.0


def evaluate_role_and_tools(jd_data, resume_data, rubrics_config):
    """Evaluate role match and tools proficiency"""
    try:
        criteria = rubrics_config.get('role_and_tools_criteria', {})

        # Role match
        jd_roles = set([r.lower() for r in criteria.get('required_roles', [])])
        resume_roles = set([c.get('role', '').lower() for c in resume_data.get('experience', {}).get('companies', [])])

        role_score = 0
        if jd_roles:
            matched_roles = len(jd_roles.intersection(resume_roles))
            role_score = (matched_roles / len(jd_roles)) * 50
        else:
            role_score = 50

        # Tools match
        jd_tools = set([t.lower() for t in criteria.get('required_tools', [])])
        resume_tools = set([t.lower() for t in resume_data.get('skills', {}).get('tools', [])])

        tools_score = 0
        if jd_tools:
            matched_tools = len(jd_tools.intersection(resume_tools))
            tools_score = (matched_tools / len(jd_tools)) * 50
        else:
            tools_score = 50

        return round(min(role_score + tools_score, 100), 2)

    except Exception as e:
        print(f"Role and tools evaluation error: {e}")
        return 50.0


def extract_years(exp_string):
    """Extract years from experience string"""
    try:
        years_match = re.findall(r'(\d+)\s*(?:year|yr)', str(exp_string).lower())
        months_match = re.findall(r'(\d+)\s*(?:month|mon)', str(exp_string).lower())

        years = int(years_match[0]) if years_match else 0
        months = int(months_match[0]) if months_match else 0

        total_years = years + (months / 12)
        return total_years

    except:
        # Try to extract just the first number
        numbers = re.findall(r'\d+', str(exp_string))
        return int(numbers[0]) if numbers else 0


def generate_score_breakdown(scores, weights):
    """Generate detailed score breakdown"""
    breakdown = []

    for category, score in scores.items():
        weight = weights.get(category, 0)
        weighted_contribution = (score * weight) / 100

        breakdown.append({
            'category': category.replace('_', ' ').title(),
            'score': round(score, 2),
            'weight': weight,
            'contribution': round(weighted_contribution, 2)
        })

    return breakdown


def rank_candidates(evaluation_results):
    """
    Rank candidates based on overall scores

    Args:
        evaluation_results: List of evaluation result dictionaries

    Returns:
        list: Sorted list with ranks assigned
    """
    # Sort by overall score (descending)
    sorted_results = sorted(
        evaluation_results,
        key=lambda x: x['overall_score'],
        reverse=True
    )

    # Assign ranks
    for rank, result in enumerate(sorted_results, 1):
        result['rank'] = rank

    return sorted_results
"""
Main Streamlit Application
AI-Powered Resume Matching System with Dynamic Rubrics
"""

import streamlit as st
import os
import json
from datetime import datetime

# Import custom modules
from modules.text_extractor import extract_text_from_file, get_files_from_folder
from modules.jd_parser import parse_jd, get_jd_summary
from modules.resume_parser import parse_resume, get_resume_summary
from modules.rubrics_generator import (
    generate_rubrics_from_jd,
    validate_rubrics,
    format_rubrics_for_display,
    normalize_weights
)
from modules.evaluator import evaluate_candidate, rank_candidates
from modules.db_manager import DatabaseManager

# Page Configuration
st.set_page_config(
    page_title="AI Resume Matcher",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Initialize Database Manager
@st.cache_resource
def get_db_manager():
    return DatabaseManager()

db = get_db_manager()


# ============== Custom CSS ==============
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        font-weight: bold;
        color: #1f77b4;
        text-align: center;
        margin-bottom: 2rem;
    }
    .success-box {
        padding: 1rem;
        border-radius: 0.5rem;
        background-color: #d4edda;
        border: 1px solid #c3e6cb;
        color: #155724;
    }
    .info-box {
        padding: 1rem;
        border-radius: 0.5rem;
        background-color: #d1ecf1;
        border: 1px solid #bee5eb;
        color: #0c5460;
    }
    .warning-box {
        padding: 1rem;
        border-radius: 0.5rem;
        background-color: #fff3cd;
        border: 1px solid #ffeaa7;
        color: #856404;
    }
</style>
""", unsafe_allow_html=True)


# ============== Helper Functions ==============

def save_to_session(key, value):
    """Save data to session state"""
    st.session_state[key] = value


def get_from_session(key, default=None):
    """Get data from session state"""
    return st.session_state.get(key, default)


# ============== Main App ==============

def main():
    st.markdown('<h1 class="main-header">🤖 AI-Powered Resume Matching System</h1>', unsafe_allow_html=True)
    st.markdown("**Powered by Google Gemini AI | Dynamic Rubrics Generation**")
    st.markdown("---")

    # Sidebar
    with st.sidebar:
        st.header("📊 Navigation")
        page = st.radio(
            "Select Page:",
            ["🏠 Home", "📤 Upload JD & Resumes", "⚙️ AI Rubrics Configuration", "🎯 Evaluate Candidates", "📈 View Results"],
            label_visibility="collapsed"
        )

        st.markdown("---")
        st.subheader("📚 Existing JDs")

        all_jds = db.get_all_jds()
        if all_jds:
            for jd in all_jds:
                st.caption(f"• {jd.get('job_title', 'Unknown')} ({jd.get('jd_id')})")
        else:
            st.caption("No JDs uploaded yet")

    # Route to pages
    if page == "🏠 Home":
        show_home_page()
    elif page == "📤 Upload JD & Resumes":
        show_upload_page()
    elif page == "⚙️ AI Rubrics Configuration":
        show_rubrics_page()
    elif page == "🎯 Evaluate Candidates":
        show_evaluation_page()
    elif page == "📈 View Results":
        show_results_page()


# ============== Page: Home ==============

def show_home_page():
    st.header("🏠 Welcome to AI-Powered Resume Matching")

    col1, col2, col3 = st.columns(3)

    with col1:
        st.info("### Step 1️⃣\n**Upload JD & Resumes**\n\nUpload job description and candidate resumes (PDF/DOCX/Image)")

    with col2:
        st.success("### Step 2️⃣\n**AI Rubrics Generation**\n\nAI automatically creates custom evaluation rubrics")

    with col3:
        st.warning("### Step 3️⃣\n**Evaluate & Rank**\n\nAI evaluates candidates and ranks them")

    st.markdown("---")

    st.subheader("✨ Key Features")

    col1, col2 = st.columns(2)

    with col1:
        st.markdown("""
        **🤖 AI-Powered Features:**
        - Automatic JD parsing with Gemini AI
        - Dynamic rubrics generation based on JD requirements
        - Intelligent weight adjustment
        - Resume parsing with comprehensive extraction
        - AI-driven candidate evaluation
        """)

    with col2:
        st.markdown("""
        **📊 Evaluation Categories:**
        - Skills Match (40%)
        - Experience (25%)
        - Education (10%)
        - Projects (10%)
        - Certifications (5%)
        - Profile Quality (3%)
        - Role & Tools (7%)
        
        *Weights auto-adjusted by AI based on JD*
        """)

    st.markdown("---")

    # Statistics
    st.subheader("📊 System Statistics")

    col1, col2, col3, col4 = st.columns(4)

    total_jds = len(db.get_all_jds())
    total_resumes = db.resumes_collection.count_documents({})
    total_evaluations = db.results_collection.count_documents({})

    col1.metric("Total JDs", total_jds)
    col2.metric("Total Resumes", total_resumes)
    col3.metric("Evaluations Done", total_evaluations)
    col4.metric("Active Rubrics", db.rubrics_collection.count_documents({}))


# ============== Page: Upload ==============

def show_upload_page():
    st.header("📤 Step 1: Upload Job Description & Resumes")

    col1, col2 = st.columns([1, 1])

    # Column 1: Upload JD
    with col1:
        st.subheader("📋 Upload Job Description")
        jd_file = st.file_uploader(
            "Upload JD File (PDF/DOCX/Image)",
            type=['pdf', 'docx', 'doc', 'png', 'jpg', 'jpeg'],
            key='jd_uploader',
            help="Upload the job description file"
        )

        if jd_file:
            st.success(f"✅ File selected: {jd_file.name}")

    # Column 2: Upload Resumes
    with col2:
        st.subheader("📁 Upload Resumes")

        upload_mode = st.radio(
            "Choose upload mode:",
            ["📎 Upload Files", "📂 Folder Path"],
            horizontal=True
        )

        resume_files = []
        folder_path = None

        if upload_mode == "📎 Upload Files":
            uploaded_files = st.file_uploader(
                "Upload Resume Files",
                type=['pdf', 'docx', 'doc', 'png', 'jpg', 'jpeg'],
                accept_multiple_files=True,
                key='resume_uploader'
            )

            if uploaded_files:
                resume_files = uploaded_files
                st.success(f"✅ {len(resume_files)} file(s) selected")
        else:
            folder_path = st.text_input(
                "Enter folder path containing resumes:",
                placeholder=r"C:\Users\YourName\Documents\Resumes"
            )

            if folder_path and os.path.exists(folder_path):
                files = get_files_from_folder(folder_path)
                st.success(f"✅ Found {len(files)} file(s) in folder")
            elif folder_path:
                st.error("❌ Folder path does not exist!")

    st.markdown("---")

    # Parse Button
    if st.button("🚀 Parse & Store Data", type="primary", use_container_width=True):
        if not jd_file:
            st.error("❌ Please upload a Job Description file!")
            return

        if upload_mode == "📎 Upload Files" and not resume_files:
            st.error("❌ Please upload at least one Resume file!")
            return

        if upload_mode == "📂 Folder Path" and not folder_path:
            st.error("❌ Please enter a valid folder path!")
            return

        with st.spinner("🔄 Processing..."):
            # Step 1: Parse JD
            st.info("📋 Parsing Job Description with AI...")
            jd_text = extract_text_from_file(jd_file)

            if not jd_text:
                st.error("❌ Failed to extract text from JD file")
                return

            jd_data = parse_jd(jd_text)

            if not jd_data:
                st.error("❌ Failed to parse Job Description")
                return

            # Save JD
            jd_id = db.save_jd(jd_data, jd_file.name)
            save_to_session('current_jd_id', jd_id)
            save_to_session('current_jd_data', jd_data)

            st.success(f"✅ Job Description parsed and stored! (ID: {jd_id})")

            # Show JD summary
            with st.expander("📋 View Parsed JD"):
                st.text(get_jd_summary(jd_data))

            # Step 2: Parse Resumes
            st.info(f"📄 Parsing Resumes with AI...")

            if upload_mode == "📂 Folder Path":
                resume_file_paths = get_files_from_folder(folder_path)
            else:
                resume_file_paths = resume_files

            progress_bar = st.progress(0)
            status_text = st.empty()

            resume_count = 0
            failed_count = 0

            for idx, resume_file in enumerate(resume_file_paths):
                status_text.text(f"Processing resume {idx + 1}/{len(resume_file_paths)}...")

                resume_text = extract_text_from_file(resume_file)

                if resume_text:
                    resume_data = parse_resume(resume_text)

                    if resume_data:
                        filename = os.path.basename(resume_file) if isinstance(resume_file, str) else resume_file.name
                        db.save_resume(resume_data, jd_id, filename)
                        resume_count += 1
                    else:
                        failed_count += 1

                progress_bar.progress((idx + 1) / len(resume_file_paths))

            status_text.empty()
            progress_bar.empty()

            if resume_count > 0:
                st.success(f"✅ Successfully parsed and stored {resume_count} resume(s)!")
                if failed_count > 0:
                    st.warning(f"⚠️ {failed_count} resume(s) failed to parse")
                st.balloons()
            else:
                st.error(f"❌ Failed to parse any resumes. {failed_count} failures.")

            # Next step prompt
            if resume_count > 0:
                st.info("🎯 **Next Step:** Go to 'AI Rubrics Configuration' to review AI-generated evaluation criteria")


# ============== Page: Rubrics ==============

def show_rubrics_page():
    st.header("⚙️ Step 2: AI-Generated Rubrics Configuration")

    # Select JD
    all_jds = db.get_all_jds()

    if not all_jds:
        st.warning("⚠️ No Job Descriptions found. Please upload a JD first.")
        return

    jd_options = {f"{jd.get('job_title', 'Unknown')} ({jd.get('jd_id')})": jd.get('jd_id') for jd in all_jds}
    selected_jd_name = st.selectbox("Select Job Description:", list(jd_options.keys()))
    selected_jd_id = jd_options[selected_jd_name]

    jd_data = db.get_jd(selected_jd_id)

    if not jd_data:
        st.error("❌ JD data not found")
        return

    st.markdown("---")

    # Check if rubrics already exist
    existing_rubrics = db.get_rubrics(selected_jd_id)

    col1, col2 = st.columns([2, 1])

    with col1:
        if existing_rubrics:
            st.info(f"ℹ️ Rubrics already exist for this JD (created on {existing_rubrics.get('timestamp', 'N/A')})")

        if st.button("🤖 Generate AI Rubrics", type="primary", use_container_width=True):
            with st.spinner("🧠 AI is analyzing JD and generating custom rubrics..."):
                rubrics = generate_rubrics_from_jd(jd_data)

                if rubrics:
                    # Save to database
                    db.save_rubrics(selected_jd_id, rubrics)
                    save_to_session(f'rubrics_{selected_jd_id}', rubrics)

                    st.success("✅ AI rubrics generated successfully!")
                    st.balloons()
                else:
                    st.error("❌ Failed to generate rubrics")
                    return

    with col2:
        if existing_rubrics or get_from_session(f'rubrics_{selected_jd_id}'):
            st.success("✅ Rubrics Ready")

    st.markdown("---")

    # Display and Edit Rubrics
    rubrics = existing_rubrics or get_from_session(f'rubrics_{selected_jd_id}')

    if rubrics:
        st.subheader("📊 Generated Rubrics Configuration")

        # Display formatted rubrics
        st.text(format_rubrics_for_display(rubrics))

        st.markdown("---")

        # Editable Rubrics
        st.subheader("✏️ Edit Rubrics (Optional)")

        st.warning("⚠️ Modify weights carefully. All weights must sum to 100%")

        col1, col2 = st.columns(2)

        weights = rubrics.get('weights', {})

        with col1:
            skills_weight = st.slider("Skills Weight (%)", 0, 100, int(weights.get('skills', 40)))
            experience_weight = st.slider("Experience Weight (%)", 0, 100, int(weights.get('experience', 25)))
            education_weight = st.slider("Education Weight (%)", 0, 100, int(weights.get('education', 10)))
            projects_weight = st.slider("Projects Weight (%)", 0, 100, int(weights.get('projects', 10)))

        with col2:
            certifications_weight = st.slider("Certifications Weight (%)", 0, 100, int(weights.get('certifications', 5)))
            profile_weight = st.slider("Profile Quality Weight (%)", 0, 100, int(weights.get('profile_quality', 3)))
            role_tools_weight = st.slider("Role & Tools Weight (%)", 0, 100, int(weights.get('role_and_tools', 7)))

        new_weights = {
            'skills': skills_weight,
            'experience': experience_weight,
            'education': education_weight,
            'projects': projects_weight,
            'certifications': certifications_weight,
            'profile_quality': profile_weight,
            'role_and_tools': role_tools_weight
        }

        total_weight = sum(new_weights.values())

        if total_weight != 100:
            st.error(f"⚠️ Total weight is {total_weight}%. Must equal 100%!")
        else:
            st.success(f"✅ Total weight = 100%")

        st.markdown("---")

        if total_weight == 100:
            if st.button("💾 Save Updated Rubrics", type="primary", use_container_width=True):
                rubrics['weights'] = new_weights
                db.save_rubrics(selected_jd_id, rubrics)
                st.success("✅ Rubrics updated successfully!")
                st.rerun()

        st.markdown("---")
        st.info("🎯 **Next Step:** Go to 'Evaluate Candidates' to start evaluation")


# ============== Page: Evaluation ==============

def show_evaluation_page():
    st.header("🎯 Step 3: Evaluate Candidates")

    # Select JD
    all_jds = db.get_all_jds()

    if not all_jds:
        st.warning("⚠️ No Job Descriptions found.")
        return

    jd_options = {f"{jd.get('job_title', 'Unknown')} ({jd.get('jd_id')})": jd.get('jd_id') for jd in all_jds}
    selected_jd_name = st.selectbox("Select Job Description:", list(jd_options.keys()))
    selected_jd_id = jd_options[selected_jd_name]

    jd_data = db.get_jd(selected_jd_id)
    rubrics = db.get_rubrics(selected_jd_id)

    if not rubrics:
        st.error("❌ Rubrics not configured for this JD. Please generate rubrics first.")
        return

    resume_count = db.count_resumes_for_jd(selected_jd_id)

    if resume_count == 0:
        st.warning("⚠️ No resumes found for this JD.")
        return

    st.info(f"📄 Found {resume_count} resume(s) for evaluation")

    with st.expander("⚙️ View Rubrics Being Used"):
        st.json(rubrics.get('weights', {}))

    st.markdown("---")

    if st.button("🚀 Start Evaluation", type="primary", use_container_width=True):
        with st.spinner("🔄 Evaluating candidates..."):
            # Clear previous results
            db.clear_results_for_jd(selected_jd_id)

            # Get all resumes
            resumes = db.get_resumes_for_jd(selected_jd_id)

            results = []
            progress_bar = st.progress(0)
            status_text = st.empty()

            for idx, resume in enumerate(resumes):
                status_text.text(f"Evaluating candidate {idx + 1}/{len(resumes)}...")

                # Evaluate
                evaluation = evaluate_candidate(jd_data, resume, rubrics)

                result = {
                    'jd_id': selected_jd_id,
                    'resume_id': resume.get('resume_id'),
                    'candidate_name': resume.get('name', 'Unknown'),
                    'overall_score': evaluation['overall_score'],
                    'individual_scores': evaluation['individual_scores'],
                    'weights_applied': evaluation['weights_applied'],
                    'breakdown': evaluation['breakdown']
                }

                results.append(result)
                progress_bar.progress((idx + 1) / len(resumes))

            status_text.empty()
            progress_bar.empty()

            # Rank candidates
            ranked_results = rank_candidates(results)

            # Save to database
            db.save_evaluation_results(ranked_results)

            st.success(f"✅ Evaluation completed! {len(ranked_results)} candidates ranked.")
            st.balloons()

            st.info("📈 **Next Step:** Go to 'View Results' to see detailed rankings")


# ============== Page: Results ==============

def show_results_page():
    st.header("📈 View Evaluation Results")

    # Select JD
    all_jds = db.get_all_jds()

    if not all_jds:
        st.warning("⚠️ No Job Descriptions found.")
        return

    jd_options = {f"{jd.get('job_title', 'Unknown')} ({jd.get('jd_id')})": jd.get('jd_id') for jd in all_jds}
    selected_jd_name = st.selectbox("Select Job Description:", list(jd_options.keys()))
    selected_jd_id = jd_options[selected_jd_name]

    # Get results
    results = db.get_results_for_jd(selected_jd_id)

    if not results:
        st.warning("⚠️ No evaluation results found. Please run evaluation first.")
        return

    st.success(f"📊 Showing results for {len(results)} candidates")

    st.markdown("---")

    # Statistics
    st.subheader("📊 Statistics")

    stats = db.get_jd_statistics(selected_jd_id)

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Total Resumes", stats.get('total_resumes', 0))
    col2.metric("Average Score", f"{stats.get('average_score', 0)}%")
    col3.metric("Highest Score", f"{stats.get('highest_score', 0)}%")
    col4.metric("Lowest Score", f"{stats.get('lowest_score', 0)}%")

    st.markdown("---")

    # Display Results
    st.subheader("🏆 Ranked Candidates")

    for result in results:
        rank = result.get('rank', 0)
        name = result.get('candidate_name', 'Unknown')
        score = result.get('overall_score', 0)

        # Rank indicator
        if rank == 1:
            rank_emoji = "🥇"
        elif rank == 2:
            rank_emoji = "🥈"
        elif rank == 3:
            rank_emoji = "🥉"
        else:
            rank_emoji = f"#{rank}"

        with st.expander(f"{rank_emoji} {name} - Score: {score}%"):
            col1, col2 = st.columns([2, 1])

            with col1:
                st.markdown("**Individual Scores:**")
                scores = result.get('individual_scores', {})

                for category, score_val in scores.items():
                    st.progress(score_val / 100, text=f"{category.replace('_', ' ').title()}: {score_val}%")

            with col2:
                st.markdown("**Weights Applied:**")
                weights = result.get('weights_applied', {})

                for category, weight in weights.items():
                    st.caption(f"{category}: {weight}%")

            st.markdown("---")
            st.markdown(f"**Resume ID:** {result.get('resume_id')}")
            st.markdown(f"**Timestamp:** {result.get('timestamp', 'N/A')}")


# ============== Run App ==============

if __name__ == "__main__":
    main()
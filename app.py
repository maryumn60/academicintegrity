import streamlit as st
import requests
import PyPDF2
import docx
import database as db
import os
import glob
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

# --- PAGE CONFIG ---
st.set_page_config(page_title="Academic Integrity Checker", page_icon="🎓", layout="centered")

# --- CUSTOM PASTEL CSS THEME ---
st.markdown("""
<style>
    /* Background and Text Colors */
    .stApp {
        background-color: #FDF1D9; /* Cream Background */
        color: #8B6D53; /* Brown Text */
    }
    
    /* Headers */
    h1, h2, h3, h4, h5, h6 {
        color: #C48FB6 !important; /* Mauve/Purple Headers */
    }

    /* Change Label text (Username, Password, etc.) to White */
    label, .stRadio label, .stSelectbox label {
        color: white !important;
        font-weight: bold !important;
    }

    /* Change the Radio Button text to White */
    div[role="radiogroup"] label p {
        color: white !important;
        font-weight: bold !important;
    }

    /* Bubbly Buttons */
    div.stButton > button:first-child {
        background-color: #C48FB6 !important; /* Mauve Button */
        color: white !important;
        border-radius: 25px !important;
        padding: 12px 30px !important;
        font-size: 18px !important;
        font-weight: bold !important;
        border: none !important;
        transition: all 0.3s ease !important;
        width: 100%;
    }
    div.stButton > button:first-child:hover {
        background-color: #FFB6D9 !important; /* Light Pink on Hover */
        transform: scale(1.02) !important;
        box-shadow: 0px 5px 15px rgba(196, 143, 182, 0.4) !important;
    }

    /* Rounded Input Boxes */
    div[data-testid="stTextArea"] textarea, div[data-testid="stTextInput"] input {
        border-radius: 15px !important;
        border: 2px solid #C48FB6 !important;
        background-color: white !important;
        color: #8B6D53 !important;
        padding: 10px !important;
    }

    /* Bubbly Feature Boxes for Login Page */
    .feature-box {
        background-color: white;
        padding: 20px;
        border-radius: 20px;
        text-align: center;
        box-shadow: 0 4px 10px rgba(0,0,0,0.05);
        border: 2px solid #FFB6D9;
        margin-bottom: 15px;
    }
    .feature-box h4 {
        color: #C48FB6 !important;
        margin-bottom: 5px;
    }
    .feature-box p {
        color: #8B6D53;
        font-size: 14px;
    }
</style>
""", unsafe_allow_html=True)

# --- SESSION STATE ---
if "logged_in" not in st.session_state:
    st.session_state.logged_in = False
    st.session_state.username = ""
    st.session_state.role = ""

# --- LOGIN / REGISTER SCREEN ---
if not st.session_state.logged_in:
    
    # Display Logo
    try:
        st.image("logo.png", width=150)
    except:
        st.title("🎓 Academic Integrity Checker")

    # Bubbly Feature Boxes
    st.markdown("### Why use this checker?")
    col1, col2, col3 = st.columns(3)
    with col1:
        st.markdown('<div class="feature-box"><h4>🤖 AI Detection</h4><p>Spot AI-generated text instantly.</p></div>', unsafe_allow_html=True)
    with col2:
        st.markdown('<div class="feature-box"><h4>📚 Plagiarism</h4><p>Compare against academic sources.</p></div>', unsafe_allow_html=True)
    with col3:
        st.markdown('<div class="feature-box"><h4>📄 File Support</h4><p>Upload PDF, DOCX, or paste text.</p></div>', unsafe_allow_html=True)

    st.divider()

    # --- Toggle between Login and Register ---
    auth_mode = st.radio("Select an option:", ["Login", "Register"], horizontal=True, label_visibility="collapsed")

    if auth_mode == "Login":
        st.subheader("Login to your account")
        login_user = st.text_input("Username", key="login_user")
        login_pass = st.text_input("Password", type="password", key="login_pass")
        if st.button("Login"):
            role = db.authenticate_user(login_user, login_pass)
            if role:
                st.session_state.logged_in = True
                st.session_state.username = login_user
                st.session_state.role = role
                st.rerun()
            else:
                st.error("Invalid username or password")

    elif auth_mode == "Register":
        st.subheader("Create a new account")
        reg_user = st.text_input("New Username", key="reg_user")
        reg_pass = st.text_input("New Password", type="password", key="reg_pass")
        reg_role = st.selectbox("Role", ["Student", "Teacher"])
        if st.button("Create Account"):
            if len(reg_user) < 3 or len(reg_pass) < 4:
                st.warning("Username must be 3+ chars, Password 4+ chars.")
            else:
                if db.add_user(reg_user, reg_pass, reg_role):
                    st.success("Account created! Please log in.")
                else:
                    st.error("Username already exists.")

# --- MAIN APP ---
else:
    with st.sidebar:
        st.write(f"Logged in as: **{st.session_state.username}**")
        if st.button("Logout"):
            st.session_state.logged_in = False
            st.session_state.username = ""
            st.session_state.role = ""
            st.rerun()

    st.title("🎓 Academic Integrity Checker")
    st.write("Check for AI content (via API) and Plagiarism (via Local TF-IDF Algorithm).")

    uploaded_file = st.file_uploader("Upload a file (PDF or DOCX)", type=["pdf", "docx"])
    user_text = st.text_area("**OR** paste your text here:", height=200)

    final_text = ""
    if uploaded_file is not None:
        try:
            if uploaded_file.type == "application/pdf":
                reader = PyPDF2.PdfReader(uploaded_file)
                for page in reader.pages:
                    final_text += page.extract_text() + "\n"
            elif uploaded_file.type == "application/vnd.openxmlformats-officedocument.wordprocessingml.document":
                doc = docx.Document(uploaded_file)
                for para in doc.paragraphs:
                    final_text += para.text + "\n"
            st.info(f"Extracted text from {uploaded_file.name}!")
        except Exception as e:
            st.error(f"Error reading file: {e}")

    text_to_check = final_text if final_text.strip() else user_text

    if st.button("Run Integrity Check", type="primary"):
        if len(text_to_check) < 300:
            st.warning("Please provide at least 300 characters.")
        else:
            # --- 1. LOCAL PLAGIARISM CHECK (TF-IDF) ---
            plag_score = 0.0
            matched_doc = "None"
            
            doc_files = glob.glob("reference_docs/*.txt")
            if doc_files:
                docs = []
                for file in doc_files:
                    with open(file, 'r', encoding='utf-8') as f:
                        docs.append(f.read())
                
                all_texts = [text_to_check] + docs
                vectorizer = TfidfVectorizer(stop_words='english')
                tfidf_matrix = vectorizer.fit_transform(all_texts)
                
                cosine_similarities = cosine_similarity(tfidf_matrix[0:1], tfidf_matrix[1:]).flatten()
                highest_match_idx = cosine_similarities.argmax()
                plag_score = cosine_similarities[highest_match_idx] * 100
                
                if plag_score > 10:
                    matched_doc = os.path.basename(doc_files[highest_match_idx])

            # --- 2. AI DETECTION API ---
            with st.spinner("Analyzing AI Content and scanning local database..."):
                try:
                    API_KEY = st.secrets["API_KEY"]
                except:
                    API_KEY = "PASTE_YOUR_KEY_HERE" # <--- PUT KEY HERE FOR LOCAL TESTING
                    
                headers = {"Authorization": f"Bearer {API_KEY}", "Content-Type": "application/json"}
                ai_url = "https://api.gowinston.ai/v2/ai-content-detection"
                
                try:
                    ai_response = requests.post(ai_url, json={"text": text_to_check}, headers=headers)
                    
                    if ai_response.status_code == 200:
                        ai_result = ai_response.json()
                        
                        st.success("Analysis Complete!")
                        st.divider()
                        
                        # --- DISPLAY RESULTS ---
                        col1, col2 = st.columns(2)
                        with col1:
                            ai_score = ai_result.get('score', 0) * 100
                            st.metric(label="Overall AI Probability", value=f"{ai_score:.1f}%")
                        with col2:
                            st.metric(label="Local Plagiarism Score", value=f"{plag_score:.1f}%")
                            if matched_doc != "None":
                                st.caption(f"Closest match: {matched_doc}")
                        
                        st.divider()
                        st.subheader("🤖 AI Detection Breakdown")
                        for sentence in ai_result.get('sentences', []):
                            score = sentence.get('score', 0)
                            text = sentence.get('text', '')
                            if score > 0.5:
                                st.error(f"**AI Prob: {score*100:.1f}%** - {text}")
                            else:
                                st.success(f"**Human Prob: {(1-score)*100:.1f}%** - {text}")
                                
                    else:
                        st.error(f"API Error: {ai_response.status_code} - {ai_response.text}")
                except Exception as e:
                    st.error(f"An error occurred: {e}")
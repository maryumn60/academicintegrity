import streamlit as st
import requests
import PyPDF2
import docx
import database as db

st.set_page_config(page_title="Academic Integrity Checker", page_icon="🎓", layout="centered")

# --- SESSION STATE FOR LOGIN ---
if "logged_in" not in st.session_state:
    st.session_state.logged_in = False
    st.session_state.username = ""
    st.session_state.role = ""

# --- LOGIN / REGISTER SCREEN ---
if not st.session_state.logged_in:
    st.title("🔐 Welcome to Academic Integrity Checker")
    tab1, tab2 = st.tabs(["Login", "Register"])
    
    with tab1:
        st.subheader("Login")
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

    with tab2:
        st.subheader("Register")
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
            st.rerun()

    st.title("🎓 Academic Integrity Checker")
    st.write("Paste your text or upload a PDF/DOCX file to check for AI content and Plagiarism.")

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
            st.info(f"Successfully extracted text from {uploaded_file.name}!")
        except Exception as e:
            st.error(f"Error reading file: {e}")

    text_to_check = final_text if final_text.strip() else user_text

    if st.button("Run Integrity Check", type="primary"):
        if len(text_to_check) < 300:
            st.warning("Please provide at least 300 characters.")
        else:
            with st.spinner("Analyzing AI Content and Scanning for Plagiarism... Please wait (this takes a few seconds)."):
                
                API_KEY = "qdnRHEHsy1vDMtu4hwLwn70pIysRxrnz8Ewpyj7c8cc4d6bf " # <--- PUT YOUR KEY HERE
                headers = {"Authorization": f"Bearer {API_KEY}", "Content-Type": "application/json"}
                
                # 1. AI Detection API
                ai_url = "https://api.gowinston.ai/v2/ai-content-detection"
                # 2. Plagiarism API
                plag_url = "https://api.gowinston.ai/v2/plagiarism"
                
                try:
                    # Make both calls
                    ai_response = requests.post(ai_url, json={"text": text_to_check}, headers=headers)
                    plag_response = requests.post(plag_url, json={"text": text_to_check}, headers=headers)
                    
                    if ai_response.status_code == 200 and plag_response.status_code == 200:
                        ai_result = ai_response.json()
                        plag_result = plag_response.json()
                        
                        st.success("Analysis Complete!")
                        st.divider()
                        
                        # --- DISPLAY OVERALL METRICS ---
                        col1, col2 = st.columns(2)
                        with col1:
                            ai_score = ai_result.get('score', 0) * 100
                            st.metric(label="Overall AI Probability", value=f"{ai_score:.1f}%")
                        with col2:
                            plag_score = plag_result.get('score', 0) * 100
                            st.metric(label="Overall Plagiarism Score", value=f"{plag_score:.1f}%")
                        
                        st.divider()
                        
                        # --- AI BREAKDOWN ---
                        st.subheader("🤖 AI Detection Breakdown")
                        for sentence in ai_result.get('sentences', []):
                            score = sentence.get('score', 0)
                            text = sentence.get('text', '')
                            if score > 0.5:
                                st.error(f"**AI Prob: {score*100:.1f}%** - {text}")
                            else:
                                st.success(f"**Human Prob: {(1-score)*100:.1f}%** - {text}")
                        
                        st.divider()
                        
                        # --- PLAGIARISM BREAKDOWN ---
                        st.subheader("📋 Plagiarism Sources")
                        sources = plag_result.get('sources', [])
                        if len(sources) > 0:
                            st.warning(f"Found {len(sources)} potential sources.")
                            for i, source in enumerate(sources):
                                st.write(f"**Source {i+1}:** {source.get('url', 'Unknown URL')}")
                                st.write(f"Similarity: {source.get('score', 0)*100:.1f}%")
                        else:
                            st.success("No plagiarism sources found!")
                            
                    else:
                        st.error("API Error. Check your credits or text length.")
                        
                except Exception as e:
                    st.error(f"An error occurred: {e}")
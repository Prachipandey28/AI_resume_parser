# ResumeAI — AI Resume Parser

A full-stack AI-powered resume parser using **Flask** (backend) + **HTML/CSS/JS** (frontend) + **Google Gemini** (AI engine).

## Features
- 📄 Upload PDF, DOCX, or TXT resumes
- 🧠 Gemini extracts structured data (name, skills, experience, education, etc.)
- 📊 Resume score with breakdown (content, formatting, keywords, impact)
- 💡 Actionable improvement suggestions with priority levels
- 🔑 ATS keyword suggestions and optimization tips
- ✨ Beautiful dark UI with tab-based navigation

## Setup

### 1. Install dependencies
```bash
pip install -r requirements.txt
```

### 2. Get a Gemini API key
- Go to https://aistudio.google.com/app/apikey
- Create a free API key

### 3. Run the server
```bash
python app.py
```

### 4. Open in browser
```
http://localhost:5000
```

### 5. Use the app
- Paste your Gemini API key in the field
- Upload your resume (PDF, DOCX, or TXT)
- Click "Analyze Resume"
- Explore parsed data and suggestions across tabs

## Project Structure
```
resume-parser/
├── app.py              # Flask backend
├── requirements.txt    # Python dependencies
├── README.md
├── uploads/            # Temp upload folder (auto-created)
└── templates/
    └── index.html      # Frontend UI
```
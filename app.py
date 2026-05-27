import os
import json
import re
from flask import Flask, request, jsonify, render_template
from werkzeug.utils import secure_filename
from google import genai
from google.genai import types
import PyPDF2
import docx
import tempfile
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = 10 * 1024 * 1024  # 10MB max
app.config['UPLOAD_FOLDER'] = 'uploads'

ALLOWED_EXTENSIONS = {'pdf', 'docx', 'txt'}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def extract_text_from_pdf(file_path):
    text = ""
    with open(file_path, 'rb') as f:
        reader = PyPDF2.PdfReader(f)
        for page in reader.pages:
            text += page.extract_text() + "\n"
    return text

def extract_text_from_docx(file_path):
    doc = docx.Document(file_path)
    return "\n".join([para.text for para in doc.paragraphs])

def extract_text_from_txt(file_path):
    with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
        return f.read()

def extract_text(file_path, filename):
    ext = filename.rsplit('.', 1)[1].lower()
    if ext == 'pdf':
        return extract_text_from_pdf(file_path)
    elif ext == 'docx':
        return extract_text_from_docx(file_path)
    elif ext == 'txt':
        return extract_text_from_txt(file_path)
    return ""

def parse_with_gemini(resume_text, api_key=None):
    key = api_key or os.environ.get("GEMINI_API_KEY")
    client = genai.Client(api_key=key)

    parse_prompt = f"""
You are an expert resume parser. Analyze the following resume text and extract structured information.
Return ONLY a valid JSON object with the following structure (no markdown, no extra text):

{{
  "personal_info": {{
    "name": "",
    "email": "",
    "phone": "",
    "location": "",
    "linkedin": "",
    "github": "",
    "website": ""
  }},
  "summary": "",
  "skills": {{
    "technical": [],
    "soft": [],
    "languages": [],
    "tools": []
  }},
  "experience": [
    {{
      "company": "",
      "role": "",
      "duration": "",
      "location": "",
      "responsibilities": []
    }}
  ],
  "education": [
    {{
      "institution": "",
      "degree": "",
      "field": "",
      "year": "",
      "gpa": ""
    }}
  ],
  "certifications": [],
  "projects": [
    {{
      "name": "",
      "description": "",
      "technologies": []
    }}
  ],
  "achievements": []
}}

Resume Text:
{resume_text}
"""

    response = client.models.generate_content(model='gemini-1.5-flash', contents=parse_prompt)
    raw = response.text.strip()
    # Remove markdown code fences if present
    raw = re.sub(r'^```[a-z]*\n?', '', raw)
    raw = re.sub(r'\n?```$', '', raw)
    return json.loads(raw.strip())

def get_suggestions_from_gemini(parsed_data, api_key=None):
    key = api_key or os.environ.get("GEMINI_API_KEY")
    client = genai.Client(api_key=key)

    suggestions_prompt = f"""
You are a professional career coach and resume expert. Based on the parsed resume data below, provide actionable improvement suggestions.
Return ONLY a valid JSON object with this structure (no markdown, no extra text):

{{
  "overall_score": 75,
  "score_breakdown": {{
    "content": 70,
    "formatting": 80,
    "keywords": 65,
    "impact": 75
  }},
  "strengths": [
    "Clear and concise professional summary",
    "Strong technical skill set"
  ],
  "improvements": [
    {{
      "category": "Summary",
      "priority": "high",
      "suggestion": "Add quantifiable achievements to your summary",
      "example": "Results-driven engineer with 5+ years experience, reducing system latency by 40%"
    }}
  ],
  "missing_sections": [],
  "keyword_suggestions": [],
  "ats_tips": []
}}

Parsed Resume:
{json.dumps(parsed_data, indent=2)}
"""

    response = client.models.generate_content(model='gemini-1.5-flash', contents=suggestions_prompt)
    raw = response.text.strip()
    raw = re.sub(r'^```[a-z]*\n?', '', raw)
    raw = re.sub(r'\n?```$', '', raw)
    return json.loads(raw.strip())


@app.route('/')
def index():
    return render_template('index.html')


@app.route('/parse', methods=['POST'])
def parse_resume():
    if 'resume' not in request.files:
        return jsonify({'error': 'No file uploaded'}), 400

    file = request.files['resume']
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()

    if not api_key or api_key == "YOUR_GEMINI_API_KEY_HERE":
        return jsonify({'error': 'Gemini API key is not configured on the server. Please set GEMINI_API_KEY in your .env file.'}), 500

    if file.filename == '':
        return jsonify({'error': 'No file selected'}), 400

    if not allowed_file(file.filename):
        return jsonify({'error': 'Only PDF, DOCX, and TXT files are allowed'}), 400

    try:
        filename = secure_filename(file.filename)
        with tempfile.NamedTemporaryFile(delete=False, suffix=os.path.splitext(filename)[1]) as tmp:
            file.save(tmp.name)
            tmp_path = tmp.name

        resume_text = extract_text(tmp_path, filename)
        os.unlink(tmp_path)

        if not resume_text.strip():
            return jsonify({'error': 'Could not extract text from file'}), 400

        parsed = parse_with_gemini(resume_text, api_key)
        suggestions = get_suggestions_from_gemini(parsed, api_key)

        return jsonify({
            'success': True,
            'parsed': parsed,
            'suggestions': suggestions,
            'raw_text_length': len(resume_text)
        })

    except json.JSONDecodeError as e:
        return jsonify({'error': f'Failed to parse Gemini response as JSON: {str(e)}'}), 500
    except Exception as e:
        error_msg = str(e)
        if 'API_KEY_INVALID' in error_msg or 'API key' in error_msg:
            return jsonify({'error': 'Invalid Gemini API key. Please check and try again.'}), 401
        return jsonify({'error': f'Error: {error_msg}'}), 500


if __name__ == '__main__':
    os.makedirs('uploads', exist_ok=True)
    app.run(debug=True, port=5000)
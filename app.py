import os
import sqlite3
import json
from datetime import datetime
from flask import Flask, request, jsonify, send_from_directory, abort

app = Flask(__name__)

# Constants
DATABASE = 'database.db'
UPLOAD_FOLDER = 'uploads'
ADMIN_PASSCODE = 'admin123'  # Simple passcode for admin auth

# Create uploads folder if it doesn't exist
if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)

app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['MAX_CONTENT_LENGTH'] = 10 * 1024 * 1024  # 10MB limit

def get_db_connection():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Create jobs table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS jobs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            department TEXT NOT NULL,
            location TEXT NOT NULL,
            type TEXT NOT NULL,
            experience TEXT NOT NULL,
            summary TEXT NOT NULL,
            responsibilities TEXT NOT NULL, -- JSON string list
            requirements TEXT NOT NULL,     -- JSON string list
            salary_range TEXT DEFAULT 'Competitive',
            active INTEGER DEFAULT 1
        )
    ''')
    
    # Dynamic upgrade for pre-existing databases
    try:
        cursor.execute("SELECT salary_range FROM jobs LIMIT 1")
    except sqlite3.OperationalError:
        cursor.execute("ALTER TABLE jobs ADD COLUMN salary_range TEXT DEFAULT 'Competitive'")
    
    # Create applications table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS applications (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT NOT NULL,
            role TEXT NOT NULL,
            portfolio TEXT NOT NULL,
            resume_path TEXT NOT NULL,
            cover TEXT NOT NULL,
            submitted_at TEXT NOT NULL
        )
    ''')
    
    # Seed default roles if empty
    cursor.execute("SELECT COUNT(*) FROM jobs")
    if cursor.fetchone()[0] == 0:
        default_jobs = [
            {
                "title": "AI Workflow Architect",
                "department": "Engineering",
                "location": "Remote (US/EU/IN)",
                "type": "Full-Time",
                "experience": "4+ Years",
                "salary_range": "$140,000 - $190,000 / year",
                "summary": "Design and optimize multi-agent swarm workflows and high-fidelity task adapters for enterprise-scale cognitive software. You will be responsible for orchestrating task topologies, self-correction triggers, and structured output formatting pipelines.",
                "responsibilities": json.dumps([
                    "Develop autonomous agent execution graphs with robust edge condition fallbacks.",
                    "Build orchestration layers for agent tool utilization, sandbox environments, and execution logic.",
                    "Benchmark and optimize model parameters (temperature, Top-P, token footprint) for lower inference cost and higher validation rates.",
                    "Collaborate on building custom instruction adapters and LoRA training formats."
                ]),
                "requirements": json.dumps([
                    "4+ years of professional backend software development experience (primarily Python).",
                    "Deep familiarity with agent routing patterns, vector index construction, and schema-structured parsing.",
                    "Practical experience with open-weight model architectures, local execution engines (Ollama, vLLM), and vector storage.",
                    "Proficiency with container deployment models (Docker, Kubernetes)."
                ])
            },
            {
                "title": "RAG Optimization Engineer",
                "department": "Research & Eng",
                "location": "Bangalore / Hybrid",
                "type": "Full-Time",
                "experience": "3+ Years",
                "salary_range": "$120,000 - $170,000 / year",
                "summary": "Scale semantic search, vector indexing, cross-encoder rerankers, and retrieval pipelines for high-throughput, billion-token corporate repositories. Focus heavily on layout extraction accuracy, token compression, and search recall optimization.",
                "responsibilities": json.dumps([
                    "Construct high-performance retrieve-and-rerank pipelines supporting hybrid search mechanics.",
                    "Optimize indexing formats, token limits, and partition structures across production vector databases.",
                    "Build customized document structure chunkers that isolate complex layouts, sheets, and text patterns.",
                    "Implement retrieval evaluation rigs using custom test suites to quantify search performance."
                ]),
                "requirements": json.dumps([
                    "3+ years in natural language processing (NLP), embedding model mechanics, or custom semantic indexing.",
                    "Hands-on experience configuring distributed vector backends (Qdrant, pgvector, or Milvus).",
                    "Proficient in constructing complex chunking, parsing, and pipeline schemas using Python/Rust.",
                    "Firm understanding of retrieval evaluation tools (Ragas, TruLens)."
                ])
            },
            {
                "title": "Fullstack Agent Platform Developer",
                "department": "Product Engineering",
                "location": "Remote (Global)",
                "type": "Full-Time",
                "experience": "3+ Years",
                "salary_range": "$110,000 - $160,000 / year",
                "summary": "Build interactive developer consoles, execution telemetry dashboards, real-time agent logging terminals, and visual pipeline builders. You will wrap high-end orchestration logic in accessible, state-of-the-art web interfaces.",
                "responsibilities": json.dumps([
                    "Develop reactive interfaces displaying trace loops, latency statistics, and token usages.",
                    "Create responsive layout patterns that render clean JSON traces, execution timelines, and logs.",
                    "Build backend API endpoints (using FastAPI, Node, or Go) to manage active workflows and execution tasks.",
                    "Implement strict security protocols (OAuth, JWT, scoped environment settings) in collaborative workspaces."
                ]),
                "requirements": json.dumps([
                    "3+ years of experience building modern frontend applications with HTML5, CSS3, Tailwind, and React/Next.js.",
                    "Experience streaming real-time events over WebSockets, Server-Sent Events (SSE), or REST long-polling.",
                    "Solid understanding of web standards, semantic markup, and accessibility (WCAG AA).",
                    "Strong capability in building robust API backend infrastructures."
                ])
            },
            {
                "title": "Security & Alignment Researcher",
                "department": "Security & Research",
                "location": "Remote (Global)",
                "type": "Full-Time",
                "experience": "5+ Years",
                "salary_range": "$150,000 - $210,000 / year",
                "summary": "Protect autonomous enterprise workflows against prompt injection vulnerabilities, data leakage vectors, poisoning attacks, and alignment drifts. You will validate adapter files and build boundary security controls.",
                "responsibilities": json.dumps([
                    "Design and evaluate filter models and regex structures to inspect outputs and block adversarial prompts.",
                    "Pentest custom tool execution endpoints against command executions and data elevation risks.",
                    "Research and test alignment fine-tuning routines (RLHF, DPO, representation engineering) for localized weights.",
                    "Maintain secure sandboxed runtime execution environments for third-party tooling scripts."
                ]),
                "requirements": json.dumps([
                    "5+ years researching AI alignment systems, adversarial ML, or web security.",
                    "Familiarity with prompt injection taxonomy, jailbreaks, and standard protection architectures.",
                    "Proficiency with secure virtualization techniques (Docker sandbox isolation, gVisor, or WASM runtimes).",
                    "Publication record in security/alignment conferences or a proven track record in advanced application security."
                ])
            }
        ]
        
        for job in default_jobs:
            cursor.execute('''
                INSERT INTO jobs (title, department, location, type, experience, summary, responsibilities, requirements, salary_range)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (job['title'], job['department'], job['location'], job['type'], job['experience'], job['summary'], job['responsibilities'], job['requirements'], job['salary_range']))
            
        conn.commit()
    conn.close()

# Initialize database tables
init_db()

# HELPER: Verify Admin Passcode
def verify_passcode(req):
    passcode = req.headers.get('X-Admin-Passcode') or req.args.get('passcode')
    return passcode == ADMIN_PASSCODE

# PAGE SERVING ROUTES
@app.route('/')
@app.route('/index.html')
def serve_index():
    return send_from_directory('.', 'index.html')

@app.route('/careers')
@app.route('/careers.html')
def serve_careers():
    return send_from_directory('.', 'careers.html')

@app.route('/admin')
@app.route('/admin.html')
def serve_admin():
    return send_from_directory('.', 'admin.html')

# Serve other static files in the directory if needed (images, css)
@app.route('/<path:path>')
def serve_static(path):
    if os.path.exists(path) and os.path.isfile(path):
        return send_from_directory('.', path)
    abort(404)

# API ENDPOINTS: JOBS MANAGEMENT
@app.route('/api/jobs', methods=['GET'])
def get_jobs():
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM jobs WHERE active = 1 ORDER BY id DESC")
        rows = cursor.fetchall()
        conn.close()
        
        jobs = []
        for row in rows:
            jobs.append({
                "id": row["id"],
                "title": row["title"],
                "department": row["department"],
                "location": row["location"],
                "type": row["type"],
                "experience": row["experience"],
                "summary": row["summary"],
                "responsibilities": json.loads(row["responsibilities"]),
                "requirements": json.loads(row["requirements"]),
                "salary_range": row["salary_range"]
            })
        return jsonify(jobs)
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/jobs', methods=['POST'])
def add_job():
    if not verify_passcode(request):
        return jsonify({"error": "Unauthorized"}), 401
        
    try:
        data = request.get_json()
        if not data:
            return jsonify({"error": "No input data provided"}), 400
            
        title = data.get('title')
        department = data.get('department')
        location = data.get('location')
        job_type = data.get('type')
        experience = data.get('experience')
        summary = data.get('summary')
        responsibilities = data.get('responsibilities', [])
        requirements = data.get('requirements', [])
        salary_range = data.get('salary_range', 'Competitive')
        
        if not all([title, department, location, job_type, experience, summary]):
            return jsonify({"error": "Missing required fields"}), 400
            
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO jobs (title, department, location, type, experience, summary, responsibilities, requirements, salary_range)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (title, department, location, job_type, experience, summary, json.dumps(responsibilities), json.dumps(requirements), salary_range))
        
        conn.commit()
        new_id = cursor.lastrowid
        conn.close()
        
        return jsonify({"success": True, "job_id": new_id}), 201
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/jobs/<int:job_id>', methods=['DELETE'])
def delete_job(job_id):
    if not verify_passcode(request):
        return jsonify({"error": "Unauthorized"}), 401
        
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        # Perform soft delete by setting active = 0
        cursor.execute("UPDATE jobs SET active = 0 WHERE id = ?", (job_id,))
        conn.commit()
        rows_affected = cursor.rowcount
        conn.close()
        
        if rows_affected == 0:
            return jsonify({"error": "Job not found"}), 404
            
        return jsonify({"success": True})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

# API ENDPOINTS: APPLICATIONS
@app.route('/api/applications', methods=['POST'])
def submit_application():
    try:
        # Check inputs
        name = request.form.get('name')
        email = request.form.get('email')
        role = request.form.get('role')
        portfolio = request.form.get('portfolio')
        cover = request.form.get('cover')
        
        if not all([name, email, role, portfolio, cover]):
            return jsonify({"error": "Missing form fields"}), 400
            
        # File upload handling
        if 'resume' not in request.files:
            return jsonify({"error": "Resume file is required"}), 400
            
        file = request.files['resume']
        if file.filename == '':
            return jsonify({"error": "No file selected"}), 400
            
        # Ensure it is PDF, DOC or DOCX
        filename = file.filename
        ext = os.path.splitext(filename)[1].lower()
        if ext not in ['.pdf', '.doc', '.docx']:
            return jsonify({"error": "Invalid file format. Allowed formats: PDF, DOC, DOCX"}), 400
            
        # Make a secure unique filename to prevent collisions
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        safe_base = "".join([c if c.isalnum() or c in ['.', '-', '_'] else '_' for c in filename])
        unique_filename = f"{timestamp}_{safe_base}"
        file_path = os.path.join(app.config['UPLOAD_FOLDER'], unique_filename)
        
        # Save file
        file.save(file_path)
        
        # Insert into database
        conn = get_db_connection()
        cursor = conn.cursor()
        submitted_at = datetime.now().isoformat()
        cursor.execute('''
            INSERT INTO applications (name, email, role, portfolio, resume_path, cover, submitted_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', (name, email, role, portfolio, unique_filename, cover, submitted_at))
        conn.commit()
        conn.close()
        
        return jsonify({"success": True}), 201
        
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/admin/applications', methods=['GET'])
def get_applications():
    if not verify_passcode(request):
        return jsonify({"error": "Unauthorized"}), 401
        
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM applications ORDER BY id DESC")
        rows = cursor.fetchall()
        conn.close()
        
        applications = []
        for row in rows:
            applications.append({
                "id": row["id"],
                "name": row["name"],
                "email": row["email"],
                "role": row["role"],
                "portfolio": row["portfolio"],
                "resume_path": row["resume_path"],
                "cover": row["cover"],
                "submitted_at": row["submitted_at"]
            })
        return jsonify(applications)
    except Exception as e:
        return jsonify({"error": str(e)}), 500

# Endpoint to serve uploaded resumes for admin download
@app.route('/uploads/<filename>')
def serve_upload(filename):
    # Verify passcode via query parameter to allow simple direct link downloads in admin panel
    if not verify_passcode(request):
        abort(401)
    return send_from_directory(app.config['UPLOAD_FOLDER'], filename)

if __name__ == '__main__':
    # Print welcome status
    print("--------------------------------------------------")
    print(" AETHERIS AI Backend Server Starting... ")
    print(" Local URL: http://localhost:5000 ")
    print(" Admin Access Code: admin123 ")
    print("--------------------------------------------------")
    app.run(host='0.0.0.0', port=5000, debug=True)

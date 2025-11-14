from flask import Flask, render_template_string, request, send_file
from fpdf import FPDF
import sqlite3
import os

app = Flask(__name__)

# -----------------------------
#  DATABASE INITIALIZATION
# -----------------------------
def init_db():
    conn = sqlite3.connect("resume.db")
    cur = conn.cursor()

    # Employee table
    cur.execute("""
        CREATE TABLE IF NOT EXISTS employee (
            emp_id TEXT PRIMARY KEY,
            name TEXT,
            summary TEXT,
            personal_details TEXT,
            technical_skills TEXT
        )
    """)

    # Project table
    cur.execute("""
        CREATE TABLE IF NOT EXISTS projects (
            project_id INTEGER PRIMARY KEY AUTOINCREMENT,
            project_name TEXT,
            description TEXT
        )
    """)

    # Mapping table
    cur.execute("""
        CREATE TABLE IF NOT EXISTS employee_project (
            emp_id TEXT,
            project_id INTEGER,
            FOREIGN KEY(emp_id) REFERENCES employee(emp_id),
            FOREIGN KEY(project_id) REFERENCES projects(project_id)
        )
    """)

    # Sample data (only inserted once)
    cur.execute("SELECT COUNT(*) FROM employee")
    if cur.fetchone()[0] == 0:
        cur.execute("INSERT INTO employee VALUES (?, ?, ?, ?, ?)", (
            "E001",
            "Pranav M",
            "A motivated software developer with 2 years of experience.",
            "Phone: 9876543210, Email: pranav@example.com",
            "Python, Flask, SQL, HTML, CSS"
        ))

        cur.execute("INSERT INTO projects (project_name, description) VALUES (?, ?)", (
            "Resume Builder System",
            "A system that auto-generates resumes."
        ))

        cur.execute("INSERT INTO employee_project VALUES (?, ?)", (
            "E001", 1
        ))

    conn.commit()
    conn.close()


# -----------------------------
# HTML PAGE FOR SEARCH
# -----------------------------
HTML_PAGE = """
<!DOCTYPE html>
<html>
<head>
    <title>Resume Generator</title>
</head>
<body style="font-family: Arial; padding: 40px;">
    <h2>Auto Resume Generator</h2>
    <form method="POST" action="/resume">
        <label>Enter Employee ID or Name:</label><br><br>
        <input type="text" name="search" style="width:250px; height:30px;" required>
        <button type="submit" style="height:35px;">Generate Resume</button>
    </form>
</body>
</html>
"""


# -----------------------------
# FETCH EMPLOYEE DETAILS
# -----------------------------
def fetch_employee(search):
    conn = sqlite3.connect("resume.db")
    cur = conn.cursor()
    
    cur.execute("""
        SELECT * FROM employee 
        WHERE emp_id = ? OR name LIKE ?
    """, (search, f"%{search}%"))

    emp = cur.fetchone()

    if not emp:
        conn.close()
        return None
    
    emp_id = emp[0]

    cur.execute("""
        SELECT project_name, description
        FROM projects p
        JOIN employee_project ep ON p.project_id = ep.project_id
        WHERE ep.emp_id = ?
    """, (emp_id,))

    projects = cur.fetchall()
    conn.close()
    return emp, projects


# -----------------------------
# GENERATE PDF
# -----------------------------
def generate_pdf(emp, projects):
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Arial", size=12)

    name = emp[1]
    summary = emp[2]
    personal = emp[3]
    technical = emp[4]

    pdf.set_font("Arial", "B", 16)
    pdf.cell(200, 10, txt=name, ln=True, align='C')

    pdf.set_font("Arial", "B", 12)
    pdf.cell(200, 10, txt="Summary", ln=True)
    pdf.set_font("Arial", size=12)
    pdf.multi_cell(0, 8, txt=summary)

    pdf.set_font("Arial", "B", 12)
    pdf.cell(200, 10, txt="Personal Details", ln=True)
    pdf.set_font("Arial", size=12)
    pdf.multi_cell(0, 8, txt=personal)

    pdf.set_font("Arial", "B", 12)
    pdf.cell(200, 10, txt="Technical Skills", ln=True)
    pdf.set_font("Arial", size=12)
    pdf.multi_cell(0, 8, txt=technical)

    pdf.set_font("Arial", "B", 12)
    pdf.cell(200, 10, txt="Projects", ln=True)
    pdf.set_font("Arial", size=12)

    for p in projects:
        pdf.multi_cell(0, 8, txt=f"- {p[0]}: {p[1]}")

    filename = "resume.pdf"
    pdf.output(filename)
    return filename


# -----------------------------
# ROUTES
# -----------------------------
@app.route("/")
def home():
    return render_template_string(HTML_PAGE)


@app.route("/resume", methods=["POST"])
def resume():
    search = request.form["search"]
    result = fetch_employee(search)

    if not result:
        return "<h2>No Employee Found</h2>"

    emp, projects = result
    filename = generate_pdf(emp, projects)
    return send_file(filename, as_attachment=True)


# -----------------------------
# RUN APP
# -----------------------------
if __name__ == "__main__":
    init_db()
    app.run(debug=True)

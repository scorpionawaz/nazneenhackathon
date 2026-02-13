import os
import json
import random
from datetime import datetime
from flask import Flask, render_template, request, jsonify
from google import genai
from google.genai import types

app = Flask(__name__)


client = genai.Client(api_key="----api key=========")

# --- HELPER: Load Data Safely ---
def load_json(filename, default=[]):
    if not os.path.exists(filename):
        with open(filename, 'w') as f: json.dump(default, f)
        return default
    try:
        with open(filename, 'r') as f:
            content = f.read().strip()
            return json.loads(content) if content else default
    except json.JSONDecodeError:
        return default

# --- ROUTE: Dashboard ---
# ... inside app.py ...

@app.route('/')
def dashboard():
    bugs = load_json('bugs.json')
    employees = load_json('employees.json')  # <--- Load employees here

    # ... (Keep existing stats logic) ...
    
    # 1. Ticket Stats
    total_tickets = len(bugs)
    critical_tickets = sum(1 for b in bugs if b.get('priority_score', 0) > 0.7)

    # 2. Employee Stats
    total_employees = len(employees)
    
    # 3. Automotive/Infotainment Expertise Count
    auto_keywords = ['Automotive', 'Infotainment', 'CAN Bus', 'ECU', 'AutoSAR']
    auto_experts = 0
    for emp in employees:
        if any(keyword in emp['skills'] for keyword in auto_keywords):
            auto_experts += 1

    stats = {
        "tickets": total_tickets,
        "critical": critical_tickets,
        "employees": total_employees,
        "auto_experts": auto_experts
    }

    # PASS 'employees' TO THE TEMPLATE HERE vvv
    return render_template('index.html', bugs=list(reversed(bugs)), stats=stats, employees=employees)

# --- ROUTE: Create Bug ---
@app.route('/create_bug', methods=['POST'])
def create_bug():
    data = request.json
    project = data.get('project')
    description = data.get('description')
    
    # Load employees to send to Gemini
    with open('employees.json', 'r') as f:
        employees_str = f.read()

    # Strict JSON Prompt
    prompt = f"""
    Role: Senior Technical Manager at TCS.
    Context: Assigning a bug for Project '{project}'.
    
    Employee List:
    {employees_str}
    
    Bug Description: "{description}"
    
    Task:
    1. Analyze severity (0.0 to 1.0).
    2. Select the BEST employee from the list based on skills.
    3. Provide a 1-sentence technical justification.
    
    Output JSON ONLY:
    {{
        "priority_score": 0.95,
        "assigned_to": "Name",
        "employee_id": "ID",
        "analysis": "Reason"
    }}
    """

    try:
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=[types.Content(role="user", parts=[types.Part.from_text(text=prompt)])],
            config=types.GenerateContentConfig(response_mime_type="application/json")
        )
        
        result = json.loads(response.text)
        
        ticket = {
            "id": f"TCS-{random.randint(10000, 99999)}",
            "project": project,
            "description": description,
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M"),
            **result
        }

        # Save to bugs.json safely
        bugs = load_json('bugs.json')
        bugs.append(ticket)
        with open('bugs.json', 'w') as f:
            json.dump(bugs, f, indent=4)
            
        return jsonify(ticket)

    except Exception as e:
        print(f"Error: {e}")
        return jsonify({"error": str(e)}), 500

if __name__ == '__main__':
    app.run(debug=True)
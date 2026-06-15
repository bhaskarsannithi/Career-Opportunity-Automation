import os
import sys
import time
import argparse
import json
from datetime import datetime
from dotenv import load_dotenv
from jinja2 import Template
from google import genai
from google.genai import types

# Import our custom modules
import database
import search
import email_sender

# Load environment variables
load_dotenv()

DEFAULT_RESUME_PATH = os.path.join(os.path.dirname(__file__), "resume.md")
TEMPLATE_PATH = os.path.join(os.path.dirname(__file__), "templates", "report.html")

def load_resume(resume_path=DEFAULT_RESUME_PATH):
    """Loads the user's resume/profile from a markdown or text file."""
    if os.path.exists(resume_path):
        try:
            with open(resume_path, "r", encoding="utf-8") as f:
                print(f"Loaded resume profile from {resume_path}")
                return f.read()
        except Exception as e:
            print(f"Error reading resume file {resume_path}: {e}")
            
    print("No resume.md found in workspace. Using default tech career profile...")
    return """
    Profile: Software Engineering & Artificial Intelligence
    Skills: Python, JavaScript, Git, SQL, basic Web Development.
    Interests: Software Development, Machine Learning, Cloud Services, Data Analysis.
    Goal: Find internships, graduate programs, and free certifications to build skills and experience.
    """

def get_new_opportunities(days_limit=3):
    """Fetches all opportunities and filters out those already sent."""
    # 1. Fetch raw data from sources
    raw_data = search.get_all_opportunities(days_limit=days_limit)
    
    # Initialize DB
    database.init_db()
    
    new_internships = []
    new_graduate_programs = []
    new_certs = []
    
    # 2. Filter internships for duplicates
    for item in raw_data["internships"]:
        # Generate a unique hash
        opp_hash = database.generate_hash(item["title"], item["company"], item.get("url", ""))
        item["hash"] = opp_hash
        
        if not database.is_already_sent(opp_hash):
            new_internships.append(item)
            
    # 3. Filter graduate programs for duplicates
    for item in raw_data["graduate_programs"]:
        opp_hash = database.generate_hash(item["title"], item["company"], item.get("url", ""))
        item["hash"] = opp_hash
        
        if not database.is_already_sent(opp_hash):
            new_graduate_programs.append(item)
            
    # 4. Filter certifications. (We keep them as raw searches, Gemini will validate them.
    # We'll pass the list of searches, but we can pre-filter search URLs if they were already sent)
    for item in raw_data["certification_searches"]:
        opp_hash = database.generate_hash(item["title"], "CertSearch", item.get("url", ""))
        item["hash"] = opp_hash
        
        if not database.is_already_sent(opp_hash):
            new_certs.append(item)
            
    print(f"\n--- Fresh Opportunities Found (After SQLite Deduplication) ---")
    print(f"New Internships: {len(new_internships)}")
    print(f"New Graduate Programs: {len(new_graduate_programs)}")
    print(f"New Certification search snippets: {len(new_certs)}")
    
    return {
        "internships": new_internships,
        "graduate_programs": new_graduate_programs,
        "certification_searches": new_certs
    }

def analyze_opportunities_with_gemini(opportunities, resume_content):
    """Feeds the opportunities and resume to Gemini 2.5 Flash for scoring, validation,
    deadline alerts, and summarization.
    """
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        print("WARNING: GEMINI_API_KEY environment variable not set. Gemini AI features will be disabled.")
        return None
        
    try:
        client = genai.Client(api_key=api_key)
    except Exception as e:
        print(f"Error initializing Gemini client: {e}")
        return None
        
    # Prepare list of items for the LLM
    internships_input = [
        {"source_id": x["source_id"], "title": x["title"], "company": x["company"], "category": x["category"], "location": x["location"]}
        for x in opportunities["internships"]
    ]
    
    grad_input = [
        {"source_id": x["source_id"], "title": x["title"], "company": x["company"], "category": x["category"], "location": x["location"]}
        for x in opportunities["graduate_programs"]
    ]
    
    cert_input = [
        {"title": x["title"], "url": x["url"], "snippet": x["snippet"]}
        for x in opportunities["certification_searches"]
    ]
    
    prompt = f"""
You are an expert AI Career Advisor agent. Your goal is to evaluate tech job listings and certification searches, filters them, score them against a candidate's resume/profile, extract deadlines, and summarize them.

Candidate Profile/Resume:
\"\"\"
{resume_content}
\"\"\"

Input Internships:
{json.dumps(internships_input, indent=2)}

Input Graduate/New-Grad Programs:
{json.dumps(grad_input, indent=2)}

Input Certification Web Search Snippets:
{json.dumps(cert_input, indent=2)}

Please perform the following operations:
1. **Deduplicate & Validate Certifications**: Analyze the Certification Web Search Snippets. Identify valid courses, programs, or credentials that are COMPLETELY FREE to learn and receive a certificate (e.g. from platforms like freeCodeCamp, Cognitive Class, Google, Salesforce, Nvidia, etc. or free vouchers). Filter out paid exams, general webinars, blog articles without certificates, or generic tutorials.
2. **Score relevance**: Grade every internship, graduate program, and validated certification on a scale from 1.0 to 10.0 based on how well they match the Candidate's Profile/Resume (skills, interests, education).
3. **Deadlines & Alerts**: For each item, review the listing/snippets to identify if there are any mentions of application deadlines or upcoming closures (e.g., "Closes June 20", "Deadline in 3 days"). If yes, create a concise alert string like "Deadline: June 20" or "Closes soon".
4. **Summary & Skills**:
   - Provide a 1-2 sentence description for each opportunity explaining why it's a good match and what it entails.
   - List targeted skills matching the resume.
5. **Executive Summary**: Write a professional 3-4 sentence paragraph summarizing today's opportunities, highlighting the highest scoring matches and general market trends.

You must return your output strictly in JSON format matching this schema:
{{
  "summary": "The executive summary paragraph.",
  "certifications": [
    {{
      "title": "Name of free certification",
      "company": "Issuer/Organization name",
      "url": "URL link from the input certification list",
      "score": 8.7,
      "description": "Short description of what the course covers.",
      "skills": "Specific skills targeted, e.g. Python, AWS",
      "deadline_alert": "Optional alert if a deadline is known (or empty string)"
    }}
  ],
  "internships": [
    {{
      "source_id": "Must match the source_id from input internships list",
      "score": 9.2,
      "description": "Short description of why it fits and what it is.",
      "skills": "Specific skills targeted",
      "deadline_alert": "Optional alert if a deadline is known (or empty string)"
    }}
  ],
  "graduate_programs": [
    {{
      "source_id": "Must match the source_id from input graduate list",
      "score": 7.5,
      "description": "Short description.",
      "skills": "Specific skills targeted",
      "deadline_alert": "Optional alert if a deadline is known (or empty string)"
    }}
  ]
}}

Only include items that score 5.0 or above. Ignore certifications that are not free or do not offer a certificate.
"""

    print("Querying Gemini 2.5 Flash for career scoring, validation, and summarization...")
    try:
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                temperature=0.2,
                system_instruction="You are an autonomous AI Agent specialized in job and certification curation."
            )
        )
        return json.loads(response.text)
    except Exception as e:
        print(f"Error querying Gemini API: {e}")
        return None

def run_agent(days_limit=3, dry_run=False):
    """Runs the full opportunity hunter workflow."""
    start_time = time.time()
    
    # 1. Fetch new opportunities
    opps = get_new_opportunities(days_limit=days_limit)
    
    total_new = len(opps["internships"]) + len(opps["graduate_programs"]) + len(opps["certification_searches"])
    if total_new == 0:
        print("No new opportunities found since the last run. Skipping email generation.")
        return
        
    # 2. Load resume
    resume_content = load_resume()
    
    # 3. Query Gemini for filtering & scoring
    gemini_data = analyze_opportunities_with_gemini(opps, resume_content)
    
    if not gemini_data:
        print("Gemini analysis failed or was disabled. Running simple local scoring fallback...")
        # Fallback to local scoring (set score=7.0 for all, description="Matched via local parser")
        gemini_data = {
            "summary": "Here is your daily update of tech opportunities. (Fallback scoring active)",
            "certifications": [],
            "internships": [
                {
                    "source_id": x["source_id"],
                    "score": 7.0,
                    "description": "Active internship opportunity.",
                    "skills": x["category"],
                    "deadline_alert": ""
                } for x in opps["internships"]
            ],
            "graduate_programs": [
                {
                    "source_id": x["source_id"],
                    "score": 7.0,
                    "description": "Active graduate role.",
                    "skills": x["category"],
                    "deadline_alert": ""
                } for x in opps["graduate_programs"]
            ]
        }
        
    # 4. Merge Gemini analysis with original opportunity details (location, company url, category)
    processed_internships = []
    internships_map = {x["source_id"]: x for x in opps["internships"]}
    for item in gemini_data.get("internships", []):
        sid = item.get("source_id")
        if sid in internships_map:
            orig = internships_map[sid]
            # Copy original fields and overlay Gemini fields
            processed_internships.append({
                **orig,
                "score": item.get("score", 7.0),
                "description": item.get("description", ""),
                "skills": item.get("skills", ""),
                "deadline_alert": item.get("deadline_alert", "")
            })
            
    processed_graduate_programs = []
    grad_map = {x["source_id"]: x for x in opps["graduate_programs"]}
    for item in gemini_data.get("graduate_programs", []):
        sid = item.get("source_id")
        if sid in grad_map:
            orig = grad_map[sid]
            processed_graduate_programs.append({
                **orig,
                "score": item.get("score", 7.0),
                "description": item.get("description", ""),
                "skills": item.get("skills", ""),
                "deadline_alert": item.get("deadline_alert", "")
            })
            
    processed_certs = []
    # Certifications from Gemini contain full info. We just need to make sure hashes are set.
    for item in gemini_data.get("certifications", []):
        opp_hash = database.generate_hash(item["title"], item.get("company", "Cert"), item.get("url", ""))
        processed_certs.append({
            "title": item["title"],
            "company": item.get("company", "Unknown"),
            "url": item.get("url"),
            "score": item.get("score", 7.0),
            "description": item.get("description", ""),
            "skills": item.get("skills", ""),
            "deadline_alert": item.get("deadline_alert", ""),
            "hash": opp_hash,
            "type": "certification"
        })
        
    # Sort opportunities by score descending
    processed_internships.sort(key=lambda x: x["score"], reverse=True)
    processed_graduate_programs.sort(key=lambda x: x["score"], reverse=True)
    processed_certs.sort(key=lambda x: x["score"], reverse=True)
    
    # 5. Check if any items actually passed the score thresholds and filters
    total_processed = len(processed_internships) + len(processed_graduate_programs) + len(processed_certs)
    if total_processed == 0:
        print("Opportunities were filtered out by Gemini scoring. No high-value matches found today.")
        return
        
    print(f"\n--- Processed & Scored Opportunities ---")
    print(f"Validated Certifications: {len(processed_certs)}")
    print(f"Scored Internships: {len(processed_internships)}")
    print(f"Scored Graduate Programs: {len(processed_graduate_programs)}")
    
    # 6. Generate the HTML report
    if not os.path.exists(TEMPLATE_PATH):
        print(f"Error: HTML template not found at {TEMPLATE_PATH}")
        return
        
    with open(TEMPLATE_PATH, "r", encoding="utf-8") as f:
        template_content = f.read()
        
    template = Template(template_content)
    date_str = datetime.now().strftime("%B %d, %Y")
    
    html_report = template.render(
        date=date_str,
        summary=gemini_data.get("summary", "Your daily opportunities report."),
        certifications=processed_certs,
        internships=processed_internships,
        graduate_programs=processed_graduate_programs,
        has_certifications=len(processed_certs) > 0,
        has_internships=len(processed_internships) > 0,
        has_graduate_programs=len(processed_graduate_programs) > 0
    )
    
    # 7. Action: Send email or dry-run
    if dry_run:
        print("\n=== DRY RUN MODE: Printing output ===")
        # Save output HTML for preview
        preview_path = os.path.join(os.path.dirname(__file__), "report_preview.html")
        with open(preview_path, "w", encoding="utf-8") as f:
            f.write(html_report)
        print(f"HTML report saved for preview at: {preview_path}")
        print("\nSample Output Summary:")
        print(gemini_data.get("summary"))
        print("\nDry run completed successfully. No emails sent, SQLite DB not modified.")
    else:
        # Get SMTP details
        sender_email = os.environ.get("GMAIL_EMAIL")
        app_password = os.environ.get("GMAIL_APP_PASSWORD")
        recipient_email = os.environ.get("RECIPIENT_EMAIL") or sender_email
        
        subject = f"Opportunity Hunter Daily - {date_str} ({total_processed} New Matches)"
        
        email_sent = email_sender.send_email(
            subject=subject,
            html_content=html_report,
            to_email=recipient_email,
            from_email=sender_email,
            app_password=app_password
        )
        
        # 8. Mark as sent in DB only if email was successfully sent
        if email_sent:
            all_sent_items = processed_internships + processed_graduate_programs + processed_certs
            database.mark_as_sent(all_sent_items)
            print(f"Saved {len(all_sent_items)} opportunities to the SQLite database.")
            
    elapsed = time.time() - start_time
    print(f"Workflow completed in {elapsed:.2f} seconds.")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Opportunity Hunter AI Agent")
    parser.add_argument("--dry-run", action="store_true", help="Run search & scoring, save preview HTML, do not send email or update DB")
    parser.add_argument("--days", type=int, default=3, help="Search for listings posted within the last X days")
    parser.add_argument("--run-now", action="store_true", help="Force the script to run immediately")
    
    args = parser.parse_args()
    
    # Check if run parameters are provided
    if not (args.dry_run or args.run_now or "GITHUB_ACTIONS" in os.environ):
        print("Usage error: Run manually with --dry-run or --run-now, or run inside GitHub Actions.")
        sys.exit(1)
        
    run_agent(days_limit=args.days, dry_run=args.dry_run)

# Career Opportunity Automation

An autonomous AI agent that discovers, filters, matches, and emails daily tech opportunities (internships, graduate programs, and free certifications) directly to your Gmail. 

It runs on a daily schedule using **GitHub Actions**, leverages **Gemini 2.5 Flash** to score opportunities against your personal resume, highlights upcoming deadlines, and utilizes a local **SQLite database** to prevent duplicate alerts.

---

## 🚀 Key Features

*   **Multi-Source Search**: Fetches software/AI/data internships and new grad roles directly from SimplifyJobs' active listings and searches DuckDuckGo for free certifications.
*   **Gemini Career Scoring (1-10)**: Analyzes opportunities against your custom `resume.md` profile and ranks them by relevance. Only alerts you to high-value opportunities.
*   **Deadline Alerts**: Programmatically flags listings closing soon (e.g., "Closes in 3 days").
*   **Deduplication Memory**: Tracks already-sent opportunities in a Git-backed SQLite database, preventing duplicate emails.
*   **Premium Email Reports**: Delivers a beautifully formatted, responsive HTML email report with responsive layouts, score badges, and category labels.
*   **Production Automation**: Runs entirely for free on GitHub Actions without needing a dedicated server.

---

## 📂 Project Structure

```text
opportunity-hunter/
├── agent.py               # Main agent flow & orchestrator
├── search.py              # Scrapes SimplifyJobs & queries DuckDuckGo
├── database.py            # SQLite helper for deduplication
├── email_sender.py        # SMTP client for Gmail
├── templates/
│   └── report.html        # Premium email HTML template
├── data/
│   └── sent_opportunities.db # Deduplication database (created on first run)
├── resume.md              # Your profile/resume used by Gemini for matching
├── .env.example           # Example local environment configuration
├── .gitignore             # Git ignore patterns
├── requirements.txt       # Dependencies
└── .github/
    └── workflows/
        └── daily.yml      # GitHub Actions daily automation workflow
```

---

## 🛠️ Setup Instructions

### 1. Local Development & Testing

#### Prerequisites
Make sure you have Python 3.10+ installed.

#### Installation
1. Clone your repository locally.
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Copy `.env.example` to `.env`:
   ```bash
   copy .env.example .env
   ```
4. Populate the `.env` file:
   - `GEMINI_API_KEY`: Get a free key from [Google AI Studio](https://aistudio.google.com/).
   - `GMAIL_EMAIL`: Your Gmail address.
   - `GMAIL_APP_PASSWORD`: A Gmail App Password (see below).
   - `RECIPIENT_EMAIL`: (Optional) The email where you want to receive the alerts.

#### Generating a Gmail App Password
Standard passwords do not work with SMTP due to Google's security requirements.
1. Go to your [Google Account Settings](https://myaccount.google.com/).
2. Select **Security**.
3. Under "How you sign in to Google", select **2-Step Verification** and turn it on (if not already enabled).
4. Scroll to the bottom and select **App passwords**.
5. Enter a name (e.g., "OpportunityBot") and click **Create**.
6. Copy the 16-character code and paste it as `GMAIL_APP_PASSWORD` in your `.env` file.

#### Customizing Your Resume
Update the `resume.md` file in the root of the project with your actual background, skills, and goals. Gemini uses this file to score opportunities.

#### Run a Local Dry-Run
Run the agent in dry-run mode to query sources, run Gemini matching, and view the report output without sending an email or updating the database:
```bash
python agent.py --dry-run
```
This saves a preview file at `report_preview.html` for you to inspect.

#### Test sending an email locally
```bash
python agent.py --run-now
```

---

### 2. GitHub Actions Deployment (Production)

To automate the script to run every morning:

1. Push this code to a private or public GitHub repository.
2. In your GitHub repository, go to **Settings** > **Secrets and variables** > **Actions**.
3. Add the following **Repository Secrets**:
   - `GEMINI_API_KEY`
   - `GMAIL_EMAIL`
   - `GMAIL_APP_PASSWORD`
   - `RECIPIENT_EMAIL` (Optional)
4. Go to **Settings** > **Actions** > **General** > **Workflow permissions** (at the bottom).
5. Select **"Read and write permissions"** and click **Save**. *(This is required so the GitHub Actions bot can push the updated SQLite database back to your repository to prevent duplicates on subsequent runs).*

You're done! The agent will run daily at **6:00 AM UTC (11:30 AM IST)**. You can also trigger it manually under the **Actions** tab of your repository by selecting the **Daily Opportunity Hunter** workflow and clicking **Run workflow**.

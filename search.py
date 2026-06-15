import requests
import time
import urllib3
from duckduckgo_search import DDGS

# Suppress insecure SSL warnings
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

INTERNSHIPS_URL = "https://raw.githubusercontent.com/SimplifyJobs/Summer2026-Internships/dev/.github/scripts/listings.json"
NEWGRAD_URL = "https://raw.githubusercontent.com/SimplifyJobs/New-Grad-Positions/dev/.github/scripts/listings.json"

def fetch_simplify_jobs(url, type_label, days_limit=3):
    """Fetches job listings from a SimplifyJobs JSON URL and filters for active,
    relevant roles posted within a certain number of days.
    
    Args:
        url: The URL to fetch.
        type_label: 'internship' or 'graduate_program'.
        days_limit: Number of days in the past to look for new postings.
    
    Returns:
        List of dictionaries with standard format.
    """
    try:
        # We use verify=False to bypass SSL errors that can occur in some local/CI python environments.
        response = requests.get(url, verify=False, timeout=15)
        response.raise_for_status()
        listings = response.json()
    except Exception as e:
        print(f"Error fetching from {url}: {e}")
        return []

    current_time = time.time()
    cutoff_time = current_time - (days_limit * 86400)
    
    filtered_opportunities = []
    
    for item in listings:
        # Check active status
        if not item.get("active"):
            continue
            
        # Check category (we target Software and AI/ML/Data)
        category = item.get("category", "")
        title = item.get("title", "")
        
        is_relevant_category = category in ["Software", "AI/ML/Data"]
        
        # Check if the title has keywords related to software, AI, cloud, or data careers
        title_lower = title.lower()
        title_keywords = ["software", "developer", "engineer", "ai", "machine learning", "deep learning", 
                          "data", "analyst", "cloud", "aws", "azure", "gcp", "devops", "sre", 
                          "platform", "cyber", "security", "networks", "ml", "quant"]
        
        has_relevant_keywords = any(kw in title_lower for kw in title_keywords)
        
        if not (is_relevant_category or has_relevant_keywords):
            continue
            
        # Filter by date posted
        date_posted = item.get("date_posted", 0)
        if date_posted < cutoff_time:
            continue
            
        # Standardize category labels
        std_category = category
        if "AI/ML/Data" in category or any(kw in title_lower for kw in ["ai", "machine learning", "ml", "deep learning"]):
            std_category = "AI / ML"
        elif any(kw in title_lower for kw in ["data", "analyst"]):
            std_category = "Data Science"
        elif any(kw in title_lower for kw in ["cloud", "aws", "azure", "gcp", "devops", "sre", "platform"]):
            std_category = "Cloud / DevOps"
        elif category == "Software":
            std_category = "Software Engineering"
            
        # Extract locations
        locations = item.get("locations", [])
        loc_str = ", ".join(locations) if isinstance(locations, list) else str(locations)
        
        filtered_opportunities.append({
            "title": title,
            "company": item.get("company_name", "Unknown"),
            "url": item.get("url"),
            "category": std_category,
            "location": loc_str or "Remote / Unspecified",
            "type": type_label,
            "date_posted": date_posted,
            "source_id": item.get("id", "")
        })
        
    # Sort with most recent first
    filtered_opportunities.sort(key=lambda x: x["date_posted"], reverse=True)
    return filtered_opportunities

def fetch_free_certifications(max_results=8):
    """Queries DuckDuckGo search for free certifications and gathers the results.
    
    Returns:
        List of dictionaries: {"title", "url", "snippet"}
    """
    # Curated set of search queries to find free certs
    queries = [
        '"free certification" (AWS OR Azure OR "Google Cloud" OR AI OR "data science" OR "software development") active 2026',
        'site:freecodecamp.org/news "free certification"',
        '"free course with certificate" (Nvidia OR Microsoft OR Salesforce OR Google OR IBM OR Oracle) 2026'
    ]
    
    results_map = {}
    
    for query in queries:
        try:
            with DDGS() as ddgs:
                ddg_results = list(ddgs.text(query, max_results=max_results))
                for r in ddg_results:
                    url = r.get("href")
                    if url and url not in results_map:
                        results_map[url] = {
                            "title": r.get("title"),
                            "url": url,
                            "snippet": r.get("body", "")
                        }
            # Short sleep to prevent rate limiting
            time.sleep(1)
        except Exception as e:
            print(f"Error querying DuckDuckGo with '{query}': {e}")
            
    return list(results_map.values())

def get_all_opportunities(days_limit=3):
    """Aggregates internships, new grad programs, and raw free certification searches."""
    print("Fetching internships...")
    internships = fetch_simplify_jobs(INTERNSHIPS_URL, "internship", days_limit)
    print(f"Fetched {len(internships)} active, recent internships.")
    
    print("Fetching graduate/new grad programs...")
    new_grads = fetch_simplify_jobs(NEWGRAD_URL, "graduate_program", days_limit)
    print(f"Fetched {len(new_grads)} active, recent graduate programs.")
    
    print("Searching for free certifications...")
    cert_searches = fetch_free_certifications()
    print(f"Gathered {len(cert_searches)} raw certification search results.")
    
    return {
        "internships": internships,
        "graduate_programs": new_grads,
        "certification_searches": cert_searches
    }

import os
import requests
import pandas as pd
from fuzzywuzzy import fuzz
from dotenv import load_dotenv

# Load API key from .env file (recommended)
load_dotenv()
SCOPUS_API_KEY = os.getenv("SCOPUS_API_KEY")

BASE_URL = "https://api.elsevier.com/content/search/scopus"

def scopus_search(query_string, count=25):
    """
    Query Scopus Search API.
    """
    params = {
        "query": query_string,
        "apiKey": SCOPUS_API_KEY,
        "count": count
    }

    response = requests.get(BASE_URL, params=params)
    response.raise_for_status()
    return response.json()


def fuzzy_score(record, search_string):
    """
    Calculate fuzzy match score on title, authors, doi, and abstract.
    """
    title = record.get("dc:title", "") or ""
    doi = record.get("prism:doi", "") or ""
    abstract = record.get("dc:description", "") or ""

    authors = ""
    if "author" in record:
        authors = " ".join(a.get("authname", "") for a in record["author"])

    scores = [
        fuzz.token_set_ratio(title, search_string),
        fuzz.token_set_ratio(authors, search_string),
        fuzz.token_set_ratio(doi, search_string),
        fuzz.token_set_ratio(abstract, search_string)
    ]

    return max(scores)  # Keep highest match


def search_and_filter_fuzzy(user_string, query="ALL", threshold=60, max_results=100):
    """
    Run Scopus search, apply fuzzy matching, return filtered DataFrame.
    """
    print("Querying Scopus…")
    data = scopus_search(query, count=max_results)

    entries = data.get("search-results", {}).get("entry", [])
    results = []

    print("Applying fuzzy matching…")
    for e in entries:
        score = fuzzy_score(e, user_string)
        if score >= threshold:
            results.append({
                "title": e.get("dc:title", ""),
                "authors": ", ".join(a.get("authname", "") for a in e.get("author", [])) if "author" in e else "",
                "doi": e.get("prism:doi", ""),
                "abstract": e.get("dc:description", ""),
                "fuzzy_score": score,
                "link": e.get("link", [{}])[0].get("@href", "")
            })

    df = pd.DataFrame(results)
    return df


def save_results(df, filename="scopus_results.csv"):
    df.to_csv(filename, index=False)
    print(f"Results saved to {filename}")


if __name__ == "__main__":
    user_query = input("Enter search string: ")

    # Example: broad Scopus search for all fields
    df = search_and_filter_fuzzy(
        user_string=user_query,
        query=f"TITLE-ABS-KEY({user_query})",  # initial query
        threshold=60,
        max_results=100
    )

    if df.empty:
        print("No fuzzy matches found.")
    else:
        save_results(df)
        print(df)
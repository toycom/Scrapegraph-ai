"""
B2B partner discovery: extract public organizational contact info from a
seed list of organization homepages, for partnership outreach.

Only extracts organizational contact details that are already published on
the page (e.g. info@, partnerships@, a contact-form URL) -- never
individual/personal contacts, and never a guessed or constructed address.
See README.md for scope and compliance notes before pointing this at a new
list of sites.
"""

import csv
import os
import time
from pathlib import Path
from typing import Optional

from dotenv import load_dotenv
from pydantic import BaseModel, Field

from scrapegraphai.graphs import SmartScraperGraph

load_dotenv()

HERE = Path(__file__).parent
SEED_FILE = HERE / "seed_organizations.csv"
OUTPUT_FILE = HERE / "result.csv"

# Be polite to target sites -- do not lower this to hammer a site.
REQUEST_DELAY_SECONDS = 5

FIELDNAMES = [
    "seed_category",
    "seed_url",
    "organization_name",
    "contact_email",
    "contact_page_url",
    "phone",
    "region",
    "fit_notes",
]

PROMPT = (
    "Extract public organizational contact details from this page for B2B "
    "partnership outreach. Only report an email, phone number, or contact "
    "page URL if it is explicitly published on the page - never guess, "
    "infer, or construct one. If a field is not present, leave it blank. "
    "Only extract general organizational contacts (e.g. info@, "
    "partnerships@, a contact form URL), never a named individual's "
    "personal contact details. Also note briefly why this organization "
    "could be a good partnership fit for a children's online school "
    "(ages 2-12) serving families in Nigeria, the US, the UK, Canada, "
    "and Europe."
)


class OrganizationContact(BaseModel):
    organization_name: Optional[str] = Field(
        default=None, description="Official name of the organization"
    )
    contact_email: Optional[str] = Field(
        default=None,
        description="A general/public organizational contact email "
        "explicitly shown on the page, e.g. info@ or partnerships@",
    )
    contact_page_url: Optional[str] = Field(
        default=None, description="URL of a contact or partnerships page, if present"
    )
    phone: Optional[str] = Field(
        default=None, description="Public phone number if listed on the page"
    )
    region: Optional[str] = Field(
        default=None, description="Primary country/region the organization serves"
    )
    fit_notes: Optional[str] = Field(
        default=None,
        description="Brief note on partnership fit for a children's online school",
    )


def build_graph_config() -> dict:
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise RuntimeError("Set OPENAI_API_KEY in your environment or .env file")
    return {
        "llm": {"api_key": api_key, "model": "openai/gpt-4o-mini"},
        "verbose": False,
        "headless": True,
    }


def load_seed_organizations() -> list[dict]:
    with open(SEED_FILE, newline="", encoding="utf-8") as f:
        return [row for row in csv.DictReader(f) if row.get("url")]


def run() -> None:
    seeds = load_seed_organizations()
    if not seeds:
        print(f"No seed URLs found in {SEED_FILE}. Add organization homepages first.")
        return

    graph_config = build_graph_config()

    with open(OUTPUT_FILE, "w", newline="", encoding="utf-8") as out:
        writer = csv.DictWriter(out, fieldnames=FIELDNAMES)
        writer.writeheader()

        for i, seed in enumerate(seeds, start=1):
            url = seed["url"].strip()
            print(f"[{i}/{len(seeds)}] Scraping {url}")

            row = {"seed_category": seed.get("category", ""), "seed_url": url}
            try:
                graph = SmartScraperGraph(
                    prompt=PROMPT,
                    source=url,
                    schema=OrganizationContact,
                    config=graph_config,
                )
                result = graph.run()
                for field in FIELDNAMES:
                    if field not in ("seed_category", "seed_url"):
                        row[field] = result.get(field, "")
            except Exception as exc:
                print(f"  failed: {exc}")
                row["fit_notes"] = f"scrape_failed: {exc}"

            writer.writerow(row)

            if i < len(seeds):
                time.sleep(REQUEST_DELAY_SECONDS)

    print(f"Done. Leads written to {OUTPUT_FILE}")


if __name__ == "__main__":
    run()

# B2B Partner Discovery Scraper

Extracts public organizational contact info (name, general contact email,
contact page, phone, region) from a seed list of organization homepages, for
B2B partnership outreach.

**What this is for:** finding organizations worth emailing about a
partnership — diaspora community associations, relocation/mobility
agencies, international schools, parenting publishers — not for collecting
individual consumer email addresses. See "Scope and compliance" below.

## Scope and compliance

- Only extracts **general organizational contact details that are already
  published on the page** (e.g. `info@`, `partnerships@`, a contact-form
  URL). The prompt explicitly tells the model not to guess or construct an
  email/phone that isn't shown on the page.
- Does not extract personal/individual contact details.
- Respect each target site's `robots.txt` and terms of use before adding it
  to `seed_organizations.csv`. The script rate-limits requests
  (`REQUEST_DELAY_SECONDS`) — don't lower this to hammer a site.
- The output is a **partnership outreach list**, not a marketing list.
  Emailing these organizational contacts about a partnership is normal B2B
  practice; it does not license sending consumer marketing email (e.g. to
  parents) — that still requires opt-in per CAN-SPAM/CASL/GDPR in Jothera's
  target markets (US/UK/Canada/Europe/Nigeria).

## Setup

```bash
pip install scrapegraphai
playwright install

cd examples/lead_generation_partner_discovery
cp .env.example .env   # add your OPENAI_API_KEY
```

## Usage

1. Fill in `seed_organizations.csv` with real organization homepages you
   want researched, one per row, categorized as `diaspora_org`,
   `relocation_agency`, `international_school`, or `parenting_publisher`.
   The rows shipped in the file are placeholders — replace them.
2. Run:

   ```bash
   python partner_discovery.py
   ```

3. Results are written to `result.csv` in this directory (seed category/URL
   plus whatever organization name, email, contact page, phone, region, and
   fit notes were found on each page — fields are left blank if the page
   doesn't publish them).

Each row should be reviewed before outreach — treat this as a research aid
that narrows down where to look, not a ready-to-blast list.

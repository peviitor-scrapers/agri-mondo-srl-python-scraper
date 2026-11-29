#!/usr/bin/env python3
"""Scraper pentru AGRI MONDO SRL (CIF 21868486) - peviitor.ro.

Sursa: profilul public BestJobs al firmei,
``https://www.bestjobs.eu/firme/agrimondo`` (redirecționează către
``/company-profile/agri-mondo``). Din datele Next.js ale profilului extragem
activările (``title`` / ``slug``), iar din fiecare pagină de job verificăm
``employerName``, ``state`` și ``expired`` - BestJobs marchează anunțurile
arhivate cu textul „Poziția nu are o recrutare activă”, deci le excludem.

La 29.11.2026: un singur anunț activ, „Contabil junior” (Tulcea), indexat
Google la 03.11.2026; al doilea activation („Assistant Manager/Specialist
contracte”) e arhivat -> exclus. **Nu era în peviitor**:
``/v1/scraper/jobs/?cif=21868486`` -> 404 și
``/v1/search/?company=AGRI%20MONDO%20SRL`` -> 404. ANOFM, 9to5.ro și site-ul
firmen (pagina „Cariere” are doar formular generic de CV) nu au anunțuri
identificabile. Code search în peviitor-ro / peviitor-scrapers după CIF / firmă
-> 0 rezultate.

Reguli respectate:
  - numai GET public, fără autentificare;
  - GDPR: nu citim date de contact personale (pagina de contact are nume de
    manageri, dar scraperul nu le accesează); folosim doar datele de firmă;
  - doar anunțurile cu ``state == "active"`` și ``expired == false``;
  - anti-dublare: verificăm URL-urile deja prezente pe CIF în peviitor;
  - ``python scraper.py`` = dry run; ``python scraper.py --upload`` = upload.
"""

import json
import re
import sys
import urllib.error
import urllib.request
from datetime import datetime, timezone

CIF = "21868486"
COMPANY = "AGRI MONDO SRL"
PROFILE = "https://www.bestjobs.eu/firme/agrimondo"
JOB_URL = "https://www.bestjobs.eu/loc-de-munca/"
PEVIITOR_JOBS_URL = "https://api.peviitor.ro/v1/scraper/jobs/?cif=" + CIF
UPLOAD_URL = "https://api.peviitor.ro/v1/scraper/jobs/upload/"
USER_AGENT = "agri-mondo-srl-python-scraper"


def fetch(url):
    """GET public cu User-Agent de browser (BestJobs cere un UA complet)."""
    request = urllib.request.Request(url, headers={
        "User-Agent": ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                       "AppleWebKit/537.36 Chrome/120 Safari/537.36")})
    with urllib.request.urlopen(request, timeout=60) as response:
        return response.read().decode("utf-8", "replace")


def unescape(html):
    """BestJobs pune datele Next.js într-un șir JS cu ghilimele escape-uite."""
    return html.replace('\\"', '"')


def activations(html):
    """Activările din datele Next.js ale profilului: (titlu, slug)."""
    items = re.findall(r'"title":"([^"]{3,90})","slug":"([^"]{3,90})"',
                       unescape(html))
    seen, out = set(), []
    for title, slug in items:
        if slug in seen:
            continue
        seen.add(slug)
        out.append((title, slug))
    return out


def field(html, name, default=""):
    html = unescape(html)
    match = re.search(r'"' + re.escape(name) + r'":"([^"]{1,120})"', html)
    return match.group(1) if match else default


def job_from_page(html, slug):
    """Jobul activ al firmei, sau None dacă e arhivat / altă firmă."""
    if field(html, "employerName").upper() != COMPANY.upper():
        return None
    # Textul „Poziția nu are o recrutare activă” e prezent în traducerile i18n
    # de pe toate paginile, deci nu poate fi folosit ca semnal; ``state`` și
    # ``expired`` din datele jobului sunt câmpurile care decid statusul.
    if field(html, "state") != "active" or re.search(r'"expired":\s*true', unescape(html)):
        return None
    location = field(html, "name") or "Tulcea"
    return {
        "url": JOB_URL + slug,
        "title": field(html, "title"),
        "company": COMPANY,
        "cif": CIF,
        "location": [location],
        "date": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "status": "scraped",
    }


def build_jobs():
    """Toate joburile active ale firmei de pe BestJobs."""
    jobs = []
    for _title, slug in activations(fetch(PROFILE)):
        job = job_from_page(fetch(JOB_URL + slug), slug)
        if job:
            jobs.append(job)
    return jobs


def existing_urls():
    """URL-uri deja încărcate pe acest CIF (anti-dublare)."""
    try:
        raw = fetch(PEVIITOR_JOBS_URL)
    except urllib.error.HTTPError as exc:
        if exc.code == 404:
            return set()
        raise
    start = min([i for i in (raw.find("["), raw.find("{")) if i >= 0], default=-1)
    if start < 0:
        return set()
    try:
        parsed = json.loads(raw[start:])
    except ValueError:
        return set()
    docs = (parsed if isinstance(parsed, list)
            else (parsed.get("response") or {}).get("docs") or parsed.get("data") or [])
    return {str(doc.get("url")) for doc in docs
            if isinstance(doc, dict) and doc.get("url")}


def upload(jobs):
    """Trimite joburile către peviitor și întoarce răspunsul API-ului."""
    body = json.dumps(jobs, ensure_ascii=False).encode("utf-8")
    request = urllib.request.Request(
        UPLOAD_URL, data=body, method="POST",
        headers={"Content-Type": "application/json", "User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=60) as response:
        return response.read().decode("utf-8")


def main():
    jobs = build_jobs()
    print(f"Sursa: {PROFILE}")
    print(f"Joburi active: {len(jobs)}")
    existing = existing_urls() if "--upload" in sys.argv else set()
    to_send = [job for job in jobs if job["url"] not in existing]
    if "--upload" in sys.argv:
        print(f"Deja în peviitor (nu se reîncarcă): {len(jobs) - len(to_send)}")
    print(json.dumps(to_send, indent=2, ensure_ascii=False))
    if "--upload" in sys.argv:
        if to_send:
            print("Uploading...", upload(to_send))
        else:
            print("No new jobs - nothing to upload.")
    else:
        print("DRY RUN - nothing was sent. Run with --upload to send the jobs.")


if __name__ == "__main__":
    main()

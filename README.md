# AGRI MONDO SRL — scraper peviitor.ro

Sursă: profilul public BestJobs al firmei, `https://www.bestjobs.eu/firme/agrimondo`
(redirecționează către `/company-profile/agri-mondo`). Activările sunt extrase
din datele Next.js ale profilului, iar fiecare pagină de job e verificată după
`employerName`, `state` și `expired`.

## De ce există

- ANAF: `21868486` — AGRI MONDO SRL, J36/184/2014, Șos. Agighiol km 8, nr. 6,
  biroul 7, Tulcea (adresa confirmată și pe site-ul firmei).
- La 29.11.2026: un anunț activ, „Contabil junior” (Tulcea), indexat Google la
  03.11.2026. Al doilea activation („Assistant Manager/Specialist contracte”)
  e arhivat („Poziția nu are o recrutare activă”) -> exclus.
- **Nu era în peviitor**: `/v1/scraper/jobs/?cif=21868486` -> 404 și
  `/v1/search/?company=AGRI%20MONDO%20SRL` -> 404.
- ANOFM / 9to5.ro: 0 anunțe. Site-ul firmei are pagină „Cariere”, dar doar un
  formular generic de încărcare CV, fără roluri listate. OLX are doar un
  anunț indexat stale („Responsabil logistica”): căutarea live pe OLX după
  numele firmei dă 0 rezultate. Code search în `peviitor-ro` /
  `peviitor-scrapers` după CIF / firmă -> 0 rezultate.

## Reguli

- numai GET public, fără autentificare;
- GDPR: pagina de contact a firmei conține nume de manageri, dar scraperul nu
  o accesează; folosim doar datele companiei;
- doar anunțurile cu `state == "active"` și `expired == false`;
- anti-dublare: URL-urile deja prezente pe CIF nu se reîncarcă;
- `python scraper.py` = dry run; `python scraper.py --upload` = upload;
- teste offline: `python -m unittest discover -s tests -v`.

## Workflow

`.github/workflows/scrape.yml` rulează zilnic la 06:55 UTC și la `workflow_dispatch`.

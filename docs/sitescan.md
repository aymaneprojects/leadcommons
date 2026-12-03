# PepiteBot: the site scan

Pépite links company websites to the companies that own them. Companies must print their
legal details on their own site (France: *mentions légales* with SIREN/RCS, UK: company number,
Germany: *Impressum*, Norway: org.nr, Australia: ABN...). Our bot reads those pages, finds a
valid register number and publishes one fact: **this domain belongs to that company**.

## For website owners

**User-Agent:** `PepiteBot/<version> (+https://github.com/aymaneprojects/leadcommons/blob/main/docs/sitescan.md)`

**What it reads**, at most **4 pages per site** and **once per month**:

1. `robots.txt` (first, always)
2. the home page
3. the legal notice / imprint page (a link found on the home page, or a usual path such as
   `/mentions-legales`, `/impressum`, `/legal-notice`)
4. an about or contact page, only if the legal notice did not hold a register number

It stops as soon as it has found a register number on a legal page.

**How it behaves.** One request at a time per site, at least one second apart (your
`Crawl-delay`, up to 10 s, if larger). HTML only, at most 1 MB per page, 10 s timeouts. It follows
redirects only inside your own domain, never logs in, never submits forms, never fetches images,
scripts or files. A `5xx` answer on `robots.txt` makes it skip your site.

**What it keeps:** the register number (and the page it was on), the home page `<title>`, and
switchboard phone numbers of the company. **Never** names, e-mail addresses or phone numbers of
people. The pages themselves are not stored.

**How to opt out.** Add this to `https://your-site/robots.txt`; the bot reads it before every
visit and will never read another page of your site:

```
User-agent: PepiteBot
Disallow: /
```

You can also disallow only some paths (`Disallow: /private/`). Entries you removed from our data
stay out of the next monthly build. For anything else open an issue on the repository.

## Running it

Pipeline: `sitescan hosts` (candidate domains) -> `sitescan run` (read the pages, write findings) ->
`sitescan shard` (a shard for the packs) -> `pack merge`.

```bash
# 1. Candidate domains. Common Crawl's URL index, per country TLD (runs in GitHub Actions:
#    .github/workflows/sitescan-hosts.yml publishes a release sitescan-hosts-YYYY-MM).
pepite sitescan hosts --tld fr --out hosts/
#    ...or the domains the packs already know (to verify them):
pepite sitescan hosts --packs packs/ --out hosts/

# 2. Scan. Resumable: run the same command again after an interruption.
pepite sitescan run --domains hosts/domains-fr.txt.gz --country FR --out findings/ --concurrency 60

# 3. Shard for the packs (domain, website, registry, company number, switchboard phone).
pepite sitescan shard findings/ --out shards/
```

`sitescan run` writes `findings-NNNNN.parquet` files (one row per domain: status, title, register
numbers as JSON, phones, pages read) to the output directory every 500 domains and skips the
domains already there. Findings status: `ok`, `no-site` (DNS or connection failure), `robots`
(disallowed, or `robots.txt` answered 5xx), `error` (other HTTP error, non-HTML, redirect to
another domain, timeout).

### On a small server

`deploy/sitescan/` holds a Dockerfile, a compose file and `run.sh`, which downloads the newest
`sitescan-hosts-*` release, scans, and builds the shard:

```bash
docker compose -f deploy/sitescan/docker-compose.yml build
TLDS="fr" PROCS=2 docker compose -f deploy/sitescan/docker-compose.yml run --rm sitescan
# monthly, from cron:  0 2 1 * *  cd /srv/pepite && TLDS=fr PROCS=2 docker compose ... run --rm sitescan
```

Findings are in the `sitescan-data` volume (`/data/findings/YYYY-MM/<tld>/part-K/`), the shard in
`/data/shards/YYYY-MM/sitescan.parquet`. Keep `PROCS` the same for the whole month: each process
owns one slice of the domains (`--part K/N`) and resumes only its own slice.

| Server | PROCS x CONCURRENCY | Throughput | A TLD of 3 million domains |
| --- | --- | --- | --- |
| 4 vCPU (GitHub runner), measured | 4 x 60 | about 19 domains/s while the queue is full (10-12 over a short run, tail included) | about 1.8 days |
| 4 vCPU, estimate | 4 x 200 | up to about 60 domains/s (CPU limit) | about 14 hours |

All 7.1 M candidate domains: about 4.3 days at the measured 19 domains/s on 4 vCPU; about 1.4 days
if the higher concurrency holds (not measured).

### Measured: real-world trial, 2026-11-24

`.github/workflows/sitescan-trial.yml` (`tools/sitescan_trial.py`) scanned a deterministic sample of
about 3,000 domains per TLD (8,963 in all) from a GitHub Actions runner (4 vCPU), default
politeness, 4 processes x 60 sites, and compared the numbers with the `packs-2026-11` packs. Second
run, after the fixes below:

| | .no | .fr | .uk |
| --- | --- | --- | --- |
| Domains scanned | 2,988 | 2,995 | 2,980 |
| Wall time | 236 s | 242 s | 291 s |
| Domains/s, overall (per process) | 12.7 (3.4) | 12.4 (3.4) | 10.2 (2.8) |
| Requests per domain, pages read per domain | 7.1, 2.3 | 7.1, 2.2 | 8.6, 2.5 |
| ok / no-site / robots / error | 2781 / 35 / 43 / 129 | 2836 / 60 / 19 / 80 | 2748 / 88 / 46 / 98 |
| Sites with a register number, of ok sites | 24.7 % | 35.2 % | 14.3 % |
| Ambiguous sites (no row written) | 19 | 59 | 14 |
| Pairs found in the pack's register | 89.2 % | 73.3 % | 94.1 % |
| Pack already has a domain: same domain | 73.6 % (261) | 27 % (11) | 33 % (9) |
| New company-to-domain links | 325 | 673 | 342 |

- **Speed.** A process is not CPU bound: 38 to 48 s of CPU for 750 domains (about 55 ms per domain),
  against 210 to 290 s of wall time. It waits on the network and the 1 s politeness delay, so more
  sites in flight (`--concurrency`) is the lever, not more cores. Each live domain costs 7 to 9
  requests, more than the 3 to 5 estimated earlier.
- **Errors** are mostly HTTP 403 and 429 (bot blocking and rate limits on shared hosts), a redirect
  to another domain (never followed), and 5xx on `robots.txt` (the site is skipped, by design).
- **Precision.** The FR pack holds 9.15 M active companies only, so a SIREN missing from it may be a
  closed company: 73 % is a floor. Each registry number is checksum-valid (FR, NO) or label-bound
  (GB, no checksum exists). The domain agreement is low where the pack's domain is the head office or
  a parent site while ours is the entity's own site; the FR and GB samples with a pack domain are
  tiny (11 and 9).
- **First run, before the fixes** (same sample): a hosting company's SIREN (OVH, o2switch, IONOS,
  Wizishop...) was read as the owner of one French site in ten (FR ambiguous sites 256, agreement
  with the pack 2 of 52), and GB read "company no. 3".

## How findings reach the packs

`sitescan shard` writes `sitescan.parquet` with exactly the pack columns, one row per
(domain, register number) for the registers the packs use (FR-SIREN, GB-CH, NO-BRREG, AU-ABN,
CA-CORP, US-SEC): `domain`, `website`, `registry`, `company_number` (FR also `siren`), `phone`
(first switchboard number), source `sitescan`, licence "n/a (public web pages, facts only)", and
the page where the number was read as the provenance URL. The merge joins it to the register's
company through the register key and attaches domain, website and phone (tier "web").

To have the monthly packs build use it, publish it as a release named `sitescan-YYYY-MM`; the
build takes the newest one:

```bash
gh release create sitescan-2026-12 /data/shards/2026-12/sitescan.parquet --latest=false --title "Site scan 2026-12" --notes "Register numbers read on company websites."
```

For a local build, copy it next to the other shards and run `pepite pack merge shards/ ...`.

A site that shows several different companies of the same register (a group site, a franchise, an
agency) is ambiguous: no row is written for it. Numbers of registers we have no pack for are not
written either.

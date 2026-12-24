# Changelog

## Unreleased

## 0.3.0 (2026-12-24)

First published version since 0.1.0: it also contains everything listed under
[0.2.0](https://github.com/aymaneprojects/leadcommons/blob/main/CHANGELOG.md). Your existing
lists, people and settings are kept.

- **A customer list from one sentence.** "restaurants à Marseille" is read as a city and a trade;
  cities, regions and common trades are understood in French and English, typos included, and the
  results page says what was left out. One click turns a search into a list of up to 1,000
  companies.
- **Detailed French activities.** Company data built from SIRENE now carries INSEE's label of the
  exact activity (NAF code) instead of a broad section. It arrives with the first monthly data
  packs built after this version: until then, a trade is only found in company names.
- **CSV that opens in Excel.** The export adds address, postal code, register number, phone and
  website, opens with the right accents and columns in a French Excel, and leaves out companies
  that opted out.
- **No more full page reloads.** Moving between pages replaces the content only, with a loading
  bar, placeholders and busy buttons. A double click no longer creates two records.
- **Phones and tablets.** Navigation drawer, larger controls, filters closed until asked for, and
  no page wider than the screen.
- **Welcome page** (`/welcome`): the product, its data sources and privacy. The public demo opens
  on it.
- **Company logos.** Refreshing a company's insights reads its site's own icon and stores it in
  your database; without one, the initials stay.
- **Security.** Crawlers connect to public addresses only; the JSON API and the pack download
  refuse writes sent by other websites; other sites cannot frame the app; spreadsheet formulas in
  enriched CSV files are neutralised; opted-out people are hidden in the API and in workflows.
- **Faster lists.** Saved companies are read in one query, and the Saved tab counts all of them.
- Fixes: the Windows installer now finds the newest release (it always installed the `main`
  branch); servers running the 0.1.0 Docker Compose file keep working after `docker compose pull`.
- **To know before updating.** Without a password, the app only answers on localhost, a local name
  or an IP address: set `PEPITE_PASSWORD_HASH` to use a domain name. On a server behind Caddy, add
  `FORWARDED_ALLOW_IPS: "*"` to the `app` service, as in `deploy/docker-compose.server.yml`, so
  that failed logins are counted per visitor.

## 0.2.0 (2026-12-03, not published; included in 0.3.0)

- **French interface.** Pépite follows your browser's language, or the choice in Settings >
  Account. The README and the getting-started guide are in French too
  ([README.fr.md](README.fr.md)). Company and people data are never translated.
- **Installs tested on every system.** Each change to the installers runs the one-line install on
  Windows, macOS and Linux, plus the Docker setups (local, and the server stack with Postgres,
  HTTPS and a login). `PEPITE_SKIP_PACK=1` skips the data download at install time.
- **Mailboxes.** Sending and reply checking are tested against real SMTP and IMAP servers (plain,
  STARTTLS, SSL). Clearer errors when a connection fails (wrong security setting for the port,
  untrusted certificate, unknown host), ports follow the security setting, and the username
  defaults to the sender address. Step-by-step setup for Gmail, Outlook and other providers in
  docs/engage.md.
- **Servers.** `PEPITE_LOCALE` in `.env` picks the country downloaded on first start. The local
  Docker setup keeps its data in a named volume (the `./data` folder failed on Linux).
- **Releases** are published from GitHub Actions (Release workflow, version number as input):
  tag, notes from this file, Python package, Docker image and desktop installers.
- Fixes: a company saved from an older pack no longer gives a 404 after an update; Save, Find
  people and Do not contact on a full company or person page reload the page instead of nesting
  it; the public demo no longer polls the jobs counter; input errors show without the Python
  exception name; the one-line installers no longer pick v0.1.0 (published under the old name).
- LeadCommons is now **Pépite** (`pepite` command, `PEPITE_*` settings), with a new logo. Existing
  installs keep their data: `~/.leadcommons`, `leadcommons.db` and `LEADCOMMONS_*` settings are
  still read.
- Company data from eight whole official registers (INSEE SIRENE, UK Companies House,
  Brønnøysund, Australian Business Register, Corporations Canada, SEC EDGAR, GLEIF, Wikidata):
  21.8 million active companies in 227 countries in `packs-2026-11`. `pepite pack sources`,
  `pack fetch-source`, `pack merge` and `pack quality` rebuild them.
- New guide [docs/getting-started.md](docs/getting-started.md): your first hour, from install to a
  first email sequence.
- Company data per country: Settings > Data packs lists the countries of the newest release
  (companies, size, installed or update available) with Download, Update and Remove; downloads
  resume after an interruption and are checked (sha256). The desktop app downloads your own
  country at the first start. `pepite pack download --country FR`, `pack countries`.
- Search stays fast with millions of companies: each downloaded pack is prepared for search
  (a local DuckDB database). On 12 million companies the results page answers in under 0.7 s
  (p95) on a laptop-sized memory budget, instead of 3.7 s.

## 0.1.1 (2026-11-15, not published; included in 0.3.0)

- Desktop app, built like the big desktop apps: an Electron shell (own window, real menu bar in
  English or French, splash screen, native "Save as" for exports, system notifications when
  background jobs finish, badge on the Dock or taskbar, one instance at a time, window size kept,
  update notice) around the Pépite engine. Installers for Windows (.exe), macOS on Apple
  Silicon (.dmg) and Linux (.deb and .AppImage), built and tested by GitHub Actions.
- In the app, pages behave like an application: no browser reload or developer shortcuts, no
  stray text selection, links to other sites open in your browser.
- Settings > Data packs: download the newest company pack from the app; search switches to it
  when the download is done. A new download replaces the previous one, never your own packs. The
  desktop app does this by itself at the first start.
- `pepite desktop` opens a window from a command-line install.

## 0.1.0 (2026-11-15)

First public release. Pépite is a free, open-source, local-first prospecting app built
on public data only.

### Find

- Search companies from open registers: Wikidata, GLEIF, INSEE SIRENE (France) and SEC EDGAR
  (United States), shipped as monthly Parquet packs.
- Find people and work emails from companies' own public pages (robots.txt respected), with
  email checks and confidence scores. Opt-outs are honoured everywhere.
- Filters for titles (simple or boolean), departments, levels, personas, location, industry,
  keywords and size; saved views; quick filters; an AI prompt that turns plain words into filters
  (rules offline, or your own OpenAI-compatible model).
- Company insights: technologies, job postings, business phones, trends and lookalikes.
- Lists, CSV import and export, and CSV enrichment.

### Engage and win

- Sequences sent from your own mailbox (SMTP, optional IMAP for replies and bounces), with
  sending windows, daily limits, a mandatory unsubscribe footer and no open tracking.
- Emails, tasks, call queue, meetings, conversations and a deals board with an activity timeline.

### Automate

- Workflows triggered by events (person found, email found, added to a list, email sent or
  replied, task completed), schedules and webhooks.
- An Assistant that searches, explains and drafts; JSON API with tokens; an MCP server for
  Claude, ChatGPT and other AI tools.

### Run it your way

- On your computer with a one-line installer (macOS, Linux, Windows), on your own server
  (Docker image on GHCR, Docker Compose with Caddy and password login), or in the public demo.

### Quality

- 1,171 automated tests; a button audit that clicks every control (624 on 41 pages); the
  status of every control from the reference screens in `docs/dev/ux-parity/`.

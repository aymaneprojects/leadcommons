"""Fill a throwaway Pépite home with invented people and two sequences for the /welcome shots.

Usage: see shoot.cjs. Every person, company and address here is made up (.example domains).
"""

from __future__ import annotations

from pepite.config import Settings
from pepite.engage import crypto, enroll
from pepite.models import Company, EmailCandidate, EmailStatus, Person, Seniority, make_id
from pepite.store import Store
from pepite.store.engage import repo_for

TOP, HEAD = Seniority.C_SUITE, Seniority.HEAD
OK, CATCH_ALL = EmailStatus.VALID, EmailStatus.CATCH_ALL
PEOPLE = [
    ("Claire Martin", "Directrice générale", "Atelier Nord", "Lyon", "FR", TOP, OK, 94),
    ("Jonas Berg", "Daglig leder", "Fjordverk", "Bergen", "NO", TOP, OK, 91),
    ("Alice Morel", "Responsable marketing", "Maison Lumen", "Nantes", "FR", HEAD, OK, 88),
    ("Tom Garnier", "Responsable des achats", "Boréal Bois", "Grenoble", "FR", HEAD, CATCH_ALL, 61),
    ("Sofia Lind", "Head of Sales", "Havn Data", "Oslo", "NO", HEAD, OK, 90),
    ("Paul Renard", "Fondateur", "Petit Four", "Lille", "FR", TOP, OK, 92),
    ("Nora Vidal", "Directrice des opérations", "Kaolin", "Limoges", "FR", TOP, CATCH_ALL, 58),
    ("Hugo Lambert", "Directeur technique", "Orme Logiciel", "Rennes", "FR", TOP, OK, 89),
]
SEQUENCES = {
    "Premiers clients": [
        (
            "Une idée pour {{company}}",
            "Bonjour {{first_name}},\n\nJe suis graphiste indépendante et j'accompagne des "
            "entreprises de votre taille.\nSeriez-vous disponible pour en parler un quart d'heure "
            "la semaine prochaine ?",
        ),
        ("", "Bonjour {{first_name}},\n\nJe me permets de revenir vers vous."),
        ("", "Dernier message de ma part, {{first_name}}."),
    ],
    "First clients": [
        (
            "An idea for {{company}}",
            "Hello {{first_name}},\n\nI am a freelance designer and I work with companies your "
            "size.\nWould you have fifteen minutes to talk about it next week?",
        ),
        ("", "Hello {{first_name}},\n\nA short follow-up to my last message."),
        ("", "One last note from me, {{first_name}}."),
    ],
}


def main() -> None:
    settings = Settings()
    settings.ensure_dirs()
    store = Store(settings.database_url)
    engage = repo_for(store)
    engage.save_settings(gap_minutes=0, postal_address="1 rue de l'Exemple, 69001 Lyon")
    mailbox = engage.create_mailbox(
        from_email="camille@studio.example",
        from_name="Camille",
        smtp_host="smtp.studio.example",
        smtp_port=587,
        smtp_security="starttls",
        smtp_username="camille",
        smtp_password=crypto.encrypt(settings, "none"),
        status="ok",
        window_start=9,
        window_end=17,
        window_days="0,1,2,3,4",
        timezone="Europe/Paris",
        daily_limit=40,
        signature="Camille",
    )
    ids = []
    for name, title, company, city, country, seniority, status, score in PEOPLE:
        domain = company.lower().replace("é", "e").replace(" ", "-") + ".example"
        cid, pid = make_id("co", domain), make_id("pe", domain, name)
        store.save_company(
            Company(id=cid, name=company, domain=domain, country=country, city=city, industry="C")
        )
        store.save_person(
            Person(
                id=pid,
                full_name=name,
                company_domain=domain,
                company_id=cid,
                title=title,
                seniority=seniority,
                source_urls=[f"https://{domain}/team"],
            )
        )
        address = name.lower().replace(" ", ".") + "@" + domain
        store.save_email(pid, EmailCandidate(address=address, status=status, confidence=score))
        ids.append(pid)
    for name, emails in SEQUENCES.items():
        steps = [
            {"kind": "auto_email", "delay_days": 3 * i, "subject": subject, "body": body}
            for i, (subject, body) in enumerate(emails)
        ]
        sid = engage.create_sequence(name, steps, status="active", mailbox_id=mailbox)
        enroll(store, sid, ids[:6])


if __name__ == "__main__":
    main()

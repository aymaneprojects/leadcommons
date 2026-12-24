"""Trades people ask for by name ("plombiers", "agence web") -> ISIC sections and the fragments
to look for in a company's name or in its register activity label (packs/naf.csv, UK SIC labels).

One line per trade: `sections | fragments | phrases`. Phrases are written without accents;
fragments keep theirs, because names and labels are matched as they are written.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Trade:
    sections: tuple[str, ...]
    fragments: tuple[str, ...]


_TRADES = """
I | restaurant, restauration traditionnelle | restaurant, restaurants, restaurateur, restaurateurs
I | restauration de type rapide, fast food, fast-food, kebab, burger, take-away | fast food, fast foods, restauration rapide, snack, snacks
I | hôtel, hotel | hotel, hotels, hotellerie
I | débits de boissons, public houses and bars | bar, bars, cafe, cafes, pub, pubs, bistrot, bistrots
I | traiteur, event catering | traiteur, traiteurs, caterer, caterers
I | camping | camping, campings
C, G | boulangerie, boulanger, boulang-pâtis, bakery | boulangerie, boulangeries, boulanger, boulangers, bakery, bakeries
C, G | pâtisserie, patisserie, boulang-pâtis | patisserie, patisseries, patissier, patissiers
C, G | boucherie, charcuterie, viande, butcher | boucherie, boucheries, boucher, bouchers, butcher, butchers
C | brasserie, bière, brewery, manufacture of beer | brasserie artisanale, brasseries artisanales, brewery, breweries
F | plomberie, plombier, installation d'eau et de gaz, plumbing | plombier, plombiers, plomberie, plumber, plumbers, plumbing
F | chauffage, chauffagiste, climatisation, équipements thermiques, heat and air-conditioning | chauffagiste, chauffagistes, climatisation, chauffage
F | électricité, electricite, installation électrique, electrical installation | electricien, electriciens, electrician, electricians
F | menuiserie | menuisier, menuisiers, menuiserie, menuiseries
F | peinture, painting | peintre en batiment, peintres en batiment, peintres
F | maçonnerie, maconnerie | macon, macons, maconnerie
F | couverture, toiture, charpente, roofing | couvreur, couvreurs, toiture, charpentier, charpentiers, roofer, roofers
S, G | coiffure, coiffeur, hairdressing | coiffeur, coiffeurs, salon de coiffure, salons de coiffure, coiffure, hairdresser, hairdressers
S | beauté, esthétique, beauty | institut de beaute, instituts de beaute, estheticienne, estheticiennes, beauty salon, beauty salons
G | automobiles légers, garage, maintenance and repair of motor vehicles | garage, garages, garagiste, garagistes
G | pharmacie, produits pharmaceutiques, dispensing chemist | pharmacie, pharmacies, pharmacy
G | fleuriste, fleurs, florist | fleuriste, fleuristes, florist, florists
G | optique, opticien, optician | opticien, opticiens, optician, opticians
G | bijouterie, bijoux, jewellery | bijouterie, bijouteries, bijoutier, bijoutiers
G | habillement, vêtement, clothing | boutique de vetements, boutiques de vetements, magasin de vetements, magasins de vetements, pret a porter
G | vente à distance, e-commerce, internet, mail order | boutique en ligne, boutiques en ligne, vente en ligne, online store, online stores
L | agences immobilières, agence immobilière, intermédiation pour les activités immobilières, real estate agencies | agence immobiliere, agences immobilieres, agent immobilier, agents immobiliers, real estate agency, real estate agencies, real estate agents, estate agents
L, F | promotion immobilière, development of building projects | promoteur immobilier, promoteurs immobiliers, promotion immobiliere
M | comptable, comptabilité, accounting | cabinet comptable, cabinets comptables, expert comptable, experts comptables, expertise comptable, comptable, comptables, accountant, accountants, accounting firm, accounting firms
M | avocat, activités juridiques, solicitors, barristers | avocat, avocats, cabinet d avocats, cabinets d avocats, law firm, law firms, lawyers
M | notaire, activités juridiques | notaire, notaires
M | architecte, architecture, architectural | architecte, architectes, cabinet d architecte, cabinets d architectes, architect, architects
M | ingénierie, ingenierie, engineering | bureau d etudes, bureaux d etudes, ingenierie, engineering firm, engineering firms
M | publicité, communication, marketing, advertising | agence de communication, agences de communication, agence de com, agences de com, agence marketing, agences marketing, agence de publicite, agences de publicite, marketing agency, marketing agencies, advertising agency, advertising agencies
M | design | agence de design, agences de design, designer, designers, graphiste, graphistes
M | photographe, photographique, photographie, photographic | photographe, photographes, photographer, photographers
M | vétérinaire, veterinaire, veterinary | veterinaire, veterinaires, clinique veterinaire, cliniques veterinaires, vet, vets, veterinary clinics
M | conseil pour les affaires, conseil de gestion, consulting, management consultancy | cabinet de conseil, cabinets de conseil, consulting firm, consulting firms
J, M | web, programmation informatique, digital, computer programming, information technology consultancy | agence web, agences web, agence digitale, agences digitales, agence internet, web agency, web agencies, developpeur web, developpeurs web
J | logiciel, software, programmation informatique | editeur de logiciels, editeurs de logiciels, software publisher, software publishers
N | nettoyage, propreté, cleaning | nettoyage, entreprise de nettoyage, entreprises de nettoyage, societe de nettoyage, societes de nettoyage, cleaning company, cleaning companies
N | sécurité privée, security | securite privee, gardiennage, security company, security companies
N | paysagiste, paysager, landscape | paysagiste, paysagistes, jardinier, jardiniers, landscaper, landscapers
N | travail temporaire, interim, intérim, temporary employment | interim, agence d interim, agences d interim, temp agency, temp agencies
N | agence de voyage, agences de voyage, voyages, travel agency | agence de voyage, agences de voyage, agence de voyages, agences de voyages, travel agency, travel agencies
H | déménagement, demenagement, removal services | demenageur, demenageurs, demenagement
H | taxi | taxi, taxis, vtc
H | routiers de fret, routier de fret, freight transport by road | transporteur, transporteurs, transport routier
K | assurance, insurance | courtier en assurance, courtiers en assurance, courtier en assurances, courtiers en assurances, insurance broker, insurance brokers
P | formation, adult education | organisme de formation, organismes de formation, centre de formation, centres de formation
P | enseignement de la conduite, auto-école, auto école, auto ecole, driving school | auto ecole, auto ecoles, driving school, driving schools
Q | dentaire, dentist, dental | dentiste, dentistes, cabinet dentaire, cabinets dentaires, dentist, dentists
Q | médecin, médecine, general medical practice | medecin, medecins, cabinet medical, cabinets medicaux, doctors
Q | infirmier, infirmière | infirmier, infirmiers, infirmiere, infirmieres
Q | ambulance | ambulance, ambulances, ambulancier, ambulanciers
Q | jeunes enfants, crèche, creche, child day-care | creche, creches, micro creche, micro creches, nursery, nurseries
R | club, sport, fitness | club de sport, clubs de sport, salle de sport, salles de sport, club sportif, clubs sportifs, gym, gyms
S | associatives, association, membership organisations | association, associations, asso, assos
"""  # noqa: E501


def _parse(spec: str) -> dict[str, Trade]:
    out: dict[str, Trade] = {}
    for line in spec.strip().splitlines():
        sections, fragments, phrases = (
            tuple(x.strip() for x in part.split(",")) for part in line.split("|")
        )
        for phrase in phrases:
            out[phrase] = Trade(sections, fragments)
    return out


TRADES: dict[str, Trade] = _parse(_TRADES)

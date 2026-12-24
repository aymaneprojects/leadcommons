"""French places the registers do not spell one way: departments (a postal code prefix) and the
districts of Paris, Lyon and Marseille ("Paris 12", "Lyon 3eme")."""

from __future__ import annotations

import re

from pepite.enrich.titles import fold

# Postal code prefix -> name. Corsica's postal codes start with 20 (2A and 2B are not used there).
_DEPARTMENTS = """
01 Ain, 02 Aisne, 03 Allier, 04 Alpes-de-Haute-Provence, 05 Hautes-Alpes, 06 Alpes-Maritimes,
07 Ardèche, 08 Ardennes, 09 Ariège, 10 Aube, 11 Aude, 12 Aveyron, 13 Bouches-du-Rhône,
14 Calvados, 15 Cantal, 16 Charente, 17 Charente-Maritime, 18 Cher, 19 Corrèze, 20 Corse,
21 Côte-d'Or, 22 Côtes-d'Armor, 23 Creuse, 24 Dordogne, 25 Doubs, 26 Drôme, 27 Eure,
28 Eure-et-Loir, 29 Finistère, 30 Gard, 31 Haute-Garonne, 32 Gers, 33 Gironde, 34 Hérault,
35 Ille-et-Vilaine, 36 Indre, 37 Indre-et-Loire, 38 Isère, 39 Jura, 40 Landes, 41 Loir-et-Cher,
42 Loire, 43 Haute-Loire, 44 Loire-Atlantique, 45 Loiret, 46 Lot, 47 Lot-et-Garonne, 48 Lozère,
49 Maine-et-Loire, 50 Manche, 51 Marne, 52 Haute-Marne, 53 Mayenne, 54 Meurthe-et-Moselle,
55 Meuse, 56 Morbihan, 57 Moselle, 58 Nièvre, 59 Nord, 60 Oise, 61 Orne, 62 Pas-de-Calais,
63 Puy-de-Dôme, 64 Pyrénées-Atlantiques, 65 Hautes-Pyrénées, 66 Pyrénées-Orientales, 67 Bas-Rhin,
68 Haut-Rhin, 69 Rhône, 70 Haute-Saône, 71 Saône-et-Loire, 72 Sarthe, 73 Savoie, 74 Haute-Savoie,
75 Paris, 76 Seine-Maritime, 77 Seine-et-Marne, 78 Yvelines, 79 Deux-Sèvres, 80 Somme, 81 Tarn,
82 Tarn-et-Garonne, 83 Var, 84 Vaucluse, 85 Vendée, 86 Vienne, 87 Haute-Vienne, 88 Vosges,
89 Yonne, 90 Territoire de Belfort, 91 Essonne, 92 Hauts-de-Seine, 93 Seine-Saint-Denis,
94 Val-de-Marne, 95 Val-d'Oise, 971 Guadeloupe, 972 Martinique, 973 Guyane, 974 La Réunion,
976 Mayotte
"""
DEPARTMENTS: dict[str, str] = dict(d.split(maxsplit=1) for d in _DEPARTMENTS.split(","))


def _name_key(text: str) -> str:
    return " ".join(re.findall(r"[a-z0-9]+", fold(text)))


# Paris and Corse are found by their city and region; "Vienne" the town stays a town (rules.py).
DEPARTMENT_NAMES: dict[str, str] = {
    **{_name_key(name): code for code, name in DEPARTMENTS.items() if code not in ("20", "75")},
    "haute corse": "20",
    "corse du sud": "20",
    "reunion": "974",
}


def postal_prefix(text: str) -> str | None:
    """The postal code prefix for a typed "31", "2A", "31000" or "Haute-Garonne", else None."""
    t = _name_key(text)
    t = "20" if t in ("2a", "2b") else t
    if t in DEPARTMENTS:
        return t
    if re.fullmatch(r"[0-9]{5}", t) and (t[:2] in DEPARTMENTS or t[:2] in ("97", "98")):
        return t
    return DEPARTMENT_NAMES.get(t)


def postal_label(prefix: str) -> str:
    name = DEPARTMENTS.get(prefix)
    return f"{name} ({prefix})" if name else prefix


_DISTRICT = r"(paris|lyon|marseille)[ -]0?\d{1,2}(?:er|e|eme|ème)?(?: arrondissement)?"
_DISTRICT_RE = re.compile(_DISTRICT)
DISTRICT_SQL = f"regexp_full_match(value_lc, '{_DISTRICT}')"


def city_of(city: str) -> str:
    """The city of a district in lower case ("lyon 3eme" -> "lyon"); other names unchanged."""
    m = _DISTRICT_RE.fullmatch(city)
    return m[1] if m else city


# Districts by city: postal code of the first one, how many.
_DISTRICTS = {"paris": (75000, 20), "lyon": (69000, 9), "marseille": (13000, 16)}


def district_postal(city: str, word: str) -> str | None:
    """("paris", "11e") -> "75011"."""
    base, count = _DISTRICTS.get(city.lower(), (0, 0))
    m = re.fullmatch(r"0?(\d{1,2})(?:er|e|eme)?", word)
    return f"{base + int(m[1]):05d}" if m and 1 <= int(m[1]) <= count else None

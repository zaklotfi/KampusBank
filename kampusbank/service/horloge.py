"""Horloge injectable : les tests peuvent fixer l'heure (utile pour RG3 et l'historique)."""

from __future__ import annotations

from collections.abc import Callable
from datetime import datetime

Horloge = Callable[[], datetime]
"""Fonction qui renvoie l'heure courante. Par défaut : datetime.now."""

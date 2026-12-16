"""Persistance isolée derrière la classe abstraite Depot (EC6)."""

from kampusbank.persistance.depot import Depot
from kampusbank.persistance.depot_json import DepotJson
from kampusbank.persistance.depot_memoire import DepotMemoire

__all__ = ["Depot", "DepotJson", "DepotMemoire"]

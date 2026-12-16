"""Interface Tkinter en MVC (EC8). À implémenter : bloc E.

Règles :
- vues (tkinter) : affichage et saisie seulement, aucune règle de gestion ;
- contrôleurs : reçoivent les services dans leur constructeur, attrapent
  KampusBankError et demandent à la vue d'afficher e.args[0] ;
- jamais d'import de kampusbank.persistance ici (EC1).

En attendant les vrais services, les contrôleurs peuvent être testés avec
des services bidon qui ont les mêmes méthodes.
"""

"""Interface Tkinter en MVC (EC8).

- vues/ : écrans tkinter, affichage et saisie seulement, aucune règle de gestion ;
- controleurs/ : reçoivent les services dans leur constructeur, attrapent
  KampusBankError et demandent à la vue d'afficher le message (EC4) ;
- presentation.py, export_csv.py : mise en forme des données, sans tkinter ;
- application.py : fenêtre principale et passage d'un écran à l'autre.

Jamais d'import de kampusbank.persistance ici (EC1).
"""

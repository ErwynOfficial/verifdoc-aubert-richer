import click

'''click.Choice restreint l'entrée à une liste de chaînes prédéfinies. 
Avec case_sensitive=False, la casse saisie par l'utilisateur est ignorée (RAPIDE, Rapide ou rapide sont acceptés) et la valeur retournée est automatiquement normalisée selon la casse définie dans la liste.
Sur powershell (exemple): py essai2.py RAPIDE'''

@click.command()
@click.argument(
    "vitesse",
    type=click.Choice(["lent", "normal", "rapide"], case_sensitive=False)
)
def choisir_vitesse(vitesse):
    click.echo(f"Mode sélectionné : {vitesse}")

if __name__ == "__main__":
    choisir_vitesse()
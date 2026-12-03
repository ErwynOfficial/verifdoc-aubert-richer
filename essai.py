import click

'''Cette fonction permet de borner une valeur entière entre 0 et 10.
Sur le PowerShell, l'utilisateur doit entrer py essai.py -n valeur, où valeur est un entier compris entre 0 et 10.
Sinon on ramène la valeur à la borne la plus proche.'''

@click.command() #transforme la fonction python en une commande CLI
@click.option(
    "-n",
    type=click.IntRange(0, 10, clamp=True),
    default=5,
    help="Un entier borné entre 0 et 10."
)
def borner_valeur(n):
    click.echo(f"Valeur retenue : {n}")

if __name__ == "__main__":
    borner_valeur()
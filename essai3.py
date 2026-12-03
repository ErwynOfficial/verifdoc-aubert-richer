import click

'''La méthode @groupe.command() permet d'attacher des sous-commandes à un groupe principal créé avec @click.group(), 
structurant ainsi une CLI multi-commandes (sur le modèle de git commit ou git push).
Sur Powershell exemple : py essai3.py saluer --nom Alice ou py essai3.py statut'''


@click.group()
def cli():
    """Outil principal regroupant plusieurs sous-commandes."""
    pass

@cli.command()
@click.option("--nom", default="Monde", help="Nom à saluer.")
def saluer(nom):
    """Affiche un message de bienvenue."""
    click.echo(f"Bonjour, {nom} !")

@cli.command()
def statut():
    """Affiche l'état du système."""
    click.echo("Système opérationnel.")

if __name__ == "__main__":
    cli()
import click
from app import create_app, db
from app.models import User

app = create_app()


@app.cli.command("seed")
def seed():
    """Maak de standaard admin gebruiker aan (als die nog niet bestaat)."""
    existing = User.query.filter_by(username="admin").first()
    if existing:
        click.echo("Admin gebruiker bestaat al.")
        return
    admin = User(username="admin", name="Beheerder")
    admin.set_password("ncc1701b")
    db.session.add(admin)
    db.session.commit()
    click.echo("Admin aangemaakt: gebruikersnaam=admin, wachtwoord=ncc1701b")


if __name__ == "__main__":
    app.run(debug=True, port=5000)

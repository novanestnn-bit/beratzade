"""Provision the first Beratzade owner from a trusted backend session.

Run with PRODUCTION=true and the Neon DATABASE_URL configured. This command
prompts interactively for the owner's email and password; it has no defaults,
does not print credentials, and refuses any database other than Neon.
"""

from getpass import getpass

from sqlmodel import Session, select

from app import models, security
from app.contact_validation import normalize_email_address
from app.db import engine
from app.seeds.seed_beratzade_menu import TENANT_ID, TENANT_NAME, TENANT_SLUG, normalize_name
from app.settings import settings


def run() -> None:
    if not settings.is_production:
        raise RuntimeError("Owner provisioning is restricted to an explicitly configured production target.")
    if not engine.url.host or not engine.url.host.lower().endswith(".neon.tech"):
        raise RuntimeError("Refusing owner provisioning: DATABASE_URL is not a Neon endpoint.")

    email = normalize_email_address(input("Owner email: ").strip())
    password = getpass("New owner password (12-128 characters): ")
    confirmation = getpass("Confirm new owner password: ")
    if len(password) < 12 or len(password) > 128:
        raise ValueError("Password must be between 12 and 128 characters.")
    if password != confirmation:
        raise ValueError("Passwords do not match.")

    with Session(engine) as session:
        tenant = session.get(models.Tenant, TENANT_ID)
        if (
            tenant is None
            or normalize_name(tenant.name) != normalize_name(TENANT_NAME)
            or tenant.public_slug != TENANT_SLUG
        ):
            raise RuntimeError("Expected Beratzade tenant 89 and its public slug; refusing owner creation.")

        existing = session.exec(
            select(models.User).where(models.User.tenant_id == TENANT_ID)
        ).first()
        if existing is not None:
            raise RuntimeError("A Beratzade user already exists; refusing to create another owner.")

        existing_email = session.exec(
            select(models.User).where(models.User.email == email)
        ).first()
        if existing_email is not None:
            raise RuntimeError("This email is already registered; refusing owner creation.")

        session.add(
            models.User(
                email=email,
                hashed_password=security.get_password_hash(password),
                role=models.UserRole.owner,
                tenant_id=TENANT_ID,
            )
        )
        session.commit()

    print("Beratzade owner account created successfully. Credentials were not displayed.")


if __name__ == "__main__":
    run()

import argparse
from getpass import getpass

from auth.auth import password_hash
from db.database import get_engine
from models import User
from sqlmodel import Session, SQLModel, select


def main():
    parser = argparse.ArgumentParser(description="Manage the application database")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("init-db", help="Create missing database tables")
    create_user = commands.add_parser("create-user", help="Create a login user")
    create_user.add_argument("username")
    args = parser.parse_args()

    if args.command == "init-db":
        SQLModel.metadata.create_all(get_engine())
        print("Database tables created.")
        return

    if not 1 <= len(args.username) <= 100:
        parser.error("username must be between 1 and 100 characters")
    password = getpass("Password: ")
    if not 1 <= len(password) <= 1024:
        parser.error("password must be between 1 and 1024 characters")
    if password != getpass("Confirm password: "):
        parser.error("passwords do not match")
    with Session(get_engine()) as session:
        if session.exec(select(User).where(User.username == args.username)).first():
            parser.error("username already exists")
        session.add(User(username=args.username, password_hash=password_hash.hash(password)))
        session.commit()
    print("User created.")


if __name__ == "__main__":
    main()

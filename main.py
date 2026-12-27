
from config.settings import create_project_directories

from core.database import initialize_database

from gui.app import CoreBankATM


def main():

    # Step 1: Create required directories

    create_project_directories()

    # Step 2: Initialize database

    initialize_database()

    # Step 3: Start ATM application

    application = CoreBankATM()

    application.run()


if __name__ == "__main__":

    main()

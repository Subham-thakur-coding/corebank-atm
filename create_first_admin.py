from getpass import getpass

from modules.admins import bootstrap_super_admin


def main():

    print("=" * 40)
    print("     COREBANK ATM")
    print("   FIRST ADMIN SETUP")
    print("=" * 40)

    username = input("Enter admin username: ").strip()

    full_name = input("Enter full name: ").strip()

    password = getpass("Enter admin password: ")

    confirm_password = getpass("Confirm admin password: ")

    if password != confirm_password:
        print("\nPasswords do not match.")
        return

    try:

        admin = bootstrap_super_admin(
            username=username,
            password=password,
            full_name=full_name
        )

        print("\nSuper Admin created successfully!")

        print(f"Username: {admin['username']}")
        print(f"Name: {admin['full_name']}")
        print(f"Role: {admin['role']}")
        print(f"Status: {admin['status']}")

    except Exception as error:

        print("\nAdmin creation failed:")
        print(error)


if __name__ == "__main__":
    main()
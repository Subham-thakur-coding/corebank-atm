
from modules.beneficiaries import (
    add_beneficiary,
    get_customer_beneficiaries,
    delete_beneficiary
)
from modules.transfers import transfer_funds
import tkinter as tk
from tkinter import ttk, messagebox

from config.settings import (
    APP_NAME,
    APP_VERSION,
    WINDOW_TITLE,
    WINDOW_WIDTH,
    WINDOW_HEIGHT,
    MIN_WINDOW_WIDTH,
    MIN_WINDOW_HEIGHT,
    THEME,
    FONT_FAMILY,
    FONT_SIZE_NORMAL,
    FONT_SIZE_MEDIUM,
    FONT_SIZE_LARGE,
    FONT_SIZE_TITLE
)

from modules.transactions import (
    withdraw,
    deposit_cash,
    generate_deposit_receipt,
    get_account_transactions
)
from modules.authentication import authenticate_card

from modules.sessions import (
    create_session,
    validate_session,
    logout_session
)

from modules.customers import (
    register_customer,
    list_customers,
    search_customers,
    get_customer_by_id,
    set_customer_status
)

from modules.admins import (
    authenticate_admin,
    check_admin_permission,
    list_admins,
    create_admin,
    update_admin_status,
    update_admin_role,
    delete_admin
)

from modules.accounts import (
    create_account,
    get_customer_accounts,
    list_accounts,
    get_account_by_id,
    get_account_balance,
    set_account_status
)

from modules.cards import (
    issue_card,
    get_card_by_id,
    get_card_by_number,
    get_account_cards,
    set_card_status,
    list_cards
)

from modules.atm_inventory import (
    get_inventory,
    load_cash,
    remove_cash
)

from modules.reports import (
    get_transaction_report,
    get_daily_transaction_summary,
    get_audit_log_report,
    get_admin_activity_report
)

class CoreBankATM:

    def __init__(self):

        self.root = tk.Tk()

        self.root.title(WINDOW_TITLE)
        self.root.geometry(f"{WINDOW_WIDTH}x{WINDOW_HEIGHT}")
        self.root.minsize(MIN_WINDOW_WIDTH, MIN_WINDOW_HEIGHT)
        self.root.configure(bg=THEME["background"])

        self.root.protocol(
            "WM_DELETE_WINDOW",
            self.close_application
        )

        # Current login information
        self.customer_session = None
        self.admin_user = None

        self.setup_styles()
        self.create_main_layout()
        self.show_home()

    # ======================================
    # APPLICATION STYLING
    # ======================================

    def setup_styles(self):

        self.style = ttk.Style()
        self.style.theme_use("clam")

        self.style.configure(
            "TFrame",
            background=THEME["background"]
        )

        self.style.configure(
            "TLabel",
            background=THEME["background"],
            foreground=THEME["text"],
            font=(FONT_FAMILY, FONT_SIZE_NORMAL)
        )

        self.style.configure(
            "TButton",
            font=(FONT_FAMILY, FONT_SIZE_NORMAL),
            padding=10,
            background=THEME["surface_light"],
            foreground=THEME["text"],
            borderwidth=0
        )

        self.style.map(
            "TButton",
            background=[
                ("active", THEME["primary"]),
                ("pressed", THEME["primary_hover"])
            ],
            foreground=[
                ("active", THEME["text"])
            ]
        )

    # ======================================
    # MAIN APPLICATION LAYOUT
    # ======================================

    def create_main_layout(self):

        self.main_container = tk.Frame(
            self.root,
            bg=THEME["background"]
        )

        self.main_container.pack(
            fill="both",
            expand=True
        )

        self.create_sidebar()

        self.content = tk.Frame(
            self.main_container,
            bg=THEME["background"]
        )

        self.content.pack(
            side="right",
            fill="both",
            expand=True
        )

    # ======================================
    # SIDEBAR
    # ======================================

    def create_sidebar(self):

        self.sidebar = tk.Frame(
            self.main_container,
            bg=THEME["surface"],
            width=230
        )

        self.sidebar.pack(
            side="left",
            fill="y"
        )

        self.sidebar.pack_propagate(False)

        tk.Label(
            self.sidebar,
            text="COREBANK",
            bg=THEME["surface"],
            fg=THEME["text"],
            font=(FONT_FAMILY, FONT_SIZE_LARGE, "bold")
        ).pack(
            anchor="w",
            padx=22,
            pady=(30, 5)
        )

        tk.Label(
            self.sidebar,
            text="ATM BANKING SYSTEM",
            bg=THEME["surface"],
            fg=THEME["text_secondary"],
            font=(FONT_FAMILY, 9)
        ).pack(
            anchor="w",
            padx=22,
            pady=(0, 25)
        )

        self.create_navigation_button(
            "Dashboard",
            self.show_home
        )

        self.create_navigation_button(
            "Customer ATM",
            self.show_customer_login
        )

        self.create_navigation_button(
            "Admin Panel",
            self.show_admin_login
        )

        tk.Frame(
            self.sidebar,
            bg=THEME["border"],
            height=1
        ).pack(
            fill="x",
            padx=15,
            pady=20
        )

        tk.Label(
            self.sidebar,
            text=f"Version {APP_VERSION}",
            bg=THEME["surface"],
            fg=THEME["text_secondary"],
            font=(FONT_FAMILY, 9)
        ).pack(
            side="bottom",
            anchor="w",
            padx=22,
            pady=20
        )

    def create_navigation_button(self, title, command):

        button = tk.Button(
            self.sidebar,
            text=title,
            anchor="w",
            bg=THEME["surface"],
            fg=THEME["text_secondary"],
            activebackground=THEME["primary"],
            activeforeground=THEME["text"],
            font=(FONT_FAMILY, FONT_SIZE_NORMAL),
            relief="flat",
            borderwidth=0,
            padx=22,
            pady=13,
            cursor="hand2",
            command=command
        )

        button.pack(
            fill="x",
            padx=10,
            pady=3
        )

    # ======================================
    # CONTENT HELPERS
    # ======================================

    def clear_content(self):

        # Remove the previous screen's keyboard shortcut.
        self.root.unbind("<Return>")

        for widget in self.content.winfo_children():
            widget.destroy()

    def create_header(self, title):

        header = tk.Frame(
            self.content,
            bg=THEME["surface"],
            height=75
        )

        header.pack(fill="x")
        header.pack_propagate(False)

        tk.Label(
            header,
            text=title,
            bg=THEME["surface"],
            fg=THEME["text"],
            font=(FONT_FAMILY, FONT_SIZE_MEDIUM, "bold")
        ).pack(
            side="left",
            padx=30
        )

        tk.Label(
            header,
            text="SYSTEM ONLINE",
            bg=THEME["surface"],
            fg=THEME["success"],
            font=(FONT_FAMILY, 10, "bold")
        ).pack(
            side="right",
            padx=30
        )

    def create_page_container(self):

        page = tk.Frame(
            self.content,
            bg=THEME["background"]
        )

        page.pack(
            fill="both",
            expand=True,
            padx=35,
            pady=35
        )

        return page

    # ======================================
    # SCROLLABLE PAGE CONTAINER
    # ======================================

    def create_scrollable_page_container(self):

        container = tk.Frame(
            self.content,
            bg=THEME["background"]
        )

        container.pack(
            fill="both",
            expand=True
        )

        canvas = tk.Canvas(
            container,
            bg=THEME["background"],
            highlightthickness=0
        )

        scrollbar = ttk.Scrollbar(
            container,
            orient="vertical",
            command=canvas.yview
        )

        canvas.configure(
            yscrollcommand=scrollbar.set
        )

        scrollbar.pack(
            side="right",
            fill="y"
        )

        canvas.pack(
            side="left",
            fill="both",
            expand=True
        )

        page = tk.Frame(
            canvas,
            bg=THEME["background"]
        )

        window_id = canvas.create_window(
            (0, 0),
            window=page,
            anchor="nw"
        )

        # Update scroll area when page content changes.

        page.bind(
            "<Configure>",
            lambda event: canvas.configure(
                scrollregion=canvas.bbox("all")
            )
        )

        # Keep the page width equal to the canvas width.

        canvas.bind(
            "<Configure>",
            lambda event: canvas.itemconfigure(
                window_id,
                width=event.width
            )
        )

        return page

    def create_label(
        self,
        parent,
        text,
        size=FONT_SIZE_NORMAL,
        color=None,
        bold=False
    ):

        return tk.Label(
            parent,
            text=text,
            bg=parent.cget("bg"),
            fg=color or THEME["text"],
            font=(
                FONT_FAMILY,
                size,
                "bold" if bold else "normal"
            )
        )

    def create_entry(
        self,
        parent,
        show=None
    ):

        entry = tk.Entry(
            parent,
            font=(FONT_FAMILY, FONT_SIZE_MEDIUM),
            bg=THEME["surface_light"],
            fg=THEME["text"],
            insertbackground=THEME["text"],
            relief="flat",
            show=show
        )

        entry.pack(
            fill="x",
            ipady=10,
            pady=(7, 18)
        )

        return entry

    def create_button(
        self,
        parent,
        text,
        command,
        color=None
    ):

        return tk.Button(
            parent,
            text=text,
            command=command,
            bg=color or THEME["primary"],
            fg=THEME["text"],
            activebackground=THEME["primary_hover"],
            activeforeground=THEME["text"],
            font=(FONT_FAMILY, FONT_SIZE_NORMAL, "bold"),
            relief="flat",
            borderwidth=0,
            padx=20,
            pady=12,
            cursor="hand2"
        )

    # ======================================
    # HOME DASHBOARD
    # ======================================

    def show_home(self):

        self.clear_content()

        self.create_header("ATM Management Dashboard")

        page = self.create_page_container()

        self.create_label(
            page,
            "Welcome to CoreBank",
            FONT_SIZE_TITLE,
            bold=True
        ).pack(anchor="w")

        self.create_label(
            page,
            "Your banking simulation environment.",
            color=THEME["text_secondary"]
        ).pack(
            anchor="w",
            pady=(8, 30)
        )

        self.create_dashboard_card(
            page,
            "CUSTOMER ATM",
            "Access ATM services using your card number and PIN.",
            "Open Customer ATM",
            self.show_customer_login
        )

        self.create_dashboard_card(
            page,
            "ADMINISTRATION",
            "Access the banking administration dashboard.",
            "Open Admin Panel",
            self.show_admin_login
        )

        self.create_dashboard_card(
            page,
            "APPLICATION STATUS",
            "Database initialized. Backend modules connected.",
            "View Dashboard",
            self.show_home
        )

    def create_dashboard_card(
        self,
        parent,
        title,
        description,
        button_text,
        command
    ):

        card = tk.Frame(
            parent,
            bg=THEME["surface"],
            highlightbackground=THEME["border"],
            highlightthickness=1
        )

        card.pack(
            fill="x",
            pady=10
        )

        self.create_label(
            card,
            title,
            FONT_SIZE_MEDIUM,
            THEME["primary"],
            True
        ).pack(
            anchor="w",
            padx=22,
            pady=(20, 8)
        )

        self.create_label(
            card,
            description,
            color=THEME["text_secondary"]
        ).pack(
            anchor="w",
            padx=22,
            pady=(0, 15)
        )

        self.create_button(
            card,
            button_text,
            command
        ).pack(
            anchor="w",
            padx=22,
            pady=(0, 20)
        )

    # ======================================
    # CUSTOMER LOGIN SCREEN
    # ======================================

    def show_customer_login(self):

        if self.customer_session is not None:
            messagebox.showinfo(
                "Customer Session",
                "A customer is already logged in."
            )
            self.show_customer_dashboard()
            return

        self.clear_content()

        self.create_header("Customer ATM Login")

        page = self.create_page_container()

        self.create_label(
            page,
            "Welcome to CoreBank ATM",
            FONT_SIZE_TITLE,
            bold=True
        ).pack(anchor="w")

        self.create_label(
            page,
            "Enter your ATM card details to continue.",
            color=THEME["text_secondary"]
        ).pack(
            anchor="w",
            pady=(8, 25)
        )

        form = tk.Frame(
            page,
            bg=THEME["surface"],
            padx=30,
            pady=30
        )

        form.pack(
            anchor="nw",
            fill="x"
        )

        self.create_label(
            form,
            "ATM Card Number",
            bold=True
        ).pack(anchor="w")

        self.card_entry = self.create_entry(form)

        self.create_label(
            form,
            "ATM PIN",
            bold=True
        ).pack(anchor="w")

        self.pin_entry = self.create_entry(
            form,
            show="*"
        )

        self.create_button(
            form,
            "Login to ATM",
            self.customer_login
        ).pack(
            fill="x",
            pady=(5, 10)
        )

        self.create_button(
            form,
            "Create New Bank Account",
            self.show_customer_registration,
            THEME["success"]
        ).pack(
            fill="x",
            pady=(5, 10)
)

        self.create_label(
            form,
            "Your card may be temporarily locked after 3 incorrect PIN attempts.",
            9,
            THEME["text_secondary"]
        ).pack(
            anchor="w",
            pady=(8, 0)
        )

        self.card_entry.focus_set()

        self.root.bind(
            "<Return>",
            self.handle_customer_enter
        )

    def handle_customer_enter(self, event):

        if self.card_entry.winfo_exists():
            self.customer_login()

    def customer_login(self):

        card_number = self.card_entry.get().strip()
        pin = self.pin_entry.get().strip()

        if not card_number or not pin:
            messagebox.showwarning(
                "Missing Information",
                "Please enter your card number and PIN."
            )
            return

        try:

            # Step 1: Authenticate card and PIN.
            authenticated_customer = authenticate_card(
                card_number,
                pin
            )

            # Step 2: Create secure ATM session.
            session = create_session(
                authenticated_customer
            )

            self.customer_session = {
                "session_token": session["session_token"],
                "customer": authenticated_customer
            }

            self.root.unbind("<Return>")

            messagebox.showinfo(
                "Login Successful",
                "Welcome to CoreBank ATM."
            )

            self.show_customer_dashboard()

        except Exception as error:

            messagebox.showerror(
                "Customer Login Failed",
                str(error)
            )


    # ======================================
    # NEW CUSTOMER REGISTRATION SCREEN
    # ======================================

    def show_customer_registration(self):

        self.clear_content()

        self.create_header("Open a New Bank Account")

        page = self.create_scrollable_page_container()

        self.create_label(
            page,
            "Become a CoreBank Customer",
            FONT_SIZE_TITLE,
            bold=True
        ).pack(anchor="w")

        self.create_label(
            page,
            "Enter your details to create your bank account.",
            color=THEME["text_secondary"]
        ).pack(
            anchor="w",
            pady=(8, 20)
        )

        form = tk.Frame(
            page,
            bg=THEME["surface"],
            padx=25,
            pady=25
        )

        form.pack(
            fill="x",
            pady=10
        )

        self.create_label(
            form,
            "Full Name",
            bold=True
        ).pack(anchor="w")

        self.registration_name_entry = self.create_entry(form)

        self.create_label(
            form,
            "Email Address",
            bold=True
        ).pack(anchor="w")

        self.registration_email_entry = self.create_entry(form)

        self.create_label(
            form,
            "Phone Number",
            bold=True
        ).pack(anchor="w")

        self.registration_phone_entry = self.create_entry(form)

        self.create_label(
            form,
            "Account Type",
            bold=True
        ).pack(anchor="w")

        self.registration_account_type = ttk.Combobox(
            form,
            values=("SAVINGS", "CURRENT"),
            state="readonly",
            font=(FONT_FAMILY, 11)
        )

        self.registration_account_type.pack(
            fill="x",
            pady=(7, 18)
        )

        self.registration_account_type.set("SAVINGS")

        self.create_button(
            form,
            "Create Bank Account",
            self.process_customer_registration,
            THEME["success"]
        ).pack(
            fill="x",
            pady=(5, 10)
        )

        self.create_button(
            form,
            "Back to ATM Login",
            self.show_customer_login,
            THEME["surface_light"]
        ).pack(fill="x")

        self.registration_name_entry.focus_set()


    # ======================================
    # PROCESS NEW CUSTOMER REGISTRATION
    # ======================================

    def process_customer_registration(self):

        full_name = (
            self.registration_name_entry.get().strip()
        )

        email = (
            self.registration_email_entry.get().strip()
        )

        phone = (
            self.registration_phone_entry.get().strip()
        )

        account_type = (
            self.registration_account_type.get().strip().upper()
        )

        # Validate required information.

        if not full_name or not email or not phone:

            messagebox.showwarning(
                "Missing Information",
                "Please complete all customer information."
            )
            return

        if account_type not in ("SAVINGS", "CURRENT"):

            messagebox.showwarning(
                "Invalid Account Type",
                "Please select SAVINGS or CURRENT."
            )
            return

        confirmation = messagebox.askyesno(
            "Confirm Registration",
            (
                f"Customer Name: {full_name}\n"
                f"Email: {email}\n"
                f"Phone: {phone}\n"
                f"Account Type: {account_type}\n\n"
                "Opening Balance: Rs. 0.00\n\n"
                "Create this customer and bank account?"
            )
        )

        if not confirmation:
            return

        try:

            # STEP 1: Register the customer.

            customer = register_customer(
                full_name=full_name,
                email=email,
                phone=phone
            )

            customer_id = customer["id"]

            # STEP 2: Create the bank account.

            account = create_account(
                customer_id=customer_id,
                account_type=account_type
            )

            # STEP 3: Issue an ATM card.

            card = issue_card(
                account["id"]
            )

            # Display the generated credentials once.

            credentials = (
                "CUSTOMER REGISTRATION SUCCESSFUL!\n\n"
                f"Customer Name: {full_name}\n"
                f"Customer ID: {customer_id}\n\n"
                f"Account Number: {account['account_number']}\n"
                f"Account Type: {account_type}\n"
                "Opening Balance: Rs. 0.00\n\n"
                f"ATM Card Number: {card['card_number']}\n"
                f"Initial ATM PIN: {card['initial_pin']}\n\n"
                "IMPORTANT:\n"
                "Save your ATM card number and PIN securely.\n"
                "Never share your PIN with anyone.\n"
                "Change your initial PIN after your first login."
            )

            messagebox.showinfo(
                "Account Created Successfully",
                credentials
            )

            self.show_customer_login()

        except Exception as error:

            messagebox.showerror(
                "Registration Failed",
                (
                    f"{error}\n\n"
                    "If customer registration succeeded but a later "
                    "step failed, contact an administrator before "
                    "trying again. A customer record may already exist."
                )
            )

    # ======================================
    # VALIDATE CUSTOMER SESSION
    # ======================================

    def get_valid_customer_session(self):

        if self.customer_session is None:
            return None

        token = self.customer_session["session_token"]

        try:

            session_data = validate_session(token)

            # Update customer information with fresh database data.
            self.customer_session["customer"] = session_data

            return session_data

        except Exception as error:

            self.customer_session = None

            messagebox.showwarning(
                "ATM Session Expired",
                f"{error}\n\nPlease login again."
            )

            self.show_home()

            return None

    # ======================================
    # CUSTOMER DASHBOARD
    # ======================================

    def show_customer_dashboard(self):

        if self.customer_session is None:
            self.show_customer_login()
            return

        # Validate session and retrieve latest account information.
        customer = self.get_valid_customer_session()

        if customer is None:
            return

        self.clear_content()

        balance = customer["balance_paise"] / 100

        self.create_header("Customer ATM Dashboard")

        page = self.create_scrollable_page_container()

        self.create_label(
            page,
            f"Welcome, {customer['customer_name']}",
            FONT_SIZE_TITLE,
            bold=True
        ).pack(anchor="w")

        self.create_label(
            page,
            "You are successfully logged in.",
            color=THEME["success"]
        ).pack(
            anchor="w",
            pady=(8, 25)
        )

        self.create_dashboard_card(
            page,
            "MY BANK ACCOUNTS",
            "View all your bank accounts and account details.",
            "Account Information",
            self.show_customer_account_information
        )

        self.create_dashboard_card(
            page,
            "AVAILABLE BALANCE",
            f"Rs. {balance:,.2f}",
            "Refresh Balance",
            self.show_customer_dashboard
        )

        self.create_dashboard_card(
            page,
            "CASH WITHDRAWAL",
            "Withdraw cash from your bank account.",
            "Withdraw Cash",
            self.show_withdrawal_screen
        )

        self.create_dashboard_card(
            page,
            "CASH DEPOSIT",
            "Deposit cash into your bank account.",
            "Deposit Cash",
            self.show_deposit_screen
        )

        self.create_dashboard_card(
            page,
            "FUND TRANSFER",
            "Transfer money to your saved beneficiaries.",
            "Transfer Money",
            self.show_transfer_screen
        )

        self.create_dashboard_card(
            page,
            "BENEFICIARY MANAGEMENT",
            "Add, view and remove saved bank beneficiaries.",
            "Manage Beneficiaries",
            self.show_beneficiary_screen
        )

        self.create_dashboard_card(
            page,
            "TRANSACTION HISTORY",
            "View your recent deposits, withdrawals and fund transfers.",
            "View Transactions",
            self.show_transaction_history
        )

        self.create_label(
            page,
            "Your account balance is retrieved from the database.",
            color=THEME["text_secondary"]
        ).pack(
            anchor="w",
            pady=15
        )

        self.create_button(
            page,
            "Logout",
            self.customer_logout,
            THEME["danger"]
        ).pack(
            anchor="w",
            pady=10
        )


    # ======================================
    # CUSTOMER ACCOUNT INFORMATION
    # ======================================

    def show_customer_account_information(self):

        customer = self.get_valid_customer_session()

        if customer is None:
            return

        self.clear_content()

        self.create_header("My Bank Accounts")

        page = self.create_scrollable_page_container()

        self.create_label(
            page,
            "All My Bank Accounts",
            FONT_SIZE_TITLE,
            bold=True
        ).pack(anchor="w")

        self.create_label(
            page,
            f"Customer: {customer['customer_name']}",
            color=THEME["text_secondary"]
        ).pack(
            anchor="w",
            pady=(8, 5)
        )

        self.create_label(
            page,
            "All accounts registered under your customer profile.",
            color=THEME["text_secondary"]
        ).pack(
            anchor="w",
            pady=(0, 15)
        )

        # ----------------------------------
        # LOAD CUSTOMER ACCOUNTS
        # ----------------------------------

        try:

            accounts = get_customer_accounts(
                customer["customer_id"]
            )

            self.customer_accounts_cache = {
                account["id"]: account
                for account in accounts
            }

        except Exception as error:

            messagebox.showerror(
                "Account Loading Error",
                str(error)
            )
            return

        # ----------------------------------
        # ACCOUNT COUNT
        # ----------------------------------

        self.create_label(
            page,
            f"Total Bank Accounts: {len(accounts)}",
            FONT_SIZE_MEDIUM,
            THEME["success"],
            True
        ).pack(
            anchor="w",
            pady=(0, 15)
        )

        # ----------------------------------
        # ACCOUNT TABLE
        # ----------------------------------

        table_frame = tk.Frame(
            page,
            bg=THEME["surface"]
        )

        table_frame.pack(
            fill="x",
            pady=(0, 15)
        )

        columns = (
            "account_number",
            "account_type",
            "balance",
            "status"
        )

        self.customer_account_tree = ttk.Treeview(
            table_frame,
            columns=columns,
            show="headings",
            height=7
        )

        headings = {
            "account_number": "Account Number",
            "account_type": "Account Type",
            "balance": "Available Balance (Rs.)",
            "status": "Account Status"
        }

        widths = {
            "account_number": 180,
            "account_type": 130,
            "balance": 180,
            "status": 120
        }

        for column in columns:

            self.customer_account_tree.heading(
                column,
                text=headings[column]
            )

            self.customer_account_tree.column(
                column,
                width=widths[column],
                anchor="center"
            )

        scrollbar = ttk.Scrollbar(
            table_frame,
            orient="vertical",
            command=self.customer_account_tree.yview
        )

        self.customer_account_tree.configure(
            yscrollcommand=scrollbar.set
        )

        self.customer_account_tree.pack(
            side="left",
            fill="x",
            expand=True,
            padx=(10, 0),
            pady=10
        )

        scrollbar.pack(
            side="right",
            fill="y",
            padx=(0, 10),
            pady=10
        )

        # ----------------------------------
        # DISPLAY ALL ACCOUNTS
        # ----------------------------------

        for account in accounts:

            balance = account["balance_paise"] / 100

            self.customer_account_tree.insert(
                "",
                tk.END,
                iid=str(account["id"]),
                values=(
                    account["account_number"],
                    account["account_type"],
                    f"{balance:,.2f}",
                    account["status"]
                )
            )

        # ----------------------------------
        # SELECTED ACCOUNT DETAILS
        # ----------------------------------

        details_frame = tk.Frame(
            page,
            bg=THEME["surface"],
            padx=20,
            pady=20
        )

        details_frame.pack(
            fill="x",
            pady=(0, 15)
        )

        self.create_label(
            details_frame,
            "Account Details",
            FONT_SIZE_MEDIUM,
            THEME["primary"],
            True
        ).pack(anchor="w")

        self.customer_account_details_label = tk.Label(
            details_frame,
            text="Select an account from the table to view its details.",
            bg=THEME["surface"],
            fg=THEME["text_secondary"],
            font=(FONT_FAMILY, FONT_SIZE_NORMAL),
            justify="left",
            anchor="w"
        )

        self.customer_account_details_label.pack(
            fill="x",
            pady=12
        )

        # ----------------------------------
        # ISSUE NEW ATM CARD
        # ----------------------------------

        self.create_button(
            details_frame,
            "Issue New ATM Card",
            self.process_customer_issue_card,
            THEME["success"]
        ).pack(
            anchor="w",
            pady=(10, 5)
        )

        self.customer_account_tree.bind(
            "<<TreeviewSelect>>",
            self.show_selected_customer_account_details
        )

        # ----------------------------------
        # ACTION BUTTONS
        # ----------------------------------

        action_frame = tk.Frame(
            page,
            bg=THEME["background"]
        )

        action_frame.pack(
            fill="x",
            pady=10
        )

        self.create_button(
            action_frame,
            "Refresh Accounts",
            self.show_customer_account_information
        ).pack(
            side="left",
            padx=(0, 10)
        )

        self.create_button(
            action_frame,
            "Back to Dashboard",
            self.show_customer_dashboard,
            THEME["surface_light"]
        ).pack(side="left")

        if not accounts:

            self.customer_account_details_label.config(
                text="No bank accounts found."
            )



    # ======================================
    # SELECTED CUSTOMER ACCOUNT DETAILS
    # ======================================

    def show_selected_customer_account_details(self, event=None):

        customer = self.get_valid_customer_session()

        if customer is None:
            return

        selected = self.customer_account_tree.selection()

        if not selected:
            return

        try:

            account_id = int(selected[0])

            account = self.customer_accounts_cache.get(
                account_id
            )

            if account is None:
                return

            balance = account["balance_paise"] / 100

            # Retrieve existing cards for this account.

            cards = get_account_cards(account_id)

            if cards:

                card_details = "\n".join(
                    (
                        f"Card: **** **** **** {card['card_number'][-4:]} | "
                        f"Status: {card['status']} | "
                        f"Expiry: {card['expiry_date']}"
                    )
                    for card in cards
                )

            else:

                card_details = "No ATM cards issued for this account."

            details = (
                f"Account ID: {account['id']}\n"
                f"Customer Name: {customer['customer_name']}\n"
                f"Account Number: {account['account_number']}\n"
                f"Account Type: {account['account_type']}\n"
                f"Available Balance: Rs. {balance:,.2f}\n"
                f"Account Status: {account['status']}\n"
                f"Account Created: {account.get('created_at', 'N/A')}\n\n"
                f"ATM CARD INFORMATION\n"
                f"{card_details}"
            )

            self.customer_account_details_label.config(
                text=details,
                fg=THEME["text"]
            )

        except Exception as error:

            messagebox.showerror(
                "Account Details Error",
                str(error)
            )


    # ======================================
    # CUSTOMER REQUESTS NEW ATM CARD
    # ======================================

    def process_customer_issue_card(self):

        customer = self.get_valid_customer_session()

        if customer is None:
            return

        selected = self.customer_account_tree.selection()

        if not selected:

            messagebox.showwarning(
                "Select Account",
                "Please select a bank account first."
            )
            return

        try:

            account_id = int(selected[0])

            # Only allow accounts belonging to this customer.

            account = self.customer_accounts_cache.get(
                account_id
            )

            if account is None:

                messagebox.showerror(
                    "Invalid Account",
                    "The selected account is not available."
                )
                return

            # Check account status.

            if account["status"] != "ACTIVE":

                messagebox.showwarning(
                    "Account Inactive",
                    "A new ATM card can only be issued for an active account."
                )
                return

            # Check existing cards.

            cards = get_account_cards(account_id)

            active_card = next(
                (
                    card for card in cards
                    if card["status"] == "ACTIVE"
                ),
                None
            )

            if active_card:

                messagebox.showinfo(
                    "Active Card Already Exists",
                    (
                        "This account already has an active ATM card.\n\n"
                        f"Card ending: {active_card['card_number'][-4:]}\n"
                        f"Expiry: {active_card['expiry_date']}\n\n"
                        "You cannot issue another active card for this account."
                    )
                )
                return

            confirmation = messagebox.askyesno(
                "Confirm New ATM Card",
                (
                    "Do you want to issue a new ATM card?\n\n"
                    f"Account Number: {account['account_number']}\n"
                    f"Account Type: {account['account_type']}\n\n"
                    "A new card number and initial PIN will be generated."
                )
            )

            if not confirmation:
                return

            # Issue card through existing backend.

            card = issue_card(account_id)

            messagebox.showinfo(
                "New ATM Card Issued",
                (
                    "ATM CARD ISSUED SUCCESSFULLY!\n\n"
                    f"Account Number: {account['account_number']}\n\n"
                    f"New Card Number: {card['card_number']}\n"
                    f"Initial ATM PIN: {card['initial_pin']}\n"
                    f"Expiry Date: {card['expiry_date']}\n"
                    f"Card Status: {card['status']}\n\n"
                    "IMPORTANT:\n"
                    "Save your new card number and PIN securely.\n"
                    "The initial PIN is displayed only once.\n"
                    "Change your PIN after your first login."
                )
            )

            # Refresh account information.

            self.show_customer_account_information()

        except Exception as error:

            messagebox.showerror(
                "ATM Card Issuance Failed",
                str(error)
            )

    # ======================================
    # CASH WITHDRAWAL SCREEN
    # ======================================

    def show_withdrawal_screen(self):

        customer = self.get_valid_customer_session()

        if customer is None:
            return

        self.clear_content()

        self.create_header("ATM Cash Withdrawal")

        page = self.create_page_container()

        self.create_label(
            page,
            "Withdraw Cash",
            FONT_SIZE_TITLE,
            bold=True
        ).pack(anchor="w")

        balance = customer["balance_paise"] / 100

        self.create_label(
            page,
            f"Available Balance: Rs. {balance:,.2f}",
            color=THEME["success"],
            bold=True
        ).pack(
            anchor="w",
            pady=(10, 25)
        )

        form = tk.Frame(
            page,
            bg=THEME["surface"],
            padx=30,
            pady=30
        )

        form.pack(
            anchor="nw",
            fill="x"
        )

        self.create_label(
            form,
            "Withdrawal Amount (Rs.)",
            bold=True
        ).pack(anchor="w")

        self.withdrawal_amount_entry = self.create_entry(form)

        self.create_label(
            form,
            "Minimum Rs. 100 | Maximum Rs. 10,000",
            10,
            THEME["text_secondary"]
        ).pack(
            anchor="w",
            pady=(0, 15)
        )

        self.create_button(
            form,
            "Confirm Withdrawal",
            self.process_cash_withdrawal
        ).pack(
            fill="x",
            pady=(5, 10)
        )

        self.create_button(
            form,
            "Back to Dashboard",
            self.show_customer_dashboard,
            THEME["surface_light"]
        ).pack(fill="x")

        self.withdrawal_amount_entry.focus_set()

    # ======================================
    # PROCESS CASH WITHDRAWAL
    # ======================================

    def process_cash_withdrawal(self):

        # Validate customer session first.
        customer = self.get_valid_customer_session()

        if customer is None:
            return

        amount_text = self.withdrawal_amount_entry.get().strip()

        if not amount_text:

            messagebox.showwarning(
                "Missing Amount",
                "Please enter a withdrawal amount."
            )
            return

        # Accept whole rupee amounts only.
        if not amount_text.isdigit():

            messagebox.showwarning(
                "Invalid Amount",
                "Please enter a valid whole number."
            )
            return

        amount_rupees = int(amount_text)

        if amount_rupees <= 0:

            messagebox.showwarning(
                "Invalid Amount",
                "Withdrawal amount must be greater than zero."
            )
            return

        amount_paise = amount_rupees * 100

        # Confirm transaction before processing.
        confirmation = messagebox.askyesno(
            "Confirm Withdrawal",
            f"Do you want to withdraw Rs. {amount_rupees:,.2f}?"
        )

        if not confirmation:
            return

        try:

            # Call existing backend withdrawal function.
            result = withdraw(
                account_id=customer["account_id"],
                amount_paise=amount_paise,
                description="ATM cash withdrawal"
            )

            # Validate session again and retrieve updated balance.
            updated_customer = self.get_valid_customer_session()

            if updated_customer is None:
                return

            # Display withdrawal details.
            notes = result["dispensed_notes"]

            message = (
                "Cash withdrawal successful!\n\n"
                f"Amount: Rs. {result['amount_paise'] / 100:,.2f}\n"
                f"Transaction Reference: {result['reference_number']}\n"
                f"Updated Balance: Rs. "
                f"{updated_customer['balance_paise'] / 100:,.2f}\n\n"
                f"Cash Dispensed:\n{notes}\n\n"
                f"Remaining Daily Limit: Rs. "
                f"{result['remaining_daily_limit_paise'] / 100:,.2f}"
            )

            messagebox.showinfo(
                "Withdrawal Successful",
                message
            )

            self.show_customer_dashboard()

        except Exception as error:

            messagebox.showerror(
                "Withdrawal Failed",
                str(error)
            )
    # ======================================
    # CASH DEPOSIT SCREEN
    # ======================================

    def show_deposit_screen(self):

        customer = self.get_valid_customer_session()

        if customer is None:
            return

        self.clear_content()

        self.create_header("ATM Cash Deposit")

        page = self.create_page_container()

        self.create_label(
            page,
            "Cash Deposit",
            FONT_SIZE_TITLE,
            bold=True
        ).pack(anchor="w")

        balance = customer["balance_paise"] / 100

        self.create_label(
            page,
            f"Available Balance: Rs. {balance:,.2f}",
            color=THEME["success"],
            bold=True
        ).pack(
            anchor="w",
            pady=(10, 25)
        )

        form = tk.Frame(
            page,
            bg=THEME["surface"],
            padx=30,
            pady=30
        )

        form.pack(
            anchor="nw",
            fill="x"
        )

        self.deposit_note_entries = {}

        self.create_label(
            form,
            "Enter the number of notes",
            bold=True
        ).pack(
            anchor="w",
            pady=(0, 15)
        )

        for denomination in (100, 200, 500):

            self.create_label(
                form,
                f"Rs. {denomination} Notes",
                bold=True
            ).pack(anchor="w")

            entry = self.create_entry(form)

            entry.pack(
                fill="x",
                pady=(5, 12)
            )

            self.deposit_note_entries[denomination] = entry

        self.create_button(
            form,
            "Confirm Cash Deposit",
            self.process_cash_deposit
        ).pack(
            fill="x",
            pady=(10, 10)
        )

        self.create_button(
            form,
            "Back to Dashboard",
            self.show_customer_dashboard,
            THEME["surface_light"]
        ).pack(fill="x")

        self.deposit_note_entries[100].focus_set()

    # ======================================
    # PROCESS CASH DEPOSIT
    # ======================================

    def process_cash_deposit(self):

        customer = self.get_valid_customer_session()

        if customer is None:
            return

        notes = {}

        # Read note counts from the form.

        for denomination, entry in self.deposit_note_entries.items():

            value = entry.get().strip()

            if value == "":
                note_count = 0

            elif value.isdigit():
                note_count = int(value)

            else:
                messagebox.showwarning(
                    "Invalid Note Count",
                    f"Please enter a valid number "
                    f"of Rs. {denomination} notes."
                )
                return

            notes[denomination] = note_count

        # Calculate total deposit amount.

        total_amount = sum(
            denomination * count
            for denomination, count in notes.items()
        )

        if total_amount <= 0:

            messagebox.showwarning(
                "Invalid Deposit",
                "Please enter at least one cash note."
            )
            return

        # Confirm deposit.

        confirmation = messagebox.askyesno(
            "Confirm Cash Deposit",
            (
                "Please confirm your cash deposit.\n\n"
                f"Rs. 100 Notes: {notes[100]}\n"
                f"Rs. 200 Notes: {notes[200]}\n"
                f"Rs. 500 Notes: {notes[500]}\n\n"
                f"Total Deposit: Rs. {total_amount:,.2f}\n\n"
                "Do you want to continue?"
            )
        )

        if not confirmation:
            return

        try:

            # Call existing backend function.

            result = deposit_cash(
                account_id=customer["account_id"],
                notes=notes,
                description="ATM cash deposit"
            )

            # Generate deposit receipt.

            receipt = generate_deposit_receipt(result)

            # Display successful transaction receipt.

            messagebox.showinfo(
                "Deposit Successful",
                receipt
            )

            # Return to customer dashboard.
            # The dashboard refreshes the balance from the database.

            self.show_customer_dashboard()

        except Exception as error:

            messagebox.showerror(
                "Deposit Failed",
                str(error)
            )

    # ======================================
    # FUND TRANSFER SCREEN
    # ======================================

    def show_transfer_screen(self):

        customer = self.get_valid_customer_session()

        if customer is None:
            return

        try:

            beneficiaries = get_customer_beneficiaries(
                customer["customer_id"]
            )

        except Exception as error:

            messagebox.showerror(
                "Beneficiary Error",
                str(error)
            )
            return

        self.clear_content()

        self.create_header("Bank Fund Transfer")

        page = self.create_page_container()

        self.create_label(
            page,
            "Fund Transfer",
            FONT_SIZE_TITLE,
            bold=True
        ).pack(anchor="w")

        balance = customer["balance_paise"] / 100

        self.create_label(
            page,
            f"Available Balance: Rs. {balance:,.2f}",
            color=THEME["success"],
            bold=True
        ).pack(
            anchor="w",
            pady=(10, 25)
        )

        form = tk.Frame(
            page,
            bg=THEME["surface"],
            padx=30,
            pady=30
        )

        form.pack(
            anchor="nw",
            fill="x"
        )

        # Check beneficiary availability.

        if not beneficiaries:

            self.create_label(
                form,
                "No saved beneficiaries found.",
                color=THEME["warning"],
                bold=True
            ).pack(
                anchor="w",
                pady=(0, 15)
            )

            self.create_button(
                form,
                "Back to Dashboard",
                self.show_customer_dashboard,
                THEME["surface_light"]
            ).pack(fill="x")

            return

        # Store actual beneficiary details.

        self.transfer_beneficiaries = {}

        beneficiary_options = []

        for beneficiary in beneficiaries:

            account_number = beneficiary["account_number"]

            display_name = (
                f"{beneficiary['beneficiary_name']} "
                f"({account_number[-4:]})"
            )

            beneficiary_options.append(display_name)

            self.transfer_beneficiaries[display_name] = beneficiary

        # Beneficiary selection.

        self.create_label(
            form,
            "Select Beneficiary",
            bold=True
        ).pack(anchor="w")

        self.transfer_beneficiary_combo = ttk.Combobox(
            form,
            values=beneficiary_options,
            state="readonly",
            font=(FONT_FAMILY, 11)
        )

        self.transfer_beneficiary_combo.pack(
            fill="x",
            pady=(8, 20)
        )

        self.transfer_beneficiary_combo.current(0)

        # Transfer amount.

        self.create_label(
            form,
            "Transfer Amount (Rs.)",
            bold=True
        ).pack(anchor="w")

        self.transfer_amount_entry = self.create_entry(form)

        self.transfer_amount_entry.pack(
            fill="x",
            pady=(8, 10)
        )

        self.create_label(
            form,
            "Enter the amount in whole rupees.",
            10,
            THEME["text_secondary"]
        ).pack(
            anchor="w",
            pady=(0, 20)
        )

        # Transfer button.

        self.create_button(
            form,
            "Confirm Fund Transfer",
            self.process_fund_transfer
        ).pack(
            fill="x",
            pady=(5, 10)
        )

        # Back button.

        self.create_button(
            form,
            "Back to Dashboard",
            self.show_customer_dashboard,
            THEME["surface_light"]
        ).pack(fill="x")

        self.transfer_amount_entry.focus_set()

    # ======================================
    # PROCESS FUND TRANSFER
    # ======================================

    def process_fund_transfer(self):

        customer = self.get_valid_customer_session()

        if customer is None:
            return

        # Get selected beneficiary.

        selected_beneficiary = (
            self.transfer_beneficiary_combo.get()
        )

        if not selected_beneficiary:

            messagebox.showwarning(
                "Select Beneficiary",
                "Please select a beneficiary."
            )
            return

        beneficiary = self.transfer_beneficiaries.get(
            selected_beneficiary
        )

        if beneficiary is None:

            messagebox.showwarning(
                "Invalid Beneficiary",
                "Please select a valid beneficiary."
            )
            return

        # Validate transfer amount.

        amount_text = self.transfer_amount_entry.get().strip()

        if not amount_text:

            messagebox.showwarning(
                "Missing Amount",
                "Please enter a transfer amount."
            )
            return

        if not amount_text.isdigit():

            messagebox.showwarning(
                "Invalid Amount",
                "Please enter a valid whole number."
            )
            return

        amount_rupees = int(amount_text)

        if amount_rupees <= 0:

            messagebox.showwarning(
                "Invalid Amount",
                "Transfer amount must be greater than zero."
            )
            return

        amount_paise = amount_rupees * 100

        # Confirm transaction.

        confirmation = messagebox.askyesno(
            "Confirm Fund Transfer",
            (
                "Please confirm your transfer.\n\n"
                f"Beneficiary: "
                f"{beneficiary['beneficiary_name']}\n"
                f"Account: "
                f"XXXX XXXX {beneficiary['account_number'][-4:]}\n"
                f"Amount: Rs. {amount_rupees:,.2f}\n\n"
                "Do you want to continue?"
            )
        )

        if not confirmation:
            return

        try:

            # Call existing backend function.

            result = transfer_funds(
                source_account_id=customer["account_id"],
                destination_account_number=(
                    beneficiary["account_number"]
                ),
                amount_paise=amount_paise,
                description="ATM fund transfer"
            )

            # Show transaction result.

            message = (
                "Fund transfer successful!\n\n"
                f"Beneficiary: "
                f"{beneficiary['beneficiary_name']}\n"
                f"Destination Account: "
                f"XXXX XXXX "
                f"{result['destination_account_number'][-4:]}\n"
                f"Amount: Rs. "
                f"{result['amount_paise'] / 100:,.2f}\n"
                f"Reference: "
                f"{result['reference_number']}\n"
                f"Transaction Date: "
                f"{result['created_at']}\n\n"
                f"Updated Balance: Rs. "
                f"{result['source_balance_paise'] / 100:,.2f}"
            )

            messagebox.showinfo(
                "Transfer Successful",
                message
            )

            # Refresh customer dashboard.

            self.show_customer_dashboard()

        except Exception as error:

            messagebox.showerror(
                "Transfer Failed",
                str(error)
            )

    # ======================================
    # BENEFICIARY MANAGEMENT SCREEN
    # ======================================

    def show_beneficiary_screen(self):

        customer = self.get_valid_customer_session()

        if customer is None:
            return

        try:

            beneficiaries = get_customer_beneficiaries(
                customer["customer_id"]
            )

        except Exception as error:

            messagebox.showerror(
                "Beneficiary Error",
                str(error)
            )
            return

        self.clear_content()

        self.create_header("Beneficiary Management")

        page = self.create_page_container()

        self.create_label(
            page,
            "Manage Beneficiaries",
            FONT_SIZE_TITLE,
            bold=True
        ).pack(anchor="w")

        self.create_label(
            page,
            "Add and manage your saved bank accounts.",
            color=THEME["text_secondary"]
        ).pack(
            anchor="w",
            pady=(8, 20)
        )

        # ==================================
        # ADD BENEFICIARY FORM
        # ==================================

        add_form = tk.Frame(
            page,
            bg=THEME["surface"],
            padx=25,
            pady=20
        )

        add_form.pack(
            fill="x",
            pady=(0, 15)
        )

        self.create_label(
            add_form,
            "Add New Beneficiary",
            FONT_SIZE_MEDIUM,
            THEME["primary"],
            True
        ).pack(anchor="w", pady=(0, 15))

        self.create_label(
            add_form,
            "Beneficiary Name",
            bold=True
        ).pack(anchor="w")

        self.beneficiary_name_entry = self.create_entry(
            add_form
        )

        self.create_label(
            add_form,
            "Bank Account Number (12 digits)",
            bold=True
        ).pack(anchor="w")

        self.beneficiary_account_entry = self.create_entry(
            add_form
        )

        self.create_button(
            add_form,
            "Add Beneficiary",
            self.process_add_beneficiary
        ).pack(
            fill="x",
            pady=(0, 5)
        )

        # ==================================
        # SAVED BENEFICIARIES
        # ==================================

        list_form = tk.Frame(
            page,
            bg=THEME["surface"],
            padx=25,
            pady=20
        )

        list_form.pack(
            fill="x",
            pady=(0, 15)
        )

        self.create_label(
            list_form,
            f"Saved Beneficiaries ({len(beneficiaries)})",
            FONT_SIZE_MEDIUM,
            THEME["primary"],
            True
        ).pack(
            anchor="w",
            pady=(0, 12)
        )

        self.beneficiary_options = {}

        if not beneficiaries:

            self.create_label(
                list_form,
                "No saved beneficiaries available.",
                color=THEME["warning"]
            ).pack(anchor="w")

        else:

            for beneficiary in beneficiaries:

                account_number = beneficiary["account_number"]

                display_text = (
                    f"{beneficiary['beneficiary_name']}  |  "
                    f"XXXX XXXX {account_number[-4:]}"
                )

                self.create_label(
                    list_form,
                    display_text,
                    color=THEME["text"]
                ).pack(
                    anchor="w",
                    pady=5
                )

                self.beneficiary_options[
                    f"{beneficiary['beneficiary_name']} "
                    f"(••••{account_number[-4:]}) "
                    f"[ID: {beneficiary['id']}]"
                ] = beneficiary

            # Beneficiary selection for deletion.

            self.create_label(
                list_form,
                "Select beneficiary to delete",
                bold=True
            ).pack(
                anchor="w",
                pady=(15, 5)
            )

            self.delete_beneficiary_combo = ttk.Combobox(
                list_form,
                values=list(self.beneficiary_options.keys()),
                state="readonly",
                font=(FONT_FAMILY, 10)
            )

            self.delete_beneficiary_combo.pack(
                fill="x",
                pady=(5, 12)
            )

            self.delete_beneficiary_combo.current(0)

            self.create_button(
                list_form,
                "Delete Selected Beneficiary",
                self.process_delete_beneficiary,
                THEME["danger"]
            ).pack(fill="x")

        # ==================================
        # BACK BUTTON
        # ==================================

        self.create_button(
            page,
            "Back to Dashboard",
            self.show_customer_dashboard,
            THEME["surface_light"]
        ).pack(
            anchor="w",
            pady=5
        )

    # ======================================
    # ADD BENEFICIARY
    # ======================================

    def process_add_beneficiary(self):

        customer = self.get_valid_customer_session()

        if customer is None:
            return

        beneficiary_name = (
            self.beneficiary_name_entry.get().strip()
        )

        account_number = (
            self.beneficiary_account_entry.get().strip()
        )

        if not beneficiary_name or not account_number:

            messagebox.showwarning(
                "Missing Information",
                "Please enter beneficiary name and account number."
            )
            return

        if len(account_number) != 12 or not account_number.isdigit():

            messagebox.showwarning(
                "Invalid Account Number",
                "Account number must contain exactly 12 digits."
            )
            return

        confirmation = messagebox.askyesno(
            "Confirm Beneficiary",
            (
                "Add this beneficiary?\n\n"
                f"Name: {beneficiary_name}\n"
                f"Account: XXXX XXXX {account_number[-4:]}"
            )
        )

        if not confirmation:
            return

        try:

            add_beneficiary(
                customer_id=customer["customer_id"],
                beneficiary_name=beneficiary_name,
                account_number=account_number
            )

            messagebox.showinfo(
                "Success",
                "Beneficiary added successfully."
            )

            self.show_beneficiary_screen()

        except Exception as error:

            messagebox.showerror(
                "Unable to Add Beneficiary",
                str(error)
            )

    # ======================================
    # DELETE BENEFICIARY
    # ======================================

    def process_delete_beneficiary(self):

        customer = self.get_valid_customer_session()

        if customer is None:
            return

        selected_beneficiary = (
            self.delete_beneficiary_combo.get()
        )

        if not selected_beneficiary:

            messagebox.showwarning(
                "Select Beneficiary",
                "Please select a beneficiary to delete."
            )
            return

        beneficiary = self.beneficiary_options.get(
            selected_beneficiary
        )

        if beneficiary is None:
            return

        confirmation = messagebox.askyesno(
            "Confirm Deletion",
            (
                "Are you sure you want to delete this beneficiary?\n\n"
                f"Name: {beneficiary['beneficiary_name']}\n"
                f"Account: XXXX XXXX "
                f"{beneficiary['account_number'][-4:]}"
            )
        )

        if not confirmation:
            return

        try:

            delete_beneficiary(
                customer_id=customer["customer_id"],
                beneficiary_id=beneficiary["id"]
            )

            messagebox.showinfo(
                "Success",
                "Beneficiary deleted successfully."
            )

            self.show_beneficiary_screen()

        except Exception as error:

            messagebox.showerror(
                "Deletion Failed",
                str(error)
            )

    # ======================================
    # TRANSACTION HISTORY SCREEN
    # ======================================

    def show_transaction_history(self):

        customer = self.get_valid_customer_session()

        if customer is None:
            return

        try:

            transactions = get_account_transactions(
                customer["account_id"],
                limit=50
            )

        except Exception as error:

            messagebox.showerror(
                "Transaction History Error",
                str(error)
            )
            return

        self.clear_content()

        self.create_header("Transaction History")

        page = self.create_page_container()

        self.create_label(
            page,
            "Transaction History",
            FONT_SIZE_TITLE,
            bold=True
        ).pack(anchor="w")

        balance = customer["balance_paise"] / 100

        self.create_label(
            page,
            f"Available Balance: Rs. {balance:,.2f}",
            color=THEME["success"],
            bold=True
        ).pack(
            anchor="w",
            pady=(8, 20)
        )

        # ----------------------------------
        # TRANSACTION TABLE
        # ----------------------------------

        table_frame = tk.Frame(
            page,
            bg=THEME["surface"]
        )

        table_frame.pack(
            fill="both",
            expand=True
        )

        columns = (
            "date",
            "type",
            "direction",
            "amount",
            "status",
            "reference"
        )

        self.transaction_tree = ttk.Treeview(
            table_frame,
            columns=columns,
            show="headings",
            height=12
        )

        self.transaction_tree.heading(
            "date",
            text="Date"
        )

        self.transaction_tree.heading(
            "type",
            text="Transaction"
        )

        self.transaction_tree.heading(
            "direction",
            text="Direction"
        )

        self.transaction_tree.heading(
            "amount",
            text="Amount (Rs.)"
        )

        self.transaction_tree.heading(
            "status",
            text="Status"
        )

        self.transaction_tree.heading(
            "reference",
            text="Reference Number"
        )

        self.transaction_tree.column(
            "date",
            width=145,
            anchor="center"
        )

        self.transaction_tree.column(
            "type",
            width=110,
            anchor="center"
        )

        self.transaction_tree.column(
            "direction",
            width=100,
            anchor="center"
        )

        self.transaction_tree.column(
            "amount",
            width=120,
            anchor="e"
        )

        self.transaction_tree.column(
            "status",
            width=100,
            anchor="center"
        )

        self.transaction_tree.column(
            "reference",
            width=190,
            anchor="center"
        )

        scrollbar = ttk.Scrollbar(
            table_frame,
            orient="vertical",
            command=self.transaction_tree.yview
        )

        self.transaction_tree.configure(
            yscrollcommand=scrollbar.set
        )

        self.transaction_tree.pack(
            side="left",
            fill="both",
            expand=True,
            padx=(10, 0),
            pady=10
        )

        scrollbar.pack(
            side="right",
            fill="y",
            padx=(0, 10),
            pady=10
        )

        # ----------------------------------
        # DISPLAY TRANSACTIONS
        # ----------------------------------

        for transaction in transactions:

            transaction_type = transaction["transaction_type"]

            if transaction_type == "DEPOSIT":

                direction = "CREDIT"

            elif transaction_type == "WITHDRAWAL":

                direction = "DEBIT"

            elif transaction_type == "TRANSFER":

                if (
                    transaction["source_account_id"]
                    == customer["account_id"]
                ):
                    direction = "OUTGOING"

                else:
                    direction = "INCOMING"

            else:

                direction = "-"

            amount = transaction["amount_paise"] / 100

            self.transaction_tree.insert(
                "",
                tk.END,
                values=(
                    transaction["created_at"],
                    transaction_type,
                    direction,
                    f"{amount:,.2f}",
                    transaction["status"],
                    transaction["reference_number"]
                )
            )

        if not transactions:

            self.create_label(
                page,
                "No transactions found.",
                color=THEME["text_secondary"]
            ).pack(
                anchor="w",
                pady=10
            )

        # ----------------------------------
        # ACTION BUTTONS
        # ----------------------------------

        button_frame = tk.Frame(
            page,
            bg=THEME["background"]
        )

        button_frame.pack(
            fill="x",
            pady=(15, 0)
        )

        self.create_button(
            button_frame,
            "Refresh History",
            self.show_transaction_history
        ).pack(
            side="left",
            padx=(0, 10)
        )

        self.create_button(
            button_frame,
            "Back to Dashboard",
            self.show_customer_dashboard,
            THEME["surface_light"]
        ).pack(side="left")

    # ======================================
    # CUSTOMER LOGOUT
    # ======================================

    def customer_logout(self):

        if self.customer_session is None:
            self.show_home()
            return

        token = self.customer_session["session_token"]

        try:

            logout_session(token)

        except Exception as error:

            messagebox.showerror(
                "Logout Warning",
                f"Unable to confirm session logout: {error}"
            )

        finally:

            self.customer_session = None

            self.show_home()

    # ======================================
    # ADMIN LOGIN SCREEN
    # ======================================

    def show_admin_login(self):

        if self.admin_user is not None:
            self.show_admin_dashboard()
            return

        self.clear_content()

        self.create_header("Administrator Login")

        page = self.create_page_container()

        self.create_label(
            page,
            "Administrator Access",
            FONT_SIZE_TITLE,
            bold=True
        ).pack(anchor="w")

        self.create_label(
            page,
            "Sign in using your administrator credentials.",
            color=THEME["text_secondary"]
        ).pack(
            anchor="w",
            pady=(8, 25)
        )

        form = tk.Frame(
            page,
            bg=THEME["surface"],
            padx=30,
            pady=30
        )

        form.pack(
            anchor="nw",
            fill="x"
        )

        self.create_label(
            form,
            "Username",
            bold=True
        ).pack(anchor="w")

        self.admin_username_entry = self.create_entry(form)

        self.create_label(
            form,
            "Password",
            bold=True
        ).pack(anchor="w")

        self.admin_password_entry = self.create_entry(
            form,
            show="*"
        )

        self.create_button(
            form,
            "Administrator Login",
            self.admin_login
        ).pack(
            fill="x",
            pady=(5, 0)
        )

        self.admin_username_entry.focus_set()

    def admin_login(self):

        username = self.admin_username_entry.get().strip()
        password = self.admin_password_entry.get()

        if not username or not password:
            messagebox.showwarning(
                "Missing Information",
                "Please enter your username and password."
            )
            return

        try:

            admin = authenticate_admin(
                username,
                password
            )

            self.admin_user = admin

            messagebox.showinfo(
                "Login Successful",
                f"Welcome, {admin['full_name']}."
            )

            self.show_admin_dashboard()

        except Exception as error:

            messagebox.showerror(
                "Administrator Login Failed",
                str(error)
            )

    # ======================================
    # ADMIN DASHBOARD
    # ======================================

    def show_admin_dashboard(self):

        if self.admin_user is None:
            self.show_admin_login()
            return

        self.clear_content()

        admin = self.admin_user

        self.create_header("Administrator Dashboard")

        page = self.create_scrollable_page_container()

        self.create_label(
            page,
            f"Welcome, {admin['full_name']}",
            FONT_SIZE_TITLE,
            bold=True
        ).pack(anchor="w")

        self.create_label(
            page,
            "Administrator authentication successful.",
            color=THEME["success"]
        ).pack(
            anchor="w",
            pady=(8, 25)
        )

        self.create_dashboard_card(
            page,
            "ADMINISTRATOR PROFILE",
            f"Username: {admin['username']}\nRole: {admin['role']}\nStatus: {admin['status']}",
            "Refresh Profile",
            self.show_admin_dashboard
        )

        self.create_dashboard_card(
            page,
            "ADMINISTRATOR MANAGEMENT",
            "Create, view, update and manage administrator accounts.",
            "Manage Administrators",
            self.show_admin_management
        )

        self.create_dashboard_card(
            page,
            "CUSTOMER MANAGEMENT",
            "View, search and manage registered bank customers.",
            "Manage Customers",
            self.show_admin_customer_management
        )

        self.create_dashboard_card(
            page,
            "ACCOUNT MANAGEMENT",
            "View bank accounts, search account details and manage account status.",
            "Manage Accounts",
            self.show_admin_account_management
        )

        self.create_dashboard_card(
            page,
            "ATM CARD MANAGEMENT",
            "View, search, activate and block ATM cards.",
            "Manage ATM Cards",
            self.show_admin_card_management
        )

        self.create_dashboard_card(
            page,
            "ATM CASH INVENTORY",
            "Monitor ATM cash, load notes and remove notes.",
            "Manage Cash Inventory",
            self.show_admin_cash_inventory
        )

        self.create_dashboard_card(
            page,
            "TRANSACTION REPORTS",
            "Monitor transactions, apply filters and view daily summaries.",
            "View Transaction Reports",
            self.show_admin_transaction_reports
        )

        self.create_dashboard_card(
            page,
            "AUDIT LOG MANAGEMENT",
            "Monitor customer, administrator and system activities.",
            "View Audit Logs",
            self.show_admin_audit_logs
        )

        self.create_dashboard_card(
            page,
            "ADMIN ACTIVITY REPORTS",
            "Monitor administrator accounts and their recorded activities.",
            "View Admin Activity",
            self.show_admin_activity_reports
        )

        self.create_button(
            page,
            "Administrator Logout",
            self.admin_logout,
            THEME["danger"]
        ).pack(
            anchor="w",
            pady=15
        )

    # ======================================
    # CHECK ADMIN PERMISSION
    # ======================================

    def verify_admin_access(self):

        if self.admin_user is None:
            messagebox.showwarning(
                "Admin Login Required",
                "Please login as an administrator."
            )
            self.show_admin_login()
            return False

        try:

            allowed = check_admin_permission(
                self.admin_user["id"],
                required_role="ADMIN"
            )

            if not allowed:
                messagebox.showerror(
                    "Permission Denied",
                    "You do not have permission to access this module."
                )
                return False

            return True

        except Exception as error:

            messagebox.showerror(
                "Permission Error",
                str(error)
            )
            return False

    # ======================================
    # ADMIN CUSTOMER MANAGEMENT
    # ======================================

    def show_admin_customer_management(self):

        if not self.verify_admin_access():
            return

        self.clear_content()

        self.create_header("Customer Management")

        page = self.create_page_container()

        self.create_label(
            page,
            "Customer Management",
            FONT_SIZE_TITLE,
            bold=True
        ).pack(anchor="w")

        self.create_label(
            page,
            "View, search and manage registered customers.",
            color=THEME["text_secondary"]
        ).pack(
            anchor="w",
            pady=(8, 20)
        )

        # ----------------------------------
        # SEARCH SECTION
        # ----------------------------------

        search_frame = tk.Frame(
            page,
            bg=THEME["surface"],
            padx=20,
            pady=15
        )

        search_frame.pack(
            fill="x",
            pady=(0, 15)
        )

        self.create_label(
            search_frame,
            "Search by customer number, name, email or phone",
            bold=True
        ).pack(anchor="w")

        self.customer_search_entry = self.create_entry(
            search_frame
        )

        search_buttons = tk.Frame(
            search_frame,
            bg=THEME["surface"]
        )

        search_buttons.pack(fill="x")

        self.create_button(
            search_buttons,
            "Search",
            self.search_admin_customers
        ).pack(side="left", padx=(0, 10))

        self.create_button(
            search_buttons,
            "Show All",
            self.load_admin_customers,
            THEME["surface_light"]
        ).pack(side="left")

        # ----------------------------------
        # CUSTOMER TABLE
        # ----------------------------------

        table_frame = tk.Frame(
            page,
            bg=THEME["surface"]
        )

        table_frame.pack(
            fill="both",
            expand=True
        )

        columns = (
            "customer_number",
            "name",
            "email",
            "phone",
            "status"
        )

        self.customer_tree = ttk.Treeview(
            table_frame,
            columns=columns,
            show="headings",
            height=10
        )

        headings = {
            "customer_number": "Customer Number",
            "name": "Customer Name",
            "email": "Email",
            "phone": "Phone",
            "status": "Status"
        }

        widths = {
            "customer_number": 140,
            "name": 180,
            "email": 200,
            "phone": 120,
            "status": 100
        }

        for column in columns:

            self.customer_tree.heading(
                column,
                text=headings[column]
            )

            self.customer_tree.column(
                column,
                width=widths[column],
                anchor="center"
            )

        scrollbar = ttk.Scrollbar(
            table_frame,
            orient="vertical",
            command=self.customer_tree.yview
        )

        self.customer_tree.configure(
            yscrollcommand=scrollbar.set
        )

        self.customer_tree.pack(
            side="left",
            fill="both",
            expand=True,
            padx=(10, 0),
            pady=10
        )

        scrollbar.pack(
            side="right",
            fill="y",
            padx=(0, 10),
            pady=10
        )

        self.customer_tree.bind(
            "<<TreeviewSelect>>",
            self.show_selected_customer_details
        )

        # ----------------------------------
        # CUSTOMER DETAILS
        # ----------------------------------

        details_frame = tk.Frame(
            page,
            bg=THEME["surface"],
            padx=20,
            pady=15
        )

        details_frame.pack(
            fill="x",
            pady=(15, 0)
        )

        self.create_label(
            details_frame,
            "Selected Customer Details",
            FONT_SIZE_MEDIUM,
            bold=True
        ).pack(anchor="w")

        self.customer_details_label = tk.Label(
            details_frame,
            text="Select a customer to view details.",
            bg=THEME["surface"],
            fg=THEME["text_secondary"],
            font=(FONT_FAMILY, FONT_SIZE_NORMAL),
            justify="left",
            anchor="w"
        )

        self.customer_details_label.pack(
            fill="x",
            pady=10
        )

        # ----------------------------------
        # CUSTOMER ACTIONS
        # ----------------------------------

        action_frame = tk.Frame(
            page,
            bg=THEME["background"]
        )

        action_frame.pack(
            fill="x",
            pady=15
        )

        self.customer_status_button = self.create_button(
            action_frame,
            "Change Customer Status",
            self.change_selected_customer_status,
            THEME["warning"]
        )

        self.customer_status_button.pack(
            side="left",
            padx=(0, 10)
        )

        self.create_button(
            action_frame,
            "Back to Admin Dashboard",
            self.show_admin_dashboard,
            THEME["surface_light"]
        ).pack(side="left")

        self.load_admin_customers()

    # ======================================
    # LOAD CUSTOMERS
    # ======================================

    def load_admin_customers(self):

        if not self.verify_admin_access():
            return

        try:

            customers = list_customers(limit=100)

            self.display_admin_customers(customers)

        except Exception as error:

            messagebox.showerror(
                "Customer Loading Error",
                str(error)
            )

    # ======================================
    # SEARCH CUSTOMERS
    # ======================================

    def search_admin_customers(self):

        if not self.verify_admin_access():
            return

        search_text = (
            self.customer_search_entry.get().strip()
        )

        if not search_text:

            self.load_admin_customers()
            return

        try:

            customers = search_customers(
                search_text,
                limit=50
            )

            self.display_admin_customers(customers)

            if not customers:

                messagebox.showinfo(
                    "Search Results",
                    "No matching customers found."
                )

        except Exception as error:

            messagebox.showerror(
                "Customer Search Error",
                str(error)
            )

    # ======================================
    # DISPLAY CUSTOMERS
    # ======================================

    def display_admin_customers(self, customers):

        for item in self.customer_tree.get_children():
            self.customer_tree.delete(item)

        self.customer_details_label.config(
            text="Select a customer to view details."
        )

        for customer in customers:

            self.customer_tree.insert(
                "",
                tk.END,
                iid=str(customer["id"]),
                values=(
                    customer.get("customer_number", ""),
                    customer.get("full_name", ""),
                    customer.get("email", ""),
                    customer.get("phone", ""),
                    customer.get("status", "")
                )
            )

    # ======================================
    # SHOW SELECTED CUSTOMER DETAILS
    # ======================================

    def show_selected_customer_details(self, event=None):

        if not self.verify_admin_access():
            return

        selected = self.customer_tree.selection()

        if not selected:
            return

        try:

            customer_id = int(selected[0])

            customer = get_customer_by_id(customer_id)

            if customer is None:

                messagebox.showwarning(
                    "Customer Not Found",
                    "The selected customer no longer exists."
                )
                return

            details = (
                f"Customer ID: {customer['id']}\n"
                f"Customer Number: {customer.get('customer_number', '')}\n"
                f"Name: {customer.get('full_name', '')}\n"
                f"Email: {customer.get('email', '')}\n"
                f"Phone: {customer.get('phone', '')}\n"
                f"Status: {customer.get('status', '')}"
            )

            self.customer_details_label.config(
                text=details,
                fg=THEME["text"]
            )

            status = customer.get("status", "").upper()

            if status == "ACTIVE":
                button_text = "Deactivate Customer"
            else:
                button_text = "Activate Customer"

            self.customer_status_button.config(
                text=button_text
            )

        except Exception as error:

            messagebox.showerror(
                "Customer Details Error",
                str(error)
            )

    # ======================================
    # CHANGE CUSTOMER STATUS
    # ======================================

    def change_selected_customer_status(self):

        if not self.verify_admin_access():
            return

        selected = self.customer_tree.selection()

        if not selected:

            messagebox.showwarning(
                "Select Customer",
                "Please select a customer first."
            )
            return

        try:

            customer_id = int(selected[0])

            customer = get_customer_by_id(customer_id)

            if customer is None:
                raise ValueError("Customer not found.")

            current_status = customer["status"].upper()

            if current_status == "ACTIVE":
                new_status = "INACTIVE"
            else:
                new_status = "ACTIVE"

            confirmation = messagebox.askyesno(
                "Confirm Status Change",
                (
                    f"Customer: {customer['full_name']}\n"
                    f"Current Status: {current_status}\n"
                    f"New Status: {new_status}\n\n"
                    "Do you want to continue?"
                )
            )

            if not confirmation:
                return

            updated_customer = set_customer_status(
                customer_id,
                new_status
            )

            if updated_customer is None:

                messagebox.showerror(
                    "Update Failed",
                    "Unable to update customer status."
                )
                return

            messagebox.showinfo(
                "Status Updated",
                f"Customer status changed to {new_status}."
            )

            self.load_admin_customers()

        except Exception as error:

            messagebox.showerror(
                "Status Update Error",
                str(error)
            )


    # ======================================
    # ADMIN ACCOUNT MANAGEMENT
    # ======================================

    def show_admin_account_management(self):

        if not self.verify_admin_access():
            return

        self.clear_content()

        self.create_header("Account Management")

        page = self.create_scrollable_page_container()

        self.create_label(
            page,
            "Bank Account Management",
            FONT_SIZE_TITLE,
            bold=True
        ).pack(anchor="w")

        self.create_label(
            page,
            "View, search and manage customer bank accounts.",
            color=THEME["text_secondary"]
        ).pack(
            anchor="w",
            pady=(8, 20)
        )

        # ==================================
        # OPEN ACCOUNT ON BEHALF OF CUSTOMER
        # ==================================

        opening_frame = tk.Frame(
            page,
            bg=THEME["surface"],
            padx=20,
            pady=15
        )

        opening_frame.pack(
            fill="x",
            pady=(0, 15)
        )

        self.create_label(
            opening_frame,
            "Open Bank Account for Customer",
            FONT_SIZE_MEDIUM,
            THEME["primary"],
            True
        ).pack(
            anchor="w",
            pady=(0, 12)
        )

        self.create_label(
            opening_frame,
            "Search Customer by Name, Customer Number, Email or Phone",
            bold=True
        ).pack(anchor="w")

        self.account_opening_search_entry = self.create_entry(
            opening_frame
        )

        self.create_button(
            opening_frame,
            "Search Customers",
            self.search_account_opening_customers
        ).pack(
            anchor="w",
            pady=(0, 12)
        )

        self.create_label(
            opening_frame,
            "Select Active Customer",
            bold=True
        ).pack(anchor="w")

        self.account_opening_customer_combo = ttk.Combobox(
            opening_frame,
            state="readonly",
            font=(FONT_FAMILY, 11)
        )

        self.account_opening_customer_combo.pack(
            fill="x",
            pady=(5, 12)
        )

        self.account_opening_customers = {}

        self.create_label(
            opening_frame,
            "Account Type",
            bold=True
        ).pack(anchor="w")

        self.account_opening_type_combo = ttk.Combobox(
            opening_frame,
            values=("SAVINGS", "CURRENT"),
            state="readonly",
            font=(FONT_FAMILY, 11)
        )

        self.account_opening_type_combo.pack(
            fill="x",
            pady=(5, 15)
        )

        self.account_opening_type_combo.set("SAVINGS")

        self.create_button(
            opening_frame,
            "Open Another Bank Account for Old Customer",
            self.process_admin_open_account,
            THEME["success"]
        ).pack(fill="x")

        # ----------------------------------
        # SEARCH SECTION
        # ----------------------------------

        search_frame = tk.Frame(
            page,
            bg=THEME["surface"],
            padx=20,
            pady=15
        )

        search_frame.pack(
            fill="x",
            pady=(0, 15)
        )

        self.create_label(
            search_frame,
            "Search by account number, customer name or customer number",
            bold=True
        ).pack(anchor="w")

        self.account_search_entry = self.create_entry(
            search_frame
        )

        search_buttons = tk.Frame(
            search_frame,
            bg=THEME["surface"]
        )

        search_buttons.pack(fill="x")

        self.create_button(
            search_buttons,
            "Search",
            self.search_admin_accounts
        ).pack(
            side="left",
            padx=(0, 10)
        )

        self.create_button(
            search_buttons,
            "Show All",
            self.load_admin_accounts,
            THEME["surface_light"]
        ).pack(side="left")

        # ----------------------------------
        # ACCOUNT TABLE
        # ----------------------------------

        table_frame = tk.Frame(
            page,
            bg=THEME["surface"]
        )

        table_frame.pack(
            fill="x",
            pady=(0, 15)
        )

        columns = (
            "account_number",
            "customer_name",
            "customer_number",
            "account_type",
            "balance",
            "status"
        )

        self.account_tree = ttk.Treeview(
            table_frame,
            columns=columns,
            show="headings",
            height=9
        )

        headings = {
            "account_number": "Account Number",
            "customer_name": "Customer Name",
            "customer_number": "Customer Number",
            "account_type": "Account Type",
            "balance": "Balance (Rs.)",
            "status": "Status"
        }

        widths = {
            "account_number": 140,
            "customer_name": 160,
            "customer_number": 140,
            "account_type": 100,
            "balance": 120,
            "status": 100
        }

        for column in columns:

            self.account_tree.heading(
                column,
                text=headings[column]
            )

            self.account_tree.column(
                column,
                width=widths[column],
                anchor="center"
            )

        scrollbar = ttk.Scrollbar(
            table_frame,
            orient="vertical",
            command=self.account_tree.yview
        )

        self.account_tree.configure(
            yscrollcommand=scrollbar.set
        )

        self.account_tree.pack(
            side="left",
            fill="both",
            expand=True,
            padx=(10, 0),
            pady=10
        )

        scrollbar.pack(
            side="right",
            fill="y",
            padx=(0, 10),
            pady=10
        )

        self.account_tree.bind(
            "<<TreeviewSelect>>",
            self.show_selected_account_details
        )

        # ----------------------------------
        # ACCOUNT DETAILS
        # ----------------------------------

        details_frame = tk.Frame(
            page,
            bg=THEME["surface"],
            padx=20,
            pady=15
        )

        details_frame.pack(
            fill="x",
            pady=(0, 15)
        )

        self.create_label(
            details_frame,
            "Selected Account Details",
            FONT_SIZE_MEDIUM,
            bold=True
        ).pack(anchor="w")

        self.account_details_label = tk.Label(
            details_frame,
            text="Select an account to view details.",
            bg=THEME["surface"],
            fg=THEME["text_secondary"],
            font=(FONT_FAMILY, FONT_SIZE_NORMAL),
            justify="left",
            anchor="w"
        )

        self.account_details_label.pack(
            fill="x",
            pady=10
        )

        # ----------------------------------
        # ACCOUNT STATUS MANAGEMENT
        # ----------------------------------

        self.create_label(
            details_frame,
            "Change Account Status",
            bold=True
        ).pack(
            anchor="w",
            pady=(10, 5)
        )

        self.account_status_combo = ttk.Combobox(
            details_frame,
            values=("ACTIVE", "FROZEN", "CLOSED"),
            state="readonly",
            font=(FONT_FAMILY, 11)
        )

        self.account_status_combo.pack(
            fill="x",
            pady=(5, 12)
        )

        self.account_status_combo.set("ACTIVE")

        self.create_button(
            details_frame,
            "Update Account Status",
            self.change_selected_account_status,
            THEME["warning"]
        ).pack(fill="x")

        # ----------------------------------
        # ACTION BUTTONS
        # ----------------------------------

        action_frame = tk.Frame(
            page,
            bg=THEME["background"]
        )

        action_frame.pack(
            fill="x",
            pady=10
        )

        self.create_button(
            action_frame,
            "Refresh Accounts",
            self.load_admin_accounts
        ).pack(
            side="left",
            padx=(0, 10)
        )

        self.create_button(
            action_frame,
            "Back to Admin Dashboard",
            self.show_admin_dashboard,
            THEME["surface_light"]
        ).pack(side="left")

        self.load_admin_accounts()

    # ======================================
    # LOAD ALL ACCOUNTS
    # ======================================

    def load_admin_accounts(self):

        if not self.verify_admin_access():
            return

        try:

            accounts = list_accounts(limit=1000)

            self.display_admin_accounts(accounts)

        except Exception as error:

            messagebox.showerror(
                "Account Loading Error",
                str(error)
            )

    # ======================================
    # SEARCH ACCOUNTS
    # ======================================

    def search_admin_accounts(self):

        if not self.verify_admin_access():
            return

        search_text = (
            self.account_search_entry.get().strip().lower()
        )

        if not search_text:

            self.load_admin_accounts()
            return

        try:

            accounts = list_accounts(limit=1000)

            matching_accounts = []

            for account in accounts:

                account_number = str(
                    account.get("account_number", "")
                ).lower()

                customer_name = str(
                    account.get("full_name", "")
                ).lower()

                customer_number = str(
                    account.get("customer_number", "")
                ).lower()

                if (
                    search_text in account_number
                    or search_text in customer_name
                    or search_text in customer_number
                ):

                    matching_accounts.append(account)

            self.display_admin_accounts(
                matching_accounts
            )

            if not matching_accounts:

                messagebox.showinfo(
                    "Search Results",
                    "No matching accounts found."
                )

        except Exception as error:

            messagebox.showerror(
                "Account Search Error",
                str(error)
            )

    # ======================================
    # DISPLAY ACCOUNTS
    # ======================================

    def display_admin_accounts(self, accounts):

        for item in self.account_tree.get_children():
            self.account_tree.delete(item)

        self.account_details_label.config(
            text="Select an account to view details.",
            fg=THEME["text_secondary"]
        )

        self.account_status_combo.set("ACTIVE")

        for account in accounts:

            balance = account["balance_paise"] / 100

            self.account_tree.insert(
                "",
                tk.END,
                iid=str(account["id"]),
                values=(
                    account["account_number"],
                    account.get("full_name", ""),
                    account.get("customer_number", ""),
                    account.get("account_type", ""),
                    f"{balance:,.2f}",
                    account.get("status", "")
                )
            )

    # ======================================
    # SHOW SELECTED ACCOUNT DETAILS
    # ======================================

    def show_selected_account_details(self, event=None):

        if not self.verify_admin_access():
            return

        selected = self.account_tree.selection()

        if not selected:
            return

        try:

            account_id = int(selected[0])

            account = get_account_by_id(account_id)

            if account is None:

                messagebox.showwarning(
                    "Account Not Found",
                    "The selected account no longer exists."
                )
                return

            balance_paise = get_account_balance(
                account["account_number"]
            )

            balance = (
                balance_paise / 100
                if balance_paise is not None
                else 0
            )

            details = (
                f"Account ID: {account['id']}\n"
                f"Account Number: {account['account_number']}\n"
                f"Customer Name: {account['full_name']}\n"
                f"Customer Number: {account['customer_number']}\n"
                f"Account Type: {account['account_type']}\n"
                f"Available Balance: Rs. {balance:,.2f}\n"
                f"Account Status: {account['status']}"
            )

            self.account_details_label.config(
                text=details,
                fg=THEME["text"]
            )

            self.account_status_combo.set(
                account["status"]
            )

        except Exception as error:

            messagebox.showerror(
                "Account Details Error",
                str(error)
            )

    # ======================================
    # CHANGE ACCOUNT STATUS
    # ======================================

    def change_selected_account_status(self):

        if not self.verify_admin_access():
            return

        selected = self.account_tree.selection()

        if not selected:

            messagebox.showwarning(
                "Select Account",
                "Please select an account first."
            )
            return

        new_status = (
            self.account_status_combo.get().strip().upper()
        )

        if new_status not in ("ACTIVE", "FROZEN", "CLOSED"):

            messagebox.showwarning(
                "Invalid Status",
                "Please select a valid account status."
            )
            return

        try:

            account_id = int(selected[0])

            account = get_account_by_id(account_id)

            if account is None:

                messagebox.showerror(
                    "Account Not Found",
                    "The selected account no longer exists."
                )
                return

            current_status = account["status"].upper()

            if current_status == new_status:

                messagebox.showinfo(
                    "No Change",
                    "The account already has this status."
                )
                return

            confirmation = messagebox.askyesno(
                "Confirm Account Status Change",
                (
                    f"Account Number: {account['account_number']}\n"
                    f"Customer: {account['full_name']}\n\n"
                    f"Current Status: {current_status}\n"
                    f"New Status: {new_status}\n\n"
                    "Do you want to continue?"
                )
            )

            if not confirmation:
                return

            updated_account = set_account_status(
                account_id,
                new_status
            )

            if updated_account is None:

                messagebox.showerror(
                    "Update Failed",
                    "Unable to update account status."
                )
                return

            messagebox.showinfo(
                "Account Updated",
                f"Account status changed to {new_status}."
            )

            self.load_admin_accounts()

        except Exception as error:

            messagebox.showerror(
                "Account Status Update Error",
                str(error)
            )

    # ======================================
    # SEARCH CUSTOMERS FOR ACCOUNT OPENING
    # ======================================

    def search_account_opening_customers(self):

        if not self.verify_admin_access():
            return

        search_text = (
            self.account_opening_search_entry.get().strip()
        )

        if not search_text:

            messagebox.showwarning(
                "Missing Search",
                "Please enter customer search information."
            )
            return

        try:

            customers = search_customers(
                search_text,
                limit=50
            )

            self.account_opening_customers = {}

            customer_options = []

            for customer in customers:

                if customer.get("status") != "ACTIVE":
                    continue

                display_text = (
                    f"{customer['full_name']} | "
                    f"{customer['customer_number']} | "
                    f"ID: {customer['id']}"
                )

                customer_options.append(display_text)

                self.account_opening_customers[
                    display_text
                ] = customer

            self.account_opening_customer_combo["values"] = (
                customer_options
            )

            self.account_opening_customer_combo.set("")

            if not customer_options:

                messagebox.showinfo(
                    "Search Results",
                    "No active customers found."
                )

                return

            self.account_opening_customer_combo.current(0)

            messagebox.showinfo(
                "Customers Found",
                f"{len(customer_options)} active customer(s) found."
            )

        except Exception as error:

            messagebox.showerror(
                "Customer Search Error",
                str(error)
            )


    # ======================================
    # ADMIN OPEN BANK ACCOUNT
    # ======================================

    def process_admin_open_account(self):

        if not self.verify_admin_access():
            return

        selected_customer = (
            self.account_opening_customer_combo.get()
        )

        if not selected_customer:

            messagebox.showwarning(
                "Select Customer",
                "Please search and select a customer first."
            )
            return

        customer = self.account_opening_customers.get(
            selected_customer
        )

        if customer is None:

            messagebox.showerror(
                "Invalid Customer",
                "Please select a valid customer."
            )
            return

        account_type = (
            self.account_opening_type_combo.get().strip().upper()
        )

        if account_type not in ("SAVINGS", "CURRENT"):

            messagebox.showwarning(
                "Invalid Account Type",
                "Please select SAVINGS or CURRENT."
            )
            return

        try:

            # Fetch fresh customer information.

            customer = get_customer_by_id(
                customer["id"]
            )

            if customer is None:

                messagebox.showerror(
                    "Customer Not Found",
                    "The selected customer no longer exists."
                )
                return

            if customer["status"] != "ACTIVE":

                messagebox.showerror(
                    "Inactive Customer",
                    "Only active customers can open bank accounts."
                )
                return

            # Confirm account opening.

            confirmation = messagebox.askyesno(
                "Confirm Account Opening",
                (
                    "Open a new bank account for this customer?\n\n"
                    f"Customer: {customer['full_name']}\n"
                    f"Customer Number: {customer['customer_number']}\n"
                    f"Account Type: {account_type}\n\n"
                    "Opening Balance: Rs. 0.00\n\n"
                    "Do you want to continue?"
                )
            )

            if not confirmation:
                return

            # Create account with administrator authorization.

            account = create_account(
                customer_id=customer["id"],
                account_type=account_type,
                admin_id=self.admin_user["id"]
            )

            messagebox.showinfo(
                "Account Opened Successfully",
                (
                    "Bank account created successfully!\n\n"
                    f"Customer: {customer['full_name']}\n"
                    f"Account Number: {account['account_number']}\n"
                    f"Account Type: {account['account_type']}\n"
                    "Opening Balance: Rs. 0.00\n"
                    "Status: ACTIVE"
                )
            )

            # Refresh the existing account table.

            self.load_admin_accounts()

        except Exception as error:

            messagebox.showerror(
                "Account Opening Failed",
                str(error)
            )

    # ======================================
    # ADMIN ATM CARD MANAGEMENT
    # ======================================

    def show_admin_card_management(self):

        if not self.verify_admin_access():
            return

        self.clear_content()

        self.create_header("ATM Card Management")

        page = self.create_scrollable_page_container()

        self.create_label(
            page,
            "ATM Card Management",
            FONT_SIZE_TITLE,
            bold=True
        ).pack(anchor="w")

        self.create_label(
            page,
            "View, search and manage issued ATM cards.",
            color=THEME["text_secondary"]
        ).pack(anchor="w", pady=(8, 20))

        # SEARCH SECTION
        search_frame = tk.Frame(
            page,
            bg=THEME["surface"],
            padx=20,
            pady=15
        )
        search_frame.pack(fill="x", pady=(0, 15))

        self.create_label(
            search_frame,
            "Search by card number, account number, customer name or customer number",
            bold=True
        ).pack(anchor="w")

        self.card_search_entry = self.create_entry(search_frame)

        search_buttons = tk.Frame(
            search_frame,
            bg=THEME["surface"]
        )
        search_buttons.pack(fill="x")

        self.create_button(
            search_buttons,
            "Search",
            self.search_admin_cards
        ).pack(side="left", padx=(0, 10))

        self.create_button(
            search_buttons,
            "Show All",
            self.load_admin_cards,
            THEME["surface_light"]
        ).pack(side="left")

        # CARD TABLE
        table_frame = tk.Frame(
            page,
            bg=THEME["surface"]
        )
        table_frame.pack(fill="x", pady=(0, 15))

        columns = (
            "card_number",
            "customer_name",
            "customer_number",
            "account_number",
            "account_type",
            "expiry_date",
            "status"
        )

        self.card_tree = ttk.Treeview(
            table_frame,
            columns=columns,
            show="headings",
            height=9
        )

        headings = {
            "card_number": "Card Number",
            "customer_name": "Customer Name",
            "customer_number": "Customer Number",
            "account_number": "Account Number",
            "account_type": "Account Type",
            "expiry_date": "Expiry Date",
            "status": "Status"
        }

        widths = {
            "card_number": 135,
            "customer_name": 145,
            "customer_number": 125,
            "account_number": 135,
            "account_type": 100,
            "expiry_date": 100,
            "status": 90
        }

        for column in columns:
            self.card_tree.heading(
                column,
                text=headings[column]
            )

            self.card_tree.column(
                column,
                width=widths[column],
                anchor="center"
            )

        scrollbar = ttk.Scrollbar(
            table_frame,
            orient="vertical",
            command=self.card_tree.yview
        )

        self.card_tree.configure(
            yscrollcommand=scrollbar.set
        )

        self.card_tree.pack(
            side="left",
            fill="both",
            expand=True,
            padx=(10, 0),
            pady=10
        )

        scrollbar.pack(
            side="right",
            fill="y",
            padx=(0, 10),
            pady=10
        )

        self.card_tree.bind(
            "<<TreeviewSelect>>",
            self.show_selected_card_details
        )

        # CARD DETAILS
        details_frame = tk.Frame(
            page,
            bg=THEME["surface"],
            padx=20,
            pady=15
        )
        details_frame.pack(fill="x", pady=(0, 15))

        self.create_label(
            details_frame,
            "Selected Card Details",
            FONT_SIZE_MEDIUM,
            bold=True
        ).pack(anchor="w")

        self.card_details_label = tk.Label(
            details_frame,
            text="Select a card to view details.",
            bg=THEME["surface"],
            fg=THEME["text_secondary"],
            font=(FONT_FAMILY, FONT_SIZE_NORMAL),
            justify="left",
            anchor="w"
        )

        self.card_details_label.pack(
            fill="x",
            pady=10
        )

        self.create_label(
            details_frame,
            "Change Card Status",
            bold=True
        ).pack(anchor="w", pady=(10, 5))

        self.card_status_combo = ttk.Combobox(
            details_frame,
            values=("ACTIVE", "BLOCKED", "EXPIRED"),
            state="readonly",
            font=(FONT_FAMILY, 11)
        )

        self.card_status_combo.pack(
            fill="x",
            pady=(5, 12)
        )

        self.card_status_combo.set("ACTIVE")

        self.create_button(
            details_frame,
            "Update Card Status",
            self.change_selected_card_status,
            THEME["warning"]
        ).pack(fill="x")

        # ACTION BUTTONS
        action_frame = tk.Frame(
            page,
            bg=THEME["background"]
        )
        action_frame.pack(fill="x", pady=10)

        self.create_button(
            action_frame,
            "Refresh Cards",
            self.load_admin_cards
        ).pack(side="left", padx=(0, 10))

        self.create_button(
            action_frame,
            "Back to Admin Dashboard",
            self.show_admin_dashboard,
            THEME["surface_light"]
        ).pack(side="left")

        self.load_admin_cards()

    # ======================================
    # MASK CARD NUMBER
    # ======================================

    def mask_admin_card_number(self, card_number):

        return f"**** **** **** {card_number[-4:]}"

    # ======================================
    # LOAD ALL ATM CARDS
    # ======================================

    def load_admin_cards(self):

        if not self.verify_admin_access():
            return

        try:
            cards = list_cards(limit=1000)

            self.display_admin_cards(cards)

        except Exception as error:
            messagebox.showerror(
                "Card Loading Error",
                str(error)
            )

    # ======================================
    # SEARCH ATM CARDS
    # ======================================

    def search_admin_cards(self):

        if not self.verify_admin_access():
            return

        search_text = (
            self.card_search_entry.get().strip().lower()
        )

        if not search_text:
            self.load_admin_cards()
            return

        try:
            cards = list_cards(limit=1000)

            matching_cards = []

            for card in cards:

                card_number = str(
                    card.get("card_number", "")
                ).lower()

                account_number = str(
                    card.get("account_number", "")
                ).lower()

                customer_name = str(
                    card.get("full_name", "")
                ).lower()

                customer_number = str(
                    card.get("customer_number", "")
                ).lower()

                if (
                    search_text in card_number
                    or search_text in account_number
                    or search_text in customer_name
                    or search_text in customer_number
                ):
                    matching_cards.append(card)

            self.display_admin_cards(matching_cards)

            if not matching_cards:
                messagebox.showinfo(
                    "Search Results",
                    "No matching ATM cards found."
                )

        except Exception as error:
            messagebox.showerror(
                "Card Search Error",
                str(error)
            )

    # ======================================
    # DISPLAY ATM CARDS
    # ======================================

    def display_admin_cards(self, cards):

        for item in self.card_tree.get_children():
            self.card_tree.delete(item)

        self.card_details_label.config(
            text="Select a card to view details.",
            fg=THEME["text_secondary"]
        )

        self.card_status_combo.set("ACTIVE")

        for card in cards:

            masked_number = self.mask_admin_card_number(
                card["card_number"]
            )

            self.card_tree.insert(
                "",
                tk.END,
                iid=str(card["id"]),
                values=(
                    masked_number,
                    card.get("full_name", ""),
                    card.get("customer_number", ""),
                    card.get("account_number", ""),
                    card.get("account_type", ""),
                    card.get("expiry_date", ""),
                    card.get("status", "")
                )
            )

    # ======================================
    # SHOW SELECTED CARD DETAILS
    # ======================================

    def show_selected_card_details(self, event=None):

        if not self.verify_admin_access():
            return

        selected = self.card_tree.selection()

        if not selected:
            return

        try:
            card_id = int(selected[0])

            card = get_card_by_id(card_id)

            account = get_account_by_id(
                card["account_id"]
            )

            masked_number = self.mask_admin_card_number(
                card["card_number"]
            )

            details = (
                f"Card ID: {card['id']}\n"
                f"Card Number: {masked_number}\n"
                f"Customer Name: {account['full_name']}\n"
                f"Customer Number: {account['customer_number']}\n"
                f"Account Number: {account['account_number']}\n"
                f"Account Type: {account['account_type']}\n"
                f"Expiry Date: {card['expiry_date']}\n"
                f"Card Status: {card['status']}"
            )

            self.card_details_label.config(
                text=details,
                fg=THEME["text"]
            )

            self.card_status_combo.set(
                card["status"]
            )

        except Exception as error:
            messagebox.showerror(
                "Card Details Error",
                str(error)
            )

    # ======================================
    # CHANGE ATM CARD STATUS
    # ======================================

    def change_selected_card_status(self):

        if not self.verify_admin_access():
            return

        selected = self.card_tree.selection()

        if not selected:
            messagebox.showwarning(
                "Select Card",
                "Please select an ATM card first."
            )
            return

        new_status = (
            self.card_status_combo.get().strip().upper()
        )

        if new_status not in (
            "ACTIVE",
            "BLOCKED",
            "EXPIRED"
        ):
            messagebox.showwarning(
                "Invalid Status",
                "Please select a valid card status."
            )
            return

        try:
            card_id = int(selected[0])

            card = get_card_by_id(card_id)

            current_status = card["status"].upper()

            if current_status == new_status:
                messagebox.showinfo(
                    "No Change",
                    "The card already has this status."
                )
                return

            if current_status == "EXPIRED":
                messagebox.showwarning(
                    "Expired Card",
                    "An expired card cannot be reactivated or changed."
                )
                return

            confirmation = messagebox.askyesno(
                "Confirm Card Status Change",
                (
                    f"Card Number: "
                    f"{self.mask_admin_card_number(card['card_number'])}\n\n"
                    f"Current Status: {current_status}\n"
                    f"New Status: {new_status}\n\n"
                    "Do you want to continue?"
                )
            )

            if not confirmation:
                return

            updated_card = set_card_status(
                card_id,
                new_status
            )

            if updated_card is None:
                messagebox.showerror(
                    "Update Failed",
                    "Unable to update ATM card status."
                )
                return

            messagebox.showinfo(
                "Card Updated",
                f"ATM card status changed to {new_status}."
            )

            self.load_admin_cards()

        except Exception as error:
            messagebox.showerror(
                "Card Status Update Error",
                str(error)
            )


    # ======================================
    # ADMIN ATM CASH INVENTORY
    # ======================================

    def show_admin_cash_inventory(self):

        if not self.verify_admin_access():
            return

        self.clear_content()

        self.create_header("ATM Cash Inventory")

        page = self.create_scrollable_page_container()

        self.create_label(
            page,
            "ATM Cash Inventory Management",
            FONT_SIZE_TITLE,
            bold=True
        ).pack(anchor="w")

        self.create_label(
            page,
            "Monitor physical cash and manage ATM note quantities.",
            color=THEME["text_secondary"]
        ).pack(anchor="w", pady=(8, 20))

        # SUMMARY SECTION
        summary_frame = tk.Frame(
            page,
            bg=THEME["surface"],
            padx=20,
            pady=15
        )
        summary_frame.pack(fill="x", pady=(0, 15))

        self.create_label(
            summary_frame,
            "Total Available Cash",
            bold=True
        ).pack(anchor="w")

        self.inventory_total_label = tk.Label(
            summary_frame,
            text="Rs. 0.00",
            bg=THEME["surface"],
            fg=THEME["success"],
            font=(FONT_FAMILY, FONT_SIZE_TITLE, "bold")
        )
        self.inventory_total_label.pack(anchor="w", pady=5)

        self.inventory_notes_label = tk.Label(
            summary_frame,
            text="Total Notes: 0",
            bg=THEME["surface"],
            fg=THEME["text_secondary"],
            font=(FONT_FAMILY, FONT_SIZE_NORMAL)
        )
        self.inventory_notes_label.pack(anchor="w")

        # INVENTORY TABLE
        table_frame = tk.Frame(
            page,
            bg=THEME["surface"],
            padx=10,
            pady=10
        )
        table_frame.pack(fill="x", pady=(0, 15))

        columns = (
            "denomination",
            "note_count",
            "total_value",
            "updated_at"
        )

        self.inventory_tree = ttk.Treeview(
            table_frame,
            columns=columns,
            show="headings",
            height=4
        )

        headings = {
            "denomination": "Denomination",
            "note_count": "Available Notes",
            "total_value": "Total Value (Rs.)",
            "updated_at": "Last Updated"
        }

        widths = {
            "denomination": 130,
            "note_count": 130,
            "total_value": 160,
            "updated_at": 180
        }

        for column in columns:

            self.inventory_tree.heading(
                column,
                text=headings[column]
            )

            self.inventory_tree.column(
                column,
                width=widths[column],
                anchor="center"
            )

        self.inventory_tree.pack(
            fill="x",
            expand=True
        )

        # NOTE QUANTITY INPUT
        input_frame = tk.Frame(
            page,
            bg=THEME["surface"],
            padx=20,
            pady=15
        )
        input_frame.pack(fill="x", pady=(0, 15))

        self.create_label(
            input_frame,
            "Enter Note Quantities",
            FONT_SIZE_MEDIUM,
            bold=True
        ).pack(anchor="w", pady=(0, 12))

        self.create_label(
            input_frame,
            "Enter the number of notes for each denomination.",
            color=THEME["text_secondary"]
        ).pack(anchor="w", pady=(0, 12))

        self.inventory_100_entry = None
        self.inventory_200_entry = None
        self.inventory_500_entry = None

        denomination_inputs = (
            ("₹100 Notes", "inventory_100_entry"),
            ("₹200 Notes", "inventory_200_entry"),
            ("₹500 Notes", "inventory_500_entry")
        )

        for label_text, attribute_name in denomination_inputs:

            input_row = tk.Frame(
                input_frame,
                bg=THEME["surface"]
            )
            input_row.pack(fill="x", pady=5)

            self.create_label(
                input_row,
                label_text,
                bold=True
            ).pack(side="left")

            entry = self.create_entry(input_row)
            entry.pack(
                side="right",
                fill="x",
                expand=True,
                padx=(20, 0)
            )

            entry.insert(0, "0")

            setattr(
                self,
                attribute_name,
                entry
            )

        # LOAD AND REMOVE BUTTONS
        button_frame = tk.Frame(
            page,
            bg=THEME["background"]
        )
        button_frame.pack(fill="x", pady=(0, 15))

        self.create_button(
            button_frame,
            "Load Cash",
            self.process_load_atm_cash,
            THEME["success"]
        ).pack(side="left", padx=(0, 10))

        self.create_button(
            button_frame,
            "Remove Cash",
            self.process_remove_atm_cash,
            THEME["danger"]
        ).pack(side="left")

        # REFRESH AND BACK
        action_frame = tk.Frame(
            page,
            bg=THEME["background"]
        )
        action_frame.pack(fill="x", pady=10)

        self.create_button(
            action_frame,
            "Refresh Inventory",
            self.load_admin_inventory
        ).pack(side="left", padx=(0, 10))

        self.create_button(
            action_frame,
            "Back to Admin Dashboard",
            self.show_admin_dashboard,
            THEME["surface_light"]
        ).pack(side="left")

        self.load_admin_inventory()

    # ======================================
    # LOAD INVENTORY DATA
    # ======================================

    def load_admin_inventory(self):

        if not self.verify_admin_access():
            return

        try:
            inventory = get_inventory()

            for item in self.inventory_tree.get_children():
                self.inventory_tree.delete(item)

            for item in inventory["items"]:

                total_value = item["total_paise"] / 100

                self.inventory_tree.insert(
                    "",
                    tk.END,
                    values=(
                        f"Rs. {item['denomination']}",
                        item["note_count"],
                        f"{total_value:,.2f}",
                        item["updated_at"] or "Not updated"
                    )
                )

            total_cash = (
                inventory["total_cash_paise"] / 100
            )

            self.inventory_total_label.config(
                text=f"Rs. {total_cash:,.2f}"
            )

            self.inventory_notes_label.config(
                text=f"Total Notes: {inventory['total_notes']:,}"
            )

        except Exception as error:

            messagebox.showerror(
                "Inventory Loading Error",
                str(error)
            )

    # ======================================
    # GET NOTE INPUT
    # ======================================

    def get_admin_inventory_notes(self):

        entries = {
            100: self.inventory_100_entry,
            200: self.inventory_200_entry,
            500: self.inventory_500_entry
        }

        notes = {}

        for denomination, entry in entries.items():

            value = entry.get().strip()

            if not value:
                value = "0"

            if not value.isdigit():

                raise ValueError(
                    f"Enter a valid whole number for "
                    f"Rs. {denomination} notes."
                )

            note_count = int(value)

            if note_count < 0:

                raise ValueError(
                    "Note quantity cannot be negative."
                )

            if note_count > 0:
                notes[denomination] = note_count

        if not notes:

            raise ValueError(
                "Please enter at least one note quantity."
            )

        return notes

    # ======================================
    # RESET NOTE INPUTS
    # ======================================

    def reset_admin_inventory_inputs(self):

        self.inventory_100_entry.delete(0, tk.END)
        self.inventory_100_entry.insert(0, "0")

        self.inventory_200_entry.delete(0, tk.END)
        self.inventory_200_entry.insert(0, "0")

        self.inventory_500_entry.delete(0, tk.END)
        self.inventory_500_entry.insert(0, "0")

    # ======================================
    # LOAD CASH INTO ATM
    # ======================================

    def process_load_atm_cash(self):

        if not self.verify_admin_access():
            return

        try:
            notes = self.get_admin_inventory_notes()

            total_paise = (
                notes.get(100, 0) * 10000
                + notes.get(200, 0) * 20000
                + notes.get(500, 0) * 50000
            )

            total_amount = total_paise / 100

            confirmation = messagebox.askyesno(
                "Confirm Cash Loading",
                (
                    f"₹100 Notes: {notes.get(100, 0)}\n"
                    f"₹200 Notes: {notes.get(200, 0)}\n"
                    f"₹500 Notes: {notes.get(500, 0)}\n\n"
                    f"Total Amount: Rs. {total_amount:,.2f}\n\n"
                    "Do you want to load this cash into the ATM?"
                )
            )

            if not confirmation:
                return

            result = load_cash(
                self.admin_user["id"],
                notes
            )

            messagebox.showinfo(
                "Cash Loaded Successfully",
                (
                    f"Cash loaded successfully.\n\n"
                    f"Total Amount: Rs. "
                    f"{result['amount_paise'] / 100:,.2f}"
                )
            )

            self.reset_admin_inventory_inputs()
            self.load_admin_inventory()

        except ValueError as error:

            messagebox.showwarning(
                "Invalid Note Quantity",
                str(error)
            )

        except Exception as error:

            messagebox.showerror(
                "Cash Loading Error",
                str(error)
            )

    # ======================================
    # REMOVE CASH FROM ATM
    # ======================================

    def process_remove_atm_cash(self):

        if not self.verify_admin_access():
            return

        try:
            notes = self.get_admin_inventory_notes()

            total_paise = (
                notes.get(100, 0) * 10000
                + notes.get(200, 0) * 20000
                + notes.get(500, 0) * 50000
            )

            total_amount = total_paise / 100

            confirmation = messagebox.askyesno(
                "Confirm Cash Removal",
                (
                    f"₹100 Notes: {notes.get(100, 0)}\n"
                    f"₹200 Notes: {notes.get(200, 0)}\n"
                    f"₹500 Notes: {notes.get(500, 0)}\n\n"
                    f"Total Amount: Rs. {total_amount:,.2f}\n\n"
                    "Do you want to remove this cash from the ATM?"
                )
            )

            if not confirmation:
                return

            result = remove_cash(
                self.admin_user["id"],
                notes
            )

            messagebox.showinfo(
                "Cash Removed Successfully",
                (
                    f"Cash removed successfully.\n\n"
                    f"Total Amount: Rs. "
                    f"{result['amount_paise'] / 100:,.2f}"
                )
            )

            self.reset_admin_inventory_inputs()
            self.load_admin_inventory()

        except ValueError as error:

            messagebox.showwarning(
                "Invalid Note Quantity",
                str(error)
            )

        except Exception as error:

            messagebox.showerror(
                "Cash Removal Error",
                str(error)
            )


    # ======================================
    # ADMIN TRANSACTION REPORTS
    # ======================================

    def show_admin_transaction_reports(self):

        if not self.verify_admin_access():
            return

        self.clear_content()

        self.create_header("Transaction Reports")

        page = self.create_scrollable_page_container()

        self.create_label(
            page,
            "Transaction Reports",
            FONT_SIZE_TITLE,
            bold=True
        ).pack(anchor="w")

        self.create_label(
            page,
            "Monitor and filter banking transactions.",
            color=THEME["text_secondary"]
        ).pack(anchor="w", pady=(8, 20))

        # FILTER SECTION
        filter_frame = tk.Frame(
            page,
            bg=THEME["surface"],
            padx=20,
            pady=15
        )
        filter_frame.pack(fill="x", pady=(0, 15))

        self.create_label(
            filter_frame,
            "Report Filters",
            FONT_SIZE_MEDIUM,
            bold=True
        ).pack(anchor="w", pady=(0, 12))

        # START DATE
        self.create_label(
            filter_frame,
            "Start Date (YYYY-MM-DD)"
        ).pack(anchor="w")

        self.report_start_date_entry = self.create_entry(
            filter_frame
        )
        self.report_start_date_entry.pack(
            fill="x",
            pady=(5, 10)
        )

        # END DATE
        self.create_label(
            filter_frame,
            "End Date (YYYY-MM-DD)"
        ).pack(anchor="w")

        self.report_end_date_entry = self.create_entry(
            filter_frame
        )
        self.report_end_date_entry.pack(
            fill="x",
            pady=(5, 10)
        )

        # TRANSACTION TYPE
        self.create_label(
            filter_frame,
            "Transaction Type"
        ).pack(anchor="w")

        self.report_type_combo = ttk.Combobox(
            filter_frame,
            values=(
                "ALL",
                "DEPOSIT",
                "WITHDRAWAL",
                "TRANSFER",
                "ADJUSTMENT"
            ),
            state="readonly",
            font=(FONT_FAMILY, 11)
        )

        self.report_type_combo.pack(
            fill="x",
            pady=(5, 10)
        )

        self.report_type_combo.set("ALL")

        # TRANSACTION STATUS
        self.create_label(
            filter_frame,
            "Transaction Status"
        ).pack(anchor="w")

        self.report_status_combo = ttk.Combobox(
            filter_frame,
            values=(
                "ALL",
                "PENDING",
                "SUCCESS",
                "FAILED",
                "REVERSED"
            ),
            state="readonly",
            font=(FONT_FAMILY, 11)
        )

        self.report_status_combo.pack(
            fill="x",
            pady=(5, 12)
        )

        self.report_status_combo.set("ALL")

        filter_buttons = tk.Frame(
            filter_frame,
            bg=THEME["surface"]
        )
        filter_buttons.pack(fill="x")

        self.create_button(
            filter_buttons,
            "Apply Filters",
            self.search_admin_transactions
        ).pack(side="left", padx=(0, 10))

        self.create_button(
            filter_buttons,
            "Reset Filters",
            self.reset_admin_transaction_filters,
            THEME["surface_light"]
        ).pack(side="left")

        # DAILY SUMMARY SECTION
        summary_frame = tk.Frame(
            page,
            bg=THEME["surface"],
            padx=20,
            pady=15
        )
        summary_frame.pack(fill="x", pady=(0, 15))

        self.create_label(
            summary_frame,
            "Daily Transaction Summary",
            FONT_SIZE_MEDIUM,
            bold=True
        ).pack(anchor="w")

        self.create_label(
            summary_frame,
            "Summary Date (YYYY-MM-DD)"
        ).pack(anchor="w", pady=(10, 5))

        self.daily_summary_date_entry = self.create_entry(
            summary_frame
        )
        self.daily_summary_date_entry.pack(
            fill="x",
            pady=(0, 10)
        )

        from datetime import datetime

        self.daily_summary_date_entry.insert(
            0,
            datetime.now().strftime("%Y-%m-%d")
        )

        self.create_button(
            summary_frame,
            "Generate Daily Summary",
            self.generate_admin_daily_summary
        ).pack(fill="x")

        self.daily_summary_label = tk.Label(
            summary_frame,
            text="Generate a daily summary to view totals.",
            bg=THEME["surface"],
            fg=THEME["text_secondary"],
            font=(FONT_FAMILY, FONT_SIZE_NORMAL),
            justify="left",
            anchor="w"
        )

        self.daily_summary_label.pack(
            fill="x",
            pady=12
        )

        # TRANSACTION TABLE
        table_frame = tk.Frame(
            page,
            bg=THEME["surface"]
        )
        table_frame.pack(fill="x", pady=(0, 15))

        self.create_label(
            table_frame,
            "Transaction Records (Latest 100)",
            FONT_SIZE_MEDIUM,
            bold=True
        ).pack(anchor="w", padx=10, pady=10)

        columns = (
            "date",
            "reference",
            "type",
            "source",
            "destination",
            "amount",
            "status"
        )

        self.transaction_report_tree = ttk.Treeview(
            table_frame,
            columns=columns,
            show="headings",
            height=12
        )

        headings = {
            "date": "Date",
            "reference": "Reference Number",
            "type": "Type",
            "source": "Source Account ID",
            "destination": "Destination Account ID",
            "amount": "Amount (Rs.)",
            "status": "Status"
        }

        widths = {
            "date": 145,
            "reference": 170,
            "type": 110,
            "source": 110,
            "destination": 120,
            "amount": 120,
            "status": 100
        }

        for column in columns:

            self.transaction_report_tree.heading(
                column,
                text=headings[column]
            )

            self.transaction_report_tree.column(
                column,
                width=widths[column],
                anchor="center"
            )

        scrollbar = ttk.Scrollbar(
            table_frame,
            orient="vertical",
            command=self.transaction_report_tree.yview
        )

        self.transaction_report_tree.configure(
            yscrollcommand=scrollbar.set
        )

        self.transaction_report_tree.pack(
            side="left",
            fill="both",
            expand=True,
            padx=(10, 0),
            pady=10
        )

        scrollbar.pack(
            side="right",
            fill="y",
            padx=(0, 10),
            pady=10
        )

        self.transaction_report_total_label = tk.Label(
            page,
            text="Total matching records: 0",
            bg=THEME["background"],
            fg=THEME["text_secondary"],
            font=(FONT_FAMILY, FONT_SIZE_NORMAL)
        )

        self.transaction_report_total_label.pack(
            anchor="w",
            pady=10
        )

        # ACTION BUTTONS
        action_frame = tk.Frame(
            page,
            bg=THEME["background"]
        )
        action_frame.pack(fill="x", pady=10)

        self.create_button(
            action_frame,
            "Refresh Report",
            self.search_admin_transactions
        ).pack(side="left", padx=(0, 10))

        self.create_button(
            action_frame,
            "Back to Admin Dashboard",
            self.show_admin_dashboard,
            THEME["surface_light"]
        ).pack(side="left")

        self.search_admin_transactions()

    # ======================================
    # SEARCH TRANSACTIONS
    # ======================================

    def search_admin_transactions(self):

        if not self.verify_admin_access():
            return

        start_date = (
            self.report_start_date_entry.get().strip()
            or None
        )

        end_date = (
            self.report_end_date_entry.get().strip()
            or None
        )

        transaction_type = (
            self.report_type_combo.get()
        )

        status = (
            self.report_status_combo.get()
        )

        if transaction_type == "ALL":
            transaction_type = None

        if status == "ALL":
            status = None

        try:
            report = get_transaction_report(
                start_date=start_date,
                end_date=end_date,
                transaction_type=transaction_type,
                status=status,
                limit=100,
                offset=0
            )

            self.display_admin_transactions(report)

        except Exception as error:

            messagebox.showerror(
                "Transaction Report Error",
                str(error)
            )

    # ======================================
    # DISPLAY TRANSACTION REPORT
    # ======================================

    def display_admin_transactions(self, report):

        for item in self.transaction_report_tree.get_children():
            self.transaction_report_tree.delete(item)

        for transaction in report["items"]:

            amount = (
                transaction["amount_paise"] / 100
            )

            created_at = transaction["created_at"]

            self.transaction_report_tree.insert(
                "",
                tk.END,
                iid=str(transaction["id"]),
                values=(
                    created_at,
                    transaction["reference_number"],
                    transaction["transaction_type"],
                    transaction["source_account_id"] or "-",
                    transaction["destination_account_id"] or "-",
                    f"{amount:,.2f}",
                    transaction["status"]
                )
            )

        self.transaction_report_total_label.config(
            text=(
                f"Total matching records: {report['total']} | "
                f"Currently displayed: {report['returned']}"
            )
        )

    # ======================================
    # RESET TRANSACTION FILTERS
    # ======================================

    def reset_admin_transaction_filters(self):

        if not self.verify_admin_access():
            return

        self.report_start_date_entry.delete(0, tk.END)
        self.report_end_date_entry.delete(0, tk.END)

        self.report_type_combo.set("ALL")
        self.report_status_combo.set("ALL")

        self.search_admin_transactions()

    # ======================================
    # GENERATE DAILY SUMMARY
    # ======================================

    def generate_admin_daily_summary(self):

        if not self.verify_admin_access():
            return

        report_date = (
            self.daily_summary_date_entry.get().strip()
        )

        try:
            summary = get_daily_transaction_summary(
                report_date
            )

            total_amount = (
                summary["total_amount_paise"] / 100
            )

            successful_amount = (
                summary["successful_amount_paise"] / 100
            )

            summary_text = (
                f"Report Date: {summary['report_date']}\n\n"
                f"Total Transactions: "
                f"{summary['total_transactions']}\n"
                f"Successful Transactions: "
                f"{summary['successful_transactions']}\n"
                f"Total Transaction Amount: "
                f"Rs. {total_amount:,.2f}\n"
                f"Successful Transaction Amount: "
                f"Rs. {successful_amount:,.2f}\n\n"
                f"TRANSACTION BREAKDOWN\n"
            )

            if summary["breakdown"]:

                for item in summary["breakdown"]:

                    amount = (
                        item["total_amount_paise"] / 100
                    )

                    summary_text += (
                        f"\n{item['transaction_type']} - "
                        f"{item['status']}\n"
                        f"Count: {item['transaction_count']} | "
                        f"Amount: Rs. {amount:,.2f}\n"
                    )

            else:

                summary_text += "\nNo transactions found for this date."

            self.daily_summary_label.config(
                text=summary_text,
                fg=THEME["text"]
            )

        except Exception as error:

            messagebox.showerror(
                "Daily Summary Error",
                str(error)
            )


    # ======================================
    # ADMIN AUDIT LOG MANAGEMENT
    # ======================================

    def show_admin_audit_logs(self):

        if not self.verify_admin_access():
            return

        self.clear_content()

        self.create_header("Audit Log Management")

        page = self.create_scrollable_page_container()

        self.create_label(
            page,
            "System Audit Logs",
            FONT_SIZE_TITLE,
            bold=True
        ).pack(anchor="w")

        self.create_label(
            page,
            "Monitor important activities recorded by CoreBank ATM.",
            color=THEME["text_secondary"]
        ).pack(anchor="w", pady=(8, 20))

        # FILTER SECTION
        filter_frame = tk.Frame(
            page,
            bg=THEME["surface"],
            padx=20,
            pady=15
        )
        filter_frame.pack(fill="x", pady=(0, 15))

        self.create_label(
            filter_frame,
            "Audit Log Filters",
            FONT_SIZE_MEDIUM,
            bold=True
        ).pack(anchor="w", pady=(0, 12))

        # START DATE
        self.create_label(
            filter_frame,
            "Start Date (YYYY-MM-DD)"
        ).pack(anchor="w")

        self.audit_start_date_entry = self.create_entry(
            filter_frame
        )
        self.audit_start_date_entry.pack(
            fill="x",
            pady=(5, 10)
        )

        # END DATE
        self.create_label(
            filter_frame,
            "End Date (YYYY-MM-DD)"
        ).pack(anchor="w")

        self.audit_end_date_entry = self.create_entry(
            filter_frame
        )
        self.audit_end_date_entry.pack(
            fill="x",
            pady=(5, 10)
        )

        # ACTOR TYPE
        self.create_label(
            filter_frame,
            "Actor Type"
        ).pack(anchor="w")

        self.audit_actor_type_combo = ttk.Combobox(
            filter_frame,
            values=(
                "ALL",
                "CUSTOMER",
                "ADMIN",
                "SYSTEM"
            ),
            state="readonly",
            font=(FONT_FAMILY, 11)
        )

        self.audit_actor_type_combo.pack(
            fill="x",
            pady=(5, 10)
        )

        self.audit_actor_type_combo.set("ALL")

        # ACTOR ID
        self.create_label(
            filter_frame,
            "Actor ID (Optional)"
        ).pack(anchor="w")

        self.audit_actor_id_entry = self.create_entry(
            filter_frame
        )
        self.audit_actor_id_entry.pack(
            fill="x",
            pady=(5, 10)
        )

        # ACTION SEARCH
        self.create_label(
            filter_frame,
            "Audit Action Search (Optional)"
        ).pack(anchor="w")

        self.audit_action_entry = self.create_entry(
            filter_frame
        )
        self.audit_action_entry.pack(
            fill="x",
            pady=(5, 12)
        )

        # FILTER BUTTONS
        filter_buttons = tk.Frame(
            filter_frame,
            bg=THEME["surface"]
        )
        filter_buttons.pack(fill="x")

        self.create_button(
            filter_buttons,
            "Apply Filters",
            self.search_admin_audit_logs
        ).pack(side="left", padx=(0, 10))

        self.create_button(
            filter_buttons,
            "Reset Filters",
            self.reset_admin_audit_filters,
            THEME["surface_light"]
        ).pack(side="left")

        # AUDIT LOG TABLE
        table_frame = tk.Frame(
            page,
            bg=THEME["surface"]
        )
        table_frame.pack(fill="x", pady=(0, 15))

        self.create_label(
            table_frame,
            "Audit Records (Latest 100)",
            FONT_SIZE_MEDIUM,
            bold=True
        ).pack(anchor="w", padx=10, pady=10)

        columns = (
            "date",
            "actor_type",
            "actor_id",
            "action",
            "description",
            "ip_address"
        )

        self.audit_log_tree = ttk.Treeview(
            table_frame,
            columns=columns,
            show="headings",
            height=14
        )

        headings = {
            "date": "Date",
            "actor_type": "Actor Type",
            "actor_id": "Actor ID",
            "action": "Action",
            "description": "Description",
            "ip_address": "IP Address"
        }

        widths = {
            "date": 145,
            "actor_type": 100,
            "actor_id": 80,
            "action": 160,
            "description": 300,
            "ip_address": 130
        }

        for column in columns:

            self.audit_log_tree.heading(
                column,
                text=headings[column]
            )

            self.audit_log_tree.column(
                column,
                width=widths[column],
                anchor="center"
            )

        scrollbar = ttk.Scrollbar(
            table_frame,
            orient="vertical",
            command=self.audit_log_tree.yview
        )

        self.audit_log_tree.configure(
            yscrollcommand=scrollbar.set
        )

        self.audit_log_tree.pack(
            side="left",
            fill="both",
            expand=True,
            padx=(10, 0),
            pady=10
        )

        scrollbar.pack(
            side="right",
            fill="y",
            padx=(0, 10),
            pady=10
        )

        # RECORD COUNT
        self.audit_log_total_label = tk.Label(
            page,
            text="Total matching records: 0",
            bg=THEME["background"],
            fg=THEME["text_secondary"],
            font=(FONT_FAMILY, FONT_SIZE_NORMAL)
        )

        self.audit_log_total_label.pack(
            anchor="w",
            pady=10
        )

        # ACTION BUTTONS
        action_frame = tk.Frame(
            page,
            bg=THEME["background"]
        )
        action_frame.pack(fill="x", pady=10)

        self.create_button(
            action_frame,
            "Refresh Logs",
            self.search_admin_audit_logs
        ).pack(side="left", padx=(0, 10))

        self.create_button(
            action_frame,
            "Back to Admin Dashboard",
            self.show_admin_dashboard,
            THEME["surface_light"]
        ).pack(side="left")

        self.search_admin_audit_logs()

    # ======================================
    # SEARCH AUDIT LOGS
    # ======================================

    def search_admin_audit_logs(self):

        if not self.verify_admin_access():
            return

        start_date = (
            self.audit_start_date_entry.get().strip()
            or None
        )

        end_date = (
            self.audit_end_date_entry.get().strip()
            or None
        )

        actor_type = self.audit_actor_type_combo.get()

        if actor_type == "ALL":
            actor_type = None

        actor_id_text = (
            self.audit_actor_id_entry.get().strip()
        )

        action = (
            self.audit_action_entry.get().strip()
            or None
        )

        actor_id = None

        if actor_id_text:

            if not actor_id_text.isdigit():

                messagebox.showerror(
                    "Invalid Actor ID",
                    "Actor ID must contain positive numbers only."
                )
                return

            actor_id = int(actor_id_text)

            if actor_id <= 0:

                messagebox.showerror(
                    "Invalid Actor ID",
                    "Actor ID must be greater than zero."
                )
                return

        try:

            report = get_audit_log_report(
                start_date=start_date,
                end_date=end_date,
                actor_type=actor_type,
                actor_id=actor_id,
                action=action,
                limit=100,
                offset=0
            )

            self.display_admin_audit_logs(report)

        except Exception as error:

            messagebox.showerror(
                "Audit Log Error",
                str(error)
            )

    # ======================================
    # DISPLAY AUDIT LOGS
    # ======================================

    def display_admin_audit_logs(self, report):

        for item in self.audit_log_tree.get_children():
            self.audit_log_tree.delete(item)

        for log in report["items"]:

            self.audit_log_tree.insert(
                "",
                tk.END,
                iid=str(log["id"]),
                values=(
                    log["created_at"],
                    log["actor_type"],
                    log["actor_id"] or "-",
                    log["action"],
                    log["description"] or "-",
                    log["ip_address"] or "-"
                )
            )

        self.audit_log_total_label.config(
            text=(
                f"Total matching records: {report['total']} | "
                f"Currently displayed: {report['returned']}"
            )
        )

    # ======================================
    # RESET AUDIT LOG FILTERS
    # ======================================

    def reset_admin_audit_filters(self):

        if not self.verify_admin_access():
            return

        self.audit_start_date_entry.delete(0, tk.END)
        self.audit_end_date_entry.delete(0, tk.END)

        self.audit_actor_type_combo.set("ALL")

        self.audit_actor_id_entry.delete(0, tk.END)
        self.audit_action_entry.delete(0, tk.END)

        self.search_admin_audit_logs()


    # ======================================
    # ADMIN ACTIVITY REPORTS
    # ======================================

    def show_admin_activity_reports(self):

        if not self.verify_admin_access():
            return

        self.clear_content()

        self.create_header("Admin Activity Reports")

        page = self.create_scrollable_page_container()

        self.create_label(
            page,
            "Administrator Activity Reports",
            FONT_SIZE_TITLE,
            bold=True
        ).pack(anchor="w")

        self.create_label(
            page,
            "Review administrator actions and account information.",
            color=THEME["text_secondary"]
        ).pack(anchor="w", pady=(8, 20))

        # FILTER SECTION
        filter_frame = tk.Frame(
            page,
            bg=THEME["surface"],
            padx=20,
            pady=15
        )
        filter_frame.pack(fill="x", pady=(0, 15))

        self.create_label(
            filter_frame,
            "Activity Filters",
            FONT_SIZE_MEDIUM,
            bold=True
        ).pack(anchor="w", pady=(0, 12))

        # START DATE
        self.create_label(
            filter_frame,
            "Start Date (YYYY-MM-DD)"
        ).pack(anchor="w")

        self.admin_activity_start_entry = self.create_entry(
            filter_frame
        )
        self.admin_activity_start_entry.pack(
            fill="x",
            pady=(5, 10)
        )

        # END DATE
        self.create_label(
            filter_frame,
            "End Date (YYYY-MM-DD)"
        ).pack(anchor="w")

        self.admin_activity_end_entry = self.create_entry(
            filter_frame
        )
        self.admin_activity_end_entry.pack(
            fill="x",
            pady=(5, 10)
        )

        # ADMIN ID
        self.create_label(
            filter_frame,
            "Administrator ID (Optional)"
        ).pack(anchor="w")

        self.admin_activity_id_entry = self.create_entry(
            filter_frame
        )
        self.admin_activity_id_entry.pack(
            fill="x",
            pady=(5, 10)
        )

        # ACTION SEARCH
        self.create_label(
            filter_frame,
            "Action Search (Optional)"
        ).pack(anchor="w")

        self.admin_activity_action_entry = self.create_entry(
            filter_frame
        )
        self.admin_activity_action_entry.pack(
            fill="x",
            pady=(5, 12)
        )

        # FILTER BUTTONS
        filter_buttons = tk.Frame(
            filter_frame,
            bg=THEME["surface"]
        )
        filter_buttons.pack(fill="x")

        self.create_button(
            filter_buttons,
            "Apply Filters",
            self.search_admin_activity_reports
        ).pack(side="left", padx=(0, 10))

        self.create_button(
            filter_buttons,
            "Reset Filters",
            self.reset_admin_activity_filters,
            THEME["surface_light"]
        ).pack(side="left")

        # ACTIVITY TABLE
        table_frame = tk.Frame(
            page,
            bg=THEME["surface"]
        )
        table_frame.pack(fill="x", pady=(0, 15))

        self.create_label(
            table_frame,
            "Administrator Activity Records (Latest 100)",
            FONT_SIZE_MEDIUM,
            bold=True
        ).pack(anchor="w", padx=10, pady=10)

        columns = (
            "date",
            "admin_id",
            "username",
            "full_name",
            "role",
            "admin_status",
            "action",
            "description",
            "ip_address"
        )

        self.admin_activity_tree = ttk.Treeview(
            table_frame,
            columns=columns,
            show="headings",
            height=14
        )

        headings = {
            "date": "Date",
            "admin_id": "Admin ID",
            "username": "Username",
            "full_name": "Full Name",
            "role": "Role",
            "admin_status": "Account Status",
            "action": "Action",
            "description": "Description",
            "ip_address": "IP Address"
        }

        widths = {
            "date": 145,
            "admin_id": 80,
            "username": 120,
            "full_name": 150,
            "role": 110,
            "admin_status": 120,
            "action": 160,
            "description": 250,
            "ip_address": 130
        }

        for column in columns:

            self.admin_activity_tree.heading(
                column,
                text=headings[column]
            )

            self.admin_activity_tree.column(
                column,
                width=widths[column],
                anchor="center"
            )

        scrollbar = ttk.Scrollbar(
            table_frame,
            orient="vertical",
            command=self.admin_activity_tree.yview
        )

        self.admin_activity_tree.configure(
            yscrollcommand=scrollbar.set
        )

        self.admin_activity_tree.pack(
            side="left",
            fill="both",
            expand=True,
            padx=(10, 0),
            pady=10
        )

        scrollbar.pack(
            side="right",
            fill="y",
            padx=(0, 10),
            pady=10
        )

        # TOTAL RECORDS
        self.admin_activity_total_label = tk.Label(
            page,
            text="Total matching records: 0",
            bg=THEME["background"],
            fg=THEME["text_secondary"],
            font=(FONT_FAMILY, FONT_SIZE_NORMAL)
        )

        self.admin_activity_total_label.pack(
            anchor="w",
            pady=10
        )

        # ACTION BUTTONS
        action_frame = tk.Frame(
            page,
            bg=THEME["background"]
        )
        action_frame.pack(fill="x", pady=10)

        self.create_button(
            action_frame,
            "Refresh Report",
            self.search_admin_activity_reports
        ).pack(side="left", padx=(0, 10))

        self.create_button(
            action_frame,
            "Back to Admin Dashboard",
            self.show_admin_dashboard,
            THEME["surface_light"]
        ).pack(side="left")

        self.search_admin_activity_reports()

    # ======================================
    # SEARCH ADMIN ACTIVITY
    # ======================================

    def search_admin_activity_reports(self):

        if not self.verify_admin_access():
            return

        start_date = (
            self.admin_activity_start_entry.get().strip()
            or None
        )

        end_date = (
            self.admin_activity_end_entry.get().strip()
            or None
        )

        admin_id_text = (
            self.admin_activity_id_entry.get().strip()
        )

        action = (
            self.admin_activity_action_entry.get().strip()
            or None
        )

        admin_id = None

        if admin_id_text:

            if not admin_id_text.isdigit():

                messagebox.showerror(
                    "Invalid Administrator ID",
                    "Administrator ID must contain positive numbers only."
                )
                return

            admin_id = int(admin_id_text)

            if admin_id <= 0:

                messagebox.showerror(
                    "Invalid Administrator ID",
                    "Administrator ID must be greater than zero."
                )
                return

        try:

            report = get_admin_activity_report(
                start_date=start_date,
                end_date=end_date,
                admin_id=admin_id,
                action=action,
                limit=100,
                offset=0
            )

            self.display_admin_activity_reports(report)

        except Exception as error:

            messagebox.showerror(
                "Admin Activity Report Error",
                str(error)
            )

    # ======================================
    # DISPLAY ADMIN ACTIVITY
    # ======================================

    def display_admin_activity_reports(self, report):

        for item in self.admin_activity_tree.get_children():
            self.admin_activity_tree.delete(item)

        for activity in report["items"]:

            self.admin_activity_tree.insert(
                "",
                tk.END,
                iid=str(activity["id"]),
                values=(
                    activity["created_at"],
                    activity["admin_id"],
                    activity["username"] or "-",
                    activity["full_name"] or "-",
                    activity["role"] or "-",
                    activity["admin_status"] or "-",
                    activity["action"],
                    activity["description"] or "-",
                    activity["ip_address"] or "-"
                )
            )

        self.admin_activity_total_label.config(
            text=(
                f"Total matching records: {report['total']} | "
                f"Currently displayed: {report['returned']}"
            )
        )

    # ======================================
    # RESET ADMIN ACTIVITY FILTERS
    # ======================================

    def reset_admin_activity_filters(self):

        if not self.verify_admin_access():
            return

        self.admin_activity_start_entry.delete(0, tk.END)
        self.admin_activity_end_entry.delete(0, tk.END)

        self.admin_activity_id_entry.delete(0, tk.END)
        self.admin_activity_action_entry.delete(0, tk.END)

        self.search_admin_activity_reports()

    # ======================================
    # VERIFY SUPER ADMIN ACCESS
    # ======================================

    def verify_super_admin_access(self):

        if self.admin_user is None:
            messagebox.showwarning(
                "Access Denied",
                "Please login as a super administrator."
            )
            self.show_admin_login()
            return False

        try:
            allowed = check_admin_permission(
                self.admin_user["id"],
                required_role="SUPER_ADMIN"
            )

            if not allowed:
                messagebox.showerror(
                    "Access Denied",
                    "Only an active SUPER_ADMIN can manage administrators."
                )
                return False

            return True

        except Exception as error:
            messagebox.showerror(
                "Permission Error",
                str(error)
            )
            return False


    # ======================================
    # ADMINISTRATOR MANAGEMENT
    # ======================================

    def show_admin_management(self):

        if not self.verify_super_admin_access():
            return

        self.clear_content()

        self.create_header("Administrator Management")

        page = self.create_scrollable_page_container()

        self.create_label(
            page,
            "Administrator Management",
            FONT_SIZE_TITLE,
            bold=True
        ).pack(anchor="w")

        self.create_label(
            page,
            "Manage administrator accounts and permissions.",
            color=THEME["text_secondary"]
        ).pack(anchor="w", pady=(8, 20))

        # ==================================
        # CREATE ADMINISTRATOR
        # ==================================

        create_frame = tk.Frame(
            page,
            bg=THEME["surface"],
            padx=20,
            pady=15
        )
        create_frame.pack(fill="x", pady=(0, 15))

        self.create_label(
            create_frame,
            "Create New Administrator",
            FONT_SIZE_MEDIUM,
            bold=True
        ).pack(anchor="w", pady=(0, 12))

        self.create_label(
            create_frame,
            "Full Name"
        ).pack(anchor="w")

        self.new_admin_full_name_entry = self.create_entry(
            create_frame
        )
        self.new_admin_full_name_entry.pack(
            fill="x",
            pady=(5, 10)
        )

        self.create_label(
            create_frame,
            "Username"
        ).pack(anchor="w")

        self.new_admin_username_entry = self.create_entry(
            create_frame
        )
        self.new_admin_username_entry.pack(
            fill="x",
            pady=(5, 10)
        )

        self.create_label(
            create_frame,
            "Password (12–128 characters)"
        ).pack(anchor="w")

        self.new_admin_password_entry = self.create_entry(
            create_frame
        )
        self.new_admin_password_entry.configure(
            show="*"
        )
        self.new_admin_password_entry.pack(
            fill="x",
            pady=(5, 10)
        )

        self.create_label(
            create_frame,
            "Administrator Role"
        ).pack(anchor="w")

        self.new_admin_role_combo = ttk.Combobox(
            create_frame,
            values=("ADMIN", "SUPER_ADMIN"),
            state="readonly",
            font=(FONT_FAMILY, 11)
        )
        self.new_admin_role_combo.pack(
            fill="x",
            pady=(5, 12)
        )
        self.new_admin_role_combo.set("ADMIN")

        self.create_button(
            create_frame,
            "Create Administrator",
            self.process_create_admin
        ).pack(fill="x")

        # ==================================
        # ADMINISTRATOR LIST
        # ==================================

        table_frame = tk.Frame(
            page,
            bg=THEME["surface"],
            padx=10,
            pady=10
        )
        table_frame.pack(fill="x", pady=(0, 15))

        self.create_label(
            table_frame,
            "Administrator Accounts",
            FONT_SIZE_MEDIUM,
            bold=True
        ).pack(anchor="w", pady=(0, 10))

        columns = (
            "admin_id",
            "username",
            "full_name",
            "role",
            "status",
            "created_at"
        )

        self.admin_management_tree = ttk.Treeview(
            table_frame,
            columns=columns,
            show="headings",
            height=10
        )

        headings = {
            "admin_id": "ID",
            "username": "Username",
            "full_name": "Full Name",
            "role": "Role",
            "status": "Status",
            "created_at": "Created At"
        }

        widths = {
            "admin_id": 60,
            "username": 130,
            "full_name": 180,
            "role": 120,
            "status": 100,
            "created_at": 170
        }

        for column in columns:

            self.admin_management_tree.heading(
                column,
                text=headings[column]
            )

            self.admin_management_tree.column(
                column,
                width=widths[column],
                anchor="center"
            )

        scrollbar = ttk.Scrollbar(
            table_frame,
            orient="vertical",
            command=self.admin_management_tree.yview
        )

        self.admin_management_tree.configure(
            yscrollcommand=scrollbar.set
        )

        self.admin_management_tree.pack(
            side="left",
            fill="both",
            expand=True
        )

        scrollbar.pack(
            side="right",
            fill="y"
        )

        self.admin_management_tree.bind(
            "<<TreeviewSelect>>",
            self.show_selected_admin_details
        )

        # ==================================
        # SELECTED ADMIN DETAILS
        # ==================================

        details_frame = tk.Frame(
            page,
            bg=THEME["surface"],
            padx=20,
            pady=15
        )
        details_frame.pack(fill="x", pady=(0, 15))

        self.create_label(
            details_frame,
            "Selected Administrator",
            FONT_SIZE_MEDIUM,
            bold=True
        ).pack(anchor="w", pady=(0, 10))

        self.selected_admin_details_label = tk.Label(
            details_frame,
            text="Select an administrator from the table.",
            bg=THEME["surface"],
            fg=THEME["text_secondary"],
            font=(FONT_FAMILY, FONT_SIZE_NORMAL),
            justify="left",
            anchor="w"
        )
        self.selected_admin_details_label.pack(
            fill="x",
            pady=(0, 12)
        )

        # ==================================
        # STATUS AND ROLE CONTROLS
        # ==================================

        self.create_label(
            details_frame,
            "Change Status"
        ).pack(anchor="w")

        self.admin_management_status_combo = ttk.Combobox(
            details_frame,
            values=("ACTIVE", "INACTIVE"),
            state="readonly",
            font=(FONT_FAMILY, 11)
        )
        self.admin_management_status_combo.pack(
            fill="x",
            pady=(5, 10)
        )
        self.admin_management_status_combo.set("ACTIVE")

        self.create_button(
            details_frame,
            "Update Administrator Status",
            self.process_update_admin_status
        ).pack(fill="x", pady=(0, 12))

        self.create_label(
            details_frame,
            "Change Role"
        ).pack(anchor="w")

        self.admin_management_role_combo = ttk.Combobox(
            details_frame,
            values=("ADMIN", "SUPER_ADMIN"),
            state="readonly",
            font=(FONT_FAMILY, 11)
        )
        self.admin_management_role_combo.pack(
            fill="x",
            pady=(5, 10)
        )
        self.admin_management_role_combo.set("ADMIN")

        self.create_button(
            details_frame,
            "Update Administrator Role",
            self.process_update_admin_role
        ).pack(fill="x", pady=(0, 12))

        # ==================================
        # DELETE ADMINISTRATOR
        # ==================================

        self.create_button(
            details_frame,
            "Delete Inactive Administrator",
            self.process_delete_admin,
            THEME["danger"]
        ).pack(fill="x")

        # ==================================
        # FOOTER BUTTONS
        # ==================================

        footer = tk.Frame(
            page,
            bg=THEME["background"]
        )
        footer.pack(fill="x", pady=10)

        self.create_button(
            footer,
            "Refresh Administrators",
            self.load_admin_management
        ).pack(side="left", padx=(0, 10))

        self.create_button(
            footer,
            "Back to Admin Dashboard",
            self.show_admin_dashboard,
            THEME["surface_light"]
        ).pack(side="left")

        self.load_admin_management()

    # ======================================
    # LOAD ADMINISTRATORS
    # ======================================

    def load_admin_management(self):

        if not self.verify_super_admin_access():
            return

        try:

            admins = list_admins()

            for item in self.admin_management_tree.get_children():
                self.admin_management_tree.delete(item)

            for admin in admins:

                self.admin_management_tree.insert(
                    "",
                    tk.END,
                    iid=str(admin["id"]),
                    values=(
                        admin["id"],
                        admin["username"],
                        admin["full_name"],
                        admin["role"],
                        admin["status"],
                        admin["created_at"]
                    )
                )

        except Exception as error:

            messagebox.showerror(
                "Administrator Loading Error",
                str(error)
            )

    # ======================================
    # SELECTED ADMIN DETAILS
    # ======================================

    def get_selected_admin_id(self):

        selected = self.admin_management_tree.selection()

        if not selected:
            messagebox.showwarning(
                "No Administrator Selected",
                "Please select an administrator first."
            )
            return None

        return int(selected[0])

    def show_selected_admin_details(self, event=None):

        selected = self.admin_management_tree.selection()

        if not selected:
            return

        admin_id = int(selected[0])

        values = self.admin_management_tree.item(
            selected[0],
            "values"
        )

        self.selected_admin_details_label.config(
            text=(
                f"Administrator ID: {values[0]}\n"
                f"Username: {values[1]}\n"
                f"Full Name: {values[2]}\n"
                f"Role: {values[3]}\n"
                f"Status: {values[4]}\n"
                f"Created At: {values[5]}"
            ),
            fg=THEME["text"]
        )

        self.admin_management_status_combo.set(
            values[4]
        )

        self.admin_management_role_combo.set(
            values[3]
        )

    # ======================================
    # CREATE ADMINISTRATOR
    # ======================================

    def process_create_admin(self):

        if not self.verify_super_admin_access():
            return

        full_name = (
            self.new_admin_full_name_entry.get().strip()
        )

        username = (
            self.new_admin_username_entry.get().strip()
        )

        password = (
            self.new_admin_password_entry.get()
        )

        role = self.new_admin_role_combo.get()

        if not messagebox.askyesno(
            "Confirm Administrator Creation",
            f"Create administrator '{username}' with role {role}?"
        ):
            return

        try:

            admin = create_admin(
                actor_admin_id=self.admin_user["id"],
                username=username,
                password=password,
                full_name=full_name,
                role=role
            )

            messagebox.showinfo(
                "Administrator Created",
                (
                    f"Administrator created successfully.\n\n"
                    f"ID: {admin['id']}\n"
                    f"Username: {admin['username']}\n"
                    f"Role: {admin['role']}"
                )
            )

            self.new_admin_full_name_entry.delete(0, tk.END)
            self.new_admin_username_entry.delete(0, tk.END)
            self.new_admin_password_entry.delete(0, tk.END)

            self.new_admin_role_combo.set("ADMIN")

            self.load_admin_management()

        except Exception as error:

            messagebox.showerror(
                "Administrator Creation Error",
                str(error)
            )

    # ======================================
    # UPDATE ADMINISTRATOR STATUS
    # ======================================

    def process_update_admin_status(self):

        if not self.verify_super_admin_access():
            return

        admin_id = self.get_selected_admin_id()

        if admin_id is None:
            return

        new_status = self.admin_management_status_combo.get()

        if not messagebox.askyesno(
            "Confirm Status Change",
            f"Change administrator {admin_id} status to {new_status}?"
        ):
            return

        try:

            update_admin_status(
                actor_admin_id=self.admin_user["id"],
                target_admin_id=admin_id,
                new_status=new_status
            )

            messagebox.showinfo(
                "Status Updated",
                "Administrator status updated successfully."
            )

            self.load_admin_management()

        except Exception as error:

            messagebox.showerror(
                "Status Update Error",
                str(error)
            )

    # ======================================
    # UPDATE ADMINISTRATOR ROLE
    # ======================================

    def process_update_admin_role(self):

        if not self.verify_super_admin_access():
            return

        admin_id = self.get_selected_admin_id()

        if admin_id is None:
            return

        new_role = self.admin_management_role_combo.get()

        if not messagebox.askyesno(
            "Confirm Role Change",
            f"Change administrator {admin_id} role to {new_role}?"
        ):
            return

        try:

            update_admin_role(
                actor_admin_id=self.admin_user["id"],
                target_admin_id=admin_id,
                new_role=new_role
            )

            messagebox.showinfo(
                "Role Updated",
                "Administrator role updated successfully."
            )

            self.load_admin_management()

        except Exception as error:

            messagebox.showerror(
                "Role Update Error",
                str(error)
            )

    # ======================================
    # DELETE ADMINISTRATOR
    # ======================================

    def process_delete_admin(self):

        if not self.verify_super_admin_access():
            return

        admin_id = self.get_selected_admin_id()

        if admin_id is None:
            return

        if not messagebox.askyesno(
            "Confirm Administrator Deletion",
            (
                f"Are you sure you want to delete administrator {admin_id}?\n\n"
                "Only inactive ADMIN accounts can be deleted.\n"
                "This action cannot be undone."
            )
        ):
            return

        try:

            delete_admin(
                actor_admin_id=self.admin_user["id"],
                target_admin_id=admin_id
            )

            messagebox.showinfo(
                "Administrator Deleted",
                "Administrator deleted successfully."
            )

            self.selected_admin_details_label.config(
                text="Select an administrator from the table.",
                fg=THEME["text_secondary"]
            )

            self.load_admin_management()

        except Exception as error:

            messagebox.showerror(
                "Administrator Deletion Error",
                str(error)
            )

    # ======================================
    # ADMIN LOGOUT
    # ======================================

    def admin_logout(self):

        self.admin_user = None
        self.show_home()

    # ======================================
    # APPLICATION CLOSE
    # ======================================

    def close_application(self):

        if self.customer_session is not None:

            answer = messagebox.askyesno(
                "Exit Application",
                "A customer session is active. Do you want to logout and exit?"
            )

            if not answer:
                return

            try:
                logout_session(
                    self.customer_session["session_token"]
                )

            except Exception:
                pass

            self.customer_session = None

        self.admin_user = None
        self.root.destroy()

    # ======================================
    # RUN APPLICATION
    # ======================================

    def run(self):

        self.root.mainloop()

import streamlit as st

from services.api_client import (
    CDSSClient,
    APIError
)


TOKEN_KEY = "cdss_security_token"


# ==========================================
# SESSION MANAGEMENT
# ==========================================

def clear_security_session():

    for key in list(st.session_state.keys()):

        del st.session_state[key]


# ==========================================
# LOGIN INTERFACE
# ==========================================

def local_signup_screen():
    try:
        available=CDSSClient().request("GET","/auth/setup/status",timeout=5).get("available")
    except APIError:
        st.warning("Cannot check setup. Check the local secured backend.")
        return
    if not available: return
    with st.expander("First-time signup - create administrator"):
        with st.form("local_signup",clear_on_submit=True):
            name=st.text_input("New username",max_chars=40)
            pin=st.text_input("6-8 digit PIN",type="password",max_chars=8)
            confirm=st.text_input("Confirm PIN",type="password",max_chars=8)
            code=st.text_input("Local setup code",type="password",max_chars=128)
            submit=st.form_submit_button("Create account")
        if submit:
            try:
                CDSSClient().request("POST","/auth/setup",json={"username":name,"pin":pin,"confirmation":confirm,"setup_code":code})
                st.success("Account created. Sign in below with your PIN.")
            except APIError as exc: st.error(str(exc))


def login_screen():

    st.title("Clinical AI Research Lab")

    st.caption(
        "SECURE RESEARCH WORKSPACE"
    )

    st.info(
        "Sign in using your administrator "
        "or researcher account."
    )

    local_signup_screen()

    left, center, right = st.columns(
        [1, 2, 1]
    )

    with center:

        with st.form(
            "cdss_login",
            clear_on_submit=True
        ):

            username = st.text_input(
                "Username",
                max_chars=40
            )

            password = st.text_input(
                "Password",
                type="password",
                max_chars=128
            )

            submitted = st.form_submit_button(
                "Sign in",
                type="primary",
                use_container_width=True
            )

        if submitted:

            if not username.strip() or not password:

                st.error(
                    "Username and password are required."
                )

            else:

                try:

                    client = CDSSClient()

                    result = client.request(
                        "POST",
                        "/auth/login",
                        timeout=30,
                        json={
                            "username": username.strip(),
                            "password": password
                        }
                    )

                    clear_security_session()

                    st.session_state[TOKEN_KEY] = (
                        result["access_token"]
                    )

                    st.rerun()

                except APIError as exc:

                    st.error(str(exc))

                except (KeyError, TypeError):

                    st.error(
                        "Unexpected authentication response."
                    )

    st.divider()

    st.caption(
        "Academic research prototype. "
        "Do not use identifiable patient information."
    )

    st.stop()


# ==========================================
# AUTHENTICATION GATE
# ==========================================

def require_authentication():

    token = st.session_state.get(
        TOKEN_KEY
    )

    if not token:

        login_screen()

    client = CDSSClient()

    client.access_token = token

    try:

        user = client.request(
            "GET",
            "/auth/me",
            timeout=15
        )

    except APIError as exc:

        if str(exc).startswith("HTTP 401"):

            clear_security_session()

            st.warning(
                "Your session has expired. "
                "Please sign in again."
            )

            login_screen()

        st.error(
            "Unable to verify the current session. "
            "Check that the secured FastAPI server is running."
        )

        if st.button("Return to login"):

            clear_security_session()

            st.rerun()

        st.stop()

    if not user.get("active"):

        clear_security_session()

        st.error("Your account is inactive.")

        login_screen()

    with st.sidebar:

        st.caption(
            "AUTHENTICATED SESSION"
        )

        st.write(
            user["username"]
        )

        st.caption(
            f"Role: {user['role']}"
        )

        if st.button(
            "Sign out",
            key="cdss_secure_logout",
            use_container_width=True
        ):

            try:

                client.request(
                    "POST",
                    "/auth/logout"
                )

            except APIError:

                clear_security_session()

                st.warning(
                    "Local session cleared. "
                    "Server logout was not confirmed."
                )

                st.stop()

            clear_security_session()

            st.rerun()

    return client, user


# ==========================================
# USER ADMINISTRATION
# ==========================================

def user_management(client):

    st.subheader("User account management")

    users = client.request(
        "GET",
        "/auth/users"
    )

    st.dataframe(
        users,
        hide_index=True,
        use_container_width=True
    )

    with st.form(
        "create_security_account",
        clear_on_submit=True
    ):

        username = st.text_input(
            "New username",
            max_chars=40
        )

        password = st.text_input(
            "Password (minimum 14 characters)",
            type="password",
            max_chars=128
        )

        role = st.selectbox(
            "Account role",
            [
                "researcher",
                "administrator"
            ]
        )

        submitted = st.form_submit_button(
            "Create account",
            type="primary"
        )

    if submitted:

        if len(password) < 14:

            st.error(
                "Password must contain at least "
                "14 characters."
            )

        else:

            result = client.request(
                "POST",
                "/auth/users",
                json={
                    "username": username,
                    "password": password,
                    "role": role
                }
            )

            st.success(
                f"Created account: {result['username']}"
            )

    researchers = [
        user for user in users
        if user["role"] == "researcher"
    ]

    if researchers:

        st.divider()

        st.subheader(
            "Activate or deactivate researcher"
        )

        mapping = {
            user["id"]: user
            for user in researchers
        }

        selected = st.selectbox(
            "Select researcher",
            options=list(mapping),
            format_func=lambda item: (
                mapping[item]["username"]
            )
        )

        active = st.checkbox(
            "Account active",
            value=mapping[selected]["active"],
            key=f"researcher_active_{selected}"
        )

        if st.button(
            "Update account status"
        ):

            client.request(
                "PATCH",
                f"/auth/users/{selected}",
                json={
                    "active": active
                }
            )

            st.success(
                "Account status updated successfully."
            )

            st.rerun()


# ==========================================
# SECURITY AUDIT LOGS
# ==========================================

def audit_page(client):

    st.subheader(
        "Security audit events"
    )

    limit = st.slider(
        "Number of audit records",
        min_value=10,
        max_value=200,
        value=100,
        step=10
    )

    records = client.request(
        "GET",
        "/security/audit",
        params={
            "limit": limit
        }
    )

    if not records:

        st.info(
            "No security audit records available."
        )

        return

    columns = st.columns(3)

    columns[0].metric(
        "Recorded events",
        len(records)
    )

    columns[1].metric(
        "Authentication failures",
        sum(
            item["event"] == "login_failed"
            for item in records
        )
    )

    columns[2].metric(
        "Permission denials",
        sum(
            item["event"] == "permission_denied"
            for item in records
        )
    )

    st.dataframe(
        records,
        hide_index=True,
        use_container_width=True
    )

    st.caption(
        "Statistics describe the loaded audit records."
    )


# ==========================================
# DATABASE BACKUP
# ==========================================

def backup_page(client):

    st.subheader(
        "Database backup and integrity verification"
    )

    st.info(
        "Backups include available clinical, evaluation "
        "and security SQLite databases."
    )

    confirm = st.checkbox(
        "I confirm creation of a local database backup."
    )

    if st.button(
        "Create verified backup",
        type="primary",
        disabled=not confirm
    ):

        with st.spinner(
            "Creating database backup..."
        ):

            result = client.request(
                "POST",
                "/security/backup",
                timeout=120,
                json={
                    "confirm": True
                }
            )

        st.success(
            "Database backup completed."
        )

        st.write(
            "Backup ID:",
            result["backup_id"]
        )

        st.dataframe(
            result["files"],
            hide_index=True,
            use_container_width=True
        )

        if result.get("unavailable"):

            st.warning(
                "Unavailable databases: "
                + ", ".join(
                    result["unavailable"]
                )
            )

        st.caption(
            "Backups are stored outside the Git repository."
        )


# ==========================================
# ADMINISTRATION WORKSPACE
# ==========================================

def administration_page(client):

    st.title(
        "Security Administration"
    )

    st.caption(
        "Administrator-only management workspace"
    )

    try:

        user = client.request(
            "GET",
            "/auth/me"
        )

        if user.get("role") != "administrator":

            st.error(
                "Administrator permission required."
            )

            return

        selected = st.radio(
            "Security workspace",
            [
                "User Management",
                "Audit Logs",
                "Database Backup"
            ],
            horizontal=True
        )

        if selected == "User Management":

            user_management(client)

        elif selected == "Audit Logs":

            audit_page(client)

        else:

            backup_page(client)

    except APIError as exc:

        st.error(str(exc))

    st.divider()

    st.caption(
        "Clinical AI Security Layer | "
        "Academic research prototype"
    )

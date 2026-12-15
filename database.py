import sqlite3


def create_table():
    connection = sqlite3.connect("applications.db")
    cursor = connection.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS applications (
            id INTEGER PRIMARY KEY,
            company TEXT NOT NULL,
            title TEXT NOT NULL,
            status TEXT NOT NULL,
            deadline TEXT,
            job_url TEXT,
            notes TEXT
        )
    """)

    connection.commit()
    connection.close()


def add_application(company, title, status, deadline, job_url, notes):
    connection = sqlite3.connect("applications.db")
    cursor = connection.cursor()

    cursor.execute(
        """
        INSERT INTO applications (
            company, title, status, deadline, job_url, notes
        )
        VALUES (?, ?, ?, ?, ?, ?)
    """,
        (company, title, status, deadline, job_url, notes),
    )

    connection.commit()
    connection.close()


def get_applications():
    connection = sqlite3.connect("applications.db")
    connection.row_factory = sqlite3.Row
    cursor = connection.cursor()

    # Show old Danish statuses in English without rewriting the original records.
    cursor.execute("""
        SELECT id, company, title,
            CASE status
                WHEN 'Gemt' THEN 'Saved'
                WHEN 'Afsendt' THEN 'Applied'
                WHEN 'Indkaldt til samtale' THEN 'Invited to interview'
                WHEN 'Jobtilbud' THEN 'Job offer'
                WHEN 'Afslag' THEN 'Rejected'
                ELSE status
            END AS status,
            deadline, job_url, notes
        FROM applications ORDER BY id DESC
    """)
    applications = cursor.fetchall()

    connection.close()
    return applications


def update_application(app_id, company, title, status, deadline, job_url, notes):
    connection = sqlite3.connect("applications.db")
    cursor = connection.cursor()

    cursor.execute(
        """
        UPDATE applications
        SET company = ?, title = ?, status = ?, deadline = ?, job_url = ?, notes = ?
        WHERE id = ?
    """,
        (company, title, status, deadline, job_url, notes, app_id),
    )

    connection.commit()
    connection.close()


def delete_application(app_id):
    connection = sqlite3.connect("applications.db")
    cursor = connection.cursor()

    cursor.execute("DELETE FROM applications WHERE id = ?", (app_id,))

    connection.commit()
    connection.close()

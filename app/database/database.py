import sqlite3
import uuid

from pathlib import Path
from datetime import datetime, timezone


DATABASE_DIR = Path(r"E:\AI\ICEROAST\Data")
DATABASE_PATH = DATABASE_DIR / "iceroast.db"


def current_timestamp():
    return datetime.now(timezone.utc).isoformat()


class Database:
    def __init__(self, db_path=DATABASE_PATH):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.initialize()

    def connect(self):
        connection = sqlite3.connect(self.db_path)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        return connection

    def initialize(self):
        with self.connect() as connection:
            # Chat history
            connection.execute("""
                CREATE TABLE IF NOT EXISTS conversations (
                    id TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
            """)

            connection.execute("""
                CREATE TABLE IF NOT EXISTS messages (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    conversation_id TEXT NOT NULL,
                    role TEXT NOT NULL,
                    content TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    FOREIGN KEY (conversation_id)
                        REFERENCES conversations(id)
                        ON DELETE CASCADE
                )
            """)

            connection.execute("""
                CREATE INDEX IF NOT EXISTS idx_messages_conversation
                ON messages(conversation_id, id)
            """)

            # Engineering project workspace
            connection.execute("""
                CREATE TABLE IF NOT EXISTS projects (
                    id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    description TEXT NOT NULL DEFAULT '',
                    status TEXT NOT NULL DEFAULT 'active',
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
            """)

            connection.execute("""
                CREATE TABLE IF NOT EXISTS subsystems (
                    id TEXT PRIMARY KEY,
                    project_id TEXT NOT NULL,
                    name TEXT NOT NULL,
                    description TEXT NOT NULL DEFAULT '',
                    created_at TEXT NOT NULL,
                    FOREIGN KEY (project_id)
                        REFERENCES projects(id)
                        ON DELETE CASCADE,
                    UNIQUE(project_id, name)
                )
            """)

            connection.execute("""
                CREATE TABLE IF NOT EXISTS components (
                    id TEXT PRIMARY KEY,
                    project_id TEXT NOT NULL,
                    subsystem_id TEXT,
                    name TEXT NOT NULL,
                    part_number TEXT NOT NULL DEFAULT '',
                    manufacturer TEXT NOT NULL DEFAULT '',
                    description TEXT NOT NULL DEFAULT '',
                    created_at TEXT NOT NULL,
                    FOREIGN KEY (project_id)
                        REFERENCES projects(id)
                        ON DELETE CASCADE,
                    FOREIGN KEY (subsystem_id)
                        REFERENCES subsystems(id)
                        ON DELETE SET NULL
                )
            """)

            connection.execute("""
                CREATE TABLE IF NOT EXISTS requirements (
                    id TEXT PRIMARY KEY,
                    project_id TEXT NOT NULL,
                    subsystem_id TEXT,
                    requirement_key TEXT NOT NULL,
                    title TEXT NOT NULL,
                    description TEXT NOT NULL,
                    rationale TEXT NOT NULL DEFAULT '',
                    priority TEXT NOT NULL DEFAULT 'medium',
                    status TEXT NOT NULL DEFAULT 'draft',
                    verification_method TEXT NOT NULL DEFAULT 'TBD',
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    FOREIGN KEY (project_id)
                        REFERENCES projects(id)
                        ON DELETE CASCADE,
                    FOREIGN KEY (subsystem_id)
                        REFERENCES subsystems(id)
                        ON DELETE SET NULL,
                    UNIQUE(project_id, requirement_key)
                )
            """)

            connection.execute("""
                CREATE TABLE IF NOT EXISTS interfaces (
                    id TEXT PRIMARY KEY,
                    project_id TEXT NOT NULL,
                    name TEXT NOT NULL,
                    source_component_id TEXT,
                    destination_component_id TEXT,
                    interface_type TEXT NOT NULL DEFAULT 'other',
                    specification TEXT NOT NULL DEFAULT '',
                    created_at TEXT NOT NULL,
                    FOREIGN KEY (project_id)
                        REFERENCES projects(id)
                        ON DELETE CASCADE,
                    FOREIGN KEY (source_component_id)
                        REFERENCES components(id)
                        ON DELETE SET NULL,
                    FOREIGN KEY (destination_component_id)
                        REFERENCES components(id)
                        ON DELETE SET NULL
                )
            """)

            connection.execute("""
                CREATE TABLE IF NOT EXISTS verification_records (
                    id TEXT PRIMARY KEY,
                    requirement_id TEXT NOT NULL,
                    method TEXT NOT NULL,
                    result TEXT NOT NULL DEFAULT 'not_run',
                    evidence_reference TEXT NOT NULL DEFAULT '',
                    notes TEXT NOT NULL DEFAULT '',
                    performed_at TEXT,
                    created_at TEXT NOT NULL,
                    FOREIGN KEY (requirement_id)
                        REFERENCES requirements(id)
                        ON DELETE CASCADE
                )
            """)

            connection.execute("""
                CREATE INDEX IF NOT EXISTS idx_subsystems_project
                ON subsystems(project_id)
            """)
            connection.execute("""
                CREATE INDEX IF NOT EXISTS idx_components_project
                ON components(project_id)
            """)
            connection.execute("""
                CREATE INDEX IF NOT EXISTS idx_requirements_project
                ON requirements(project_id)
            """)
            connection.execute("""
                CREATE INDEX IF NOT EXISTS idx_interfaces_project
                ON interfaces(project_id)
            """)
            connection.execute("""
                CREATE INDEX IF NOT EXISTS idx_verification_requirement
                ON verification_records(requirement_id)
            """)

    # Chat history methods

    def create_conversation(self, title="New conversation"):
        conversation_id = str(uuid.uuid4())
        timestamp = current_timestamp()

        with self.connect() as connection:
            connection.execute("""
                INSERT INTO conversations
                (id, title, created_at, updated_at)
                VALUES (?, ?, ?, ?)
            """, (conversation_id, title, timestamp, timestamp))

        return conversation_id

    def add_message(self, conversation_id, role, content):
        if role not in ("user", "assistant", "system"):
            raise ValueError(f"Invalid message role: {role}")

        timestamp = current_timestamp()

        with self.connect() as connection:
            connection.execute("""
                INSERT INTO messages
                (conversation_id, role, content, created_at)
                VALUES (?, ?, ?, ?)
            """, (conversation_id, role, content, timestamp))

            connection.execute("""
                UPDATE conversations
                SET updated_at = ?
                WHERE id = ?
            """, (timestamp, conversation_id))

            if role == "user":
                connection.execute("""
                    UPDATE conversations
                    SET title = ?
                    WHERE id = ? AND title = 'New conversation'
                """, (content[:60], conversation_id))

    def get_messages(self, conversation_id):
        with self.connect() as connection:
            rows = connection.execute("""
                SELECT role, content, created_at
                FROM messages
                WHERE conversation_id = ?
                ORDER BY id ASC
            """, (conversation_id,)).fetchall()

        return [dict(row) for row in rows]

    def list_conversations(self):
        with self.connect() as connection:
            rows = connection.execute("""
                SELECT id, title, created_at, updated_at
                FROM conversations
                ORDER BY updated_at DESC
            """).fetchall()

        return [dict(row) for row in rows]

    def delete_conversation(self, conversation_id):
        with self.connect() as connection:
            connection.execute(
                "DELETE FROM conversations WHERE id = ?",
                (conversation_id,),
            )

    # Engineering project methods

    def create_project(self, name, description=""):
        project_id = str(uuid.uuid4())
        timestamp = current_timestamp()

        with self.connect() as connection:
            connection.execute("""
                INSERT INTO projects
                (id, name, description, status, created_at, updated_at)
                VALUES (?, ?, ?, 'active', ?, ?)
            """, (project_id, name, description, timestamp, timestamp))

        return project_id

    def list_projects(self):
        with self.connect() as connection:
            rows = connection.execute("""
                SELECT id, name, description, status, created_at, updated_at
                FROM projects
                ORDER BY updated_at DESC
            """).fetchall()

        return [dict(row) for row in rows]

    def get_project(self, project_id):
        with self.connect() as connection:
            row = connection.execute("""
                SELECT id, name, description, status, created_at, updated_at
                FROM projects
                WHERE id = ?
            """, (project_id,)).fetchone()

        return dict(row) if row else None

    def add_subsystem(self, project_id, name, description=""):
        subsystem_id = str(uuid.uuid4())

        with self.connect() as connection:
            connection.execute("""
                INSERT INTO subsystems
                (id, project_id, name, description, created_at)
                VALUES (?, ?, ?, ?, ?)
            """, (
                subsystem_id, project_id, name, description,
                current_timestamp(),
            ))
            connection.execute("""
                UPDATE projects SET updated_at = ? WHERE id = ?
            """, (current_timestamp(), project_id))

        return subsystem_id

    def list_subsystems(self, project_id):
        with self.connect() as connection:
            rows = connection.execute("""
                SELECT id, project_id, name, description, created_at
                FROM subsystems
                WHERE project_id = ?
                ORDER BY name COLLATE NOCASE
            """, (project_id,)).fetchall()

        return [dict(row) for row in rows]

    def add_component(
        self, project_id, name, subsystem_id=None,
        part_number="", manufacturer="", description=""
    ):
        component_id = str(uuid.uuid4())

        with self.connect() as connection:
            connection.execute("""
                INSERT INTO components
                (id, project_id, subsystem_id, name, part_number,
                 manufacturer, description, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                component_id, project_id, subsystem_id, name,
                part_number, manufacturer, description,
                current_timestamp(),
            ))
            connection.execute("""
                UPDATE projects SET updated_at = ? WHERE id = ?
            """, (current_timestamp(), project_id))

        return component_id

    def list_components(self, project_id):
        with self.connect() as connection:
            rows = connection.execute("""
                SELECT c.id, c.project_id, c.subsystem_id, c.name,
                       c.part_number, c.manufacturer, c.description,
                       s.name AS subsystem_name
                FROM components AS c
                LEFT JOIN subsystems AS s ON s.id = c.subsystem_id
                WHERE c.project_id = ?
                ORDER BY c.name COLLATE NOCASE
            """, (project_id,)).fetchall()

        return [dict(row) for row in rows]

    def add_requirement(
        self, project_id, requirement_key, title, description,
        subsystem_id=None, rationale="", priority="medium",
        status="draft", verification_method="TBD"
    ):
        requirement_id = str(uuid.uuid4())
        timestamp = current_timestamp()

        with self.connect() as connection:
            connection.execute("""
                INSERT INTO requirements
                (id, project_id, subsystem_id, requirement_key, title,
                 description, rationale, priority, status,
                 verification_method, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                requirement_id, project_id, subsystem_id,
                requirement_key, title, description, rationale,
                priority, status, verification_method,
                timestamp, timestamp,
            ))
            connection.execute("""
                UPDATE projects SET updated_at = ? WHERE id = ?
            """, (timestamp, project_id))

        return requirement_id

    def list_requirements(self, project_id):
        with self.connect() as connection:
            rows = connection.execute("""
                SELECT r.id, r.project_id, r.subsystem_id,
                       r.requirement_key, r.title, r.description,
                       r.rationale, r.priority, r.status,
                       r.verification_method, r.created_at, r.updated_at,
                       s.name AS subsystem_name
                FROM requirements AS r
                LEFT JOIN subsystems AS s ON s.id = r.subsystem_id
                WHERE r.project_id = ?
                ORDER BY r.requirement_key
            """, (project_id,)).fetchall()

        return [dict(row) for row in rows]

    def add_interface(
        self, project_id, name, source_component_id=None,
        destination_component_id=None, interface_type="other",
        specification=""
    ):
        interface_id = str(uuid.uuid4())

        with self.connect() as connection:
            connection.execute("""
                INSERT INTO interfaces
                (id, project_id, name, source_component_id,
                 destination_component_id, interface_type,
                 specification, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                interface_id, project_id, name, source_component_id,
                destination_component_id, interface_type,
                specification, current_timestamp(),
            ))
            connection.execute("""
                UPDATE projects SET updated_at = ? WHERE id = ?
            """, (current_timestamp(), project_id))

        return interface_id

    def list_interfaces(self, project_id):
        with self.connect() as connection:
            rows = connection.execute("""
                SELECT i.id, i.project_id, i.name,
                       i.source_component_id, i.destination_component_id,
                       i.interface_type, i.specification, i.created_at,
                       src.name AS source_component_name,
                       dst.name AS destination_component_name
                FROM interfaces AS i
                LEFT JOIN components AS src
                    ON src.id = i.source_component_id
                LEFT JOIN components AS dst
                    ON dst.id = i.destination_component_id
                WHERE i.project_id = ?
                ORDER BY i.name COLLATE NOCASE
            """, (project_id,)).fetchall()

        return [dict(row) for row in rows]

    def add_verification_record(
        self, requirement_id, method, result="not_run",
        evidence_reference="", notes="", performed_at=None
    ):
        allowed_results = {"not_run", "pass", "fail", "inconclusive"}
        if result not in allowed_results:
            raise ValueError(f"Invalid verification result: {result}")

        record_id = str(uuid.uuid4())

        with self.connect() as connection:
            connection.execute("""
                INSERT INTO verification_records
                (id, requirement_id, method, result, evidence_reference,
                 notes, performed_at, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                record_id, requirement_id, method, result,
                evidence_reference, notes, performed_at,
                current_timestamp(),
            ))

        return record_id

    def list_verification_records(self, requirement_id):
        with self.connect() as connection:
            rows = connection.execute("""
                SELECT id, requirement_id, method, result,
                       evidence_reference, notes, performed_at, created_at
                FROM verification_records
                WHERE requirement_id = ?
                ORDER BY created_at DESC
            """, (requirement_id,)).fetchall()

        return [dict(row) for row in rows]

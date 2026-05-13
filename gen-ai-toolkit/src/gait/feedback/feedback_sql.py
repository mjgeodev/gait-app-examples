from __future__ import annotations

import json
import re
from datetime import timezone

from sqlalchemy import Column, DateTime, String, Text, delete, inspect, select, text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import declarative_base

from .feedback import Feedback
from .feedback_manager import FeedbackManager

FEEDBACK_PREFIXES = {
    "sqlite": "sqlite+aiosqlite:///",
    "postgresql": "postgresql+asyncpg://",
}

_VALID_SCHEMA_RE = re.compile(r"^[a-zA-Z_][a-zA-Z0-9_]*$")

Base = declarative_base()


def _make_feedback_table(schema: str | None):
    """Create a FeedbackTable class bound to a specific schema.

    Each call returns a unique class so that multiple FeedbackSQL instances
    with different schemas do not interfere with each other.
    """

    class FeedbackTable(Base):
        __tablename__ = "feedback"
        __table_args__ = {"schema": schema, "extend_existing": True}

        feedback_id = Column(String, primary_key=True)
        feedback_dt = Column(DateTime(timezone=True), nullable=False)
        kb_name = Column(Text, nullable=False)
        prompt = Column(Text, nullable=False)
        response = Column(Text, nullable=False)
        feedback_comment = Column(Text, nullable=True)

    return FeedbackTable


def _row_to_feedback(row) -> Feedback:
    """Convert a FeedbackTable row to a Feedback instance."""
    feedback_dt = row.feedback_dt
    # Ensure timezone-aware datetime for consistency with Feedback defaults
    if feedback_dt.tzinfo is None:
        feedback_dt = feedback_dt.replace(tzinfo=timezone.utc)
    return Feedback(
        feedback_id=row.feedback_id,
        feedback_dt=feedback_dt,
        kb_name=row.kb_name,
        prompt=row.prompt,
        response=json.loads(row.response),
        feedback_comment=row.feedback_comment,
    )


class FeedbackSQL(FeedbackManager):
    """RDBMS-based implementation of FeedbackManager using SQLAlchemy."""

    def __init__(
        self,
        db_url: str,
        schema: str | None = None,
    ) -> None:
        """Initialize the RDBMS feedback manager.

        :param db_url: The database connection URL.
        :param schema: The schema to use for the feedback table (optional).
        :raises ValueError: If schema contains invalid characters.

        Examples:
            sqlite: "sqlite+aiosqlite:///example.db"
            postgresql: "postgresql+asyncpg://user:password@localhost/dbname"
        """
        if schema is not None and not _VALID_SCHEMA_RE.match(schema):
            raise ValueError(
                f"Invalid schema name: {schema!r}. "
                "Schema must start with a letter or underscore and contain only alphanumerics and underscores."
            )
        self.db_url = db_url
        self.schema = schema
        self.engine = create_async_engine(db_url, echo=False)
        self.async_session = async_sessionmaker(self.engine, expire_on_commit=False, class_=AsyncSession)
        self._table = _make_feedback_table(schema)

    async def __aenter__(
        self,
    ):
        """Enter the asynchronous context manager."""
        async with self.engine.begin() as conn:

            def setup_schema_and_table(
                sync_conn,
            ):
                inspector = inspect(sync_conn)
                schema_created = False

                if self.schema:
                    existing_schemas = inspector.get_schema_names()
                    if self.schema not in existing_schemas:
                        schema_created = True

                existing_tables = inspector.get_table_names(schema=self.schema)
                table_exists = "feedback" in existing_tables

                return schema_created, table_exists

            schema_needs_creation, table_exists = await conn.run_sync(setup_schema_and_table)

            # Create schema if needed (this must be done in async context)
            if schema_needs_creation and self.schema:
                # Only attempt to create schemas on backends that support them.
                # For example, PostgreSQL supports CREATE SCHEMA, while SQLite does not.
                if self.engine.dialect.name == "postgresql":
                    await conn.execute(
                        text(f"CREATE SCHEMA IF NOT EXISTS {self.schema}")
                    )
                else:
                    # On dialects that do not support schemas (e.g., SQLite),
                    # silently skip schema creation and rely on the default schema.
                    pass

            if not table_exists:
                await conn.run_sync(Base.metadata.create_all)

        return self

    async def __aexit__(
        self,
        exc_type,
        exc_val,
        exc_tb,
    ) -> bool:
        """Exit the asynchronous context manager."""
        await self.close()
        return False

    async def add_feedback(
        self,
        feedback: Feedback,
    ) -> None:
        """Add a new feedback entry to the database.

        :param feedback: The Feedback object to store.
        """
        async with self.async_session() as session:
            async with session.begin():
                feedback_entry = self._table(
                    feedback_id=feedback.feedback_id,
                    feedback_dt=feedback.feedback_dt,
                    kb_name=feedback.kb_name,
                    prompt=feedback.prompt,
                    response=json.dumps(feedback.response, ensure_ascii=False),
                    feedback_comment=feedback.feedback_comment,
                )
                session.add(feedback_entry)

    async def list_all_feedbacks(
        self,
        kb_name: str | None = None,
    ) -> list[Feedback]:
        """Retrieve all feedback entries from the database, optionally filtered by knowledge base name.

        :param kb_name: If provided, only return feedbacks matching this knowledge base name.
        :return: A list of Feedback objects.
        """
        async with self.async_session() as session:
            stmt = select(self._table)
            if kb_name is not None:
                stmt = stmt.filter_by(kb_name=kb_name)
            result = await session.execute(stmt)
            rows = result.scalars().all()

        return [_row_to_feedback(row) for row in rows]

    async def get_feedback(
        self,
        feedback_id: str,
    ) -> Feedback | None:
        """Retrieve a specific feedback entry by ID.

        :param feedback_id: The ID of the feedback to retrieve.
        :return: The Feedback object if found, None otherwise.
        """
        async with self.async_session() as session:
            result = await session.execute(select(self._table).filter_by(feedback_id=feedback_id))
            row = result.scalar_one_or_none()

        if row is None:
            return None

        return _row_to_feedback(row)

    async def delete_feedback(
        self,
        feedback_id: str,
    ) -> bool:
        """Permanently delete a feedback entry.

        :param feedback_id: The ID of the feedback to delete.
        :return: True if the entry was found and deleted, False if the ID was not found.
        """
        async with self.async_session() as session:
            async with session.begin():
                result = await session.execute(delete(self._table).filter_by(feedback_id=feedback_id))
                return result.rowcount > 0

    async def close(
        self,
    ) -> None:
        """Close the database connection and release all resources."""
        await self.engine.dispose()

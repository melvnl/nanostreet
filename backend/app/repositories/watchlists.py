import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager

from app.errors import AppError
from app.models.assets import Asset
from app.models.errors import ErrorCode
from app.models.watchlists import Watchlist, WatchlistItem, WatchlistSummary

# AUTOINCREMENT stops SQLite from giving a removed item's id to a new item, which
# would let an out-of-date reorder look valid.
SCHEMA = """
CREATE TABLE IF NOT EXISTS watchlists (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    watchlist_id INTEGER NOT NULL REFERENCES watchlists (id) ON DELETE CASCADE,
    asset_type TEXT NOT NULL,
    provider_id TEXT NOT NULL,
    symbol TEXT NOT NULL,
    name TEXT NOT NULL,
    position INTEGER NOT NULL,
    UNIQUE (watchlist_id, asset_type, provider_id)
);
"""


class WatchlistRepository:
    def __init__(self, database_path: str):
        self.database_path = database_path

    @contextmanager
    def connect(self) -> Iterator[sqlite3.Connection]:
        connection = sqlite3.connect(self.database_path)
        connection.row_factory = sqlite3.Row
        # SQLite ignores foreign keys unless each connection turns them on.
        connection.execute("PRAGMA foreign_keys = ON")
        try:
            with connection:  # commits, or rolls back on an exception
                yield connection
        finally:
            connection.close()

    def create_tables(self) -> None:
        with self.connect() as db:
            db.executescript(SCHEMA)

    def create(self, name: str) -> WatchlistSummary:
        with self.connect() as db:
            cursor = db.execute("INSERT INTO watchlists (name) VALUES (?)", (name,))
            return WatchlistSummary(id=cursor.lastrowid, name=name, item_count=0)

    def list_all(self) -> list[WatchlistSummary]:
        with self.connect() as db:
            rows = db.execute(
                """
                SELECT watchlists.id, watchlists.name, COUNT(items.id) AS item_count
                FROM watchlists LEFT JOIN items ON items.watchlist_id = watchlists.id
                GROUP BY watchlists.id ORDER BY watchlists.id
                """
            )
            return [WatchlistSummary(**row) for row in rows]

    def get(self, watchlist_id: int) -> Watchlist:
        with self.connect() as db:
            row = db.execute(
                "SELECT id, name FROM watchlists WHERE id = ?", (watchlist_id,)
            ).fetchone()
        if row is None:
            raise watchlist_not_found()
        return Watchlist(**row)

    def delete(self, watchlist_id: int) -> None:
        with self.connect() as db:
            deleted = db.execute("DELETE FROM watchlists WHERE id = ?", (watchlist_id,)).rowcount
        if not deleted:
            raise watchlist_not_found()

    def list_items(self, watchlist_id: int) -> list[WatchlistItem]:
        with self.connect() as db:
            rows = db.execute(
                """
                SELECT id, asset_type, provider_id, symbol, name
                FROM items WHERE watchlist_id = ? ORDER BY position
                """,
                (watchlist_id,),
            )
            return [WatchlistItem(**row) for row in rows]

    def add_item(self, watchlist_id: int, asset: Asset) -> WatchlistItem:
        values = {
            "watchlist_id": watchlist_id,
            "asset_type": asset.asset_type,
            "provider_id": asset.provider_id,
            "symbol": asset.symbol,
            "name": asset.name,
        }
        try:
            with self.connect() as db:
                cursor = db.execute(
                    """
                    INSERT INTO items
                        (watchlist_id, asset_type, provider_id, symbol, name, position)
                    SELECT :watchlist_id, :asset_type, :provider_id, :symbol, :name,
                        COALESCE(MAX(position) + 1, 0)
                    FROM items WHERE watchlist_id = :watchlist_id
                    """,
                    values,
                )
        except sqlite3.IntegrityError as error:
            if error.sqlite_errorcode == sqlite3.SQLITE_CONSTRAINT_UNIQUE:
                raise AppError(
                    ErrorCode.DUPLICATE_ASSET, f"{asset.symbol} is already in this watchlist."
                ) from error
            if error.sqlite_errorcode == sqlite3.SQLITE_CONSTRAINT_FOREIGNKEY:
                raise watchlist_not_found() from error  # deleted while we asked the provider
            raise
        return WatchlistItem(id=cursor.lastrowid, **values)

    def remove_item(self, watchlist_id: int, item_id: int) -> None:
        with self.connect() as db:
            deleted = db.execute(
                "DELETE FROM items WHERE watchlist_id = ? AND id = ?", (watchlist_id, item_id)
            ).rowcount
        if not deleted:
            raise AppError(ErrorCode.ITEM_NOT_FOUND, "This item is not in the watchlist.")

    def reorder(self, watchlist_id: int, item_ids: list[int]) -> None:
        with self.connect() as db:
            # Take the write lock before reading, so nobody can add or remove an item
            # between the check and the update.
            db.execute("BEGIN IMMEDIATE")
            rows = db.execute("SELECT id FROM items WHERE watchlist_id = ?", (watchlist_id,))
            if sorted(item_ids) != sorted(row["id"] for row in rows):
                raise AppError(
                    ErrorCode.ORDER_MISMATCH,
                    "The watchlist has changed. Reload it and reorder again.",
                )
            db.executemany(
                "UPDATE items SET position = ? WHERE id = ?",
                [(position, item_id) for position, item_id in enumerate(item_ids)],
            )


def watchlist_not_found() -> AppError:
    return AppError(ErrorCode.WATCHLIST_NOT_FOUND, "This watchlist does not exist.")

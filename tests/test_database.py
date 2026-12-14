"""Tests for database module."""

import pytest
from pathlib import Path

from src.database import Database


@pytest.fixture
def db(tmp_path):
    """Create a temporary database for testing."""
    db_path = tmp_path / "test.db"
    return Database(db_path)


@pytest.fixture
def db_with_data(db):
    """Create a database with sample data."""
    stmt_id = db.insert_statement("test.pdf", bank="fnb", account_number="12345678901", statement_date="2025-01-01")
    db.insert_transaction(
        statement_id=stmt_id,
        date="2025-01-15",
        description="Woolworths Groceries",
        amount=500.00,
        balance=1000.00,
        transaction_type="debit",
        category="groceries",
    )
    db.insert_transaction(
        statement_id=stmt_id,
        date="2025-01-16",
        description="Salary Payment",
        amount=10000.00,
        balance=11000.00,
        transaction_type="credit",
        category="salary",
    )
    db.insert_transaction(
        statement_id=stmt_id,
        date="2025-01-17",
        description="Shell Fuel",
        amount=800.00,
        balance=10200.00,
        transaction_type="debit",
        category="fuel",
    )
    return db


class TestDatabaseInit:
    """Tests for Database initialization."""

    def test_creates_db_file(self, tmp_path):
        """Test database file is created."""
        db_path = tmp_path / "test.db"
        Database(db_path)
        assert db_path.exists()

    def test_creates_parent_dirs(self, tmp_path):
        """Test parent directories are created."""
        db_path = tmp_path / "subdir" / "nested" / "test.db"
        Database(db_path)
        assert db_path.exists()

    def test_schema_created(self, db):
        """Test tables are created."""
        with db._get_connection() as conn:
            tables = conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
            ).fetchall()
            table_names = [t["name"] for t in tables]
            assert "statements" in table_names
            assert "transactions" in table_names

    def test_migration_adds_statement_number_column(self, tmp_path):
        """Test migration adds statement_number column to old databases."""
        import sqlite3

        db_path = tmp_path / "old_schema.db"

        # Create database with old schema (without statement_number)
        conn = sqlite3.connect(db_path)
        conn.executescript("""
            CREATE TABLE statements (
                id INTEGER PRIMARY KEY,
                filename TEXT UNIQUE NOT NULL,
                account_number TEXT,
                statement_date DATE,
                imported_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
            CREATE TABLE transactions (
                id INTEGER PRIMARY KEY,
                statement_id INTEGER REFERENCES statements(id),
                date DATE NOT NULL,
                description TEXT NOT NULL,
                amount DECIMAL(10,2) NOT NULL,
                balance DECIMAL(10,2),
                transaction_type TEXT,
                category TEXT,
                recipient_or_payer TEXT,
                reference TEXT,
                raw_text TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
        """)
        conn.close()

        # Verify old schema doesn't have statement_number
        conn = sqlite3.connect(db_path)
        cursor = conn.execute("PRAGMA table_info(statements)")
        columns = [row[1] for row in cursor.fetchall()]
        assert "statement_number" not in columns
        conn.close()

        # Create Database instance - should trigger migration
        db = Database(db_path)

        # Verify migration added the column
        with db._get_connection() as conn:
            cursor = conn.execute("PRAGMA table_info(statements)")
            columns = [row[1] for row in cursor.fetchall()]
            assert "statement_number" in columns


class TestStatements:
    """Tests for statement operations."""

    def test_insert_statement(self, db):
        """Test inserting a statement."""
        stmt_id = db.insert_statement("test.pdf", bank="fnb", account_number="12345678901", statement_date="2025-01-01")
        assert stmt_id == 1

    def test_statement_exists(self, db):
        """Test checking if statement exists."""
        assert not db.statement_exists("test.pdf")
        db.insert_statement("test.pdf")
        assert db.statement_exists("test.pdf")

    def test_duplicate_statement_raises(self, db):
        """Test inserting duplicate statement raises error."""
        db.insert_statement("test.pdf")
        with pytest.raises(Exception):
            db.insert_statement("test.pdf")


class TestTransactions:
    """Tests for transaction operations."""

    def test_insert_transaction(self, db):
        """Test inserting a transaction."""
        stmt_id = db.insert_statement("test.pdf")
        tx_id = db.insert_transaction(
            statement_id=stmt_id,
            date="2025-01-15",
            description="Test transaction",
            amount=100.00,
        )
        assert tx_id == 1

    def test_insert_transactions_batch(self, db):
        """Test batch inserting transactions."""
        stmt_id = db.insert_statement("test.pdf")
        transactions = [
            {"date": "2025-01-15", "description": "Tx 1", "amount": 100},
            {"date": "2025-01-16", "description": "Tx 2", "amount": 200},
            {"date": "2025-01-17", "description": "Tx 3", "amount": 300},
        ]
        db.insert_transactions_batch(stmt_id, transactions)

        all_tx = db.get_all_transactions()
        assert len(all_tx) == 3

    def test_get_all_transactions(self, db_with_data):
        """Test getting all transactions."""
        transactions = db_with_data.get_all_transactions()
        assert len(transactions) == 3

    def test_get_all_transactions_with_limit(self, db_with_data):
        """Test getting transactions with limit."""
        transactions = db_with_data.get_all_transactions(limit=2)
        assert len(transactions) == 2

    def test_get_transactions_by_category(self, db_with_data):
        """Test filtering by category."""
        groceries = db_with_data.get_transactions_by_category("groceries")
        assert len(groceries) == 1
        assert groceries[0]["description"] == "Woolworths Groceries"

    def test_get_transactions_by_type(self, db_with_data):
        """Test filtering by transaction type."""
        debits = db_with_data.get_transactions_by_type("debit")
        credits = db_with_data.get_transactions_by_type("credit")
        assert len(debits) == 2
        assert len(credits) == 1

    def test_search_transactions(self, db_with_data):
        """Test searching transactions."""
        results = db_with_data.search_transactions("Woolworths")
        assert len(results) == 1
        assert results[0]["category"] == "groceries"

    def test_search_transactions_case_insensitive(self, db_with_data):
        """Test search is case-insensitive."""
        results = db_with_data.search_transactions("woolworths")
        assert len(results) == 1

    def test_search_transactions_escapes_wildcards(self, db):
        """Test LIKE wildcards in search terms are matched literally."""
        stmt_id = db.insert_statement("test.pdf")
        db.insert_transaction(stmt_id, "2025-01-15", "PAYPAL_WITHDRAWAL", 100)
        db.insert_transaction(stmt_id, "2025-01-16", "PAYPALXWITHDRAWAL", 200)

        results = db.search_transactions("PAYPAL_WITHDRAWAL")
        assert len(results) == 1
        assert results[0]["description"] == "PAYPAL_WITHDRAWAL"

        results = db.search_transactions("%")
        assert len(results) == 0

    def test_search_transactions_by_amount(self, db_with_data):
        """Test searching by exact amount, with or without formatting."""
        assert len(db_with_data.search_transactions("500")) == 1
        assert len(db_with_data.search_transactions("500.00")) == 1
        assert len(db_with_data.search_transactions("R500")) == 1
        assert db_with_data.search_transactions("500")[0]["description"] == "Woolworths Groceries"

    def test_search_transactions_by_amount_with_separators(self, db):
        """Test amount search ignores thousands separators and sign."""
        stmt_id = db.insert_statement("test.pdf")
        db.insert_transaction(stmt_id, "2025-01-15", "Large Purchase", 3341.00)

        assert len(db.search_transactions("3,341")) == 1
        assert len(db.search_transactions("3341")) == 1
        assert len(db.search_transactions("-3341.00")) == 1

    def test_search_transactions_amount_no_match(self, db_with_data):
        """Test a numeric term with no matching amount returns nothing."""
        assert db_with_data.search_transactions("1234") == []

    def test_get_transactions_in_date_range(self, db_with_data):
        """Test getting transactions by date range."""
        results = db_with_data.get_transactions_in_date_range(
            "2025-01-15", "2025-01-16"
        )
        assert len(results) == 2

    def test_get_unclassified_transactions(self, db):
        """Test getting unclassified transactions."""
        stmt_id = db.insert_statement("test.pdf")
        db.insert_transaction(stmt_id, "2025-01-15", "Unclassified", 100)
        db.insert_transaction(
            stmt_id, "2025-01-16", "Classified", 200, category="other"
        )

        unclassified = db.get_unclassified_transactions()
        assert len(unclassified) == 1
        assert unclassified[0]["description"] == "Unclassified"

    def test_update_transaction_classification(self, db):
        """Test updating transaction classification."""
        stmt_id = db.insert_statement("test.pdf")
        tx_id = db.insert_transaction(stmt_id, "2025-01-15", "Test", 100)

        db.update_transaction_classification(tx_id, "groceries", "Woolworths")

        transactions = db.get_all_transactions()
        assert transactions[0]["category"] == "groceries"
        assert transactions[0]["recipient_or_payer"] == "Woolworths"

    def test_update_transaction_classifications_batch(self, db):
        """Test batch updating classifications."""
        stmt_id = db.insert_statement("test.pdf")
        first = db.insert_transaction(stmt_id, "2025-01-15", "One", 100)
        second = db.insert_transaction(stmt_id, "2025-01-16", "Two", 200)

        db.update_transaction_classifications([
            (first, "groceries", "Woolworths"),
            (second, "fuel", None),
        ])

        by_id = {tx["id"]: tx for tx in db.get_all_transactions()}
        assert by_id[first]["category"] == "groceries"
        assert by_id[first]["recipient_or_payer"] == "Woolworths"
        assert by_id[second]["category"] == "fuel"
        assert by_id[second]["recipient_or_payer"] is None

    def test_update_transaction_classifications_empty(self, db):
        """Test batch update with no changes is a no-op."""
        stmt_id = db.insert_statement("test.pdf")
        db.insert_transaction(stmt_id, "2025-01-15", "One", 100, category="other")

        db.update_transaction_classifications([])

        assert db.get_all_transactions()[0]["category"] == "other"


class TestAggregations:
    """Tests for aggregation queries."""

    def test_get_category_summary(self, db_with_data):
        """Test getting category summary."""
        summary = db_with_data.get_category_summary()
        assert len(summary) == 3

        groceries = next(s for s in summary if s["category"] == "groceries")
        assert groceries["count"] == 1
        assert groceries["total_debits"] == 500.00

    def test_get_all_categories(self, db_with_data):
        """Test getting all categories."""
        categories = db_with_data.get_all_categories()
        assert set(categories) == {"groceries", "salary", "fuel"}

    def test_get_stats(self, db_with_data):
        """Test getting database stats."""
        stats = db_with_data.get_stats()
        assert stats["total_statements"] == 1
        assert stats["total_transactions"] == 3
        assert stats["total_debits"] == 1300.00
        assert stats["total_credits"] == 10000.00
        assert stats["categories_count"] == 3

    def test_get_stats_date_range(self, db_with_data):
        """Test stats scoped to a full date range."""
        stats = db_with_data.get_stats("2025-01-16", "2025-01-31")
        assert stats["total_statements"] == 1
        assert stats["total_transactions"] == 2
        assert stats["total_debits"] == 800.00
        assert stats["total_credits"] == 10000.00
        assert stats["categories_count"] == 2

    def test_get_stats_start_date_only(self, db_with_data):
        """Test stats scoped to a start date only."""
        stats = db_with_data.get_stats(start_date="2025-01-16")
        assert stats["total_transactions"] == 2

    def test_get_stats_end_date_only(self, db_with_data):
        """Test stats scoped to an end date only."""
        stats = db_with_data.get_stats(end_date="2025-01-16")
        assert stats["total_transactions"] == 2

    def test_get_stats_empty_range(self, db_with_data):
        """Test stats for a range with no transactions."""
        stats = db_with_data.get_stats("2025-02-01", "2025-02-28")
        assert stats["total_statements"] == 0
        assert stats["total_transactions"] == 0
        assert stats["total_debits"] == 0
        assert stats["total_credits"] == 0
        assert stats["categories_count"] == 0

    def test_get_category_summary_date_range(self, db_with_data):
        """Test category summary scoped to a date range."""
        summary = db_with_data.get_category_summary("2025-01-16", "2025-01-31")
        assert len(summary) == 2
        categories = {item["category"] for item in summary}
        assert categories == {"salary", "fuel"}

    def test_get_category_summary_start_date_only(self, db_with_data):
        """Test category summary scoped to a start date only."""
        summary = db_with_data.get_category_summary(start_date="2025-01-17")
        assert len(summary) == 1
        assert summary[0]["category"] == "fuel"

    def test_get_category_summary_end_date_only(self, db_with_data):
        """Test category summary scoped to an end date only."""
        summary = db_with_data.get_category_summary(end_date="2025-01-15")
        assert len(summary) == 1
        assert summary[0]["category"] == "groceries"

    def test_get_transaction_months(self, db_with_data):
        """Test listing the months that contain transactions."""
        stmt_id = db_with_data.get_all_statements()[0]["id"]
        db_with_data.insert_transaction(
            stmt_id, "2025-02-03", "February purchase", 50.00, transaction_type="debit"
        )

        assert db_with_data.get_transaction_months() == ["2025-02", "2025-01"]

    def test_get_transaction_months_empty(self, db):
        """Test listing months when there are no transactions."""
        assert db.get_transaction_months() == []


class TestStatementQueries:
    """Tests for statement query methods."""

    def test_get_all_statements(self, db_with_data):
        """Test getting all statements."""
        statements = db_with_data.get_all_statements()
        assert len(statements) == 1
        assert statements[0]["account_number"] == "12345678901"

    def test_get_latest_statement(self, db_with_data):
        """Test getting latest statement."""
        latest = db_with_data.get_latest_statement()
        assert latest is not None
        assert latest["account_number"] == "12345678901"

    def test_get_latest_statement_empty(self, db):
        """Test getting latest statement when empty."""
        latest = db.get_latest_statement()
        assert latest is None

    def test_get_transactions_by_statement(self, db):
        """Test getting transactions by statement number."""
        stmt_id = db.insert_statement("test.pdf", statement_number="287")
        db.insert_transaction(stmt_id, "2025-01-15", "Test", 100.00)

        transactions = db.get_transactions_by_statement("287")
        assert len(transactions) == 1

    def test_get_category_summary_for_statement(self, db):
        """Test getting category summary for specific statement."""
        stmt_id = db.insert_statement("test.pdf", statement_number="287")
        db.insert_transaction(
            stmt_id, "2025-01-15", "Groceries", 500.00,
            transaction_type="debit", category="groceries"
        )
        db.insert_transaction(
            stmt_id, "2025-01-16", "Fuel", 300.00,
            transaction_type="debit", category="fuel"
        )

        summary = db.get_category_summary_for_statement("287")
        assert len(summary) == 2


class TestBudgetOperations:
    """Tests for budget CRUD operations."""

    def test_upsert_budget_insert(self, db):
        """Test inserting a new budget."""
        budget_id = db.upsert_budget("groceries", 10000.00)
        assert budget_id is not None

        budgets = db.get_all_budgets()
        assert len(budgets) == 1
        assert budgets[0]["category"] == "groceries"
        assert budgets[0]["amount"] == 10000.00

    def test_upsert_budget_update(self, db):
        """Test updating an existing budget."""
        db.upsert_budget("groceries", 10000.00)
        db.upsert_budget("groceries", 15000.00)

        budgets = db.get_all_budgets()
        assert len(budgets) == 1
        assert budgets[0]["amount"] == 15000.00

    def test_get_all_budgets(self, db):
        """Test getting all budgets."""
        db.upsert_budget("groceries", 10000.00)
        db.upsert_budget("fuel", 5000.00)

        budgets = db.get_all_budgets()
        assert len(budgets) == 2

    def test_get_budget_by_category(self, db):
        """Test getting budget by category."""
        db.upsert_budget("groceries", 10000.00)

        budget = db.get_budget_by_category("groceries")
        assert budget is not None
        assert budget["amount"] == 10000.00

    def test_get_budget_by_category_not_found(self, db):
        """Test getting non-existent budget."""
        budget = db.get_budget_by_category("nonexistent")
        assert budget is None

    def test_delete_budget(self, db):
        """Test deleting a budget."""
        db.upsert_budget("groceries", 10000.00)

        deleted = db.delete_budget("groceries")
        assert deleted is True

        budgets = db.get_all_budgets()
        assert len(budgets) == 0

    def test_delete_budget_not_found(self, db):
        """Test deleting non-existent budget."""
        deleted = db.delete_budget("nonexistent")
        assert deleted is False

    def test_delete_all_budgets(self, db):
        """Test deleting all budgets."""
        db.upsert_budget("groceries", 10000.00)
        db.upsert_budget("fuel", 5000.00)
        db.upsert_budget("entertainment", 2000.00)

        deleted = db.delete_all_budgets()
        assert deleted == 3

        budgets = db.get_all_budgets()
        assert len(budgets) == 0

    def test_delete_all_budgets_empty(self, db):
        """Test deleting all budgets when none exist."""
        deleted = db.delete_all_budgets()
        assert deleted == 0


class TestDeleteStatement:
    """Tests for delete_statement_by_filename method."""

    def test_delete_statement_success(self, db_with_data):
        """Test deleting a statement and its transactions."""
        # Verify statement exists
        assert db_with_data.statement_exists("test.pdf")
        transactions_before = db_with_data.get_all_transactions()
        assert len(transactions_before) == 3

        # Delete the statement
        deleted = db_with_data.delete_statement_by_filename("test.pdf")
        assert deleted is True

        # Verify statement is gone
        assert not db_with_data.statement_exists("test.pdf")

        # Verify transactions are gone
        transactions_after = db_with_data.get_all_transactions()
        assert len(transactions_after) == 0

    def test_delete_statement_not_found(self, db):
        """Test deleting non-existent statement returns False."""
        deleted = db.delete_statement_by_filename("nonexistent.pdf")
        assert deleted is False

    def test_delete_statement_only_deletes_target(self, db):
        """Test deleting one statement doesn't affect others."""
        # Insert two statements with transactions
        stmt1 = db.insert_statement("statement1.pdf", account_number="111", statement_date="2025-01-01")
        stmt2 = db.insert_statement("statement2.pdf", account_number="222", statement_date="2025-02-01")

        db.insert_transaction(stmt1, "2025-01-15", "Tx1", 100.00)
        db.insert_transaction(stmt1, "2025-01-16", "Tx2", 200.00)
        db.insert_transaction(stmt2, "2025-02-15", "Tx3", 300.00)

        # Delete first statement
        deleted = db.delete_statement_by_filename("statement1.pdf")
        assert deleted is True

        # First statement should be gone
        assert not db.statement_exists("statement1.pdf")

        # Second statement should still exist
        assert db.statement_exists("statement2.pdf")

        # Only transactions from second statement should remain
        remaining = db.get_all_transactions()
        assert len(remaining) == 1
        assert remaining[0]["description"] == "Tx3"


class TestUpdateStatementsBank:
    """Tests for update_statements_bank method."""

    def test_update_statements_bank_sets_null_banks(self, db):
        """Test updating bank for statements with NULL bank."""
        # Insert statements without bank
        db.insert_statement("stmt1.pdf", account_number="111", statement_date="2025-01-01")
        db.insert_statement("stmt2.pdf", account_number="222", statement_date="2025-02-01")

        # Update bank
        updated = db.update_statements_bank("fnb")
        assert updated == 2

        # Verify bank is set
        statements = db.get_all_statements()
        assert all(s["bank"] == "fnb" for s in statements)

    def test_update_statements_bank_skips_existing(self, db):
        """Test update doesn't overwrite existing bank values."""
        # Insert statement with bank already set
        db.insert_statement("stmt1.pdf", bank="capitec", account_number="111")
        # Insert statement without bank
        db.insert_statement("stmt2.pdf", account_number="222")

        # Update bank
        updated = db.update_statements_bank("fnb")
        assert updated == 1  # Only one had NULL bank

        # Verify original bank preserved
        statements = db.get_all_statements()
        banks = {s["filename"]: s["bank"] for s in statements}
        assert banks["stmt1.pdf"] == "capitec"
        assert banks["stmt2.pdf"] == "fnb"

    def test_update_statements_bank_returns_zero_when_all_set(self, db):
        """Test returns zero when all statements already have bank."""
        db.insert_statement("stmt1.pdf", bank="fnb", account_number="111")

        updated = db.update_statements_bank("capitec")
        assert updated == 0


class TestTransactionDeduplication:
    """Tests for transaction deduplication."""

    def test_transaction_exists(self, db):
        """Test checking if a transaction already exists."""
        stmt_id = db.insert_statement(
            filename="test.pdf",
            bank="investec",
            account_number="10014670887",
        )
        db.insert_transaction(
            statement_id=stmt_id,
            date="2026-01-13",
            description="KEANU PAYMENT",
            amount=502.00,
            transaction_type="debit",
        )

        assert db.transaction_exists(
            account_number="10014670887",
            date="2026-01-13",
            description="KEANU PAYMENT",
            amount=502.00,
        )

    def test_transaction_not_exists(self, db):
        """Test that non-existent transaction returns False."""
        assert not db.transaction_exists(
            account_number="10014670887",
            date="2026-01-13",
            description="KEANU PAYMENT",
            amount=502.00,
        )

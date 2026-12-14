import duckdb
import pytest


@pytest.fixture
def sample_db():
    """In-memory DuckDB with tables that repeat rows and have null keys."""
    connection = duckdb.connect()
    connection.execute("CREATE SCHEMA sales")
    connection.execute(
        """
        CREATE TABLE sales.orders AS
        SELECT * FROM (VALUES
            (1, 'a', 'x', 10),
            (1, 'a', 'x', 10),
            (1, 'a', 'y', 10),
            (2, 'b', 'x', 20),
            (NULL, 'c', 'x', 30),
            (NULL, 'c', 'x', 30),
            (3, NULL, 'z', 40)
        ) AS v(pk1, pk2, att1, att2)
        """
    )
    connection.execute(
        """
        CREATE TABLE sales.logs AS
        SELECT * FROM (VALUES ('a', 1), ('a', 1), ('b', 2)) AS v(message, level)
        """
    )
    yield connection
    connection.close()

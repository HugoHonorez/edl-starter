# =============================================================================
# ANCIENNE VERSION (TP 1 & 2 - stockage en mémoire)
# =============================================================================
#
# import pytest
# from fastapi.testclient import TestClient
# from src.app import app, clear_tasks
#
# # Une fixture de test (ou banc/cadre de test) est un ensemble d'éléments
# # (code, données ou dispositif physique) conçu pour placer un système
# # dans un état connu et fixe afin d'exécuter des tests de manière reproductible.
# # Rôle : Préparer l'environnement (jeu de données, base de données de test,
# # objets simulés ou mocks) avant de lancer un test, puis nettoyer après son
# # exécution.
# # Objectif : Éviter la duplication de code et garantir que les tests
# # donnent toujours les mêmes résultats, indépendamment de l'état du système.
# @pytest.fixture(autouse=True)
# def clean_tasks():
#     """
#     Clear all tasks before each test.
#     This ensures tests don't interfere with each other.
#     """
#     clear_tasks()
#     yield
#     clear_tasks()
#
#
# @pytest.fixture
# def client():
#     """
#     Provide a test client for making API requests.
#
#     Usage in tests:
#         def test_something(client):
#             response = client.get("/tasks")
#             assert response.status_code == 200
#     """
#     with TestClient(app) as test_client:
#         yield test_client
#
# def pytest_configure(config):
#     """Enregistre les markers personnalisés"""
#     config.addinivalue_line(
#         "markers",
#         "e2e: mark test as end-to-end test (slow)"
#     )


# =============================================================================
# NOUVELLE VERSION (TP 3 - base SQLite temporaire)
# =============================================================================

import logging
import tempfile

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from src.app import app
from src.database import Base, get_db
from src.models import TaskModel

# N'affiche pas chaque requête HTTP du client de test sous les tests en échec
logging.getLogger("httpx2").setLevel(logging.WARNING)

TEST_DB_FILE = tempfile.mktemp(suffix=".db")
TEST_DATABASE_URL = f"sqlite:///{TEST_DB_FILE}"

test_engine = create_engine(
    TEST_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)

TestSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)


@pytest.fixture(scope="session")
def setup_test_database():
    """Crée les tables une seule fois pour tous les tests."""
    Base.metadata.create_all(bind=test_engine)
    yield
    Base.metadata.drop_all(bind=test_engine)


@pytest.fixture(autouse=True)
def clear_test_data(setup_test_database):
    """Nettoie les données entre chaque test."""
    db = TestSessionLocal()
    db.query(TaskModel).delete()
    db.commit()
    db.close()


@pytest.fixture
def client(setup_test_database):
    """Client de test avec base de données isolée."""
    def override_get_db():
        db = TestSessionLocal()
        try:
            yield db
        finally:
            db.close()

    # Remplace get_db par une version qui utilise la base de test
    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


def pytest_configure(config):
    """Enregistre le marker e2e du TP 2 (exercice 6)."""
    config.addinivalue_line("markers", "e2e: mark test as end-to-end test (slow)")

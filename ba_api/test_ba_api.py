Ich werde pytest-Tests für verschiedene Aspekte der BA-API erstellen. Hier sind Beispiele für verschiedene Testdateien:

1. tests/test_auth.py:
```python
import pytest
from api.auth import create_access_token, verify_password, get_password_hash

def test_password_hashing():
    password = "testpassword123"
    hashed_password = get_password_hash(password)
    
    assert hashed_password != password
    assert verify_password(password, hashed_password) == True
    assert verify_password("wrongpassword", hashed_password) == False

def test_access_token_creation():
    username = "testuser"
    token = create_access_token({"sub": username})
    
    assert token is not None
    assert isinstance(token, str)
    assert len(token) > 0
```

2. tests/test_routes.py:
```python
import pytest
from fastapi.testclient import TestClient
from main import app

client = TestClient(app)

def test_root_endpoint():
    response = client.get("/")
    assert response.status_code == 200
    assert "message" in response.json()

def test_unauthorized_access():
    response = client.get("/protected")
    assert response.status_code == 401

def test_login_endpoint():
    login_data = {
        "username": "testuser",
        "password": "testpassword"
    }
    response = client.post("/login", json=login_data)
    
    assert response.status_code == 200
    assert "access_token" in response.json()
```

3. tests/test_integration.py:
```python
import pytest
from fastapi.testclient import TestClient
from main import app
from api.auth import create_access_token

client = TestClient(app)

@pytest.fixture
def access_token():
    return create_access_token({"sub": "testuser"})

def test_full_user_workflow(access_token):
    # Teste Benutzer-Registrierung
    register_data = {
        "username": "newuser",
        "email": "newuser@example.com",
        "password": "securepassword123"
    }
    register_response = client.post("/register", json=register_data)
    assert register_response.status_code == 201

    # Teste Login mit neuem Benutzer
    login_data = {
        "username": "newuser",
        "password": "securepassword123"
    }
    login_response = client.post("/login", json=login_data)
    assert login_response.status_code == 200
    assert "access_token" in login_response.json()

def test_protected_endpoint_access(access_token):
    headers = {"Authorization": f"Bearer {access_token}"}
    response = client.get("/protected", headers=headers)
    
    assert response.status_code == 200
    assert "user_data" in response.json()
```

4. tests/test_models.py:
```python
import pytest
from api.models import User, UserCreate

def test_user_model_creation():
    user_data = {
        "username": "testuser",
        "email": "test@example.com",
        "password": "securepassword"
    }
    user = UserCreate(**user_data)
    
    assert user.username == "testuser"
    assert user.email == "test@example.com"

def test_user_model_validation():
    with pytest.raises(ValueError):
        UserCreate(
            username="testuser", 
            email="invalid_email", 
            password="short"
        )
```

5. tests/test_config.py:
```python
import pytest
from api.config import Settings

def test_config_loading():
    settings = Settings()
    
    assert hasattr(settings, 'DATABASE_URL')
    assert hasattr(settings, 'SECRET_KEY')
    assert hasattr(settings, 'ALGORITHM')
    assert hasattr(settings, 'ACCESS_TOKEN_EXPIRE_MINUTES')
```

Zusätzliche Hinweise:
- Stelle sicher, dass du `pytest` in deinen `requirements.txt` aufnimmst
- Konfiguriere `pytest.ini` für zusätzliche Einstellungen
- Verwende Mocking für externe Abhängigkeiten
- Stelle sicher, dass Umgebungsvariablen für Tests korrekt gesetzt sind

Empfohlene pytest-Konfiguration in pytest.ini:
```ini
[pytest]
testpaths = tests
python_files = test_*.py
addopts = -v -s
```

Diese Beispiele zeigen verschiedene Testszenarien für Authentifizierung, Routen, Integration, Modelle und Konfiguration. Passe sie an deine spezifische Implementierung an.
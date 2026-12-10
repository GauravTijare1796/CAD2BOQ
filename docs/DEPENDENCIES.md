# Dependencies

Step 3 introduces no new packages and does not change requirement declarations.
Python: 3.12.10 in backend/.venv312. Direct backend packages installed for validation:

| Package | Installed version | Existing purpose |
| --- | --- | --- |
| fastapi | 0.165.2 | API routing and validation |
| uvicorn | 0.56.0 | Live ASGI server |
| sqlalchemy | 2.1.10 | Persistence, transactions and schema inspection |
| pydantic | 2.14.4 | API schemas |
| pydantic-settings | 2.16.4 | Environment configuration |
| ezdxf | 1.4.5 | DXF parsing |
| shapely | 2.2.0 | Geometry |
| numpy | 2.5.5 | Existing geometry dependency |
| openpyxl | 3.1.5 | Excel export and export assertions |
| python-multipart | 0.0.34 | File uploads |
| aiofiles | 25.1.0 | Existing file dependency |
| pytest | 9.2.0 | Test runner |
| httpx | 0.29.0 | API tests and live endpoint checks |

Starlette emits an existing TestClient/httpx deprecation warning. No package was
added to hide it. These are observed environment versions, not a new lockfile.


## Step 7 additions

Installed by the user in backend/.venv312; declared in backend/requirements.txt.

| Package | Installed version | Reason |
| --- | --- | --- |
| simpleeval | 1.0.3 | Safe arithmetic expression evaluation for user-defined BOQ formulas; prevents code injection in formula engine |

## Step 5 additions

Installed by the user in backend/.venv312; no network/package-download tool was
invoked by the agent. Direct declarations are pinned in backend/requirements.txt.

| Package | Installed version | Reason |
| --- | --- | --- |
| PyJWT | 2.10.1 | HS256 JWT signing, required claims and expiry verification |
| argon2-cffi | 23.1.0 | Argon2id password hashing and verification |
| argon2-cffi-bindings | 26.2.0 | Argon2 native binding, transitive dependency |
| cffi | 2.1.1 | Native binding interface, transitive dependency |
| pycparser | 3.12 | CFFI parser, transitive dependency |

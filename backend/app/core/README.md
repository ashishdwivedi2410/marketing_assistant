# core

| File | What it does |
| --- | --- |
| `config.py` | All settings. Each field maps to an env var (`openai_api_key` reads `OPENAI_API_KEY`), read from `backend/.env`. `.env.example` lists them all. |
| `security.py` | Password hashing (bcrypt), login tokens (JWT), and `TokenCipher`, which encrypts saved platform tokens (Fernet). |
| `logging.py` | One log format for the API and the workers. |

In production (`ENVIRONMENT=production`) the app refuses to start without a `JWT_SECRET` of at least 32 characters and a `TOKEN_ENCRYPTION_KEY`.

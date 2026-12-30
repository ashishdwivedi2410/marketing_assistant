# env

`production.env.example` lists the settings only the live server needs: the domain, the email for certificates, the passwords, and the S3 bucket.

On every deploy, GitHub Actions builds the server's `.env` from:

1. every name in `backend/.env.example` (your API keys and model settings), and
2. every name in `production.env.example`.

Each name takes its value from the GitHub Secret with the same name, or else the GitHub Variable with that name, or else the default written here. Names marked `# required` stop the deploy when they're empty. `../scripts/write_env.py` does this.

Don't put real values in this file: it's in git.

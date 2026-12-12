# Setup on Windows (Day 0)

About 30 minutes. Run commands in **PowerShell** (Start menu → type "PowerShell").
Paste one command at a time.

## 1. Check what you already have

```powershell
python --version
git --version
code --version
```

- Python 3.11 or newer is good. If it's older or missing, that's fine: uv (step 2) can
  install Python for you.
- If `git` is not found, install it from https://git-scm.com/download/win (keep the
  default options), then close and reopen PowerShell.
- `code` is VS Code. If it's missing, install it from https://code.visualstudio.com.

## 2. Install uv

**What is uv?** You know `npm` from your Node projects: it installs packages listed in
`package.json` into `node_modules`. **uv does the same job for Python.** It reads
`pyproject.toml` (Python's `package.json`), installs packages into a `.venv` folder (Python's
`node_modules`), and records exact versions in `uv.lock` (like `package-lock.json`). It
replaces `pip` + `venv` and is much faster.

```powershell
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

Close PowerShell, open a new one, and check it worked:

```powershell
uv --version
```

## 3. Get the code

Pick a folder for your projects, for example `Documents\projects`:

```powershell
cd $HOME\Documents
mkdir projects -Force
cd projects
git clone https://github.com/Kishensai05/ClaimCheck.git
cd ClaimCheck
```

## 4. Install the project's packages

```powershell
uv sync
```

This creates `.venv` and installs everything from `pyproject.toml`. If Python 3.12 isn't
installed, uv downloads it automatically.

## 5. Get your free Gemini API key

1. Go to https://aistudio.google.com/apikey and sign in with your Google account.
2. Click **Create API key** and copy it.
3. In the ClaimCheck folder, make your own `.env` file from the template:

   ```powershell
   copy .env.example .env
   code .
   ```

4. In VS Code, open `.env` and replace `paste-your-key-here` with your key. Save.

**Keep the key secret.** Don't paste it into chats, screenshots or code. `.env` is listed in
`.gitignore`, so git will never upload it.

**Privacy note:** on Gemini's free tier, Google may use what you send to improve its
products. Never send your real medical bills or personal details. We'll use sample and
made-up data throughout.

## 6. Test it

```powershell
uv run python experiments/day01/01_hello_llm.py
```

You should see a short answer about waiting periods plus a `[tokens]` line. 🎉

**If you get an error:**
- `GEMINI_API_KEY is not set` → check step 5: the file must be named exactly `.env`, not
  `.env.txt`.
- `404` / `model not found` → run `uv run python experiments/day01/00_list_models.py`, then
  copy one of the listed "flash" model names (without the `models/` part) into
  `GEMINI_MODEL` in `.env`.
- `429` / `RESOURCE_EXHAUSTED` → you hit the free tier's per-minute limit. Wait a minute.

## 7. Daily routine

At the start of each day, get the new day's code:

```powershell
git pull
uv sync
```

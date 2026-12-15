# Day 0: The tools behind the project

Setup looked like "type commands until it works". Each command, though, used a concept
that every software job relies on. This page explains them.

---

## 1. The terminal (PowerShell)

A **terminal** is a text interface to your computer. Instead of clicking folders, you
type commands. `PS E:\ClaimCheck\projectV1\ClaimCheck>` is the **prompt**. It shows your
**current directory**, the folder every command runs in.

| Command | Meaning |
|---|---|
| `cd folder` | change directory (move into a folder) |
| `dir` | list what's in the current folder (`ls` on Mac and Linux) |
| `mkdir name` | make a new folder |
| `copy a b` | copy file a to b |
| `code .` | open the current folder (`.`) in VS Code |

**Why developers use it:** commands can be repeated exactly, written down in a guide,
automated in scripts and CI pipelines, and run on servers that have no screen.

## 2. PATH: how Windows finds a command

When you type `uv`, Windows looks through a list of folders called the **PATH**
environment variable, looking for `uv.exe`. The uv installer added its folder to PATH.
But an already-open PowerShell window keeps the PATH it started with, which is why you
had to **close and reopen** it. A "command not recognized" error usually means the
program isn't installed, or its folder isn't on PATH.

## 3. Git and GitHub

- **Git** is a *version control* tool on your laptop. It records snapshots
  (**commits**) of your project, so you can see history, undo mistakes and work in
  parallel.
- **GitHub** is a website that hosts a copy of a git repository (the **remote**,
  named `origin`), so it's backed up, shareable, and visible to recruiters.

```
   your laptop                                GitHub (origin)
 ┌───────────────────┐   git push  ───────▶   ┌──────────────────┐
 │ working files     │                        │ Kishensai05/     │
 │ + .git (history)  │   ◀─────── git pull    │ ClaimCheck       │
 └───────────────────┘   ◀─────── git clone   └──────────────────┘
                              (first time)
```

| Command | What it does |
|---|---|
| `git clone URL` | download a full copy of a repo, history included (done once) |
| `git status` | show what you've changed since the last commit. **Run it before every commit.** |
| `git add file` | choose ("stage") changes for the next commit |
| `git commit -m "msg"` | save a snapshot with a message |
| `git push` | upload your commits to GitHub |
| `git pull` | download new commits from GitHub (you'll do this every day) |
| `git checkout -- file` | throw away your changes to a file, back to the last commit |

**Branches** are separate lines of history. `main` is the main line. We saved the first
prototype on a branch called `prototype`, and then restarted `main` with a clean
Day 0 / Day 1 history.

**`.gitignore`** lists files git must never track. Ours includes `.venv/` (which can be
rebuilt), `data/` (private PDFs) and, most importantly, **`.env` (your secret key)**.

## 4. Package managers and virtual environments (uv)

**The problem:** project A needs `pydantic 1.x`, project B needs `pydantic 2.x`, and
ClaimCheck needs Python 3.11 or newer while your laptop has 3.10. If everything were
installed into one global Python, projects would break each other.

**The fix: a virtual environment.** This is a private folder (`.venv`) holding a Python
interpreter and the packages for *one* project.

| Python + uv | Node + npm (you know this) |
|---|---|
| `pyproject.toml`: project info and the packages it needs | `package.json` |
| `uv.lock`: exact version of every package | `package-lock.json` |
| `.venv/`: where the packages are installed | `node_modules/` |
| `uv sync`: install exactly what the lock file says | `npm ci` / `npm install` |
| `uv run python script.py`: run using the project's environment | `npx …` / `npm run …` |

- **Dependencies:** we listed 2 packages, but 35 were installed, because packages need
  other packages (**transitive dependencies**).
- **Why a lock file?** `pyproject.toml` says `google-genai>=1.0` (any version from 1.0
  up). `uv.lock` pins the exact version (3.9.0), so your laptop, my test machine and a
  future server all run the same code. This is called **reproducibility**.
- **Why `uv run`?** It guarantees the script uses `.venv`'s Python 3.12 and its
  packages, not your system's Python 3.10, which doesn't have them.

## 5. Secrets, environment variables and `.env`

An **environment variable** is a named value that the operating system passes to every
program it starts (PATH is one). Programs read them with `os.getenv("NAME")`.

Secrets like API keys must **never be written in code**, because the code is on public
GitHub. The standard pattern (part of a well-known approach called the "12-factor app"):

1. The real values live in **`.env`**, which is git-ignored and stays on your laptop.
2. **`.env.example`** is committed and shows *which* variables are needed, with fake
   values. It's a template for new developers.
3. `load_dotenv()` (from python-dotenv) reads `.env` into environment variables when
   the program starts.
4. On a real server, the same variables come from the hosting platform's secret
   settings instead of a file. **The code doesn't change.**

**What happened today:** the key was pasted into `.env.example`, a tracked file.
`git status` showed `modified: .env.example`, so we caught it before any commit. Leaked
keys in public repos are a real and common security incident; bots scan GitHub for
them within minutes. **If a key is ever pushed, deleting the commit isn't enough:
revoke the key and create a new one.**

## 6. APIs and HTTP

An **API** (Application Programming Interface) is a defined way for one program to ask
another for something. Gemini's API is a **web API over HTTP**, the same protocol your
React frontend uses to call your Express backend.

```
 your script ──── HTTP request ───▶ Google's servers (the LLM runs here)
             ◀─── HTTP response ───
```

**Request** (see `experiments/day00/raw_api_call.py`):
- **Method + URL:** `POST https://generativelanguage.googleapis.com/v1beta/models/<model>:generateContent`
- **Headers:** `x-goog-api-key: <your key>` (*who* is asking) and `Content-Type: application/json`
- **Body (JSON):** the prompt, the system instruction, and settings such as temperature

**Response:**
- a **status code**, plus a JSON body with the answer (`candidates[0].content.parts[0].text`)
  and token counts (`usageMetadata`)

**Status codes you met today:**

| Code | Meaning | When you saw it |
|---|---|---|
| 200 | OK | the successful call |
| 400 | Bad request: something in the request is wrong | my test with a fake key |
| 401 / 403 | Not authenticated / not allowed | wrong key or no permission |
| 404 | Not found | `gemini-2.5-flash` was retired |
| 429 | Too many requests: rate limit | you'll see this if you call too fast on the free tier |
| 5xx | Server error: their problem, retry later | |

Rule of thumb: **4xx = the request needs fixing; 5xx = the server had a problem.**

**SDK (Software Development Kit):** `google-genai` wraps these HTTP calls in Python
functions such as `client.models.generate_content(...)`. It builds the JSON, sends the
request, retries on temporary failures (the `tenacity` lines in your traceback), and
turns the response into Python objects. `raw_api_call.py` does the same job by hand.

## 7. Reading a traceback

When Python crashes, it prints a **traceback**: the chain of function calls that led to
the error.

1. **Read the last line first.** It's the error itself
   (`ClientError: 404 NOT_FOUND … model … no longer available`).
2. **Then find your own files** in the list (`01_hello_llm.py, line 15` →
   `claimcheck/llm.py, line 43`). That's where *your* code made the call that failed.
3. Lines inside `.venv\Lib\site-packages\...` are library code. You rarely need to
   read them.

## 8. Models are versioned and get retired

Model names (`gemini-3.5-flash-lite`) change as providers release new models and retire
old ones. That's why the model name is **configuration** (in `.env`), not hard-coded:
switching models is a one-line change with no code edit. In this family, "flash" models
are fast and cheap and "lite" is the smallest. Bigger models are smarter but slower,
and have tighter free-tier limits.

## 9. Markdown

`**bold**`, `# Heading`, `- bullet`, `` `code` ``: a simple text format used by READMEs,
these notes and LLM answers. In VS Code, press `Ctrl+Shift+V` to preview it.

---

## Try it

```powershell
uv run python experiments/day00/raw_api_call.py
```

Compare its output with `01_hello_llm.py`: it's the same call, without the SDK.

## Interview questions

**Q1. How do you keep API keys out of your code?**
> Keys live in a git-ignored `.env` file, loaded into environment variables at startup
> with python-dotenv. I commit a `.env.example` with placeholder values as a template.
> In production the same variables come from the platform's secret manager, so the code
> doesn't change. If a key ever leaked, I'd revoke it immediately; rewriting git history
> isn't enough.

**Q2. What is a virtual environment, and why use one?**
> It's an isolated Python installation plus packages for one project, so projects with
> different versions don't conflict. I use uv: `pyproject.toml` declares the
> dependencies, `uv.lock` pins exact versions for reproducible installs, and `uv run`
> runs code inside the environment.

**Q3. What's the difference between a 4xx and a 5xx error?**
> 4xx means the client sent something wrong (400 bad request, 401 not authenticated,
> 404 not found, 429 rate-limited), so you fix the request or slow down. 5xx means the
> server failed, so you retry with backoff.

**Q4. What does an SDK do compared with calling the API directly?**
> The SDK wraps the HTTP API: it builds the request, handles authentication and
> retries, and parses the JSON into typed objects. I've called the Gemini REST endpoint
> directly with `requests` to understand what the SDK does underneath.

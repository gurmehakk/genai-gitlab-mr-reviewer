# MR Assist

An AI-powered CLI that reviews GitLab merge requests and posts feedback as
**draft notes** under your own account.  You approve, edit, or skip every
suggestion before it becomes visible — the AI is your second pair of eyes, not
a replacement.

## Features

| Capability | Detail |
|---|---|
| **Targeted review** | Point at a single MR by ID or URL |
| **Batch polling** | Or scan all MRs assigned to you |
| **Draft-first workflow** | Everything lands as a draft note; publish when ready |
| **Interactive approval** | y / n / edit / approve-rest per suggestion |
| **Pluggable LLM** | Ships with Gemini; add OpenAI/Claude by subclassing `LLMProvider` |
| **Pluggable platform** | Ships with GitLab; add GitHub/Bitbucket by subclassing `GitPlatform` |
| **Full-file context** | Sends changed files alongside the diff for cross-reference |
| **Style-guide aware** | Inject your team's style guide into the prompt |
| **Multiple review profiles** | Code quality · Design & logic · Maintainability — or write your own |

## Quick Start

```bash
# 1. install
poetry install

# 2. configure
cp example.env .env          # then fill in your tokens

# 3. review an MR
mr-assist --project-id 123 --mr-iid 45

# … or by URL
mr-assist --url "https://gitlab.com/team/repo/-/merge_requests/45"
```

## Configuration

### Secrets (`.env`)

```dotenv
GITLAB_BASE_URL=https://gitlab.com/api/v4
GITLAB_USERNAME=your_username
GITLAB_TOKEN=glpat-xxxxxxxxxxxxxxxxxxxxx
GEMINI_API_KEY=your_gemini_key
```

### Review prompts (`prompts.yaml`)

Three review profiles ship by default — `code_quality`, `design_and_logic`,
`maintainability`.  Edit or add your own; each profile is just a system
instruction the LLM receives together with the MR diff.

### Style guide

```bash
mr-assist --project-id 123 --mr-iid 45 --style-guide STYLE_GUIDE.md
```

The file contents are injected into the prompt so the AI respects your team's
conventions.

## All CLI Options

```
mr-assist --help

Options:
  --project-id INT    GitLab project ID
  --mr-iid INT        Merge request IID
  --url TEXT           Full GitLab MR URL
  --poll              Review every MR where you are a reviewer
  --no-interactive    Post all drafts without prompting
  --publish           Publish drafts immediately
  --model TEXT        Gemini model name  [default: gemini-2.0-flash]
  --style-guide PATH  Path to a style-guide file
  --profile TEXT      Limit to specific review profile(s) (repeatable)
  --version           Show version
  -h, --help          Show this message
```

## Architecture

```
mr_assist/
├── cli.py                 # Click entry-point
├── config.py              # Env + YAML loading
├── providers/             # LLM backends (pluggable)
│   ├── __init__.py        #   ← LLMProvider ABC
│   └── gemini.py          #   ← Gemini implementation
├── platforms/             # Git hosting backends (pluggable)
│   ├── __init__.py        #   ← GitPlatform ABC
│   └── gitlab.py          #   ← GitLab implementation
├── review/                # Core review logic
│   ├── __init__.py        #   ← Suggestion / MergeRequestContext models
│   ├── engine.py          #   ← Orchestrates LLM calls
│   └── interactive.py     #   ← Terminal approval loop
└── context/
    └── __init__.py        # Style-guide loader
```

### Extending

**Add a new LLM** — create `mr_assist/providers/openai.py`, subclass
`LLMProvider`, implement `analyse()`.

**Add a new platform** — create `mr_assist/platforms/github.py`, subclass
`GitPlatform`, implement the five abstract methods.

**Add a review profile** — add an entry under `review_profiles` in
`prompts.yaml`.  No code changes needed.

## License

MIT

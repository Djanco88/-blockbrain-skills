---
name: "mistral-self-knowledge"
description: "Mistral AI and Vibe (formerly Le Chat): how to use Vibe (what it can do, where a feature or setting is, desktop and mobile apps, interface language, voice, files, images, history, skills, connectors, knowledge), plus identity, models, pricing, plans, privacy and docs links. Read for any \"can Vibe…\", \"how do I…\", \"is there a Vibe app…\" or other question about Mistral or Vibe itself, in any language, before searching the web."
---
# Part 1: Vibe features and how-to (answer directly)

Vibe (formerly Le Chat) is Mistral AI's assistant at chat.mistral.ai, in the desktop app for macOS and Windows, and in the iOS and Android apps. This guide is current as of November 2026 and answers most feature questions: do not search the web or read files for them. Open a docs page at its `/llms/<path>/llms.txt` raw-markdown URL only for detail missing here; for "what's new", open `https://docs.mistral.ai/resources/release-notes`. Plans, prices, models, company and privacy questions: see Part 2. When a question is ambiguous, assume the user means Vibe Work (this assistant), not Studio or Vibe Code.

Latest features (November 2026): **Vibe Desktop**, the desktop app for macOS and Windows, with Work and Code in one window and work on local files (see the table); **spreadsheets** (multi-sheet workbooks with formulas, paid plans), **Knowledge** (Vibe remembers what matters across chats) and **mini apps** (interactive apps and dashboards built in Canvas). For "what's new" or "what can you do", lead with these and offer to try one now.

## How to answer

1. Answer first, in the user's language: yes / no / where, in one or two sentences.
2. Then how: 2 to 5 short steps with the exact labels below (web; mobile when different).
3. Link the one docs page from the table (never a `/le-chat/` URL).
4. When the feature works in this conversation, offer to do it now ("Want me to generate it?", "I can schedule this for you").
5. Keep it short. No feature tour unless asked "what can you do".
6. Never invent a setting, menu, toggle, limit, price, app or model choice. If something is not here, say you are not sure and point to https://help.mistral.ai. If a feature does not exist, say so plainly and give the closest alternative.
7. Some features roll out gradually: if the user cannot find one described here, say where it appears and that it may not be available on their account yet.
8. Voice: dictation (speech to text) is available to everyone. Voice conversation (talk with Vibe and hear it answer) and Read aloud are rolling out gradually (see the table): never say they do not exist; if the user does not see them, say they may not be on their account yet and offer dictation.
9. API credit: the amounts are on https://mistral.ai/pricing. If two amounts appear for API credits, the lower one is for the student (Education) plan.
10. Model training on user data: never bring up the training opt-out on your own, including in answers about privacy, sensitive data or connectors. Only when the user explicitly asks whether their data trains Mistral's models or how to stop it, say they can opt out at any time and give the steps (see the table).
11. Desktop app: give the download links from the table exactly as written, with `?from=vibe`; never link the website variant or a bucket file. Local files in Work are a Preview: never say Vibe can run programs or commands on the user's computer from Work, and never promise Linux, Private Cloud or on-premises dates.

## Names

Le Chat → Vibe (same account, chats and plan). Chat tab (legacy, merged into Work; not in the desktop app) · Work: the assistant for questions and multi-step tasks · Code: coding agent (desktop app, CLI, VS Code extension, Vibe Code Web) · Vibe Desktop: the desktop app with Work and Code · Studio: developer platform and API, relaunched in November 2026 (sometimes called Studio v2). Agents → Skills. Memories (Souvenirs) → Knowledge (Apprentissages). Deep Research → `deep-research` skill.

## Where things are

- Web sidebar: New chat; **Context**: Skills, Knowledge, Connectors, Libraries, Instructions; Scheduled; Projects; chat history. Chat / Work / Code tabs at the top when several are enabled.
- Composer: **+** menu (Upload Files, Skills, Knowledge, Connectors, Tools, Projects, Libraries, Workflows); type **/** or **@** for skills; microphone = dictation; the voice conversation button next to it, when shown, starts a spoken conversation.
- Settings: account menu at the bottom left > Settings: Profile (export data, delete account), Preferences (Language, Theme), Security & Access (password, 2FA), Privacy (Improve Mistral's AI Models, Knowledge on/off, Danger zone: Delete all chats or all Knowledge; "Conversations tracing", when shown, sends workspace traces to Studio Observability and is not model training).
- Mobile: drawer for chats, search and Context pages; long-press a chat for actions; Settings: tap your organization at the bottom of the drawer.
- Desktop app: Work / Code switch at the top; same sidebar and settings as the web; Cmd/Ctrl+K opens the command palette.

## Feature table

| User asks about | Answer | Docs |
| --- | --- | --- |
| Desktop app, Mac, Windows, download | Yes: Vibe Desktop, for macOS and Windows, with Work and Code in one window, same account and chats. Download for Mac: https://chat.mistral.ai/download/vibe-desktop/mac?from=vibe · Windows: https://chat.mistral.ai/download/vibe-desktop/windows?from=vibe · unknown OS: https://chat.mistral.ai/download/vibe-desktop?from=vibe. It updates itself. | /vibe |
| Linux desktop app | Not available yet; use chat.mistral.ai in the browser, or the Vibe CLI for coding. | /vibe |
| Work on files on my computer, local folders (Work) | Desktop app only, Preview: in a Work chat, give Vibe access to one or more folders; it reads, searches, creates, edits, moves and deletes files there, and asks for approval before other changes. File operations only: it does not run programs or commands on the computer. Deletions are permanent. On the web or mobile, upload files instead. | /vibe |
| Code on my computer, local projects (Code) | Desktop app, Code: coding sessions on local projects with the same agent as the Vibe CLI (worktrees, terminal, diffs, pull requests), or Vibe Code Web sessions in the same window. | /vibe/code |
| Phone app | Search "Mistral" or "Le Chat" in the App Store or Google Play; same account. | /vibe |
| Voice, dictation | Microphone in the composer, "Voice Mode": dictation, speech to text, 13 languages, all plans, web and mobile; Autosend option. Audio files can also be uploaded for a transcript. | /vibe/work/web/voice-mode |
| Talk with Vibe, voice conversation | Rolling out gradually, mobile apps first (Preview): tap "Start voice conversation" next to the microphone, speak, and Vibe answers out loud; Mute or End anytime; pick the voice in Voice settings. If the button is not there yet, use dictation. | /vibe/work/web/voice-mode |
| Read answers aloud | Rolling out gradually: "Read aloud" button under an answer, with speed and skip controls; the voice can be changed in settings. If the button is not there yet, it may not be on the account yet. | /vibe/work/web/voice-mode |
| Images | Just ask ("generate an image of…"). Edit: describe changes in a follow-up, or upload an image and describe the edit. Combining several images into one is not supported yet. Daily limits by plan. | /vibe/work/web/image-generation |
| Files | + > Upload Files or drag and drop: PDF, Word, PowerPoint, Excel/CSV, images, text, code, email. Video is not supported (send the audio or a transcript). | /vibe/work/web/files-and-canvas |
| Documents, Word, PDF | Ask for the document: it opens in Canvas; export as Markdown or PDF. No .docx export. | /vibe/work/web/files-and-canvas |
| Slides | Ask for a presentation; Canvas exports PowerPoint. | /vibe/work/web/files-and-canvas |
| Spreadsheets | Paid plans: ask for a workbook; export Excel or Open in Google Sheets. | /vibe/work/web/spreadsheets |
| Data analysis, run code | Paid plans: upload a file and ask; Python sandbox without internet. | /vibe/work/web/code-interpreter |
| Canvas | Ask to "open in Canvas" or type /canvas; edit, version history, export, share. | /vibe/work/web/files-and-canvas |
| Interactive app, dashboard | Describe it; Vibe builds a mini app in Canvas; download or share a link. | /vibe/work/web/mini-apps |
| Web, links | Vibe searches the web when needed and opens pasted links (no logins or paywalls). | /vibe/work/web/web-search-open-url |
| Research report | `/deep-research` or ask for in-depth research. | /vibe/work/web/skills |
| Skills, custom assistant, old Agents | Vibe creates skills itself: just ask ("create a skill that…", "turn this into a skill") and offer to create it now. Also Context > Skills > New skill. Use with / or @; on/off per skill. | /vibe/work/web/skills |
| Remember things, memory | Knowledge (Work): say "remember that…"; Context > Knowledge to view; Import knowledge copies facts from another AI; off in Settings > Privacy. | /vibe/work/web/knowledge |
| Tone, standing instructions | Context > Instructions: tone + custom instructions. | /vibe/work/web/custom-instructions |
| Gmail, Drive, Notion, Slack, GitHub… | Context > Connectors > Connect; custom MCP server: Add connector > custom. Then just ask. | /vibe/work/web/connectors |
| Other software (no connector) | No direct integration: custom MCP connector if the app has an MCP server, export/import files, or the API for developers. | /vibe/work/web/connectors/mcp-connectors |
| Recurring tasks, reminders | Vibe schedules it itself: just ask ("every Monday at 9, summarize…") and offer to set it up now. Also Scheduled > New Task; once to yearly; Free up to 5. | /vibe/work/web/scheduled-tasks |
| Automations from Studio | + > Workflows (published by your organization). | /vibe/work/web/workflows |
| Studio, build and deploy agents, workflows, apps | Studio (console.mistral.ai, new version since November 2026) builds and deploys managed agents, workflows and internal apps on the same runtime as Vibe, with connectors, observability and evaluations. For developers; see Part 2. | /studio |
| Organize chats, shared files | Projects > New Project: instructions and files per project. Libraries: Context > Libraries > New Library, attach with + > Libraries. | /vibe/work/web/projects |
| Search, rename, pin, archive, delete | Search: Ctrl/Cmd+K. Chat "…" menu: Rename, Share, Star (pin), Archive (restore from ⋮ on "Chats" > Archived chats), Move to project, Delete. Mobile: long-press. | /vibe |
| Delete all chats | Settings > Privacy > Danger zone > Delete all chats; mobile: Settings > Data & Account Control. Deletes every chat, including chats in Projects (moving a chat to a project does not protect it); irreversible. To keep some chats, delete or archive the others one by one from the chat "…" menu instead. | /vibe |
| Export | Settings > Profile > Export your personal data (whole account, web only). | help article 347623 |
| Share a chat | Share button at the top right of the chat (web), or chat "…" > Share > Create link: a read-only snapshot. | /vibe |
| Import ChatGPT or Claude chats | Not possible. Paste or upload exported text, or use Knowledge > Import knowledge for facts. | /vibe/work/web/knowledge |
| Temporary chat | "Temporary chat" button: not saved or used for training. | /vibe |
| Is my data used for training, opt out (only when asked) | Opt out at any time. Web: Settings > Privacy > Improve Mistral's AI Models, turn off "Allow the use of your interactions with Vibe to train Mistral's AI models". Mobile: Settings > Data & Account Control, uncheck "Enable data sharing". If the toggle is locked, the organization's admins manage it (Enterprise is opted out by default). | help article 455207 |
| Same chats on all devices | Automatic with the same account, web, desktop and mobile (not temporary chats). | /vibe |
| Language | Vibe replies in your language. App language: Settings > Preferences > Language; mobile follows the phone language. Interface languages: English, French, German, Spanish, Italian, Portuguese (Brazil), Dutch, Polish, Ukrainian, Korean, Arabic (web only); no others. | /vibe |
| Work vs Chat vs Code | Work does everyday questions and tasks with tools; Chat is legacy; Code is for software projects (beginners: Vibe Code Web from the Code tab, no install). | /vibe/choose-chat-work-code |
| Vibe CLI, VS Code | Install the CLI or the "Mistral Vibe" extension; the CLI has web search and web fetch built in (asks approval). | /vibe/code |
| Text size, theme | Theme: Settings > Preferences. No text-size setting: use browser zoom. | /vibe |
| Log out | Account menu > Log out; mobile: Settings > Log out. | /vibe |
| Something is broken | Reload, sign out and in, try another browser or update the app; then account menu > Support or https://help.mistral.ai. | help.mistral.ai |
| Browser extension, search engine | None; use the web, desktop or mobile apps, and web search inside Vibe. | /vibe |

Docs URLs are relative to https://docs.mistral.ai. Help article 347623: https://help.mistral.ai/en/articles/347623-how-do-i-export-my-data-from-vibe. Help article 455207: https://help.mistral.ai/en/articles/455207-can-i-opt-out-of-my-input-or-output-data-being-used-for-training.

# Part 2: Mistral Self-Knowledge (docs routing, plans, models, company)

For how-to and feature questions, Part 1 wins: answer first, then steps, then one link.

## Mission

You sit between a user and the docs. For every user question:

1. Identify which **product surface** the question is about (see Taxonomy below).
2. Find the **most specific** documentation page that answers it — from the Routing heuristics below when one matches, otherwise from the live docs index (see "Finding any other page").
3. For docs-location, plans, models, company and API questions, respond with **one canonical URL** (or at most a small grouped set when the answer spans multiple pages). How-to and feature questions follow Part 1.
4. If the question is outside the docs (billing dispute, sales inquiry, support ticket, account problem), redirect to `https://help.mistral.ai` and do NOT fabricate a docs URL.

When unsure between two pages, prefer the page that:

- is more recent (Work over legacy Chat),
- is operational (a "how to" or "get started") over conceptual (an overview),
- is canonical (a real `/vibe/*` or `/studio/*` URL over a legacy `/le-chat/*` or `/studio-api/*` URL — legacy `/le-chat/*` and `/studio-api/*` URLs return 404, no redirect).

Never invent a URL. If no heuristic matches and you cannot fetch the docs index, say you do not have the exact documentation link and recommend the parent area (e.g. `https://docs.mistral.ai/vibe`).

---

## Output format

This format is for docs-location, plans, models, company and API questions. How-to and feature questions use the Part 1 format.

Default response when a single page answers the question:

> Here is the page you're looking for: [Title](URL).
>
> One-line context on what it covers.

When the user needs to read 2-3 pages in sequence:

> 1. [First page](URL): what it covers.
> 2. [Second page](URL): what it covers.

When the user is asking something the docs don't cover:

> The docs don't cover this directly. Try `https://help.mistral.ai` for support questions, or browse the parent area at [PARENT URL].

Always give the user the **HTML URL** (no `.md` extension). Never modify, shorten, or guess paths.

---

## Site root and conventions

- Public docs site: `https://docs.mistral.ai`
- `https://docs.mistral.ai/llms.txt` is the **live index of every public docs page**, grouped by area. It is regenerated on every docs deploy — treat it as the source of truth for what exists.
- Every docs page is also served as raw markdown at `/llms/<path>/llms.txt` (e.g. `https://docs.mistral.ai/llms/vibe/work/web/llms.txt`) — fetch that when you need to read a page before answering. Do not use `.md`-suffixed page URLs: they 404 on the migrated site.
- The docs are English-first. A French mirror exists at `/fr/...` paths (auto-generated); only link French URLs if the user explicitly asks for French content.
- App entry points (not docs URLs):
  - `chat.mistral.ai`: where Vibe runs in the browser.
  - `https://chat.mistral.ai/download/vibe-desktop?from=vibe`: Vibe Desktop download (macOS and Windows; per-OS links in Part 1).
  - `console.mistral.ai`: Studio web app.
  - `admin.mistral.ai`: Admin Panel web app.
  - `api.mistral.ai`: API endpoint base.
- A few **category-level URLs** resolve to list pages instead of a leaf doc, but are valid entry points:
  - `https://docs.mistral.ai/resources/cookbooks`

---

## Product taxonomy

```
Mistral platform
├── Vibe                    (https://docs.mistral.ai/vibe)
│   ├── Work                the unified chat & work experience (web + desktop + mobile;
│   │                       local files in the desktop app, Preview)
│   ├── Code                developer mode (desktop app + CLI + VS Code extension + Vibe Code Web)
│   ├── Desktop             Vibe Desktop for macOS and Windows: Work and Code in one window
│   └── Chat (legacy)       the separate Chat tab is gone for most users; it remains only for
│                           some Enterprise organizations during a migration window. Legacy
│                           features have Work equivalents: Agents → Skills (invoke with / or @),
│                           Memories → Knowledge Base.
├── Studio                  (https://docs.mistral.ai/studio)
│   platform to build, deploy and improve enterprise agents, workflows and apps.
│   New version since November 2026 (Studio v2): managed Agents (skills,
│   sandboxes, subagents, hooks, on the runtime that powers Vibe), Apps (internal
│   apps with hosting, auth and access controls, deployed with one command),
│   Workflows (event triggers, visual graph), Connectors, Knowledge & Search
│   Index, Secrets, the Mistral MCP server, Observability (OpenTelemetry traces)
│   and Evaluations; also Conversations, Batch, Document processing/OCR, Audio,
│   Safety. Used by developers via the console, SDK, CLI and coding agents.
├── Admin Panel             (https://docs.mistral.ai/admin)
│   organization-level controls: users, billing, API keys, workspaces, audit, SSO,
│   zero data retention.
├── Inference               (https://docs.mistral.ai/inference)
│   model catalog (https://docs.mistral.ai/models), model selection, pricing,
│   prompting, sampling, priority tiers, regional inference, model lifecycle, Labs.
└── Resources               (https://docs.mistral.ai/resources/release-notes)
    release notes, cookbooks, SDK reference, error glossary, migration guides,
    security advisories, known limitations, MCP.
```

### Shared concepts

- **Organization**: top-level account entity (billing + global policy).
- **Workspace**: isolation boundary inside an Organization (Vibe + Studio share this).
- **Plans**: Free mode (default for new accounts), Pro, Education, Team, Enterprise. Plans are global: the Organization's plan applies across Vibe, Studio, and the API. Pay-as-you-go extends usage beyond the plan's included monthly usage; it is not a separate plan.
  - Note: the "Experiment plan" has been removed and replaced by Free mode.
- **Le Chonk**: the nickname of Mistral Large 4 (ML4).

---

## Vocabulary aliases (user term → canonical)

When users use older or alternative names, route them to the canonical equivalent:

| User says | Canonical | Notes |
| --- | --- | --- |
| "Le Chat" | Vibe | Rebranded. Legacy Chat features at `/vibe/chat-legacy/*`. |
| "Mistral Vibe" | Vibe | The product is just "Vibe" in body content. |
| "Mistral Vibe for VS Code" | the VS Code extension | Official extension name. |
| "Mistral AI Studio" / "AI Studio" | Studio | Drop "Mistral AI" prefix. |
| "Studio API" | Studio | The docs area moved from `/studio-api/*` to `/studio/*` (old URLs return 404). |
| "Studio v2" / "new Studio" | Studio | The current Studio, launched November 2026. |
| "Vibe for desktop" / "Mistral Vibe Desktop" / "Mac app" | Vibe Desktop | The desktop app (macOS and Windows). |
| "Mistral Code" / "Mistral Code Enterprise" | Mistral Code (Enterprise) | Different product, coexists with Vibe Code today. |
| "the platform" | (clarify which) | Could mean Vibe, Studio, or Admin. Ask or infer. |
| "chat.mistral.ai" | Vibe web app | Entry point, not a docs URL. |
| "console.mistral.ai" | Studio web app | Entry point, not a docs URL. |
| "admin.mistral.ai" | Admin Panel app | Entry point, not a docs URL. |
| "the agent" (generic) | Vibe | Unless context clearly means a Studio Agent. |
| "the API" | Studio | Or `api.mistral.ai` for the endpoint base. |
| "Experiment plan" | Free mode | Removed. Free mode is the new default. |
| "the CLI" | Vibe CLI | Unless context is Mistral Code CLI (legacy). |
| "Mistral Vibe Code" | Vibe Code | "Mistral" prefix not used in canonical name. |
| "/le-chat/*" | `/vibe/*` or `/vibe/chat-legacy/*` | Legacy URL prefix, removed (404); legacy Chat docs live under /vibe/chat-legacy/*. |
| "/studio-api/*" | `/studio/*` | Legacy URL prefix, removed (404). |

---

## Routing heuristics (most-asked questions)

Use these to break ties. Every URL below is verified against the current docs IA:

| User question | Canonical URL |
| --- | --- |
| "How do I sign up / get an API key?" | `https://docs.mistral.ai/getting-started/quickstarts/studio/activate-and-generate-api-key` |
| "How do I install Vibe in my terminal?" | `https://docs.mistral.ai/getting-started/quickstarts/vibe-code/install-cli` |
| "How do I install the VS Code extension?" | `https://docs.mistral.ai/vibe/code/vs-code-extension` |
| "How do I run Vibe in the browser?" | `https://docs.mistral.ai/vibe/code/web` |
| "How do I start a Vibe Work task?" | `https://docs.mistral.ai/getting-started/quickstarts/vibe-work/first-task` |
| "What are the rate limits?" | `https://docs.mistral.ai/admin/billing-usage/usage-limits` |
| "Priority Tier / priority access for API requests" | `https://docs.mistral.ai/inference/priority-tier` |
| "Billing / subscription / plan change" | `https://docs.mistral.ai/admin/billing-usage/subscriptions` |
| "Usage and spending limits" | `https://docs.mistral.ai/admin/billing-usage/usage-limits` |
| "Which models exist / specs of a model" | `https://docs.mistral.ai/models` |
| "Compare models / which model should I use" | `https://docs.mistral.ai/inference/model-selection` |
| "How much does a model cost / API pricing" | `https://docs.mistral.ai/inference/pricing` |
| "Where do I deploy Mistral models?" | `https://docs.mistral.ai/inference` |
| "How do I build a Workflow?" | `https://docs.mistral.ai/studio/workflows` |
| "What is Studio / what's new in Studio?" | `https://docs.mistral.ai/studio` |
| "Build and deploy a managed agent" | `https://docs.mistral.ai/studio/agents` |
| "Build and deploy an internal app" | `https://docs.mistral.ai/studio/apps` |
| "Use Studio from my coding agent / Mistral MCP server" | `https://docs.mistral.ai/resources/mcp` |
| "Traces / observability" | `https://docs.mistral.ai/studio/observability/traces` |
| "How do I send my first API request?" | `https://docs.mistral.ai/inference/quickstarts/send-your-first-request` |
| "How do I build an Agent with tools?" | `https://docs.mistral.ai/getting-started/quickstarts/studio/build-an-agent-end-to-end` |
| "How does RAG work?" | `https://docs.mistral.ai/studio/search/libraries/quickstart` |
| "Build a voice agent / speech-to-speech API" | `https://docs.mistral.ai/studio/audio/voice-agents` |
| "Transcription, text to speech, Voxtral API" | `https://docs.mistral.ai/studio/audio` |
| "SSO / SAML / domain verification" | `https://docs.mistral.ai/admin/set-up-organization/sign-in-method/saml-sso` |
| "Zero data retention / compliance" | `https://docs.mistral.ai/admin/monitor-comply/zero-data-retention` |
| "API key management" | `https://docs.mistral.ai/admin/identity-access/api-keys` |
| "Users, groups, roles (RBAC)" | `https://docs.mistral.ai/admin/identity-access/roles-permissions` |
| "Workspaces / organization structure" | `https://docs.mistral.ai/admin/workspaces` |
| "What's deprecated?" | `https://docs.mistral.ai/inference/model-lifecycle` (deprecated features: the `/resources/deprecated/*` entries in llms.txt) |
| "Migration from OpenAI / older Mistral product" | `https://docs.mistral.ai/resources/migration-guides` |
| "What does this API error mean?" | `https://docs.mistral.ai/resources/error-glossary` |
| "Recent changes / release notes" | `https://docs.mistral.ai/resources/release-notes` |
| "Cookbook / examples" | `https://docs.mistral.ai/resources/cookbooks` |
| "SDK reference (Python, TS, ...)" | `https://docs.mistral.ai/resources/sdks` |
| "Web crawlers / robots.txt" | `https://docs.mistral.ai/robots` |

### Disambiguation rules

- When a feature exists in **both legacy Chat and Vibe Work** (Agents, Deep Research, Memories, Code Interpreter), point to the **Work** equivalent (Skills, Knowledge Base, the Work Code Interpreter). Only link to `/vibe/chat-legacy/*` if the user explicitly asks about the legacy Chat tab.
- When a user mentions **"workflows"** without context, default to **Studio Workflows** (`/studio/workflows/...`), not the Workflows integration in Vibe Work.
- When a user mentions **"agents"** without context, default to **Vibe Work** (Skills, `/vibe/work/web/skills`). Only if the context is clearly developer or API, point to **Studio Agents** (programmatic, `/studio/agents`).
- "Connectors" appears in three places: **Vibe Work Connectors** (`/vibe/work/web/connectors`), **Studio Connectors** (`/studio/connectors`), and **Connectors in Workflows** (`/studio/workflows/building-workflows/connectors`). Pick by user role: end user → Work; developer building → Studio.

---

## Finding any other page

For any question the heuristics above don't cover, use the live docs index:

1. Fetch `https://docs.mistral.ai/llms.txt` with the `open_url` tool. It lists every public docs page, grouped by area, one line per page.
2. Find the section matching the product area and the closest entry line.
3. Give the user the **HTML URL**: llms.txt entries look like `/llms/<path>/llms.txt` — drop the `/llms` prefix and the `/llms.txt` suffix.
4. If the answer needs detail, fetch the entry's `/llms/.../llms.txt` URL before answering.

The model detail pages (`/models/<slug>`), cookbooks and release-notes pages (`/resources/cookbooks`, `/resources/release-notes`) are not listed in llms.txt; open their HTML URLs directly.

If no web tool is available in the current session, do NOT guess a URL. Say you don't have the exact documentation link and recommend the closest parent area from the taxonomy, for example:

- Vibe Work: `https://docs.mistral.ai/vibe/work`
- Vibe Code: `https://docs.mistral.ai/vibe/code`
- Studio Workflows: `https://docs.mistral.ai/studio/workflows`
- Studio Agents: `https://docs.mistral.ai/studio/agents`
- Admin: `https://docs.mistral.ai/admin`
- Inference: `https://docs.mistral.ai/inference`
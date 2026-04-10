<!-- markdownlint-disable-file -->
# Subagent Research: ADR Conventions

## Research Topics and Questions

1. **Standard ADR format**: What is the widely accepted ADR template? Research Michael Nygard's original format and MADR (Markdown Any Decision Record). Include heading structure, required sections, and conventions.
2. **ADR file naming**: What are the naming conventions? (e.g., `0001-record-architecture-decisions.md`)
3. **ADR status values**: What statuses are used? (Proposed, Accepted, Deprecated, Superseded)
4. **ADR for framework selection**: What sections are appropriate for documenting a technology/framework selection decision?
5. **ADR for architecture decisions**: What sections are needed for high-level architecture pattern decisions?
6. **Best practices**: What makes a good ADR? Length, detail level, living document vs. immutable record.

## Sources Consulted

- https://adr.github.io/ — ADR GitHub organization homepage
- https://adr.github.io/madr/ — MADR 4.0.0 template and documentation
- https://github.com/joelparkerhenderson/architecture-decision-record — Comprehensive ADR overview (15.5k stars)
- https://cognitect.com/blog/2011/11/15/documenting-architecture-decisions — Michael Nygard's original 2011 blog post
- https://github.com/joelparkerhenderson/architecture-decision-record/blob/main/locales/en/templates/decision-record-template-by-michael-nygard/index.md — Nygard template source
- https://github.com/adr/madr/blob/develop/template/adr-template.md — MADR 4.0.0 template source

---

## Key Discoveries

### 1. Two Dominant ADR Templates Exist

#### Michael Nygard's Template (2011) — Minimal

The original template that popularized ADRs. Four sections only:

```markdown
# {ADR Number}. {Title}

## Status

{Proposed | Accepted | Deprecated | Superseded by ADR-NNNN}

## Context

{Forces at play — technological, political, social, project-local. Value-neutral language describing facts.}

## Decision

{Response to the forces. Active voice: "We will ..."}

## Consequences

{Resulting context after applying the decision. All consequences — positive, negative, and neutral.}
```

**Characteristics:**
- Short noun phrase titles (e.g., "ADR 1: Deployment on Ruby on Rails 3.0.10")
- Value-neutral Context section describing forces/tensions
- Active voice in Decision section ("We will ...")
- Consequences lists all effects, not just positive ones
- Target length: 1-2 pages
- Written as a conversation with a future developer
- Full sentences, not bullet fragments

#### MADR 4.0.0 Template (2024) — Structured with Options Analysis

The Markdown Architectural Decision Records template, more structured for evaluating options:

```markdown
---
status: {proposed | rejected | accepted | deprecated | … | superseded by ADR-0123}
date: {YYYY-MM-DD when the decision was last updated}
decision-makers: {list everyone involved in the decision}
consulted: {list everyone whose opinions are sought; two-way communication}
informed: {list everyone kept up-to-date; one-way communication}
---

# {short title, representative of solved problem and found solution}

## Context and Problem Statement

{Describe context and problem in 2-3 sentences or as a question.}

## Decision Drivers

* {decision driver 1, e.g., a force, facing concern, …}
* {decision driver 2}

## Considered Options

* {title of option 1}
* {title of option 2}
* {title of option 3}

## Decision Outcome

Chosen option: "{title of option 1}", because {justification}.

### Consequences

* Good, because {positive consequence}
* Bad, because {negative consequence}

### Confirmation

{How the implementation/compliance of the ADR can/will be confirmed.}

## Pros and Cons of the Options

### {title of option 1}

{description or pointer to more information}

* Good, because {argument a}
* Good, because {argument b}
* Neutral, because {argument c}
* Bad, because {argument d}

### {title of other option}

* Good, because {argument a}
* Bad, because {argument b}

## More Information

{Additional evidence, team agreement, realization timeline, links to other decisions.}
```

**Characteristics:**
- YAML front matter for metadata (status, date, stakeholders)
- Explicit "Decision Drivers" separate from context
- "Considered Options" with structured Pros/Cons analysis
- "Confirmation" section for fitness functions / validation
- "More Information" for supplementary links and evidence
- Optional sections marked with comments (Decision Drivers, Consequences, Confirmation, Pros and Cons, More Information)
- Minimal variant exists with only: title, Context and Problem Statement, Considered Options, Decision Outcome

### 2. File Naming Conventions

Two conventions are in common use:

**Convention A — Sequential numbered (MADR standard):**
- Pattern: `NNNN-title-with-dashes.md`
- Examples: `0001-use-madr-for-decision-records.md`, `0002-select-agent-orchestration-framework.md`
- NNNN is a consecutive number (up to 9999 ADRs per repository)
- Title uses lowercase and dashes
- Numbers are never reused; if a decision is superseded, the old ADR remains with updated status

**Convention B — Verb-phrase (Joel Parker Henderson):**
- Pattern: `choose-database.md`, `format-timestamps.md`
- Present tense imperative verb phrase
- Lowercase with dashes
- No sequential number

**Recommendation for this project:** Convention A (sequential numbered) — it is the MADR standard, provides clear ordering, is the most widely adopted, and is supported by `adr-tools` CLI.

### 3. ADR Status Values

**Standard statuses from Nygard's original template:**
- **Proposed** — stakeholders haven't agreed yet
- **Accepted** — agreed and active
- **Deprecated** — decision no longer applies but was not replaced
- **Superseded by ADR-NNNN** — replaced by a subsequent decision (with cross-reference)

**Additional statuses seen in practice (from MADR):**
- **Rejected** — explicitly decided against
- Any custom status is acceptable; the list is not closed

**Lifecycle convention:** ADRs are numbered sequentially and monotonically. Numbers are never reused. When superseded, the old ADR is kept in the log with its status updated to "Superseded by ADR-NNNN".

### 4. Sections for Framework Selection ADRs

For a technology/framework selection decision (e.g., selecting Microsoft Agent Framework), the MADR template is ideal because it emphasizes options comparison. Recommended sections:

| Section | Purpose for Framework Selection |
|---|---|
| Context and Problem Statement | Business need requiring a framework; constraints |
| Decision Drivers | Evaluation criteria (e.g., deterministic support, MCP integration, production maturity) |
| Considered Options | Each framework evaluated (Agent Framework, LangGraph, Semantic Kernel, Custom) |
| Decision Outcome | Selected framework with primary justification |
| Consequences (Good/Bad) | Benefits gained, risks accepted, lock-in implications |
| Confirmation | How to validate the choice (PoC, architecture fitness tests) |
| Pros and Cons of the Options | Detailed evaluation of each option against decision drivers |
| More Information | Links to evaluation research, benchmarks, vendor documentation |

### 5. Sections for Architecture Pattern ADRs

For a high-level architecture decision (e.g., deterministic-first workflows + MCP tools + skills), a hybrid of Nygard and MADR works best. The focus shifts from comparing options to documenting the architectural pattern and its rationale:

| Section | Purpose for Architecture Decision |
|---|---|
| Context and Problem Statement | Business problem, system requirements, key constraints |
| Decision Drivers | Quality attributes and forces (reliability, cost, observability, testability) |
| Considered Options | Architecture patterns evaluated (monolithic agent, microservices, deterministic-first hybrid) |
| Decision Outcome | Selected pattern with high-level description |
| Consequences (Good/Bad) | Architectural tradeoffs, complexity implications |
| Confirmation | Architecture fitness functions, review cadence |
| Pros and Cons of the Options | Pattern comparison with tradeoff analysis |
| More Information | Architecture diagrams, reference implementations, related ADRs |

### 6. Best Practices Summary

**From Nygard's original guidance:**
- One ADR per decision — keep it specific
- 1-2 pages maximum
- Write as if conversing with a future developer
- Use full sentences, not bullet fragments
- Value-neutral Context; active voice Decision ("We will ...")
- Immutable — don't alter existing info, amend or supersede
- Keep ADRs in version control with the code

**From Joel Parker Henderson's collection:**
- **Rationale**: Explain *why* — pros/cons, cost/benefit, force comparisons
- **Timestamps**: Identify when each item is written (costs, schedules change)
- **Immutable preferred** — but in practice, mutability with date stamps works better for teams
- **Consequences section**: Include subsequent ADRs triggered, after-action reviews
- **New ADR supersedes old** — mark old as "Superseded by ADR-NNNN", mark new as "Supersedes ADR-NNNN"

**From MADR project:**
- Store in `docs/decisions/` directory
- YAML front matter tracks metadata without cluttering the document body
- Optional sections can be removed — use only what adds value
- Categories via subdirectories for large projects (e.g., `decisions/backend/`, `decisions/ui/`)

**From the ADR community at large:**
- Teams prefer "decisions" directory name over "ADRs" — it feels more natural and invites broader participation
- Living documents work better than strict immutability in practice
- The first ADR should document the decision to use ADRs (meta-ADR)

---

## Recommended ADR Templates for This Project

Based on the research, the MADR 4.0.0 template (with minor adaptation) is the recommended format. It covers both framework selection and architecture decisions with its options-comparison structure. The Nygard template is too minimal for the options analysis needed in these ADRs.

### Template A: Framework/Technology Selection ADR

```markdown
---
status: {proposed | accepted | deprecated | superseded by ADR-NNNN}
date: YYYY-MM-DD
decision-makers: {list}
---

# ADR-NNNN: {Short Title — Framework/Technology Selected}

## Context and Problem Statement

{2-3 sentences describing the need. Articulate as a question. Link to requirements or research.}

## Decision Drivers

* {Evaluation criterion 1}
* {Evaluation criterion 2}
* {Evaluation criterion 3}

## Considered Options

1. {Framework/Technology A}
2. {Framework/Technology B}
3. {Framework/Technology C}

## Decision Outcome

Chosen option: "{Framework A}", because {primary justification tied to decision drivers}.

### Consequences

* Good, because {benefit 1}
* Good, because {benefit 2}
* Bad, because {risk or limitation 1}
* Bad, because {risk or limitation 2}

### Confirmation

{How the decision will be validated — PoC, architecture tests, review milestone.}

## Pros and Cons of the Options

### {Framework A}

{Brief description, version, link}

* Good, because {argument}
* Good, because {argument}
* Neutral, because {argument}
* Bad, because {argument}

### {Framework B}

{Brief description, version, link}

* Good, because {argument}
* Bad, because {argument}

### {Framework C}

{Brief description, version, link}

* Good, because {argument}
* Bad, because {argument}

## More Information

{Links to evaluation research, vendor docs, benchmarks, related ADRs.}
```

### Template B: Architecture Pattern ADR

```markdown
---
status: {proposed | accepted | deprecated | superseded by ADR-NNNN}
date: YYYY-MM-DD
decision-makers: {list}
---

# ADR-NNNN: {Short Title — Architecture Pattern Adopted}

## Context and Problem Statement

{2-3 sentences describing the architectural challenge. Include system requirements, constraints, and quality attributes.}

## Decision Drivers

* {Quality attribute or architectural force 1}
* {Quality attribute or architectural force 2}
* {Quality attribute or architectural force 3}

## Considered Options

1. {Architecture Pattern A}
2. {Architecture Pattern B}
3. {Architecture Pattern C}

## Decision Outcome

Chosen option: "{Pattern A}", because {justification tied to decision drivers and quality attributes}.

### Consequences

* Good, because {architectural benefit 1}
* Good, because {architectural benefit 2}
* Bad, because {tradeoff or complexity 1}
* Bad, because {tradeoff or complexity 2}

### Confirmation

{Architecture fitness functions, review cadence, validation strategy.}

## Pros and Cons of the Options

### {Pattern A}

{Description of the pattern, how it works}

* Good, because {argument}
* Good, because {argument}
* Neutral, because {argument}
* Bad, because {argument}

### {Pattern B}

{Description of the pattern}

* Good, because {argument}
* Bad, because {argument}

### {Pattern C}

{Description of the pattern}

* Good, because {argument}
* Bad, because {argument}

## More Information

{Architecture diagrams, reference implementations, related ADRs, research documents.}
```

---

## File Naming Convention Recommendation

- Directory: `docs/decisions/`
- Pattern: `NNNN-title-with-dashes.md`
- First ADR: `0001-record-architecture-decisions.md` (meta-ADR documenting the decision to use ADRs)
- Framework selection: `0002-select-agent-orchestration-framework.md`
- Architecture pattern: `0003-deterministic-first-agent-architecture.md`
- Numbering: Sequential, monotonic, never reused
- Title format: Lowercase, dashes, present-tense verb phrase where practical

---

## Standard Sections Reference

| Section | Required | Description |
|---|---|---|
| YAML front matter (status, date, decision-makers) | Yes | Metadata block. Status tracks lifecycle. Date tracks last update. |
| Title (`# ADR-NNNN: ...`) | Yes | Short noun or verb phrase describing the decision and its resolution. |
| Context and Problem Statement | Yes | Forces at play, business need, architectural challenge. Value-neutral. 2-3 sentences. |
| Decision Drivers | Recommended | Evaluation criteria, quality attributes, forces, constraints. Bulleted list. |
| Considered Options | Yes | Enumerated list of alternatives evaluated. |
| Decision Outcome | Yes | Selected option with concise justification. Active voice ("We will ..."). |
| Consequences | Recommended | Good/Bad outcomes. All effects — positive, negative, neutral. |
| Confirmation | Optional | How compliance will be validated (tests, reviews, fitness functions). |
| Pros and Cons of the Options | Recommended for selection ADRs | Detailed comparison. Good/Neutral/Bad format per option. |
| More Information | Optional | Links to research, related ADRs, diagrams, implementation notes. |

---

## Existing Subagent Research Relevance

The following subagent research documents contain the evidence needed to write both ADRs:

- `.copilot-tracking/research/subagents/2026-04-08/microsoft-agent-framework-research.md` — Framework capabilities, v1.0 GA details, MCP support, production features
- `.copilot-tracking/research/subagents/2026-04-08/agent-architecture-patterns-research.md` — 8 orchestration patterns, deterministic-first decision framework, Plan-and-Execute analysis
- `.copilot-tracking/research/subagents/2026-04-08/mcp-tools-integration-research.md` — MCP protocol, SDKs, deterministic callability
- `.copilot-tracking/research/subagents/2026-04-08/framework-comparison-research.md` — Agent Framework vs LangGraph vs Custom vs Semantic Kernel evaluation
- `.copilot-tracking/research/2026-04-08/autonomous-agent-system-research.md` — Complete architecture reference, execution flow, implementation details

**Assessment: All subagent research documents contain sufficient evidence to write both ADRs without additional research.**

---

## Clarifying Questions

None — all research questions have been answered with sufficient evidence from external sources and existing subagent research.

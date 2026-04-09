---
title: "Record architecture decisions"
description: "Adopt MADR format for documenting architecture decisions"
status: accepted
date: 2026-04-08
decision-makers: team
ms.topic: concept
---

## Context and Problem Statement

We are building an autonomous agent system as a greenfield project. Architecture and technology decisions will shape the system's evolution. We need a consistent, structured format to record these decisions for future reference, enable informed revisitation, and onboard new team members.

## Decision Drivers

* Structured options comparison for technology evaluations
* Version-controlled alongside application code
* Machine-readable metadata for tooling and automation
* Industry adoption and community familiarity
* Minimal overhead per decision record

## Considered Options

* MADR 4.0.0 (Markdown Any Decision Record)
* Nygard minimal template
* No formal decision records

## Decision Outcome

Chosen option: "MADR 4.0.0", because it provides structured options analysis with YAML metadata, enabling both human readability and machine processing. The template includes explicit sections for decision drivers, considered options with pros and cons, and confirmation criteria.

### Consequences

* Good, because every decision follows a consistent, reviewable structure
* Good, because YAML frontmatter enables automated status tracking and tooling integration
* Good, because the pros/cons structure forces explicit evaluation of alternatives
* Good, because MADR is the most widely adopted ADR template with active community maintenance
* Bad, because each decision requires more writing effort than a minimal format
* Bad, because new contributors must learn the MADR section structure
* Neutral, because MADR's optional sections (Decision Drivers, Confirmation) can be omitted when they add no value

### Confirmation

All subsequent ADRs in this project follow the MADR 4.0.0 structure. Periodic review of ADR utility during retrospectives.

## Pros and Cons of the Options

### MADR 4.0.0

MADR (Markdown Any Decision Record) version 4.0.0 provides a structured template with YAML frontmatter, decision drivers, options analysis, and confirmation sections.

* Good, because YAML frontmatter tracks status, date, and stakeholders without cluttering the document body
* Good, because dedicated "Considered Options" and "Pros and Cons" sections enforce explicit alternatives evaluation
* Good, because the template is actively maintained by the ADR community (adr.github.io/madr)
* Good, because optional sections can be removed to reduce overhead for simpler decisions
* Neutral, because the template is longer than minimal formats, requiring more writing per decision
* Bad, because the full template may feel heavyweight for small, uncontroversial decisions

### Nygard minimal template

Michael Nygard's original ADR template (2011) uses four sections: Status, Context, Decision, and Consequences.

* Good, because the minimal structure is quick to write and easy to learn
* Good, because the format is widely recognized as the original ADR template
* Bad, because no structured options comparison section exists
* Bad, because no YAML frontmatter for machine-readable metadata
* Bad, because evaluating alternatives requires ad-hoc formatting within the Context or Consequences sections

### No formal decision records

Rely on informal communication (Slack, meetings, comments) to capture and share architecture decisions.

* Good, because zero overhead per decision
* Bad, because decisions are lost as team members change and memory fades
* Bad, because no structured way to revisit or challenge past decisions
* Bad, because onboarding new team members requires verbal knowledge transfer

## More Information

* MADR 4.0.0 template and documentation: [https://adr.github.io/madr/](https://adr.github.io/madr/)
* Michael Nygard's original ADR blog post: [https://cognitect.com/blog/2011/11/15/documenting-architecture-decisions](https://cognitect.com/blog/2011/11/15/documenting-architecture-decisions)
* ADR community resources: [https://adr.github.io/](https://adr.github.io/)
* File naming convention: `NNNN-title-with-dashes.md` in `docs/decisions/`, sequential numbering, never reused.

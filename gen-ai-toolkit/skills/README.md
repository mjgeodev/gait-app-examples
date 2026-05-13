# Skills

This is inspired by [Claude Skills](https://docs.claude.com/en/docs/agents-and-tools/agent-skills/overview).

## Overview

Skills are modular agent instruction sets that define behavior, guidelines, and context for LLM agents. Each skill is a self-contained folder with configuration and instructions that can be loaded into agent instances.

## Structure

- A skill is a folder with a file named `SKILL.md`.
- The content of `SKILL.md` is divided into two sections:
    - **YAML front matter** (delimited by `---`) with:
        - `name`: Name of the skill (used for identification)
        - `description`: Human-readable description of the skill's purpose
    - **Markdown instructions**: The actual skill content that gets passed to the agent

## Key Features

- **Mustache Templates**: Markdown instructions can use [Mustache](https://mustache.github.io/) syntax for dynamic content and variable substitution
- **Automatic Datetime**: `Skill.render()` and `Skill.render2()` automatically inject a `datetime` context variable (UTC date and time). Include `{{{datetime}}}` in the body to render it. Callers should not build datetime strings manually.
- **Agent Integration**: Skills are loaded via agent instantiation, typically by folder name
- **Reusable Instructions**: Define consistent behavior across agent instances without code duplication
- **Modular Design**: Each skill folder can contain related assets or configuration files

## Naming Conventions

- The skill folder name should be descriptive and typically corresponds to the agent's role or purpose (e.g., `ChatAgent`, `FELLLM0`, `ChatRouter`)
- Use PascalCase or descriptive names that reflect the skill's function

## Available Skills

| Skill | Description |
|-------|-------------|
| **ChatAgent** | Conversational response agent with content-policy constraints (no politics/religion, legal caution). |
| **ChatRouter** | Semantic router that classifies user utterances into routes and emits JSON. Supports follow-on questions. |
| **FELLLM0** | Classifies a query as single-layer (FEL1) or dual-layer with spatial relation (FEL2) and emits a FEL0 JSON. |
| **FELLLM1** | Translates a single-layer query into a FEL1 JSON with layer name and optional SQL WHERE clause. |
| **FELLLM2** | Translates a dual-layer spatial query into a FEL2 JSON with layers, WHERE clauses, spatial relation, and optional distance/unit. |
| **SummaryStatisticJSON** | Extracts summary statistics parameters (layer, field statistics, WHERE clause, grouping fields) from a query into a SummaryStatistic JSON. |
| **SummarizeWithinJSON** | Extracts spatial aggregation parameters (polygon boundary layer, summary layer, WHERE clauses, field statistics) from a query into a SummarizeWithin JSON. |

## Example Skill Structure

```
skills/
└── ChatAgent/
    ├── SKILL.md          # Skill definition with instructions
    └── [optional files]  # Additional resources or config
```

## Best Practices

1. **Clear Role**: Lead with a concise role statement that anchors the agent's behavior
2. **Focused Scope**: Each skill should have a single, well-defined responsibility
3. **No Redundancy**: State each rule once — repeated instructions dilute signal
4. **Positive Framing**: Tell the model what to do, not just what to avoid
5. **Include Examples**: An input/output example anchors the expected format better than verbose rules
6. **Consistent Format**: Use the YAML front matter consistently across all skills
7. **Datetime**: Include `{{{datetime}}}` at the end of the body for UTC date/time context
8. **Field Names**: When referencing layer/field definitions, instruct the model to use exact names — not aliases

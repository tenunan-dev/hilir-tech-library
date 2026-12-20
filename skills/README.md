# Skills

Agent skills in the shared agentskills format (`SKILL.md` with `name` + `description`
frontmatter). **The canonical home is `tenunan-dev/hilir-skills`** (see that repo's
README): the copy here is a synced mirror, not a fork.

- `skills/hilir-techlib/SKILL.md` — mirror of `hilir-skills/skills/hilir-techlib/SKILL.md`.
- `.claude/skills/hilir-techlib` and `.github/skills/hilir-techlib` — relative symlinks to the
  mirror directory, so Claude Code and GitHub Copilot discover it without duplicating
  content inside this repo.

To update the skill: change it in `hilir-skills`, then re-sync here and to
`~/.agents/skills/hilir-techlib/`. Do not edit the mirror in place. The repository stays
assistant-neutral: a skill step that works in only one tool is a documentation bug (see
AGENTS.md).

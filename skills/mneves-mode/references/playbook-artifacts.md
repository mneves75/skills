# Playbook: specialized artifacts and learning

Use the dedicated skill when it is installed. Otherwise follow the fallback's boundary, and
report `BLOCKED` when its tools are missing.

- **Markdown to HTML, DOCX or PDF:** `mneves-render`. Fallback: a small project-local export
  with document tools already installed. Reject raw active HTML, and inspect the rendered output.
- **Product launch film:** `mneves-motion-film`. Fallback: take every on-screen claim verbatim
  from product copy, check that the media tools exist before rendering, and check the duration,
  codecs and audio sync.
- **YouTube video:** `mneves-youtube-decision-system`. Fallback: check real videos on the topic
  before choosing it, and script only what the title promises.
- **Learn a codebase:** `mneves-teach-back-srs`, or `teach` for one explanation. Fallback:
  check the user's explanation against the source, with file and line citations. Say that spaced
  repetition needs the skill.
- **Technical prose:** `technical-writing`.

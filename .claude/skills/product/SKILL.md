---
name: product
description: Product or app promo video - phone mock-ups, screen recordings, feature checklists, glass stats, logo reveal and branded outro, with the user's logo, colours and footage. Voice-over or music only. E.g. "/product 30 second reel for my fitness app", "/product launch video for my SaaS, 16:9".
---

Run the `/video` workflow (read `.claude/skills/video/SKILL.md`) with `--style product`. Default 9:16, 20-45 seconds.
Ask the user for: logo file, brand colour, 2-4 app screenshots or a screen recording, the one-line promise, the call to
action and URL (only ask for what you can't find in their files). Put them in `projects/<slug>/brand/` and `media/`, and set
`"brand"` in `project.json`. Only claim features and numbers the user confirms; label demo numbers. Read
`styles/product/guide.md` first.

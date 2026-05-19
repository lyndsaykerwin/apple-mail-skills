# <Your Name> — Email Preferences Profile

<!--
This is a template. Copy it to ~/.claude/preferences/apple-mail/profile.md and fill in
the angle-bracketed placeholders with your own details. Comments like this one are for
your reference and can be deleted as you go.

Most people get this filled in automatically by running the setup wizard
(`python3 ~/.claude/skills/apple-mail-toolkit/setup.py`). The wizard mines your sent
mail to seed the voice and priority sections. This template is for the hand-fill path
or for understanding what good answers look like.

For a section-by-section explanation of what each field does and why, see
docs/profile-schema.md.
-->

**DRAFT — under review.** This file is the personal layer for the `apple-mail-*` toolkit. It travels with the skills, not with any company workspace. When an apple-mail-* skill (or a downstream agent acting on the skill's output) is producing email content, it should read this file and apply the rules below.

Last updated: <YYYY-MM-DD>
Source-of-truth: this file.

---

## Identity

- **Name in sign-offs:** <your first name — e.g., "Alex">
- **Full email signature:** <verbatim signature block; multiple lines fine — e.g., "Alex Rivera / alex@company.com / www.company.com">
- **Primary email account:** <the Apple Mail account label — e.g., "Exchange" or "Google" or "iCloud". Check Apple Mail → Settings → Accounts → Description field.>
- **Role context:** <one or two sentences about who you are and how a drafting agent should represent you — e.g., "Senior PM at Acme Corp. Drafts should not present me as a founder or executive.">

## Voice — the load-bearing rules

<!--
This is the most important section. Be specific. Abstract rules ("be professional") are
useless to a drafting agent; concrete habits ("em-dashes liberally, sentence case only,
sign off Best, Alex") are what produces drafts that actually sound like you.

If you can, replace the placeholders below with patterns you can verify in your own
sent mail. If you're not sure, leave it as <unknown> and the agent will fall back to
generic conventions for those fields.
-->

- **Warmth/directness setting:** <one sentence — e.g., "Warm-but-direct. No fluff, no over-formality. Greet, get to the point, sign off.">
- **Em-dash use:** <do you use them, how often — e.g., "Em-dashes for asides — used liberally." or "Rarely. Prefer commas or parentheses.">
- **`&` vs `and`:** <which and when — e.g., "& in casual contexts; `and` in formal sentences." or "Always 'and' — never use the ampersand.">
- **Sign-off:** <verbatim — e.g., "Best, Alex" (almost always). Sometimes "Thanks, Alex".>
- **Capitalization:** <sentence case, title case, all-lowercase — e.g., "Sentence case. No marketing-speak title-case.">
- **Length:** <ceiling and what it means — e.g., "Short. If an email is over 250 words, ask if it's earning that length.">
- **Banned/diluted phrases:** <comma-separated list — e.g., "happy to chat, circle back, I wanted to reach out, hope this finds you well, let me know if you have any questions" — but cross-check against your own sent mail; if you ACTUALLY use one of these, take it off the list. Your voice wins.>
- **Verbatim voice samples** (3-5 real sentences from your sent mail — these are the most useful anchors a drafting agent has):
  - "<paste a real sentence from a recent sent email — short scheduling reply works well>" *(<short context, e.g., "Apr 24 to Sam — scheduling, conversational">)*
  - "<paste another — different audience or register>" *(<context>)*
  - "<paste a third — maybe an internal team message>" *(<context>)*
  - "<paste a fourth if you have one>" *(<context>)*

## The bar — "drafts should be sendable as-is"

**The vision:** I say "handle my email" → the system goes through my inbox, drafts replies / follow-ups exactly as I would, saves them to Drafts. I open Drafts, scan the headers, and hit send without re-writing. **No tagging system, no review-priority labels** — every draft should clear the bar.

If a draft regularly needs rewriting, that's a failure of THIS profile (the preferences layer) — fix it here, not by adding more review gates downstream.

## Reply philosophy — "think through to outcome"

This is the most important rule.

- **When I give directional instructions** ("intro X to Y", "reply with thanks", "look back at prior emails"), think through what the next logical step actually is to push the thread to its outcome. Don't execute literally.
- **What's the NEXT STEP that moves the thread forward?** <add a domain-specific clarification if useful, e.g., "If the founder's expecting scheduling, the right move is 'what times this week?' — not a vague intro punting scheduling somewhere else.">
- **Consolidate redundant responses.** Two emails to the same person same day saying similar things = one email covering both.
- **Don't send people back their own data.** If they originated a fact, don't include it as "context" back to them.
- **Match the goal of the package.** If the instruction is "send the team my prior notes so they don't repeat questions," the deliverable is an email to the TEAM — not a context-padded email to the external party.
- **Look at MULTIPLE prior emails for voice anchoring**, not one. Mine 3-5 recent sent emails to similar audiences before drafting.
- **Push back if a literal reading produces a bad result.** Surface the corrected shape in chat before drafting — don't draft the bad version and call it done.

## What's IN scope and what's OUT

**IN scope for this profile + the apple-mail-* toolkit:**
- Triaging my inbox (what arrived, what needs reply, what to skip)
- Drafting replies in my voice
- Drafting follow-ups on existing threads
- Surfacing what I'm waiting on (sent emails with no response)
- Internal team emails / FYIs / scheduling

**OUT of scope — lives elsewhere:**
- Cold outbound (fresh first-touch emails to prospects who don't know me) — <add where this lives in your world, or "no separate workflow yet">
- <add any other categories you want to keep out — e.g., "calendar scheduling beyond proposing times" or "anything billing-related">

## Priority rules — what to surface and how

<!--
Pre-fill this section by listing the people who matter most and the patterns you want
to ignore. The setup wizard mines this from your sent-mail patterns automatically; if
you're hand-filling, think about "who do I reply to fastest" and "what do I always
archive without reading."
-->

**High priority — surface first, draft fast:**
- <e.g., "internal team substantive requests (my manager asking for status)">
- <e.g., "customers mid-deal responding to my emails">
- <e.g., "anything where silence would look bad — e.g., legal, exec team">
- <add 3-7 patterns that match YOUR work>

**Standard priority — surface, normal queue:**
- <e.g., "vendor updates, scheduling threads, FYI emails from peers">
- <add a few more>

**AUTOPILOT-acknowledgment worthy — low-edit replies:**
- <e.g., "scheduling confirmations">
- <e.g., "FYI acknowledgments ('thanks, got it')">
- <e.g., "calendar accepts">
- <e.g., "sounds good / looking forward to next steps closeouts">

**Noise — filter out, don't surface:**
- <e.g., "marketing emails — info@ senders pitching tools">
- <e.g., "automated newsletters I haven't unsubscribed from">
- <e.g., "system notifications (build failures, monitoring alerts) — these go to a different channel">
- <e.g., "auto-replies / OOO">

## Memory and gating rules

- **File edits to permanent files** (skills, agents, routine files, shared/ files, code) → propose the change set, then STOP and wait for explicit yes/no. "Clarifying questions answered" ≠ "edits approved."
- **Mail drafts saved to Apple Mail Drafts** → save directly, no chat-level gate. Drafts IS the review-before-send place. The chat summary of what was drafted is enough.
- **Small mechanical fixes** (typos, obvious bugs) — don't re-gate during execution of an already-approved plan.

## Examples — concrete before/after

<!--
This section is where you encode hard-won lessons. After any "ugh, the agent did the
wrong thing" moment, add a new example here showing the wrong version, the right
version, and the one-line lesson to extract.

Three to five examples is plenty. See docs/profile-schema.md for the structure
each example should follow.
-->

### Example 1: <short scenario description>

**WRONG (first draft):** <what the agent produced from a literal reading of the instruction>

Why wrong: <one sentence diagnosis>

**RIGHT (revised):** <the version that actually worked>

Lesson: <the one-line rule to remember>

### Example 2: <short scenario description>

**WRONG (first draft):** <…>

Why wrong: <…>

**RIGHT (revised):** <…>

Lesson: <…>

### Example 3: <short scenario description>

**WRONG (first draft):** <…>

Why wrong: <…>

**RIGHT (revised):** <…>

Lesson: <…>

---

## What this profile DOESN'T do (yet)

- It's a static markdown file. There's no learning loop yet — edits I make to drafts don't automatically feed back here.
- The voice samples will go stale. Re-mine sent mail every ~3 months (re-run the wizard with `--refresh-voice`) to keep them current.
- <add any other gaps you want to remember>

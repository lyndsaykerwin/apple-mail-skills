# Profile Schema

Every section that lives in your profile file (`~/.claude/preferences/apple-mail/profile.md`), what it does, what "good" looks like when you fill it in, and why it exists.

The profile is plain markdown. Section headers (`##`) are what the toolkit parses into structured data. The body under each section is mostly free text — the drafting agent reads it the way a human would.

The setup wizard fills most of this in for you (mining your sent mail to seed voice and priority sections). You can also fill it in by hand using [examples/profile-template.md](../examples/profile-template.md) as a starting point.

---

## Identity

**What it does.** Tells every skill who it's acting as. Your name (for sign-offs), your signature (appended to drafts), which Apple Mail account to use, and any role context the drafting agent should keep in mind.

**Fields:**

- **Name in sign-offs** — the name that goes after "Best," at the bottom of drafts. Usually just your first name (e.g., `Lyndsay`).
- **Full email signature** — the block that appears under your name on every email. Multiple lines fine. Drafts will reproduce this verbatim.
- **Primary email account** — the label Apple Mail uses for the account you want the toolkit to act on. This is mirrored in your workspace config (`apple-mail-config.json` → `account_name`); having it in the profile too is a safety net.
- **Role context** — one or two sentences about what you do and how you should be presented. E.g., "Contractor to AscendX (software investment firm). Not an employee — the toolkit is her personal toolkit, not company property." This is what stops a drafting agent from describing you wrong when introducing you to someone new.

**Why this section exists.** Without identity, a drafting agent has to guess or ask. With identity, every draft can sign off correctly, append the right signature, and represent you accurately in introductions — no "I'm an AI assistant for Lyndsay" weirdness.

---

## Voice — the load-bearing rules

**What it does.** Tells the drafting agent how you actually write, so drafts sound like you instead of like a generic AI. This is the single most important section of the profile.

**Fields:**

- **Warmth/directness setting** — one sentence describing your default register. E.g., "Warm-but-direct. No fluff, no over-formality. Greet, get to the point, sign off."
- **Em-dash use** — do you use them, and how often? E.g., "Em-dashes for asides — used liberally. Reads like spoken cadence."
- **"&" vs "and"** — which do you use and when? E.g., "& over and in casual contexts; and in formal sentences."
- **Sign-off** — the exact phrase you end emails with. E.g., `"Best, Lyndsay" (almost always). Sometimes "Thanks, Lyndsay".`
- **Capitalization style** — sentence case, title case, all-lowercase? E.g., "Sentence case. No marketing-speak title-case."
- **Length ceiling** — at what word count should a draft trigger a "is this earning its length?" check? E.g., "Short. If an email is over 250 words, ask if it's earning that length."
- **Banned/diluted phrases** — the list of LLM filler phrases that should never appear in a draft. The wizard cross-checks a baked-in list against your actual sent mail (phrases you legitimately use get pulled off the ban list). Examples: "happy to chat," "circle back," "I wanted to reach out," "hope this finds you well."
- **Verbatim voice samples** — three to five real sentences from your sent mail. These are concrete anchors the drafting agent can pattern-match against — much more useful than abstract rules. The wizard mines these; you should refresh them every few months as your voice drifts.

**Why this section exists.** "Sound like the user" is the ENTIRE difference between a useful drafting assistant and an annoying one. Abstract rules ("be warm but direct") are not enough — drafting agents will produce technically-warm-and-direct output that still reads as AI. Concrete sample sentences, a banned-phrases list mined from real evidence, and explicit punctuation/capitalization habits give the agent enough specificity to actually mimic you.

This section is "load-bearing" in the structural sense: take it away, and the drafts collapse into generic output.

---

## The bar — "drafts should be sendable as-is"

**What it does.** Sets the quality standard the drafting agent should hold itself to. Every draft should clear the bar of "Lyndsay opens it, scans it, hits send without editing."

**Body.** A few sentences stating the bar, plus the corollary: if drafts regularly need rewriting, the fix is in THIS profile (better voice rules, more samples, better priority context) — not in adding more review gates downstream.

**Why this section exists.** Without an explicit quality bar, drafting agents drift toward "produce something safe and editable." That's the wrong target. The right target is "produce something sendable." Stating the bar in the profile pushes drafts toward the higher target and tells the agent what to do when it's not sure (escalate to a question, don't draft something half-baked and call it done).

---

## Reply philosophy — "think through to outcome"

**What it does.** Gives the drafting agent the meta-rule for how to interpret your instructions. Without this, "intro X to Y" becomes a literal intro email; with this, the agent thinks one step further — what does this thread actually need to move forward? — and drafts THAT.

**Fields (suggested bullets):**

- **Don't execute literally — execute to outcome.** When the user gives directional instructions ("intro X to Y," "reply with thanks," "look back at prior emails"), think about the NEXT logical step that pushes the thread to its outcome.
- **What's the next step that moves the thread forward?** If a founder is expecting scheduling, propose times — don't punt scheduling somewhere else.
- **Consolidate redundant responses.** Two emails to the same person on the same day saying similar things should become one email covering both.
- **Don't send people back their own data.** If they originated a fact, don't quote it back to them as "context."
- **Match the goal of the package.** If the instruction is "send the team my prior notes so they don't repeat questions," the deliverable is an email to the TEAM — not a context-padded email to the external party.
- **Look at multiple prior emails for voice anchoring**, not one. Mine three to five recent sent emails to similar audiences before drafting.
- **Push back if a literal reading produces a bad result.** Surface the corrected shape in chat before drafting — don't draft the bad version and call it done.

**Why this section exists.** This is the rule that separates "AI that does what you said" from "AI that does what you meant." Most short user instructions in email are directional — they assume the agent will figure out the right shape from context. Without a reply philosophy, the agent takes the instruction literally and produces drafts that are technically correct but functionally useless. Encoding the philosophy in the profile means every drafting skill runs through this lens automatically.

---

## What's IN scope and what's OUT

**What it does.** Tells the agent what kinds of email work the toolkit is for, and what kinds it should refuse or punt to a different tool.

**Fields:**

- **IN scope** — typical bullets: triaging your inbox, drafting replies to existing threads, drafting follow-ups, surfacing what you're waiting on, internal team emails / FYIs / scheduling.
- **OUT of scope** — typical bullets: cold outbound (fresh first-touch emails to prospects). These have different voice, different goals, different success criteria; they belong in a separate workflow.

**Why this section exists.** Saves you from getting half-baked drafts for things the toolkit isn't designed to do well. If you ask for a cold outreach email and it's marked OUT of scope, the agent can flag that and point you at the right tool — instead of producing a generic cold email that sounds like you, in your voice, but breaks all the cold-outreach rules (because there's no cold-outreach profile to apply).

---

## Priority rules — what to surface and how

**What it does.** Tells the triage skill how to classify each incoming message: high priority (surface first, draft fast), standard (normal queue), autopilot-acknowledgment (low-edit replies like "thanks, got it"), or noise (filter out, don't surface).

**Fields:**

- **High priority — surface first, draft fast.** Specific people or patterns. E.g., "internal team substantive requests (Sam asking for status on a deal)," "founders mid-deal responding to her emails," "bankers reaching out with referrals," "anything where silence would look bad."
- **Standard priority — surface, normal queue.** E.g., "founder updates, NDA exchanges, scheduling threads," "new cold outbounds that responded."
- **Autopilot-acknowledgment worthy — low-edit replies.** E.g., "scheduling confirmations," "FYI acknowledgments ('thanks, got it')," "calendar accepts," "sounds good / looking forward to next steps closeouts."
- **Noise — filter out, don't surface.** E.g., "marketing emails — `info@` senders pitching tools," "automated newsletters," "system notifications," "calendar invite responses (already filtered by skill)," "auto-replies / OOO."

The wizard pre-fills the High/Noise lists from sent-mail patterns (people you reply to fastest, senders you've never replied to and who use `info@`/`noreply@` patterns). You review and edit.

**Why this section exists.** Without priority rules, triage is just a list. With priority rules, triage is "here are the three things that actually need you this morning, here are the eleven things you can ack with one click, here are the forty-seven things you can ignore." That's the difference between a useful morning routine and a fancier inbox.

**Reminder on the guardrail.** Priority labels are FOR YOU. They appear in your triage summary and nowhere else. They are stripped from any message before a drafting skill sees it, so a recipient never sees "[HIGH]" in a subject line or anywhere else in an outgoing email. This is enforced in code (the `strip_internal_fields` helper plus a unit test), not just by convention. See [architecture.md](architecture.md) for the details.

---

## Memory and gating rules

**What it does.** Tells the agent when to pause and ask for your explicit yes/no, and when to just do the thing without re-checking.

**Fields (suggested bullets):**

- **File edits to permanent files** (skills, agents, routine files, shared/ files, code) → propose the change set, then STOP and wait for explicit yes/no. "Clarifying questions answered" does not equal "edits approved."
- **Mail drafts saved to Apple Mail Drafts** → save directly, no chat-level gate. The Drafts folder IS the review-before-send place. A short chat summary of what was drafted is enough.
- **Small mechanical fixes** (typos, obvious bugs) — don't re-gate during execution of an already-approved plan.

**Why this section exists.** Different actions have different reversibility and different blast radii. Saving a draft is fully reversible (you just don't hit send). Editing a permanent file IS the action. The gating rules let the agent move fast on the safe stuff and pause on the destructive stuff, instead of treating every action with the same paranoid prompt-for-confirmation step.

---

## Examples — concrete before/after

**What it does.** Anchoring examples for "what good looks like." Each example pairs a "wrong" first draft (often a literal interpretation of an instruction) with a "right" revised version, plus a one-sentence lesson.

**Suggested structure for each example:**

1. **Scenario** (one sentence): what was the original instruction?
2. **WRONG (first draft):** the version that gets produced from a literal reading.
3. **Why wrong:** one sentence diagnosing the problem.
4. **RIGHT (revised):** the version that actually works.
5. **Lesson:** the one-line rule to extract.

Three to five examples is plenty. Cover the failure modes you've actually seen — wrong audience, punted scheduling, sending people back their own data, consolidation misses, length problems.

**Why this section exists.** Abstract rules are necessary but not sufficient. Concrete examples teach the drafting agent (and you, when you re-read the profile six months later) what the abstract rules actually MEAN in practice. They're also where you encode lessons learned from specific failure modes — "remember that time we sent Alex back his own financials? Don't do that again" — in a form the agent will read on every invocation.

---

## What this profile DOESN'T do (yet)

Optional final section — a place to honestly note what's missing. Examples: "no learning loop yet," "voice samples will go stale, need refresh every few months," "no cross-device sync." Helps you remember what to refresh and what's outside the toolkit's current capability.

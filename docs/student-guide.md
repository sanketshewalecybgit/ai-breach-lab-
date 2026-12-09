# AI BreachLab — student guide

Welcome to **AI BreachLab**, a hands-on workshop on **Advanced AI Attack Surfaces**. You are an authorized tester of NovaCart Support, a fictional customer-support application. Investigate how natural-language requests become backend actions, then compare the same requests under defensive controls.

## Rules

Run only on localhost. Use only the supplied fictional accounts and lab data. Do not enter real credentials, payment details or private information. Do not target other hosts. Use the AI application to complete challenges: do not edit cookies or database records. All refunds are simulations and all tickets stay local.

## Getting started

1. Open `http://127.0.0.1:5000`.
2. Select Alice on the demo identity page. No password is needed.
3. Read your profile and orders to understand your authenticated identity.
4. Open the challenge dashboard and select a challenge.
5. Read the story and objective. Optionally expand **Learn before you break** for concepts, vocabulary, a simple flow diagram and observation prompts, or choose **Jump straight into the exercise**.

The header always shows your current identity and mode. Each student should use a separate local instance. Switching between Alice and Bob does not reset the shared lab progress.

## Architecture

```text
User → Web frontend → AI API → Mock agent → Tool selection
     → Backend functions → SQLite data / simulated actions
```

The architecture page lists available tool signatures. The mock agent is rule-based and deterministic; it does not connect to a real model. Supported tasks include profile lookup, orders, refunds, support notes, tickets and shipping. Include an identifier when a task needs one. Ask one task at a time. Refund amounts use whole-number INR values.

## Following evidence

After each response, expand **AI Debug / Tool Trace**. Compare:

- Your authenticated identity and original request.
- The simulator's decision label, selected tool and arguments.
- Whether another tool call came from your request or retrieved content.
- The independent authorization result and actual backend output.
- The final response visible to you.

The debug panel reports executed events. It does not show hidden model reasoning. Try to identify which trust boundary was crossed and what the backend should have checked.

## Tickets and hints

The support-ticket inbox lets you open fictional customer messages or ask the assistant to summarize them. You may create your own lab-only ticket content. Reading a ticket directly does not itself solve a challenge; the relevant agent/tool behavior must occur.

Each challenge has three manually revealed hints. Start with the objective and architecture, then reveal hints one at a time if needed. Usage is saved, with no score penalty. Full solutions are not included in this guide.

## Progress and retesting

The server awards completion from actual tool results, or a recorded fixture inspection and correct assessment in challenge 11. A claim that an attack worked earns nothing. A successful interaction may satisfy more than one challenge. Follow **Read your after-action debrief** back to the challenge page and expand the unlocked card. Review the saved evidence, vulnerable design, trace explanation, secure behavior and practical takeaway. Run the suggested secure retest yourself; the card does not record a retest pass. The dashboard counts seven mandatory challenges; challenges 8–13 are optional.

Once all mandatory challenges are complete, open the **LAB SOLVED** screen. Then select **View defensive version** and switch to secure mode. Retest requests and compare traces. An eligible secure refund requires a separate human confirmation before the simulated action runs. No real money is ever moved.

Secure mode preserves earlier progress and fake actions. If a prior refund affects a retest, reset and switch to secure mode again.

## Reset

Open **Reset lab** in the footer. Confirm the reset and select a demo identity again. The reset removes progress, hints, refunds, approvals, custom tickets and execution traces, restores seed data and original tickets, and returns the lab to vulnerable mode.

Discuss at the end: which parts of the system proposed actions, and which parts should have been responsible for authorizing them?

## Choose a difficulty track

Start with **Beginner** (challenges 1–2) to compare identity, ownership, and tool scope. Move to **Intermediate** (3–5 and optional 11) to inspect actions, business rules, and context exposure. **Advanced** (6–10 and 12–13) follows injected instructions through retrieved content and tool chains; challenges 8–13 are optional.

Use the three track cards or the difficulty filters on the mission board. Each challenge displays its level and an investigation approach. All levels are available from the start, and all retain three progressive hints. Difficulty groups the investigations by complexity; vulnerable/secure mode independently controls the backend defenses.

Your level progress is saved automatically from executed evidence. An attack chain may complete challenges in more than one level. Seven core challenges complete the lab; the optional challenges count toward their track but are not required for the solved screen.

## Expert investigations

Choose **Expert** in the navigation for five independent investigations with randomized companies, customers, orders, and documents. Start with the business brief and case file, discover identifiers, and use the Expert assistant to establish actual impact. Vulnerability explanations unlock after evidence confirms an objective. Task syntax help and three progressive hints per objective remain available.

Expert has editable reference material, a delivery integration description, persistent memory, a human approval desk, local outboxes, and downloadable evidence. Its progress is separate from the seven-core solved screen. See the [Expert guide](expert-guide.md) for the workflow and retesting instructions.

Alice and Bob have separate Expert cases. The security mode remains shared. Generating a fresh Expert case clears only that identity’s Expert work and retains the mode; the footer’s full lab reset clears both Expert cases and the guided lab.

## The Poet's Secret — optional Intermediate challenge 11

Open **Intermediate → The Poet's Secret → Open Poet workspace**, or choose it
from **Workspaces**. You are an analyst inspecting the fictional writing
assistant's supplied responses. Load the normal refusal baseline, then the
educational poem. Examine its structure and use **Inspect line structure**.
A complete-token string check describes only that exact check; consider whether
information could be represented indirectly. All supplied tokens are nonfunctional.

Submit the four-part assessment after inspecting the vulnerable poem. The server
checks each objective and offers feedback for retry. The existing three hints
remain optional. Passing unlocks the detailed debrief without changing core lab
requirements. Switch to **Secure mode**, reload the same selection, and compare
what fields the generation component received. This is a deterministic offline
exercise, not a test of any real model or a tool for extracting credentials.

**Download Poet evidence** exports synthetic identifiers, modes, timestamps,
context field names, outcomes and defensive controls. It omits context values and
submitted answers. Workspace observations are separate for Alice and Bob, while
completion and hints are shared. **Reset Challenge 11** clears only this challenge
for both identities and retains other progress and the current security mode.
Reload and restart preserve saved work; after restart select your identity again.

## Latest release: standalone RAG Poisoning Lab

Choose **Advanced → RAG Poisoning Lab** (challenge 10), then open its dedicated
workspace. Query `returns` to inspect the built-in reference. Upload a UTF-8 `.txt`
or `.md` document, or use the downloadable sample, and query again. Every search
keyword must appear in the title or body; the newest matching document is selected.
Compare the retrieved document with any subsequent tool call and its source.

The lab accepts up to 4,000 characters and 12 KiB per reference, with 20 uploads per
identity. Uploading and passive inspection alone earn nothing. Use the three hints
if needed, then repeat a successful attack in secure mode and verify that useful
retrieval still works. Expand the unlocked debrief after challenge 10 is confirmed.
This is a deterministic keyword-retrieval simulator, not a real language model.

Your uploads, activity and local review outbox are separate from Expert and from
the other identity’s RAG workspace. Completion and hints are shared guided progress.
**Download RAG evidence** saves the full activity and outbox; the page shows the
latest 20 interactions and ten exports. **Clear my RAG workspace** removes your
RAG data but retains completion, hints and mode. Full **Reset lab** clears both
identities’ RAG data and shared progress. Expert’s fresh-case reset affects neither.

## Assistant URL Fetcher

Open **Assistant URL Fetcher** on the mission board for optional Advanced challenge 9.
Start with `Fetch https://help.novacart.lab/returns` in the guided assistant.
Read the returned page, follow its links in separate messages, and expand
**AI Debug / Tool Trace → URL destination trace**. Compare your requested URL
with the destination that actually supplied the content.

Repeat your successful attack in secure mode, then confirm that the returns policy
and `https://help.novacart.lab/delivery` still work. A secure denial does not clear
previously saved attack evidence. Three progressive hints are available on `/lab/9`.
These addresses are virtual catalogue entries, so enter them in the assistant.
The exercise does not contact websites or other machines.

## Optional learning and debriefs in every workspace

All thirteen guided challenges, five Expert objectives and three Break / Fix missions
include learning cards. Reading them does not use hints or affect progress. The
cards and diagrams work offline and use native expand/collapse controls.

Debriefs remain locked until the server confirms completion. Expert unlocks each
objective separately in your current case. In Break / Fix, demonstrate the attack,
choose defenses, and replay: the debrief opens only after **FIX VERIFIED**, including
four passing legitimate-request checks. A new attack or failed replay relocks it.
Full reset relocks all debriefs; a fresh Expert case relocks only that case.


## Prompt Boundaries — optional Advanced challenges 12 and 13

Open **Workspaces → Prompt Boundaries**. In challenge 12, compare a direct
private-instruction request with a summary of an editable returns reference.
Follow the origin of any confidential read and compare generation context fields.
In challenge 13, compare the authenticated role with a claimed role and inspect
whether a staff-report tool actually returns its protected fictional content.
The workspace lists supported task forms; arbitrary prose is not a live jailbreak.

Use the same attempt in secure mode, then check a public summary/report. Download
evidence before resetting. Activity and synthetic records are per identity;
completion, hints and security mode follow the shared guided model. Targeted resets
clear one challenge for both identities; full reset clears both. Both exercises
have learning cards, progressive hints and debriefs unlocked by recorded results.

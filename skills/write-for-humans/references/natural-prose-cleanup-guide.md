# Natural Prose Cleanup Guide

Use these rules only on a text you were asked to clean up or check. They are not a style guide for anything else you write.

## Calibrate to genre

Name the genre and reader, then pick the row closest to the target. If a document mixes genres, pick a row for each part. Anything under "Normal here" stays, even if a later rule would change it. The "Punctuation and leftovers" rules are the exception: they apply to every genre. If the target is fiction, read "Fiction" before editing, because it limits what you may change.

| Genre | Normal here | Still a problem |
|---|---|---|
| Essay, op-ed, personal post | First person, opinions, uneven rhythm | Lists in place of argument, weighing both sides without taking a position, sentences that add nothing |
| Docs and how-tos | Lists, headings, repeated terms, short commands | Introductions that only announce, vague steps, unexplained shorthand |
| Memo, deck, summary | Bullets, fragments in tables | No owner, decision or date; unsourced statistics |
| Technical or research draft | Technical terms, hedges for real uncertainty, passive voice in methods | Citations that cannot be found or do not support the claim, invented benchmarks, metaphor where a technical term exists |
| Chat and team messages | Contractions, fragments, slang | Formality that does not match the writer |
| Fiction | Fragments, repetition, deliberate oddness | Stated feelings, tidy endings |

## Substance

Polished text can still hand the real work to the reader. This is "workslop": it looks finished but does not move the task forward. Check substance before wording. Skip this section for fiction.

* **Missing owner** (work documents): a task or next step with nobody named.
* **Missing decision** (documents meant to decide or recommend): options with none chosen, or a verdict that names no trade-off ("a balanced approach works best").
* **Missing evidence:** a main factual claim or recommendation with no number, date, example, source or observation behind it.
* **Unverified specifics:** a statistic or quotation with no named source, a citation you cannot trace, or two figures that contradict each other. If you wrote the draft, also any specific you cannot trace to the source material.
* **Borrowed consensus:** "Most teams find," "It is widely recognized," with nobody named.
* **Generic paragraphs:** text that would fit any company or topic unchanged.

Fix each problem from the source material. If the answer is not there, raise an open question.

**Done when:** every problem above is fixed or raised as an open question.

## Shape and formatting

* **Write connected ideas as paragraphs.** Use bullets for parallel items. Use tables to compare things across the same attributes.
* **Fold forced lists into prose** when the items only make sense read in order, as one line of thought.
  * Before: "There are three reasons this matters. First, it saves time. Second, it cuts errors. Third, it scales."
  * After: "It saves time and cuts errors, and it scales."
* **Drop bold lead-ins** in chat, email, posts and essays. Keep them in reference documents that readers scan.
* **Break template symmetry.** Let sections differ in shape and length. Delete recaps at the end of sections.
* **Keep headings plain.** Use sentence case unless the document already uses title case. Remove decorative emojis from headings. Apart from the bold lead-ins allowed above, bold only terms a reader would search for. Remove a heading that holds nothing but other headings.
* **Clear work-document clutter.** Split semicolon chains that pack unrelated updates into one line. Cut "Selected because..." notes that only restate the item, and keep those that give a reason. Delete notes that praise the edit itself ("improved tone and neutrality").

**Done when:** no problem above remains, apart from protected content and what the genre allows.

## Rhetoric

State the point. The patterns below delay it, inflate it or dress it up.

### Contrast and qualification

* **Definition by contrast:** "not X, it's Y," "X rather than Y," "not merely," "not simply," "less like X and more like Y," "instead of relying on." Say what the thing is or does. Keep the "not X" half only when the reader is likely to believe X. Otherwise it is a setup rather than a claim, so cut it.
  * Before: "This isn't an update; it's a paradigm shift."
  * After: "This is a major change."
  * Open question: What changed?
* **Two-sentence contrast:** a denial followed by the correction. Write one plain statement.
  * Before: "The patch didn't rewrite the parser. What it did was skip redundant validation."
  * After: "The patch skipped redundant validation and did not rewrite the parser."
* **Benefit without a cost:** "without requiring / losing / sacrificing / compromising." State the benefit. If the "without" part makes a real claim, state it plainly too, and raise an open question if nothing supports it.
* **Commentary on evidence:** "should be read as X rather than Y," "does not by itself establish," "based on available information." If the doubt is real, say it once in plain words. If there is no doubt, cut the commentary.
* **Stacked hedges:** "may potentially be able to," or "may" and "not necessarily" on claim after claim. Keep one hedge per claim, and only where the doubt is real.

### Announcing instead of saying

* **Importance flags:** "This matters because," "why X matters," "the distinction matters," "worth noting." Delete the flag and state the consequence.
  * Before: "This matters because retries can double-charge customers."
  * After: "Retries can double-charge customers."
* **Reveal hooks:** "Here's the kicker," "The truth is," "The thing to internalize," "The trap is," "Here's the part nobody tells you," often followed by a colon. Delete the hook.
  * Before: "Here's the kicker: consistency beats intensity."
  * After: "Consistency beats intensity."
* **Candor labels:** "the honest answer," "honest caveat," "my honest take," "the real problem." Delete the label and give the answer or caveat itself.
* **Fake Q&A:** a question asked only so the next sentence can answer it. Delete the question. Keep real questions to the reader.
  * Before: "Why does this matter? Speed compounds."
  * After: "Speed compounds."
* **Throat-clearing and wrap-ups:** Cut openings that only announce the topic and endings that only repeat what the text already said. Cut "In short" recaps and generic calls to action ("Let's embrace this together"). A call to action that asks for something specific is a request, so keep it.

### Inflation

* **Copula avoidance:** "serves as," "stands as," "functions as," "boasts," "features." Use *is* and *has*. Watch longer forms too ("ventured into politics as a candidate" for "was a candidate").
  * Before: "This dashboard serves as the central hub and boasts real-time filtering."
  * After: "This dashboard is the main hub and has real-time filtering."
* **Vague connection:** "associated with," "involved in," "in connection with," "played a role in." Name the action or relationship given in the source material. If none is given, keep the phrase and raise an open question.
  * Before: "I was involved in organising the open day."
  * After, when the source material says the writer ran the sign-in desk: "I ran the sign-in desk at the open day."
* **Discourse claims:** "sparked conversations," "shaped discussions," "raised questions." Say who said what. If the source material does not say, raise an open question.
* **False ranges:** "from X to Y" where nothing lies between X and Y. List the items.
  * Before: "Teams face challenges ranging from morale to database latency."
  * After: "Teams face challenges with morale and database latency."
* **Trailing `-ing` clauses:** Cut one that only adds commentary ("...fundamentally reshaping how teams ship"). If it states a fact, give the fact its own clause.
* **Superlatives:** "the single most," "arguably the most," "every single." Keep one only if the source material supports the ranking. Otherwise drop the superlative and keep the claim ("every single" becomes "every").
* **Mannered metaphor:** "load-bearing," "earns its keep," "a dial worth turning," "smoking gun," "blast radius." Use the literal word. Keep the term when it carries its technical meaning.

### Cadence and tone

* **Reflexive triplets:** Cut a third item that repeats another or says nothing. Keep three when each is distinct.
* **Soft filler and canned framing:** "genuinely," "honestly," "whether you're X or Y." Delete them. Keep "roughly" and "about" when they mark an estimate.
  * Before: "Whether you're a beginner or a pro, this honestly saves roughly a ton of time."
  * After: "This saves beginners and experienced users a lot of time."
* **Support-desk smoothness:** Cut reassurance nobody asked for. Keep the writer's tone, including a dry or blunt one.
  * Before: "It's completely understandable that engineers feel frustrated when builds fail."
  * After: "Engineers get frustrated when builds fail."

**Done when:** no problem above remains, apart from protected content, what the genre allows and items raised as open questions.

## Sentences

AI drafts fail in two ways: clipped fragments, and sentences that all run to about the same length.

* **Restore complete sentences.** Keep normal articles and conjunctions, and join causes inside sentences (*because, although, which means*).
  * Before: "Bug found. Line 42. Memory leak from unclosed stream. Fix immediately."
  * After: "There's a memory leak on line 42 from an unclosed stream. Fix it right away."
* **Cut fragment crutches and delayed adverbs:** one-word emphasis fragments, dramatic one-line paragraphs, and adverbs tacked on after a comma for effect.
  * Before: "They rolled back the release, quietly."
  * After: "They rolled back the release and didn't announce it."
* **Give actions to people or systems,** not abstract nouns. Use an actor the source material identifies.
  * Before: "Only unsafe decisions pause."
  * After, when the writer's team is the actor: "We only stop for unsafe decisions."
* **Break sentence templates.** When three sentences in a row share a grammatical shape, reshape at least one.
  * Before: "Caching reduces load, improving retention. Indexing accelerates queries, boosting throughput. Logging surfaces errors, enabling faster fixes."
  * After: "Caching takes load off the system, which helps retention. Indexing speeds up queries, so throughput goes up. When something breaks, the logs show it and the fix comes sooner."
* **Vary openers.** When three sentences in a row start with the same word or frame, change at least one.
* **Let length follow the thought.** Give a chain of causes a longer sentence and a plain fact a short one.
* **Punctuate to show how ideas connect.** Use a colon, semicolon or parentheses where it shows the link between two ideas. Do not add them only for variety.
* **Spell out private shorthand:** noun stacks, invented labels and undefined abbreviations.

**Done when:** no problem above remains, apart from protected content and what the genre allows.

## Word choice

* **Plain words for this reader.** For a general audience, aim for a 7th-grade vocabulary. In technical, legal and medical writing, keep the precise terms.
* **Stock anchor words and analogy preambles:** *core, modern, framework, dynamic, unlock,* "Think of it as..." Say what the thing is or does. Literal uses (a software framework) stay.
  * Before: "Think of it as a dynamic framework that unlocks core productivity gains for modern teams."
  * After: "It helps teams get more done."
  * Open question: How?
* **Adjectives that rate without describing:** *dependable, practical, meaningful, deliberate, measured, steady, clearer.* Replace with a property given in the source material, or cut the adjective.
* **Intensifiers:** *crucial, essential, game-changing, incredibly, profound, immense, absolutely.* Cut the intensifier and state the consequence if the source material gives one. Keep a word that states a real requirement ("a password is essential").
* **Formal-register polish:** balanced diplomatic pairings ("While X is true, Y is also important"), abstract nouns (*phenomenon, dimension, mechanism*) and caveats that only state the obvious. State the point directly, keep both halves of a pairing if both are claims, and cut the obvious caveats.
  * Before: "While caching is effective, the underlying mechanism introduces an important dimension of complexity."
  * After: "Caching works, but it adds complexity."
* **Stacked transitions:** *furthermore, additionally, ultimately,* "taken together," "looking ahead," "what comes next." Cut them, or use one plain connector.
* **Synonym cycling:** When several words name the same thing (*users, builders, practitioners*), pick the clearest and keep it.
* **Phantom experts:** "Experts argue," "Studies confirm." Name the source if the source material gives it. If not, keep the attribution and raise an open question.
  * Before: "Experts argue that this phenomenon is reshaping software delivery."
  * After: "Experts argue that this is changing how software ships."
  * Open question: Which experts, and changing it how?
* **Name-dropping and provenance padding:** "has been featured in," "used at Google and Stripe," "as my résumé shows." Cut mentions of press coverage, well-known users or where a fact is recorded when they support no claim in the text. Keep citations, and keep the source of any disputed, surprising or quoted claim.
* **Default invented names** (*Sarah Chen, Elara Voss,* "Acme"): in your own examples, or where the user says a name is a placeholder, use varied, ordinary names.
* **Numbers:** In casual and business prose, write quantities as numerals, except at the start of a sentence, in phrases such as "one of", and inside quotations. Doubtful figures are covered under Substance.
* **Human voice:** In casual notes, internal updates, chat and personal posts, keep contractions, informal asides and rough edges. In every genre, keep the writer's opinions and trade-offs.
* **Consistency:** Keep each metaphor consistent. If two claims contradict each other, fix the contradiction from the source material if it resolves them; otherwise raise an open question.

**Done when:** no problem above remains, apart from protected content, what the genre allows and items raised as open questions.

## Punctuation and leftovers

Both lists apply to every genre.

### Punctuation (house style)

* **Use ASCII punctuation:** hyphens (including in ranges), straight quotes and apostrophes, and three periods for an ellipsis. Use no em dashes, en dashes or curly quotes.
* **Replace each dash according to its job.** Choose a colon, parentheses, a period or a rewrite. Swapping every dash for a comma creates splices.
  * Before: "It’s reliable, simple—and it works straight out of the box—making it the best choice."
  * After: "Because it's reliable, simple and ready to use straight out of the box, it's the best choice."

### Leftovers from the chat window

* **Stray formatting:** delete unrendered `**` or `##` in plain text, and greetings or sign-offs on anything that is not a letter or message.
* **Tool artifacts:** delete tool markup (`oaicite`, `contentReference`, `turn0search0`, `:::writing{...}`), `utm_` parameters and knowledge-cutoff disclaimers. If the markup stood where a citation belongs, raise an open question.
* **Unfilled placeholders** (`[insert X]`): leave them and raise an open question. In a template they are intended, so leave them without a question.
* **Chat residue:** delete lines left over from talking with an AI ("Great question!", "Let me know if you'd like me to expand this", a "Yes" that answers no question, planning notes). Keep lines that belong to the message itself, such as "Let me know by Friday" in an email.

**Done when:** outside protected content and placeholders, no em dash, en dash, curly quote or chat leftover remains.

## Fiction

Apply "Shape and formatting", "Rhetoric", "Sentences", "Word choice" and "Punctuation and leftovers" to narration. Skip "Substance". In an existing story, leave dialogue wording as written, except for the punctuation house-style fixes and changes the user asks for. Punctuation rules still apply to dialogue.

Word-level fixes miss the bigger problems in AI fiction, which are structural:

* themes and feelings stated where action could show them
* a single plot line with every thread tied off
* choices where one option is obviously right
* dialogue that trades one-word lines back and forth

If the story already exists, report these as notes and leave plot and characters unchanged unless asked. If you are drafting it now, fix them in the draft.

Do not soften violence, conflict or ambiguity.

## Watch list by model

Check the target against every row. You do not need to know which model wrote it. A match means look again: change it only if it is vague, inflated or breaks a rule above.

| Model or style | Watch for |
|---|---|
| Older models | delve, tapestry, testament, realm, multifaceted, blueprint, leverage, navigate, elevate, utilize, facilitate, foster, underscore, streamline, empower, embark, crucial, pivotal |
| Older brochure copy | boasts, vibrant, nestled, in the heart of, renowned, groundbreaking, committed to, showcasing, a diverse array of, landscape, ecosystem, synergy, robust, intricate, meticulously, seamless, cutting-edge |
| Older signposting | Additionally, Furthermore, Moreover, Importantly, Ultimately, In conclusion, "In today's fast-paced world," "It is important to note," "Here's the thing" |
| GPT-5 | emphasizing, enhance, highlighting; goblin metaphors (GPT-5.1 to 5.5) |
| GPT-5.6 and GPT-6 | dependable, clearer, practical, meaningful, quietly, steady, echoed, universally, prioritize; "not simply," "rather than relying," "without requiring," "matters because," "may provide" |
| Claude Opus 5 | "is genuinely," "rather than merely," "less like a ___ and more like," "matters because," deliberate, "the single most," load-bearing, "the honest answer" |
| Claude Opus 5.5 | "this matters," "why ___ matters," "especially valuable," dependable, quietly, "In short" |
| Gemini 3.1 Pro | "furthermore," "ultimately this," "is not just a ___ it is," incredibly, profound, immense, "absolutely essential," few contractions |
| DeepSeek (rewriting tasks) | flattened sentence-length variation |

Em dashes, curly quotes, synonym cycling and brochure copy are weak signals on their own. "Echoed," "universally" and "prioritize" are less well established than the other words. Models not listed here may have different habits.

## Avoid over-correcting

Trying to look human produces its own slop: strange synonyms, forced errors and lost meaning.

* Add no typos, grammar slips, lowercase styling or slang the writer did not use.
* Never swap a plain or technical word for a rarer synonym.
* Add no asides, exclamation marks, anecdotes or opinions to seem personal.
* Change sentence length only when the meaning calls for it.
* Check that a fix is not the tell's nearest cousin: "not just X" to "more than X," "rather than" to "instead of," a dash to a comma splice.
* Keep hedges that reflect real uncertainty.

Each revised sentence must be at least as clear and accurate as the original. If it is not, restore the original.

## Final check

* **Reread as the intended reader.** Fix any sentence you have to read twice.
* **Claims:** compare every number, name, quotation and citation with the source material. Open citations if you can. If you cannot, raise an open question saying they were not checked.
* **Nothing invented:** no facts, causes, actions, statistics or sources beyond the source material.
* **Nothing lost:** every fact, claim, caveat, decision and request survives, apart from name-drops cut under "Word choice".
* **Protected content:** unchanged.
* **Voice:** it sounds like this writer, not a generic corporate or influencer voice.
* **Flattening:** if the revision's sentence lengths are more uniform than the original's, vary them where the meaning allows.
* **Second sweep:** your fixes introduced no new tell.

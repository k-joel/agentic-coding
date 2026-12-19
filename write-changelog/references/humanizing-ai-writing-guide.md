# How to make AI writing sound human

*A practical guide. Last updated December 2026.*

The aim is writing that says something specific and sounds like you.

## Start here

AI drafts sound generic largely because the model doesn't know what you know. It leans toward likely, safe phrasing. It hasn't met your customer or sat in your meeting, and it has nothing riding on the argument.

If you only swap words, you get a better-disguised empty paragraph. Work in this order:

1. Give the model real material.
2. Fix what the draft says.
3. Fix how it says it.

## 1. Before you generate

- **Name the reader and the job.** "A parent deciding whether to enrol their child" will get you further than "our target audience."
- **Hand over the raw material.** Include facts, numbers, names, what happened and what you think about it. Tell the model not to invent anything.
- **Show your voice.** Paste in a few things you wrote yourself. Samples tell a model much more than "friendly but professional."
- **Talk first if writing is slow.** Record yourself explaining the idea, transcribe it, and ask the AI to tidy it while keeping your phrasing.
- **Describe what you want.** A list of banned words often just brings in their nearest substitutes.

### Prompt template

```text
Write a [format] for [reader], who [what they know and care about].
After reading it, they should [action].

Use only the facts below. If something is missing, ask me or write [TODO].
Do not invent examples, quotes or numbers.

Facts:
[paste]

The point I want to make:
[your opinion, in your own words]

Match the voice of these samples, but don't reuse their content:
[paste 2 or 3 things you wrote]

Open with the main point. Use plain, direct sentences.
Stop when the point is made. About [number] words.
```

## 2. Edit in four passes

### Pass 1: Substance

- **Get to the point.** Delete the warm-up before your first real sentence.
- **Try the swap test.** Could this sentence sit on a competitor's website? If so, make it specific or cut it.
- **Back up claims.** Add a number, a name or an example, but only a real one.
- **Take a side** where you have one. A draft that weighs everything equally helps nobody decide.
- **Check every fact, figure, quote and link** the AI supplied.

### Pass 2: Structure

| Pattern | Looks like | What to do |
|---|---|---|
| Contrast framing | "It's not X, it's Y" or "more than an X, it's a Y" | Say what the thing is. |
| Automatic threes | "Faster, smarter and easier" | List as many items as you really have. |
| Announcements | "Let's dive in," "It's worth noting" | Delete and start. |
| Declared importance | "This matters," "Why X matters" | State the consequence. |
| Tidy wrap-up | "Ultimately, success depends on..." | End on your last useful point. |
| Stacked hedges | "This may potentially help" | Hedge once, where you're unsure. |
| Identical blocks | Every paragraph the same size, every section bulleted | Let the content set the shape. |

### Pass 3: Sentences and words

- Use the plain word: "use," "start," "help."
- Prefer the verb: "decide" beats "make a decision."
- Cut filler and intensifiers such as "basically," "truly" and "incredibly."
- Vary sentence length as the ideas vary. A short sentence can carry your main point. Alternating long and short on a schedule sounds just as mechanical.
- Use contractions where you'd say them aloud.

**Words to look at twice**

| Period they stood out | Examples |
|---|---|
| 2023 to 2024 | delve, tapestry, testament, furthermore, moreover |
| 2025 | emphasizing, enhance, highlighting, showcasing |
| 2026 | quietly, steady, dependable, "this matters," "another dimension" |

None of these words is wrong when it's the one you mean. The list also goes stale fast, since each new model picks up different habits. The patterns in Pass 2 are a better thing to learn.

### Pass 4: Read it aloud

Mark every place you stumble and every line you'd never say to a person. Then ask whether you could explain or defend each sentence if someone challenged it. If you couldn't, fix it or remove it.

## 3. Before and after

The details in the rewrites are invented to show the method. In real use they must come from you.

**Work email**

> **Before:** I hope this email finds you well. I wanted to provide a comprehensive update on the website redesign. While we have encountered some challenges, the team remains committed to delivering a high-quality solution.

> **After:** The website redesign will launch two weeks late, on 17 March. The payment page failed testing on older Android phones, and Priya is fixing it. Can you approve the new date by Friday?

**Product description**

> **Before:** In today's fast-paced world, hydration is more important than ever. Our innovative bottle isn't just a container, it's a lifestyle companion designed to elevate your routine.

> **After:** This steel bottle keeps water cold through a workday and fits a car cup holder. The lid comes apart, so you can clean it properly.

**Opinion post**

> **Before:** Remote work offers flexibility, productivity and balance. However, it also presents challenges in communication, collaboration and culture. Ultimately, success depends on finding the right approach.

> **After:** I like remote work for writing and dislike it for onboarding. Our last two hires took weeks to learn who to ask about what. New people now spend their first fortnight in the office.

## 4. Match the setting

| Writing | Aim for | Watch out for |
|---|---|---|
| Marketing | Concrete benefits, proof, one voice from headline to call to action | Hype such as "We're thrilled to announce" |
| Teaching | Clear goals, examples, short sections, quick checks | Chatty filler that buries the concept |
| Business leadership | Recommendation first, then evidence and trade-offs | Strategy vocabulary with no decision in it |
| Email and chat | The request and deadline up front | Long greetings and recaps |
| Academic, legal, technical | Precision, consistent terms, expected structure | Swapping a defined term for a synonym |
| Applications and personal notes | Your own stories and reasons | Letting AI write the part about you |

Formal writing can be perfectly human. If you naturally write "furthermore" and it's the right word, keep it.

For teams, a one-page style guide helps: voice, preferred spellings, standard terms, and two or three examples of good writing.

## 5. Use AI as a critic

Asking for another rewrite can add new habits while removing old ones. Try asking for a critique instead:

```text
Read this as a sceptical [reader]. Quote each sentence that could appear
in anyone's piece on this topic, each unsupported claim, and anything
you would skim. Don't rewrite it.
```

If you like your wording and only want it cleaned up, say "Fix grammar and spelling only. Keep my phrasing." This is especially useful if English isn't your first language.

## Quick checklist

- [ ] The first sentence says something the reader needs.
- [ ] Specific details are real and checked.
- [ ] My own view or experience is in there.
- [ ] No reflex contrasts, threes or summary ending.
- [ ] The tone fits this reader.
- [ ] I read it aloud.
- [ ] I'd put my name to every line.
- [ ] I've followed any rules on disclosing AI use.

## Additional reading

- Chakrabarty, Laban and Wu, [Can AI writing be salvaged?](https://arxiv.org/abs/2409.14509) Professional writers edited AI paragraphs and identified recurring faults, including cliché, needless explanation, purple prose and lack of detail. It tested older models, but the faults make a useful editing lens.
- TechCrunch, [report on Graphite's study of AI writing tells](https://techcrunch.com/2026/10/01/opus-5-5-loves-to-tell-you-this-matters-and-other-ai-writing-tells/) (October 2026)
- Wikipedia, [Signs of AI writing](https://en.wikipedia.org/wiki/Wikipedia:Signs_of_AI_writing). The 2025 and 2026 word examples draw partly on this list, as summarised by [Automattic Design](https://automattic.design/2026/11/16/design-writing-working-with-ai-agents/) and [VoiceMoat](https://voicemoat.com/blog/words-ai-overuses).

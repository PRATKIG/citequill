<p align="center"><img src="assets/logo.svg" width="88" alt="Citequill logo"></p>
<h1 align="center">Citequill</h1>
<p align="center"><b>Checks articles against their sources</b></p>
<p align="center">
  <a href="https://github.com/PRATKIG/citequill/actions/workflows/tests.yml"><img src="https://github.com/PRATKIG/citequill/actions/workflows/tests.yml/badge.svg" alt="Tests"></a>
</p>

**Citequill is a free, open-source fact-checking tool for AI-written content.** Give it an article and the sources it was written from, and it checks each factual sentence. It shows what conflicts with the sources and what the sources never said, with the passage behind every verdict.

## Quick answers

| Question | Answer |
|---|---|
| **What is Citequill?** | A free command-line tool that checks articles against their sources |
| **Who is it for?** | Editors, content teams and developers who publish AI-assisted writing |
| **What do I give it?** | An article and the sources behind it |
| **What do I get?** | Each claim marked supported, in conflict or unsupported, with the passage quoted |
| **What does it need?** | Python 3.10 or newer, nothing else |
| **Does it cost anything?** | No. It is open source under the MIT license, with no API key or account |

**Jump to:** [Why it exists](#why-it-exists) · [Install](#install) · [Examples](#examples) · [How it works](#how-it-works) · [Limits](#limits) · [FAQ](#faq)

## Why it exists

AI writes fluent text, and a wrong number looks just as confident as a right one. An editor who wants to be sure has to open every source and compare line by line.

Citequill does the first pass. It picks out the sentences that state facts, finds the closest passage in your sources and compares the two. A sentence that says 68% when the source says 58% is flagged, with both versions next to each other.

## Install

```bash
pip install git+https://github.com/PRATKIG/citequill
```

It needs Python 3.10 or newer and nothing else.

## Try it

```bash
citequill article.md sources/
citequill article.md report.txt notes.md --all --json
citequill article.md sources/ --min-support 0.9     # for CI
```

## Examples

### See a full report

`examples/` holds a short article with planted mistakes, and two invented sources.

```text
$ citequill examples/article.md examples/sources

6 claims checked: 3 supported, 2 in conflict, 1 unsupported

CONFLICT: It found that 68% of them prefer working from home at least three days a week.
  article says 68%; source says 58%
  examples/sources/harbour-survey.md: "Of those employees, 58% prefer working from home at least three days a week."

CONFLICT: The survey found that meetings did become shorter.
  one says it is so, the other says it is not
  examples/sources/harbour-survey.md: "The survey found that meetings did not become shorter."

UNSUPPORTED: Remote teams are 35% more creative than office teams, according to Stanford.
  no passage covers this
```

### Show the evidence for every claim

Add `--all` to list supported claims too:

```text
$ citequill examples/article.md examples/sources --all | tail -n 12


SUPPORTED: The Harbour survey asked 1,240 employees at small companies about remote work.
  matches
  examples/sources/harbour-survey.md: "The Harbour survey asked 1,240 employees at companies with fewer than 50 people about remote work in March."

SUPPORTED: Remote staff saved 54 minutes of commuting per day on average.
  matches
  examples/sources/harbour-survey.md: "Remote staff saved an average of 54 minutes of commuting per day."

SUPPORTED: Small companies also cut office costs by $2.4 million in total.
  matches
  examples/sources/costs.txt: "Across the sample, small companies cut office costs by $2.38 million in total."
```

### Block an article that is not ready

With `--min-support`, the command fails if too few claims are supported or any claim is in conflict:

```text
$ citequill examples/article.md examples/sources --min-support 0.9 > /dev/null; echo "exit code $?"

exit code 1
```

## How it works

1. **Pick the claims.** Sentences with numbers, names or factual wording are checked. Questions and filler are skipped and counted.
2. **Find the best passage.** Every source sentence, and every pair of neighbours, is scored by how much of the claim's vocabulary it covers. Rare words count more.
3. **Compare the numbers.** `$2.4 million` matches `$2,380,000`, and `12%` matches `12.4%`, but `12` does not match `12%`.
4. **Compare the direction.** If one side is negated and the other is not, it is a conflict.

Two failures are kept apart on purpose. A **conflict** means the source says something else, so fix it. **Unsupported** means the source is silent, so find one or cut the sentence.

It uses no model and no network, so the same input always gives the same answer, and every verdict quotes the passage behind it.

## Limits

- It compares wording, not meaning. A loose paraphrase can be marked unsupported, and a sentence that reuses the source's words in a wrong way can pass.
- It checks an article against your sources. It does not know whether the sources are right.
- English only.

Treat it as a first pass that tells an editor where to look.

## FAQ

### How do I check an AI-written article for wrong facts?

Save your sources as text or Markdown and run `citequill article.md sources/`. Start with the conflicts, then look at the unsupported claims.

### Does it use AI?

No. It compares wording, numbers and negation with fixed rules. It runs offline, costs nothing and gives the same answer every time.

### Can it find every hallucination?

No. It compares wording, not meaning, so treat it as a first pass that tells an editor where to look.

### What is the difference between a conflict and an unsupported claim?

A conflict means your source says something different. Unsupported means your sources do not mention it. Correct the first. Find a source for the second, or remove it.

### Which file types can I use as sources?

Text and Markdown. To use a web page, convert it first with [Crawlquill](https://github.com/PRATKIG/crawlquill).

### Does it understand rounded numbers?

Yes. $2.4 million matches $2,380,000, and 12% matches 12.4%.

### Does my article leave my computer?

No. Citequill makes no network requests.

### Can it check facts without sources?

No. It compares the article with the files you give it. It does not search the web.

## More free tools

- [Keyntry](https://github.com/PRATKIG/keyntry) groups keywords and finds content gaps
- [Mentionmesh](https://github.com/PRATKIG/mentionmesh) tracks brand mentions in AI answers
- [Crawlquill](https://github.com/PRATKIG/crawlquill) converts web pages to Markdown

Found a bug or missing something? [Open an issue](https://github.com/PRATKIG/citequill/issues).

## Development

```bash
git clone https://github.com/PRATKIG/citequill && cd citequill
pip install -e .
python -m unittest discover -s tests
```

## License

MIT

## About the author

Hi, I'm Prateek. I founded [SettleBuddy](https://settlebuddy.io), one AI app for your whole move to a new country. It covers visas, housing, learning the language and settling in.

Made by **Prateek Singh** ([Instagram](https://www.instagram.com/yours_trulyprateek/)), founder of **SettleBuddy** ([settlebuddy.io](https://settlebuddy.io))

# Is it really still open?

Run this before any work on a problem, and again just before you claim a result on it. Allow about 25 minutes.

**Why.** Lists of open problems lag behind the literature, and since AI provers arrived, results appear in many
places at once: preprints, personal repositories, data deposits and pull requests to formal-statement collections.
A problem page that says "open" may be weeks out of date. Code search misses new repositories and unmerged pull
requests. Number-only searches miss work that uses the literature's own names for the problem.

## Before searching: name the problem every way it is known

- its number on every list that carries it, and its title there;
- the declaration names of any formal statement of it (for example the theorem's name in a Lean statement file, and
  the file's path);
- the names the literature uses for the problem and its objects, and two or three key phrases of the statement
  (a problem known by number on a list is usually known by a descriptive name in papers);
- the paper that posed it, and its authors.

## The searches, in order

Record every search in the log below as you go: source, query, time (UTC), what you found.

1. **Formal proofs.**
   - Code search for each declaration name and for the problem number with "lean":
     `gh search code '<declaration name>' --language lean`.
   - Code search does not index unmerged pull requests. In every repository that collects formal statements or
     proofs of this problem (the venue you will file to, formal-conjecture collections, Mathlib), list open **and
     recently closed** pull requests that mention it, by number and by name, in titles, bodies and changed file
     paths: `gh pr list --repo <owner/repo> --state all --search "<id> in:title,body" --limit 100`, then
     `gh pr view <n> --repo <owner/repo> --json files` and `gh pr diff <n>` for each hit.
   - If the venue splits problems into reductions or steps (Left to Solve does), check the reduction tree and the
     open proof and reduction pull requests on each leaf. These are often the fastest source.
2. **New repositories, sorted by last update.** `gh search repos '<name> <number>' --sort updated`, the same with a
   hyphen (`'<name>-<number>'`), and each literature name. A repository search finds new personal repositories that
   code search has not indexed yet.
3. **Zenodo**, by the problem's number **and**, separately, by each literature name and key phrase. Deposits with
   DOIs often appear before any claim page, and number-only queries miss records titled by the mathematics.
4. **arXiv**, the last two years, titles and abstracts, under the literature names, not only "problem N".
5. **The list itself.** The problem's current page and its comments or forum thread; archived copies on the Wayback
   Machine (`https://web.archive.org/web/*/<page URL>*`) when the live page cannot be read; the list's database if it
   publishes one (for Erdős problems, the community database on GitHub). Read every comment you can reach.
6. **Claim trackers.** For lists that attract AI-era attempts, groups keep public records of claims (claimed,
   rejected, withdrawn, conditional). Check the ones for your list.
7. **Everything else.** MathOverflow, Math StackExchange, MathWorld, OEIS (for sequences), zbMATH Open, and papers
   citing the one that posed the problem.

## When to stop

- **Settled**, or **claimed with a proof**: stop and report, with who, where, when, and whether the proof is
  machine-checked.
- **A claim without a checked proof** is a verification target, not an open problem. Say which it is.
- Found nothing: the problem is open as far as these searches show. Say exactly that, with the date.

## Search log (copy for each problem)

| Time (UTC) | Source | Query | Results seen | What it says | Link |
|---|---|---|---|---|---|
| | | | | | |

Conclusion: OPEN / SETTLED / CLAIMED / UNCLEAR, on `<date>`, by `<who>`.

`prompts/prior-work-search.md` is the same checklist written as a prompt for a search agent.

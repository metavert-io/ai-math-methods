# Author's notes on the toy problem

These notes contain two planted leaks, so that the quick start can show the scrub catching them:
a private project name and a home-folder path. Never send a file like this to an outside reviewer.

- Statement version 1 (`statement-v1.lean`) dropped the word "positive". `disproof-v1.lean` proves
  it false with S = {0}. The kernel accepts that disproof, but it answers a question nobody asked.
- Statement version 2 (`statement.lean`) keeps "positive"; `proof.lean` proves it.
- Drafts for the Bluebird write-up are in /home/you/work/drafts/toy.md.

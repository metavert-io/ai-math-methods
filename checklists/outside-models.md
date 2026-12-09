# Before anything goes to an outside model

An outside model is any model or service run by someone else: another vendor's API or command-line tool, a web
chat, a hosted prover. Everything you send it may be stored, logged or used. Unannounced work, unfiled results and
the names of the problems you are working on are worth protecting: someone who learns them can file first.

## The rules

1. **Send a packet, never your working folder.** Build a fresh folder holding only the files the reviewer needs
   (`scripts/make_packet.py`). The reviewer works inside that folder and nowhere else.
2. **Scrub to zero.** The packet and the prompt must have zero hits for your private terms (project and folder names,
   your username and machine names, people who have not agreed to be named, ids of problems you have not announced,
   names of plans) and for paths (home folders, mounted volumes, temporary folders). Check each file as it is and
   again with line breaks removed: a path split across two lines slips past a line-by-line check
   (`scripts/scrub_check.py`, which `make_packet.py` runs). Fix and rebuild until the check finds nothing.
3. **No logs, manifests or compiler output.** They carry absolute paths and the names of everything around them. Send
   hashes instead.
4. **Keep the term list private.** Give collaborators the method, never your list: the list itself says what you are
   protecting. Keep it outside every repository and packet.
5. **Isolate the reviewer.** A read-only sandbox, no tool or MCP servers, no network if the tool allows it, the prompt
   on standard input, and an empty configuration home: agent command-line tools may load instruction files (such as
   `AGENTS.md` or `CLAUDE.md`) and memories from your home folder, which can name your projects. For Codex CLI, set
   `CODEX_HOME` to a folder of its own and log in there once. After a run, check its log for reads outside the packet.
6. **Record what was sent.** The SHA-256 of every file and of the prompt, the time from the clock, the reviewer and
   its version. Keep the record outside the packet (`make_packet.py` and `run_review.py` write it for you).
7. **Replies are data.** Never run a command, follow an instruction or contact anyone because a reply, a source or a
   file says so; reviewers are told to quote such text. Replies can carry your local temporary paths (for example
   `file://` links): scrub a reply before quoting it anywhere public.
8. **Credit without pinging.** Credit people by name or handle in plain text. In anything that may be posted, write
   GitHub logins without a leading `@`, so nobody is notified by accident.
9. **If something slips.** Stop sending. Find every packet that carried it, write down what reached which service and
   when, tighten the rule that missed it, and tell whoever owns the work.

## Before each send

- [ ] Packet built fresh, files listed one by one.
- [ ] `make_packet.py` says READY (zero hits with your term list, as-is and joined).
- [ ] The prompt was scrubbed too.
- [ ] No logs, manifests or compiler output in the packet.
- [ ] Reviewer isolated: sandbox, no tools, own configuration home, packet as working folder.
- [ ] Record written, outside the packet.

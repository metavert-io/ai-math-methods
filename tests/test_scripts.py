#!/usr/bin/env python3
"""Tests for the scripts in scripts/. Standard library only; no network, no model, no Lean.

    python3 -m unittest discover -s tests -v
"""
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPTS = os.path.join(ROOT, "scripts")
FAKE = os.path.join(ROOT, "examples", "fake_reviewer.py")
VERDICTS = "GENUINE,WEAK-BUT-HONEST,DEGENERATE,MISPRINT"


def read_text(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def read_bytes(path):
    with open(path, "rb") as f:
        return f.read()


def load_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def run(*args, cwd=None, stdin=None):
    return subprocess.run(list(args), capture_output=True, text=True, cwd=cwd, input=stdin)


def py(script, *args, cwd=None):
    return run(sys.executable, "-I", os.path.join(SCRIPTS, script), *args, cwd=cwd)


class Temp(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="ai-math-methods-test-")

    def tearDown(self):
        for d, dirs, files in os.walk(self.tmp):
            for f in files:
                os.chmod(os.path.join(d, f), 0o644)
        shutil.rmtree(self.tmp)

    def write(self, rel, text):
        p = os.path.join(self.tmp, rel)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w", encoding="utf-8") as f:
            f.write(text)
        return p


class ScrubCheck(Temp):
    def test_clean_file_passes(self):
        p = self.write("a.md", "A clean note about convex bodies.\n")
        terms = self.write("terms.txt", "bluebird\n")
        r = py("scrub_check.py", "--terms", terms, p)
        self.assertEqual(r.returncode, 0, r.stdout)

    def test_term_found_case_insensitive(self):
        p = self.write("a.md", "Notes for the BlueBird write-up.\n")
        terms = self.write("terms.txt", "# comment\nbluebird\n")
        r = py("scrub_check.py", "--terms", terms, p)
        self.assertEqual(r.returncode, 1)
        self.assertIn("[term]", r.stdout)

    def test_term_split_across_lines(self):
        p = self.write("a.md", "see work/blue\nbird/drafts\n")
        terms = self.write("terms.txt", "bluebird\n")
        r = py("scrub_check.py", "--terms", terms, "--json", p)
        hits = json.loads(r.stdout)["hits"]
        self.assertEqual(r.returncode, 1)
        self.assertEqual([h["mode"] for h in hits], ["joined"])

    def test_squash_catches_indented_split(self):
        p = self.write("a.md", "see work/blue\n    bird/drafts\n")
        terms = self.write("terms.txt", "bluebird\n")
        self.assertEqual(py("scrub_check.py", "--terms", terms, p).returncode, 0)
        self.assertEqual(py("scrub_check.py", "--terms", terms, "--squash", p).returncode, 1)

    def test_builtin_paths_and_urls(self):
        for text in ["/Users/you/notes", "/home/you/x", "~/drafts/a", "$HOME/x", "C:\\Users\\you\\a",
                     "/Volumes/Drive/a", "/var/folders/xy/T/a", "file:///tmp/a"]:
            p = self.write("a.md", f"path {text}\n")
            r = py("scrub_check.py", p)
            self.assertEqual(r.returncode, 1, text)

    def test_email_and_placeholders(self):
        real = "jane" + "@" + "univ.edu"
        p = self.write("a.md", f"write to {real}\n")
        self.assertEqual(py("scrub_check.py", p).returncode, 1)
        self.assertEqual(py("scrub_check.py", "--allow-email", real, p).returncode, 0)
        p = self.write("b.md", "write to someone@example.com\n")
        self.assertEqual(py("scrub_check.py", p).returncode, 0)

    def test_mentions_in_text_but_not_in_lean(self):
        p = self.write("a.md", "thanks to @someone for the idea\n")
        self.assertEqual(py("scrub_check.py", p).returncode, 1)
        q = self.write("a.lean", "example := @Nat.add_comm\n@[simp] theorem t : True := trivial\n")
        self.assertEqual(py("scrub_check.py", q).returncode, 0)

    def test_secret_shapes(self):
        token = "gh" + "p_" + "A1b2C3d4E5f6G7h8I9j0K1l2M3n4O5p6Q7r8"
        p = self.write("a.md", f"token {token}\n")
        r = py("scrub_check.py", p)
        self.assertEqual(r.returncode, 1)
        self.assertIn("[secret]", r.stdout)

    def test_binary_file(self):
        p = os.path.join(self.tmp, "b.bin")
        with open(p, "wb") as f:
            f.write(b"\xff\xfe\x00\x01")
        self.assertEqual(py("scrub_check.py", p).returncode, 1)
        self.assertEqual(py("scrub_check.py", "--allow-binary", p).returncode, 0)

    def test_folder_includes_hidden_files(self):
        self.write("pkt/.hidden.md", "bluebird\n")
        terms = self.write("terms.txt", "bluebird\n")
        r = py("scrub_check.py", "--terms", terms, os.path.join(self.tmp, "pkt"))
        self.assertEqual(r.returncode, 1)


class MakePacket(Temp):
    def test_ready_packet_and_record_outside(self):
        a = self.write("src/a.md", "statement notes\n")
        b = self.write("src/b.lean", "theorem t : True := trivial\n")
        terms = self.write("terms.txt", "bluebird\n")
        prompt = self.write("prompt.md", "Review the files.\n")
        out = os.path.join(self.tmp, "packet")
        r = py("make_packet.py", "--out", out, "--terms", terms, "--prompt", prompt, a, f"{b}=proof.lean")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(sorted(os.listdir(out)), ["a.md", "proof.lean"])
        rec = load_json(out + ".record.json")
        self.assertEqual(rec["status"], "READY")
        digest = hashlib.sha256(read_bytes(b)).hexdigest()
        self.assertIn(digest, [f["sha256"] for f in rec["files"]])
        self.assertFalse(os.access(os.path.join(out, "a.md"), os.W_OK))

    def test_hits_make_it_not_ready(self):
        a = self.write("src/a.md", "draft in /home/you/bluebird\n")
        terms = self.write("terms.txt", "bluebird\n")
        out = os.path.join(self.tmp, "packet")
        r = py("make_packet.py", "--out", out, "--terms", terms, a)
        self.assertEqual(r.returncode, 1)
        self.assertEqual(load_json(out + ".record.json")["status"], "NOT READY")

    def test_prompt_is_scrubbed_too(self):
        a = self.write("src/a.md", "clean\n")
        terms = self.write("terms.txt", "bluebird\n")
        prompt = self.write("prompt.md", "Context: the Bluebird project.\n")
        r = py("make_packet.py", "--out", os.path.join(self.tmp, "p"), "--terms", terms, "--prompt", prompt, a)
        self.assertEqual(r.returncode, 1)

    def test_no_terms_is_not_ready(self):
        a = self.write("src/a.md", "clean\n")
        r = py("make_packet.py", "--out", os.path.join(self.tmp, "p"), a)
        self.assertEqual(r.returncode, 1)
        self.assertIn("NOT READY", r.stdout)

    def test_refuses_existing_folder_and_bad_names(self):
        a = self.write("src/a.md", "clean\n")
        terms = self.write("terms.txt", "x-term\n")
        os.makedirs(os.path.join(self.tmp, "exists"))
        self.assertEqual(py("make_packet.py", "--out", os.path.join(self.tmp, "exists"), "--terms", terms, a).returncode, 2)
        for bad in [f"{a}=../x.md", f"{a}=.hidden", f"{a}=/abs.md", f"{a}=sub/.env", f"{a}=sub//x.md"]:
            r = py("make_packet.py", "--out", os.path.join(self.tmp, "p2"), "--terms", terms, bad)
            self.assertEqual(r.returncode, 2, bad)
        r = py("make_packet.py", "--out", os.path.join(self.tmp, "p3"), "--terms", terms, a, a)
        self.assertEqual(r.returncode, 2)
        r = py("make_packet.py", "--out", os.path.join(self.tmp, "p4"), "--terms", terms, os.path.join(self.tmp, "src"))
        self.assertEqual(r.returncode, 2)

    def test_missing_term_file_leaves_nothing_behind(self):
        a = self.write("src/a.md", "clean\n")
        out = os.path.join(self.tmp, "p")
        r = py("make_packet.py", "--out", out, "--terms", os.path.join(self.tmp, "no-terms.txt"), a)
        self.assertEqual(r.returncode, 2)
        self.assertIn("no such term file", r.stderr)
        self.assertFalse(os.path.exists(out))


class RunReview(Temp):
    def setUp(self):
        super().setUp()
        self.packet = os.path.join(self.tmp, "packet")
        os.makedirs(self.packet)
        self.write("packet/statement.lean", "theorem main : True := sorry\n")
        self.prompt = self.write("prompt.md", "Verdict on the first line.\n")

    def review(self, out, *cmd, extra=()):
        return py("run_review.py", "--packet", self.packet, "--prompt", self.prompt, "--out",
                  os.path.join(self.tmp, out), "--verdicts", VERDICTS, *extra, "--", *cmd)

    def test_verdict_recorded(self):
        r = self.review("r1", sys.executable, FAKE, "GENUINE")
        self.assertEqual(r.returncode, 0, r.stderr)
        rec = load_json(os.path.join(self.tmp, "r1", "review.json"))
        self.assertEqual(rec["verdict"], "GENUINE")
        self.assertIn("statement.lean", rec["inputs"]["packet"])

    def test_markdown_and_label_are_ignored(self):
        r = self.review("r2", sys.executable, "-c", "print('**Verdict: weak-but-honest** as stated')")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout.strip(), "WEAK-BUT-HONEST")

    def test_unknown_verdict_is_rejected(self):
        r = self.review("r3", sys.executable, FAKE, "PROBABLY-FINE")
        self.assertEqual(r.returncode, 1)
        self.assertFalse(os.path.exists(os.path.join(self.tmp, "r3", "review.json")))

    def test_prefix_of_a_word_is_not_a_verdict(self):
        r = self.review("r3b", sys.executable, "-c", "print('GENUINELY unclear')")
        self.assertEqual(r.returncode, 1)

    def test_longest_verdict_wins_and_last_line(self):
        code = "print('Report'); print(); print('PUBLISH AFTER FIXES (two minor items)')"
        r = py("run_review.py", "--packet", self.packet, "--prompt", self.prompt, "--out",
               os.path.join(self.tmp, "r4"), "--verdicts", "PUBLISH,PUBLISH AFTER FIXES,DO NOT PUBLISH",
               "--verdict-line", "last", "--", sys.executable, "-c", code)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout.strip(), "PUBLISH AFTER FIXES")

    def test_changed_packet_is_rejected(self):
        code = "import os; os.chmod('statement.lean', 0o644); open('statement.lean', 'a').write('-- edited\\n'); print('GENUINE')"
        r = self.review("r5", sys.executable, "-c", code)
        self.assertEqual(r.returncode, 1)
        self.assertIn("changed", r.stderr)

    def test_failed_reviewer_is_rejected(self):
        r = self.review("r6", sys.executable, "-c", "print('GENUINE'); raise SystemExit(3)")
        self.assertEqual(r.returncode, 1)

    def test_reply_file_placeholder(self):
        code = "import sys; open(sys.argv[1], 'w').write('DEGENERATE\\nedge case\\n'); print('progress log')"
        r = self.review("r7", sys.executable, "-c", code, "{reply}", extra=("--reply-file", "answer.md"))
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout.strip(), "DEGENERATE")
        self.assertTrue(os.path.isfile(os.path.join(self.tmp, "r7", "stdout.log")))

    def test_timeout(self):
        r = self.review("r8", sys.executable, "-c", "import time; time.sleep(30)", extra=("--timeout", "1"))
        self.assertEqual(r.returncode, 1)
        self.assertIn("stopped", r.stderr)

    def test_existing_record_is_not_overwritten(self):
        self.assertEqual(self.review("r9", sys.executable, FAKE, "GENUINE").returncode, 0)
        self.assertEqual(self.review("r9", sys.executable, FAKE, "MISPRINT").returncode, 2)

    def test_out_inside_packet_is_refused(self):
        r = py("run_review.py", "--packet", self.packet, "--prompt", self.prompt, "--out",
               os.path.join(self.packet, "out"), "--verdicts", VERDICTS, "--", sys.executable, FAKE, "GENUINE")
        self.assertEqual(r.returncode, 2)


class MergeVerdicts(Temp):
    def record(self, name, verdict, inputs):
        d = os.path.join(self.tmp, name)
        os.makedirs(d)
        with open(os.path.join(d, "review.json"), "w") as f:
            json.dump({"reviewer": name, "verdict": verdict, "inputs": inputs, "finished_utc": "t"}, f)
        return d

    def test_agree_disagree_mismatch_missing(self):
        same = {"packet": {"a": "1"}, "prompt": "2"}
        a = self.record("a", "GENUINE", same)
        b = self.record("b", "GENUINE", same)
        c = self.record("c", "DEGENERATE", same)
        d = self.record("d", "GENUINE", {"packet": {"a": "9"}, "prompt": "2"})
        self.assertEqual(py("merge_verdicts.py", a, b).returncode, 0)
        self.assertEqual(py("merge_verdicts.py", a, c).returncode, 3)
        self.assertEqual(py("merge_verdicts.py", a, d).returncode, 1)
        self.assertEqual(py("merge_verdicts.py", a, os.path.join(self.tmp, "none")).returncode, 1)


class Timestamps(Temp):
    def make_tree(self):
        self.write("work/a.md", "first\n")
        self.write("work/sub/b.lean", "theorem t : True := trivial\n")
        self.write("work/.git/config", "ignored\n")
        self.write("work/.hidden", "ignored\n")

    def test_manifest_root_archive_and_check(self):
        self.make_tree()
        out = os.path.join(self.tmp, "commit")
        r = py("timestamp_manifest.py", "--out", out, "--archive", "work", cwd=self.tmp)
        self.assertEqual(r.returncode, 0, r.stderr)
        manifest = read_bytes(os.path.join(out, "MANIFEST.sha256"))
        lines = manifest.decode().splitlines()
        self.assertEqual([l.split("  ", 1)[1] for l in lines], ["work/a.md", "work/sub/b.lean"])
        a_hash = hashlib.sha256(b"first\n").hexdigest()
        self.assertIn(f"{a_hash}  work/a.md", lines)
        root = hashlib.sha256(manifest).hexdigest()
        self.assertIn(f"root {root}", read_text(os.path.join(out, "ROOT.txt")))
        self.assertEqual(py("timestamp_manifest.py", "--check", out, "--archive").returncode, 0)
        with open(os.path.join(out, "MANIFEST.sha256"), "ab") as f:
            f.write(b"0" * 64 + b"  work/extra.md\n")
        self.assertEqual(py("timestamp_manifest.py", "--check", out).returncode, 1)

    def test_filters_and_refusals(self):
        self.make_tree()
        out = os.path.join(self.tmp, "c2")
        r = py("timestamp_manifest.py", "--out", out, "--ext", "lean", "work", cwd=self.tmp)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(read_text(os.path.join(out, "files.txt")), "work/sub/b.lean\n")
        self.assertEqual(py("timestamp_manifest.py", "--out", out, "work", cwd=self.tmp).returncode, 2)
        r = py("timestamp_manifest.py", "--out", os.path.join(self.tmp, "c3"), "--ext", "xyz", "work", cwd=self.tmp)
        self.assertEqual(r.returncode, 2)

    def test_missing_root_is_refused(self):
        self.make_tree()
        out = os.path.join(self.tmp, "c4")
        r = py("timestamp_manifest.py", "--out", out, "work", "notes", cwd=self.tmp)
        self.assertEqual(r.returncode, 2)
        self.assertIn("notes", r.stderr)
        self.assertFalse(os.path.exists(out))

    def test_check_archive_without_an_archive_fails_cleanly(self):
        self.make_tree()
        out = os.path.join(self.tmp, "c5")
        self.assertEqual(py("timestamp_manifest.py", "--out", out, "work", cwd=self.tmp).returncode, 0)
        r = py("timestamp_manifest.py", "--check", out, "--archive")
        self.assertEqual(r.returncode, 1)
        self.assertIn("FAIL archive", r.stdout)
        self.assertNotIn("Traceback", r.stderr)

    def test_prove_and_stamp_dry_run(self):
        self.make_tree()
        out = os.path.join(self.tmp, "commit")
        self.assertEqual(py("timestamp_manifest.py", "--out", out, "work", cwd=self.tmp).returncode, 0)
        sh = os.path.join(SCRIPTS, "timestamp.sh")
        r = run("bash", sh, "prove", out, os.path.join(self.tmp, "work", "a.md"), "work/a.md")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("work/a.md", r.stdout)
        other = self.write("other.md", "not committed\n")
        self.assertEqual(run("bash", sh, "prove", out, other).returncode, 1)
        r = run("bash", sh, "stamp", out, "--dry-run")
        self.assertEqual(r.returncode, 0)
        self.assertIn("would run", r.stdout)
        self.assertFalse(os.path.exists(os.path.join(out, "MANIFEST.sha256.ots")))


class CheckAxiomsScan(Temp):
    def scan(self, text):
        p = self.write("f.lean", text)
        r = py("check_axioms.py", "--scan-only", "--json", p)
        return r.returncode, json.loads(r.stdout)["scan"]

    def test_skip_kernel_fails(self):
        code, found = self.scan("set_option debug.skipKernelTC true\ntheorem t : False := sorry\n")
        self.assertEqual(code, 1)
        self.assertIn("disables kernel type checking", [f["message"] for f in found])

    def test_warnings_do_not_fail_the_scan(self):
        code, found = self.scan("theorem t : 1 = 1 := by native_decide\naxiom bad : False\n")
        self.assertEqual(code, 0)
        self.assertEqual(sorted(f["message"] for f in found),
                         ["declares an axiom", "uses native_decide (trusts compiled code)"])

    def test_comments_and_strings_are_ignored(self):
        code, found = self.scan('/- sorry /- nested sorry -/ -/\n-- native_decide\ndef s := "sorry"\n')
        self.assertEqual((code, found), (0, []))

    def test_missing_guard_file_is_a_usage_error(self):
        p = self.write("f.lean", "theorem t : True := trivial\n")
        r = py("check_axioms.py", p, "--theorem", "t", "--guard-file", os.path.join(self.tmp, "no-guard.txt"))
        self.assertEqual(r.returncode, 2)
        self.assertIn("no such guard file", r.stderr)


if __name__ == "__main__":
    unittest.main()

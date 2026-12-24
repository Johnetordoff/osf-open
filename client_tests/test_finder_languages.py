"""The Finders' own words in the six official UN languages. No network: replies are fixtures."""
import ast
import asyncio
import json
import os
import re
import subprocess
import sys
import unicodedata
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CORE = ROOT / "scripts/finders"
sys.path.insert(0, str(CORE))
import finder_core as core  # noqa: E402
import finder_text as text  # noqa: E402

OTHERS = text.LANGUAGES[1:]
SCRIPT = {"ar": "ARABIC", "zh": "CJK", "ru": "CYRILLIC"}
TITLE = "Études sur l’eau: مياه 水"


def constants(path, wanted):
    """Sentences that the code hands over: the first argument of say(), and values under the given names."""
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Call) and getattr(node.func, "id", None) == "say" and isinstance(node.args[0], ast.Constant):
            yield node.args[0].value
        pairs = (zip(node.keys, node.values) if isinstance(node, ast.Dict) else
                 [(ast.Constant(k.arg), k.value) for k in node.keywords] if isinstance(node, ast.Call) else [])
        for key, value in pairs:
            if isinstance(key, ast.Constant) and key.value in wanted and isinstance(value, ast.Constant):
                yield value.value


class Languages(unittest.TestCase):
    def setUp(self):
        saved = core.fetch
        self.addCleanup(setattr, core, "fetch", saved)
        self.addCleanup(text.choose)
        self.rows = [{"id": "10.17632/abcde12345.1", "type": "dois",
                      "relationships": {"client": {"data": {"type": "clients", "id": "bl.mendeley"}}},
                      "attributes": {"doi": "10.17632/abcde12345.1", "state": "findable", "titles": [{"title": TITLE}],
                                     "creators": [{"name": "Müller, Ü."}]}}, None]
        core.fetch = lambda url, *_args, **_kw: core.Response(200, {}, [json.dumps(
            {"data": self.rows if "?" in url else self.rows[0], "meta": {"total": 2}}).encode()])
        self.dispatch = core.dispatcher(core.repository_options(core.datacite_provider(
            key="m", name="Mendeley Data", idHelp="A PANGAEA DOI or doi.org link. Only public DataCite metadata is available.",
            client="bl.mendeley", prefix="10.17632", pattern=r"10\.17632/[a-z0-9.]+", canonical=str.lower, interval=0)))

    async def call(self, operation, **args):
        reply = await self.dispatch({"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                                     "params": {"name": "m_" + operation, "arguments": args}})
        return reply["result"]

    def ask(self, operation, **args):
        return asyncio.run(self.call(operation, **args))

    def test_every_sentence_has_five_translations(self):
        self.assertEqual(text.LANGUAGES, ("en", "ar", "zh", "fr", "ru", "es"))
        for english, others in text.TEXT.items():
            self.assertEqual(len(others), 5, english)
            for language, words in zip(OTHERS, others):
                with self.subTest(language=language, english=english):
                    self.assertNotEqual(words, english)
                    self.assertEqual(sorted(re.findall(r"\{\w+\}", words)), sorted(re.findall(r"\{\w+\}", english)))
                    self.assertFalse([c for c in words if unicodedata.category(c) in ("Cc", "Cf")], "hidden characters")
                    if language in SCRIPT:
                        self.assertTrue(any(SCRIPT[language] in unicodedata.name(c, "") for c in words))
                    # Names, formats and argument names are not translated.
                    for name in re.findall(r"\b(?:DOI|JSON|HTTP|BibTeX|RIS|APA|ROR|GEO|limit|page|bibtex|https://doi\.org/)", english):
                        if name not in ("limit", "page") or "1–10" in english:
                            self.assertIn(name, words)

    def test_no_sentence_is_left_out(self):
        spoken = set(constants(CORE / "finder_core.py", ())) | set(constants(CORE / "lookup.py", ()))
        spoken |= {core.DRAFT_LABEL, core.UNAVAILABLE}
        spoken |= {"Missing " + k + "." for k in ("title", "publicationDate", "year", "version", "doi", "url", "publisher")}
        providers = [*ROOT.glob("plugins/finder-for-*/runtime.py"), CORE / "clinicaltrials.py", ROOT / "r1/build.py"]
        helps = {s for path in providers for s in constants(path, ("idHelp",))}
        self.assertGreaterEqual(len(helps), 11)
        self.assertEqual((spoken | helps) - text.TEXT.keys(), set())
        codes = ["network", "redirect", "offline", "format", "busy", "privateQuery", "draft", "invalid", "unavailable", "schema",
                 "too large", "http500", None]
        explain = core.error_handler("A PANGAEA DOI or doi.org link. Only public DataCite metadata is available.", "Example")
        for language in OTHERS:
            text.choose("en")
            english = [explain(core.FinderError(code)) for code in codes]
            text.choose(language)
            self.assertFalse(set(english) & {explain(core.FinderError(code)) for code in codes}, language)

    def test_messages_follow_the_language_and_records_do_not(self):
        plain = self.ask("search", query="water")["structuredContent"]
        self.assertNotIn("language", plain)
        self.assertEqual(plain["warnings"], ["Unverified results omitted from this page (1)."])
        english = self.ask("cite", id="10.17632/abcde12345.1")["structuredContent"]
        for language in OTHERS:
            with self.subTest(language=language):
                found = self.ask("search", query="water", language=language)["structuredContent"]
                self.assertEqual((found["language"], found["direction"]), (language, "rtl" if language == "ar" else "ltr"))
                self.assertEqual(found["records"], plain["records"])
                self.assertEqual(found["records"][0]["title"], TITLE)
                self.assertIn("1", found["warnings"][0])
                self.assertNotEqual(found["warnings"], plain["warnings"])
                cited = self.ask("cite", id="10.17632/abcde12345.1", language=language)["structuredContent"]
                self.assertEqual(cited["citation"], english["citation"])
                self.assertEqual(len(cited["warnings"]), len(english["warnings"]))
                self.assertFalse(set(cited["warnings"] + cited["limitations"]) & set(english["warnings"] + english["limitations"]))
                bad = self.ask("record", id="nonsense", language=language)
                self.assertTrue(bad["isError"])
                self.assertIn(text.TEXT["A PANGAEA DOI or doi.org link. Only public DataCite metadata is available."]
                              [OTHERS.index(language)], bad["content"][0]["text"])
        self.assertTrue(self.ask("search", query="water", language="de")["isError"], "an unknown language is not guessed")

    def test_simultaneous_answers_never_mix_languages(self):
        async def body():
            jobs = [self.call("search", query="water", language=text.LANGUAGES[i % 6]) for i in range(24)]
            return await asyncio.gather(*(asyncio.ensure_future(j) for j in jobs))
        for i, reply in enumerate(asyncio.run(body())):
            language = text.LANGUAGES[i % 6]
            text.choose(language)
            self.assertEqual(reply["structuredContent"]["warnings"],
                             [text.say("Unverified results omitted from this page ({count}).", count=1)])

    def test_a_lasting_choice_applies_where_a_request_names_none(self):
        code = "import finder_text as t; t.choose(); a = t.spoken(); t.choose('fr'); print(a['language'], t.spoken()['language'])"
        for kept, expected in (("ar", "ar fr"), ("zh-Hans", "zh fr"), ("de", "en fr"), ("", "en fr")):
            out = subprocess.run([sys.executable, "-B", "-c", code], cwd=CORE, text=True, capture_output=True, check=True,
                                 env=dict(os.environ, OPEN_SCHOLARSHIP_LANGUAGE=kept, PYTHONIOENCODING="utf-8")).stdout
            self.assertEqual(out.strip(), expected)

    def test_every_tool_offers_the_choice(self):
        for tool in core.repository_tools("m", "Mendeley Data", "A DOI."):
            option = tool["inputSchema"]["properties"]["language"]
            self.assertEqual((tuple(option["enum"]), option["default"]), (text.LANGUAGES, "en"))
            self.assertNotIn("language", tool["inputSchema"]["required"])


if __name__ == "__main__":
    unittest.main()

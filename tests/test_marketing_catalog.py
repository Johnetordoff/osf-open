"""Offline checks of the shared research catalog. No provider or user data."""
from html.parser import HTMLParser
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
import os
from pathlib import Path
import secrets
import shutil
import subprocess
import tempfile
import time
import unittest

PAGE = (Path(__file__).resolve().parents[1] / "marketing/index.html").read_text(encoding="utf-8")


class Catalog(HTMLParser):
    def __init__(self):
        super().__init__()
        self.english = {}
        self.translations = {}
        self.tools = []
        self.languages = set()
        self.untranslated = []
        self.tag, self.attrs = "", {}

    def handle_starttag(self, tag, attrs):
        self.tag, self.attrs = tag, dict(attrs)
        if tag == "a" and self.attrs.get("href") == "https://openscholarshipframework.org/about/":
            self.attrs["data-i18n"] = "about"
        if tag == "article":
            self.tools.append(self.attrs["data-tool"])
        if tag == "option":
            self.languages.add(self.attrs["value"])

    def handle_endtag(self, tag):
        self.tag, self.attrs = "", {}

    def handle_data(self, data):
        if not data.strip():
            return
        if self.attrs.get("id") == "translations":
            self.translations = json.loads(data)
        elif "data-i18n" in self.attrs:
            key = self.attrs["data-i18n"]
            if self.english.setdefault(key, data) != data:
                raise ValueError("Different source text for " + key)
        elif self.tag not in {"style", "script", "option"} and any(c.isalpha() for c in data):
            if self.attrs.get("lang") != "en" or self.attrs.get("dir") != "ltr":
                self.untranslated.append(data)


# Exercise the actual selector in an iframe at each exact width. Keep checks
# local even if a link or remote asset gets added to the production page.
CHECK = """
<!doctype html><meta charset="utf-8"><body>
<iframe style="border:0" height="640" width="320"></iframe>
<script>
const frame = document.querySelector("iframe");
frame.onload = async () => {
  let count = 0;
  let error = "";
  try {
    const d = frame.contentDocument;
    const root = d.documentElement;
    const picker = d.getElementById("language");
    const strings = JSON.parse(d.getElementById("translations").textContent);
    const nodes = Array.from(d.querySelectorAll("[data-i18n]"));
    const links = () => Array.from(d.querySelectorAll("main a"), a => a.href).join(" ");
    const original = links();
    if (picker.offsetWidth === 0 || root.lang !== "de") throw Error("automatic selection");
    for (const summary of d.querySelectorAll("summary")) summary.click();
    if (d.querySelector("details:not([open])")) throw Error("disclosure");
    for (const code of [...Object.keys(strings), "en"]) {
      picker.value = code;
      picker.dispatchEvent(new Event("change"));
      if (root.lang !== code || root.dir !== (code === "ar" ? "rtl" : "ltr"))
        throw Error("language or direction: " + code);
      if (code === "en" ? d.title !== "Open Scholarship · Research plugins" :
          !nodes.every(e => e.textContent === strings[code][e.dataset.i18n]))
        throw Error("untranslated text: " + code);
      const about = d.querySelector("#independence a");
      if (about.pathname !== (["es","fr"].includes(code) ? "/" + code + "/about/" : "/about/"))
        throw Error("About link: " + code);
      if (links() !== original || d.querySelector("details:not([open])"))
        throw Error("lost links or disclosure state");
      await d.fonts.ready;
      for (const [width, height, scale, expand] of [
        [320,640,100],[390,844,100],[768,1024,100],[1024,768,100],
        [1440,900,100],[2560,1080,100],[320,640,200],[320,640,100,true]
      ]) {
        if (expand) {
          for (const el of nodes) {
            const chars = Array.from(el.textContent);
            el.textContent += chars.slice(0, Math.ceil(chars.length / 2)).join("");
          }
        }
        frame.width = width;
        frame.height = height;
        root.style.fontSize = scale + "%";
        void frame.offsetWidth;
        if (frame.contentWindow.innerWidth !== width || root.scrollWidth > root.clientWidth + 1)
          throw Error("width: " + [code,width,scale,!!expand]);
        count++;
      }
    }
  } catch (e) { error = String(e); }
  await fetch("__PREFIX__/result", {method:"POST",body:JSON.stringify({count,error})});
};
frame.src = "__PREFIX__/catalog";
</script>
"""


class CatalogTests(unittest.TestCase):
    def setUp(self):
        self.page = Catalog()
        self.page.feed(PAGE)
        self.page.close()

    def test_all_locales_match_the_english_text(self):
        page = self.page
        self.assertFalse(page.untranslated)
        self.assertEqual(page.languages, {"en", *page.translations})
        self.assertTrue({"de", "ar", "zh-Hans", "fr", "ru", "es"} <= page.languages)
        for code, messages in page.translations.items():
            with self.subTest(code=code):
                self.assertEqual(messages.keys(), page.english.keys())
                self.assertTrue(all(isinstance(m, str) and m.strip() for m in messages.values()))

    def test_every_card_has_a_description_and_question(self):
        self.assertTrue({"osf", "zenodo", "figshare", "dryad", "pangaea",
                         "mendeley", "harvard"} <= set(self.page.tools))
        self.assertEqual(len(self.page.tools), len(set(self.page.tools)))
        for name in self.page.tools:
            self.assertIn(name, self.page.english)
            self.assertIn(name + "Prompt", self.page.english)

    def test_language_switch_and_layout(self):
        # Use an already-installed browser only. WebKitGTK is not iPhone Safari.
        webkit = Path("/usr/lib/x86_64-linux-gnu/webkit2gtk-4.1/MiniBrowser")
        chrome = shutil.which("google-chrome") or shutil.which("chromium")
        token = "/" + secrets.token_hex(16)
        page = PAGE.replace("<head>", """<head><script>
            Object.defineProperty(navigator, "languages", {value:["xx", "de-AT"]});
            </script>""")
        result = {}

        class Server(BaseHTTPRequestHandler):
            timeout = 3

            def log_message(self, *args):
                pass

            def do_GET(self):
                if self.path not in (token, token + "/catalog"):
                    return self.send_error(404)
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Security-Policy",
                                 "default-src 'self' 'unsafe-inline'; img-src 'none'")
                self.end_headers()
                content = CHECK.replace("__PREFIX__", token) if self.path == token else page
                self.wfile.write(content.encode())

            def do_POST(self):
                if self.path != token + "/result":
                    return self.send_error(404)
                result.update(json.loads(self.rfile.read(min(4096, int(self.headers['Content-Length'])))))
                self.send_response(204)
                self.end_headers()

        with tempfile.TemporaryDirectory() as profile, HTTPServer(("127.0.0.1", 0), Server) as server:
            if webkit.is_file() and os.environ.get("DISPLAY"):
                cmd = [str(webkit), "-p", "--profile-dir=" + profile]
            elif chrome:
                cmd = [chrome, "--headless", "--no-first-run", "--disable-background-networking",
                       "--user-data-dir=" + profile]
            else:
                self.skipTest("Requires local Chromium or WebKitGTK with a display")
            cmd.append(f"http://127.0.0.1:{server.server_port}{token}")
            server.timeout = 0.2
            end = time.monotonic() + 20
            with subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL) as proc:
                try:
                    while not result and proc.poll() is None and time.monotonic() < end:
                        server.handle_request()
                finally:
                    proc.terminate()
                    try:
                        proc.wait(timeout=4)
                    except subprocess.TimeoutExpired:
                        proc.kill()
            self.assertTrue(result, "Browser failed to report a result")
            self.assertFalse(result["error"], result)
            self.assertEqual(result["count"], len(self.page.languages) * 8)


if __name__ == "__main__":
    unittest.main()

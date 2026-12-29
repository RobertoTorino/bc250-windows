# SPDX-License-Identifier: GPL-3.0-or-later
"""The article keeps up with the portal: a line for every app and category of portal/apps.toml, the links, the
stills, the license and the disclaimer from the README, and only the portal's apps (no development app)."""

from __future__ import annotations

import json
import re
import tomllib
from pathlib import Path

from nexus_website import CHECKOUT, article, peaks
from nexus_website.scores import average

APPS_TOML = CHECKOUT / "portal" / "apps.toml"
APPS = """[apps.fan]
name = "Win Fan Control"
category = "sustainable"
changes_board = true

[apps.quickfix]
name = "Win Quickfix"
category = "system"

[[apps.quickfix.quickfixes]]
name = "First fix"

[apps.gone]
name = "Win Gone"
category = "system"
withdrawn = "Taken back."
"""
LINES = "| fan | Stay cool under load. |\n| quickfix | Always installed. |\n"


def suite_with_apps(tmp_path, monkeypatch):
    """A checkout whose portal has apps, and the copy with a line for each in place of the suite's own lines. The
    rest is the checkout's own (the portal's package and pictures, core's fonts, the README)."""
    root = tmp_path / "suite"
    (root / "portal").mkdir(parents=True)
    (root / "portal" / "apps.toml").write_text(APPS, encoding="utf-8")
    for name in ("core", "README.md", "docs"):
        (root / name).symlink_to(CHECKOUT / name)
    for path in (CHECKOUT / "portal").iterdir():
        if path.is_dir():
            (root / "portal" / path.name).symlink_to(path)
    copy = tmp_path / "copy-with-apps.md"
    table = "| App | Line |\n|---|---|\n"
    copy.write_text(re.sub(r"^\| App \| Line \|\n\|---\|---\|\n(\|.*\n)*", lambda _: table + LINES,
                           article.COPY.read_text(encoding="utf-8"), flags=re.M), encoding="utf-8")
    monkeypatch.setattr(article, "COPY", copy)
    return root, copy


def test_copy_has_a_line_for_every_app_and_category():
    """A new app in the portal fails here until copy.md has its line (owner, 25-11-2026: kept in sync)."""
    assert article.missing() == []


def test_missing_names_an_app_without_a_line_and_a_line_for_nothing(tmp_path, monkeypatch):
    root, with_apps = suite_with_apps(tmp_path, monkeypatch)
    assert article.missing(root, with_apps) == []
    first, last = article.apps(root)[0].key, article.apps(root)[-1].key
    copy = with_apps.read_text(encoding="utf-8")
    copy = re.sub(rf"^\| {first} \|.*\n", "", copy, flags=re.M).replace(f"| {last} |", "| gone |")
    path = tmp_path / "copy.md"
    path.write_text(copy, encoding="utf-8")
    problems = article.missing(root, path)
    assert f"No line for the app {first}." in problems
    assert f"No line for the app {last}." in problems
    assert "A line for gone, which the portal does not have." in problems


def test_every_part_of_the_copy_is_there():
    words = article.read_copy()
    assert all(words.get(name) for name in article.SECTIONS)


def test_the_page_shows_every_portal_app_and_no_development_app(tmp_path, monkeypatch):
    page = article.build().html
    data = tomllib.loads(APPS_TOML.read_text(encoding="utf-8")).get("apps", {})
    for key, entry in data.items():
        if not entry.get("withdrawn"):
            assert f'href="{article.SUITE_MANUAL_URL}apps/{key}/"' in page
    dev_names = [re.search(r'^APP_NAME = "([^"]+)"', init.read_text(encoding="utf-8"), re.M)
                 for init in (CHECKOUT / "dev").glob("*/*/__init__.py")]
    for found in filter(None, dev_names):
        assert found.group(1) not in page
    with_apps = article.build(suite_with_apps(tmp_path, monkeypatch)[0]).html
    assert [f'href="{article.SUITE_MANUAL_URL}apps/{key}/"' in with_apps for key in ("fan", "quickfix", "gone")] == [
        True, True, False]                                              # a withdrawn app has no card


def test_the_article_gives_no_count_of_apps():
    """A count goes out of date (owner, 25-12-2026): the ecosystem's lines stand where the counts stood."""
    page = article.build().html
    assert not re.search(r"\d+ (apps|categories|quickfixes)\b", page, flags=re.I) and "{apps}" not in page
    assert "<p>A Smart Ecosystem.</p>" in page
    assert '<p><span class="mark">*</span> Developers have access to a second portal.</p>' in page


def test_the_page_links_the_release_the_wiki_the_video_and_github():
    page = article.build().html
    assert f'href="{article.SUITE_REPO_URL}/releases/latest"' in page
    assert f'href="{article.SUITE_MANUAL_URL}"' in page
    assert f'href="{article.SUITE_MANUAL_URL}portal-tour/"' in page
    # Watch the tour and the poster play the video itself, not its wiki page (owner, 26-11-2026)
    assert page.count(f'href="{article.SUITE_MANUAL_URL}videos/portal-tour.mp4"') == 4      # the hero, See it in action, Get it
    assert page.count(f'href="{article.SUITE_MANUAL_URL}portal-tour/"') == 1               # the footer's link
    assert f'href="{article.SUITE_REPO_URL}"' in page


def test_the_license_and_the_disclaimer_are_the_readmes():
    page = article.build().html
    for heading in ("License", "Disclaimer"):
        paragraphs = article.readme_section(heading)
        assert paragraphs
        assert article.inline(paragraphs[0]) in page
    assert "is not affiliated with, endorsed by, or sponsored by AMD" in page


def test_a_readme_link_points_at_the_repository():
    assert article.inline("See [LICENSE](LICENSE).") == (
        f'See <a href="{article.SUITE_REPO_URL}/blob/main/LICENSE">LICENSE</a>.')


def test_the_changes_board_mark_follows_apps_toml(tmp_path, monkeypatch):
    for root, manifest in ((CHECKOUT, APPS_TOML.read_text(encoding="utf-8")),
                           (suite_with_apps(tmp_path, monkeypatch)[0], APPS)):
        page = article.build(root).html
        cards = re.findall(r'<a class="card[^"]*" href="[^"]*apps/([a-z0-9]+)/">(.*?)</a>', page, flags=re.S)
        data = tomllib.loads(manifest).get("apps", {})
        for key, card in cards:
            assert ("Changes the board" in card) == bool(data[key].get("changes_board")), key
    assert [key for key, _card in cards] == ["fan", "quickfix"]


def test_the_driver_card_comes_first_with_the_nagi_logo(tmp_path, monkeypatch):
    """Two cards high, with the logo and its license (owner, 19-12-2026). Without the driver there is no logo."""
    page = article.build()
    graphics = page.html[page.html.index('id="graphics"'):]
    assert re.search(r'class="card[^"]*" href="[^"]*apps/([a-z0-9]+)/"', graphics).group(1) == "driver"
    assert page.html.count('class="card card--tall"') == 1 and page.html.count('alt="Nagi"') == 2
    license_text = page.files[f"images/{article.NAGI}-LICENSE.txt"].read_text(encoding="utf-8")
    assert "Required Notice: Copyright (c) 2026 D-Ogi" in license_text
    assert 'alt="Nagi"' not in article.build(suite_with_apps(tmp_path, monkeypatch)[0]).html


def test_stills_and_hero_go_along_when_there_are_some(tmp_path):
    shots = tmp_path / "shots"
    shots.mkdir()
    for name in ("sustainable", "settings"):
        (shots / f"{name}.webp").write_bytes(b"RIFF")
    hero = tmp_path / "hero.webp"
    page = article.build(shot_folder=shots, hero=hero)
    assert "images/portal-sustainable.webp" in page.files and "images/portal-gaming.webp" not in page.files
    assert "hero--placeholder" in page.html                 # no hero picture: the drawn placeholder
    hero.write_bytes(b"RIFF")
    page = article.build(shot_folder=shots, hero=hero)
    assert "hero--placeholder" not in page.html and page.files["images/hero.webp"] == hero


def test_write_puts_every_file_beside_the_page(tmp_path):
    built = article.build()
    page = article.write(built, tmp_path / "out")
    assert page.read_text(encoding="utf-8") == built.html
    assert all((tmp_path / "out" / name).is_file() for name in built.files)
    for target in re.findall(r'(?:src|href)="((?!https?:|data:|#)[^"]+)"', built.html):
        assert (tmp_path / "out" / target.partition("?")[0]).is_file(), target


def test_every_file_of_the_page_exists():
    assert all(Path(source).is_file() for source in article.build().files.values())


def test_every_link_between_the_pages_leads_to_a_file(tmp_path):
    """The preview and the website: a tab of the menu bar, a picture and a style sheet are all there (owner, 29-12-2026)."""
    built = article.build()
    article.write(built, tmp_path)
    for name in ("index.html", *built.pages):
        page = tmp_path / name
        html = page.read_text(encoding="utf-8")
        assert 'scores.html"' in html and 'trend.html"' in html, name
        for link in re.findall(r'(?:src|href)="(?!https?:|data:|mailto:|#)([^"#]+)', html):
            assert (page.parent / link.partition("?")[0]).is_file(), f"{name}: {link}"


def test_a_new_style_file_gets_a_new_link(tmp_path, monkeypatch):
    """No browser shows a new page with the style file it kept of the old one (owner, 29-12-2026)."""
    old = article.style_link()
    built = article.build()
    assert all(f'href="{old}"' in html for html in (built.html, built.pages["scores.html"], built.pages["trend.html"]))
    changed = tmp_path / "article.css"
    changed.write_bytes(article.STYLE.read_bytes() + b"/* new */")
    monkeypatch.setattr(article, "STYLE", changed)
    assert article.style_link() != old and f'href="{article.style_link()}"' in article.build().html


def test_the_quickfix_card_has_only_its_line_from_the_copy(tmp_path, monkeypatch):
    """The quickfix card is like every other card: its one line from copy.md, no list of names under it (owner,
    26-11-2026)."""
    root, copy = suite_with_apps(tmp_path, monkeypatch)
    page = article.build(root).html
    card = re.search(r'<a class="card" href="[^"]*apps/quickfix/">(.*?)</a>', page, flags=re.S).group(1)
    assert re.findall(r"<p>(.*?)</p>", card) == [
        article.inline(article.table(article.read_copy(copy)["Apps"])["quickfix"])]


def test_and_more_sits_above_the_safety_band():
    page = article.build().html
    assert page.index('<section class="more">') < page.index('<section class="safety">')
    assert page.count('<ul class="chips"><li>') == 1


def test_changes_and_publish_touch_only_the_articles_files(tmp_path):
    built = article.build()
    site = tmp_path / "site"
    site.mkdir()
    (site / ".nojekyll").write_text("")
    (site / "README.md").write_text("mine")
    assert "index.html" in article.changes(built, site)
    (site / "images").mkdir()
    (site / "images" / "gone.webp").write_bytes(b"old")
    changed = article.publish(built, site)
    assert "images/gone.webp" in changed and not (site / "images" / "gone.webp").exists()
    assert article.changes(built, site) == []                    # published: nothing left to change
    assert (site / ".nojekyll").exists() and (site / "README.md").read_text() == "mine"
    assert (site / "index.html").read_text(encoding="utf-8") == built.html


def test_publish_commands_commit_every_change_in_the_folder_and_push(tmp_path):
    """Run against a local bare repository: the commit has the article's files and the folder's other changes, its
    message, and reaches the remote (owner, 15-12-2026: the CHANGELOG needed a commit by hand)."""
    import subprocess

    remote, site = tmp_path / "remote.git", tmp_path / "site"
    git = ["git", "-c", "user.name=Test", "-c", "user.email=test@example.invalid"]
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(remote)], check=True)
    subprocess.run(["git", "clone", "-q", str(remote), str(site)], check=True, capture_output=True)
    (site / ".nojekyll").write_text("")
    (site / "CHANGELOG").write_text("start")
    subprocess.run([*git, "-C", str(site), "add", ".nojekyll", "CHANGELOG"], check=True)
    subprocess.run([*git, "-C", str(site), "commit", "-qm", "start"], check=True)
    subprocess.run([*git, "-C", str(site), "push", "-q", "-u", "origin", "main"], check=True, capture_output=True)
    (site / "CHANGELOG").write_text("an entry")
    article.publish(article.build(), site)
    for command in article.publish_commands(site):
        subprocess.run([command[0], *git[1:], *command[1:]], check=True, capture_output=True)
    log = subprocess.run(["git", "-C", str(remote), "log", "-1", "--format=%s", "--name-only"],
                         capture_output=True, text=True, check=True).stdout
    assert log.splitlines()[0] == "see the changelog"
    assert "index.html" in log and "article.css" in log and "CHANGELOG" in log


def test_unsent_lists_what_github_lacks_until_the_push(tmp_path):
    """An Export into the website's folder writes the article without a commit (owner, 30-11-2026: the app said
    Up to date). Until the push, those files still count, and a commit already made leaves only the push."""
    import subprocess

    remote, site = tmp_path / "remote.git", tmp_path / "site"
    git = ["git", "-c", "user.name=Test", "-c", "user.email=test@example.invalid", "-C", str(site)]
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(remote)], check=True)
    subprocess.run(["git", "clone", "-q", str(remote), str(site)], check=True, capture_output=True)
    (site / ".nojekyll").write_text("")
    subprocess.run([*git, "add", ".nojekyll"], check=True)
    subprocess.run([*git, "commit", "-qm", "start"], check=True)
    subprocess.run([*git, "push", "-q", "-u", "origin", "main"], check=True, capture_output=True)
    assert article.unsent(site) == [] and not article.uncommitted(site)
    built = article.build()
    article.publish(built, site)                                   # as Export does: written, not committed
    assert article.changes(built, site) == []
    assert "index.html" in article.unsent(site) and article.uncommitted(site)
    subprocess.run([*git, "add", "-A"], check=True)
    subprocess.run([*git, "commit", "-qm", "article"], check=True)
    assert "index.html" in article.unsent(site) and not article.uncommitted(site)
    assert [command[3] for command in article.publish_commands(site, commit=False)] == ["push"]
    subprocess.run([*git, "push", "-q"], check=True, capture_output=True)
    assert article.unsent(site) == []
    (site / "CHANGELOG").write_text("an entry")                   # not the article's, and it counts
    assert article.unsent(site) == ["CHANGELOG"] and article.uncommitted(site)


def test_unsent_is_empty_without_git(tmp_path):
    assert article.unsent(tmp_path) == [] and not article.uncommitted(tmp_path)


def test_each_headline_line_in_the_copy_is_a_line_on_the_page(tmp_path, monkeypatch):
    """copy.md sets where the headline breaks: a line there is a line on the page (owner, 25-11-2026)."""
    copy = re.sub(r"(## Headline\n\n(?:<!--.*?-->\n\n)?).*?\n\n", r"\1One portal. Every part\nof your board.\n\n",
                  article.COPY.read_text(encoding="utf-8"), count=1, flags=re.S)
    path = tmp_path / "copy.md"
    path.write_text(copy, encoding="utf-8")
    monkeypatch.setattr(article, "COPY", path)
    html = article.build().html
    assert "<h1>One portal. Every part<br>of your board.</h1>" in html
    assert '<p class="hero__powered">Powered by <img' in html               # the Nagi logo under the headline


def test_the_specs_row_has_its_numbers_and_their_notes(tmp_path, monkeypatch):
    """The board's numbers sit under the hero, a label with asterisks has its note at the bottom (owner,
    26-11-2026), and a copy.md without the "Specs" part has no row."""
    plain = re.sub(r"## Specs.*?(?=## Ecosystem)", "", article.COPY.read_text(encoding="utf-8"), flags=re.S)
    copy = tmp_path / "copy.md"
    copy.write_text(plain.replace("## Portal", "## Specs\n\n- 3.5 GHz\n- 40 COMPUTE UNITS*\n- 2 TB**\n\n"
                                  "## Spec notes\n\n- * In theory.\n- ** An example.\n\n## Portal"), encoding="utf-8")
    monkeypatch.setattr(article, "COPY", copy)
    assert article.specs(article.read_copy(copy)["Specs"]) == [("3.5", "GHz", ""), ("40", "COMPUTE UNITS", "*"),
                                                               ("2", "TB", "**")]
    page = article.build().html
    assert page.index("</header>") < page.index('class="band band--specs"') < page.index("A Smart Ecosystem.")
    assert '<span>COMPUTE UNITS<sup><a href="#spec-notes">*</a></sup></span>' in page
    assert page.index('id="spec-notes"') > page.index("<h4>Disclaimer</h4>")
    assert '<p><span class="mark">**</span> An example.</p>' in page
    copy.write_text(plain, encoding="utf-8")
    page = article.build().html
    assert "band--specs" not in page and "spec-notes" not in page


def test_the_newest_report_is_the_third_page_with_the_menu_bar(tmp_path):
    """The benchmark reports in results/: the newest is the site's third page, with the menu bar on top, and the
    article links it (owner, 22-12-2026). Without a report there is no third page."""
    results = tmp_path / "results"
    results.mkdir()
    for name in ("benchmark-2026-11.html", "benchmark-2026-12.html", "notes.html"):
        (results / name).write_text("<!DOCTYPE html><html><head></head><body><p>report</p></body></html>",
                                    encoding="utf-8")
    page = article.build(results=results)
    third = page.pages["results/benchmark-2026-12.html"]
    assert '<nav class="site">' in third and third.index('<nav class="site">') < third.index("<p>report</p>")
    assert 'class="on" href="../results/benchmark-2026-12.html"' in third
    assert "results/benchmark-2026-11.html" not in page.pages and "results/benchmark-2026-11.html" not in page.files
    assert 'href="results/benchmark-2026-12.html"' in page.html
    assert '>Benchmark results Dec 2026</a>' in third                  # no tab line: named by its month
    newest = results / "benchmark-2026-12.html"
    newest.write_text(newest.read_text(encoding="utf-8").replace("<head>", '<head><meta name="tab" content="h-12/21/2026">'),
                      encoding="utf-8")
    assert '>h-12/21/2026</a>' in article.build(results=results).html
    assert "results/" not in "".join(article.build(results=tmp_path / "none").pages)


def test_every_page_has_the_same_menu_bar():
    built = article.build()
    for html in (built.html, *built.pages.values()):
        nav = re.search(r'<nav class="site">.*?</nav>', html, flags=re.S).group(0)
        assert re.sub(r'(class="on" |\.\./)', "", nav) == re.sub(r'(class="on" |\.\./)', "", re.search(
            r'<nav class="site">.*?</nav>', built.html, flags=re.S).group(0))


def trend_data(*versions, **more):
    return {"title": "Driver trends", "system": "Windows", "board": "Windows on BC-250", "settings": "1080p High",
            "versions": list(versions), **more}


def trend_page(tmp_path, data):
    path = tmp_path / "trend.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    return article.load_trend(path), article.build(trend_file=path)


def test_the_trend_shows_each_game_against_the_start_and_the_average_when_all_are_measured(tmp_path):
    """Every version is a percentage of the start, and the average of all games is only for a version measured in every
    game (owner, 22-12-2026)."""
    data = trend_data({"name": "v1", "date": "22-12-2026", "games": {"A": {"fps": 50.0}, "B": {"fps": 80.0}}},
                      {"name": "v2", "date": "23-12-2026", "games": {"A": {"fps": 51.0}}})
    trend, built = trend_page(tmp_path, data)
    assert trend.percent(trend.versions[1], "A") == 102.0 and trend.percent(trend.versions[1], "B") is None
    assert trend.average(trend.versions[0]) == 100.0 and trend.average(trend.versions[1]) is None
    html = built.pages["trend.html"]
    assert "waits for B" in html and "not measured yet" in html and "102.0%" in html
    data["versions"][1]["games"]["B"] = {"fps": 84.0}
    trend, built = trend_page(tmp_path, data)
    assert trend.average(trend.versions[1]) == 103.5
    assert "v2: 103.5% of v1" in built.html                             # Home's card


def test_a_new_benchmark_is_one_more_version_and_comes_on_top(tmp_path):
    """The page is a template (owner, 25-12-2026): a version added at the end of trend.json is the newest on the page, with
    the others under it, newest first. The start keeps its boxes wherever it is, and no version is dropped."""
    games = {"A": {"fps": 50.0, "low": 40.0}}
    data = trend_data({"name": "v1", "games": games}, {"name": "v2", "with": "plain", "start": True, "games": games},
                      {"name": "v2", "with": "extra", "short": "v2 + e", "games": {"A": {"fps": 55.0}}})
    html = trend_page(tmp_path, data)[1].pages["trend.html"]

    def order(text):
        return re.findall(r'<div class="vh"><small>([^<]*)</small><h2>([^<]*)<em>([^<]*)</em>', text)

    assert order(html) == [("Newest", "v2 ", "extra"), ("Before that", "v2 ", "plain"), ("Earlier drivers", "v1 ", "")]
    assert "<b>+10.0%</b> extra" in html and "v2 + e</text>" in html and "Our start" in html
    data["versions"].append({"name": "v3", "games": {"A": {"fps": 45.0}}, "note": "A note on v3."})
    html = trend_page(tmp_path, data)[1].pages["trend.html"]
    assert order(html) == [("Newest", "v3 ", ""), ("Before that", "v2 ", "extra"), ("Earlier drivers", "v2 ", "plain"),
                           ("", "v1 ", "")]
    assert "<b>&minus;10.0%</b> v3" in html and "A note on v3." in html and html.count("Our start") == 1


def test_the_trend_keeps_the_start_and_the_ten_newest(tmp_path):
    versions = [{"name": f"v{i}", "games": {"A": {"fps": 50.0 + i}}} for i in range(15)]
    trend, _ = trend_page(tmp_path, trend_data(*versions))
    assert [v["name"] for v in trend.shown()] == ["v0", *(f"v{i}" for i in range(5, 15))]
    versions[2]["start"] = True
    trend, _ = trend_page(tmp_path, trend_data(*versions))
    assert [v["name"] for v in trend.shown()] == ["v2", *(f"v{i}" for i in range(5, 15))]


def test_the_runs_under_the_title_come_from_the_games_own_files(tmp_path):
    from nexus_website.trend import seconds

    run = tmp_path / "run.txt"
    run.write_text("Frame, Time (ms), Delta (ms) , Memory (mb)\n"
                   + "".join(f"{i + 1},{i * 20.0:.3f},20.0,1\n" for i in range(175)), encoding="utf-8")
    assert seconds(run) == [50.0, 50.0, 50.0]                           # the last second is not whole
    data = trend_data({"name": "v1", "games": {"A": {"fps": 50.0}}},
                      lines={"game": "A", "version": "v1", "runs": [[50.0, 51.0, 52.0], [50.0, 49.0]]})
    html = trend_page(tmp_path, data)[1].pages["trend.html"]
    assert html.count('class="ridge"') == 2 and "one benchmark run of A on v1." in html
    del data["lines"]
    assert 'class="ridge"' not in trend_page(tmp_path, data)[1].pages["trend.html"]


def scores_page(tmp_path, runs=(1700, 1800, 1765, 1790, 1750), **scene):
    """The site with a scores page of this suite's own data, with numbers in it."""
    data = json.loads((article.RESULTS / "scores.json").read_text(encoding="utf-8"))
    data["mark"]["runs"], data["shader_ms"] = list(runs), 17.3
    for entry in data["scenes"]:
        entry["start"] = 50.0
        entry.pop("fps", None)
    data["scenes"][0].update(scene)
    path = tmp_path / "scores.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    return article.load_scores(path), article.build(scores_file=path)


def test_the_scores_page_waits_until_every_number_was_measured(tmp_path):
    """A first score is never published: the page and its link need five runs, every start and the shader's time (owner,
    28-12-2026)."""
    for scores, built in (scores_page(tmp_path, runs=(1765,)), scores_page(tmp_path, start=None)):
        assert not scores.complete() and "scores.html" not in built.pages and "scores.html" not in built.html
        assert not any(name.startswith("images/scenes/") for name in built.files)
    scores, built = scores_page(tmp_path)
    assert scores.complete() and scores.points == 1761                  # the average of all five
    assert "lowest 1,700, highest 1,800" in built.pages["scores.html"]
    for html in (built.html, *built.pages.values()):
        assert html.count('scores.html">Scores</a>') == 1
    folder = tmp_path / "site"
    article.publish(built, folder)
    assert article.changes(built, folder) == []
    for target in re.findall(r'(?:src|href)="((?!https?:|data:|#)[^"#]+)|url\((images/[^)]+)\)', built.pages["scores.html"]):
        assert (folder / (target[0] or target[1]).partition("?")[0]).is_file(), target
    article.publish(scores_page(tmp_path, runs=())[1], folder)          # not complete: the page and its pictures go
    assert not (folder / "scores.html").exists() and not list((folder / "images" / "scenes").iterdir())


def test_the_scores_compare_the_board_with_each_card(tmp_path):
    html = scores_page(tmp_path)[1].pages["scores.html"]
    assert re.findall(r'<div class="rival"[^>]*><h3>([^<]+)</h3>', html) == [
        "RX 7600", "RX 5700 XT", "RX 6700", "RTX 3060", "RX 6600 XT", "RX 6600"]                  # the fastest first
    assert 'href="https://benchmarks.ul.com/"' in html                  # the maker of 3DMark
    assert "On the level of the<b>RX 6600 XT</b>" in html and "<b>as fast</b> as the BC&#8209;250" in html
    assert "BC&#8209;250 is <b>19% faster</b>" in html and "BC&#8209;250 reaches <b>76%</b> of it" in html
    html = scores_page(tmp_path, runs=(2600,) * 5)[1].pages["scores.html"]             # past the end of a ring
    assert "12% faster than the<b>RX 7600</b>" in html


def test_a_scene_shows_its_newest_result_against_the_start(tmp_path):
    html = scores_page(tmp_path, fps=52.5)[1].pages["scores.html"]
    assert html.count('class="one">100%</text>') == 5 and html.count('class="one">105.0%</text>') == 1
    assert "<b>52.5</b> fps" in html and "costs a whole picture or more" in html


SPREAD = (-200, 100, 0, 300, -200)                   # five runs around their average


def geekbench_html(tmp_path, count=5, total=None, **points) -> str:
    """The scores page with a Geekbench part of two tests, Up and Down, each with *count* runs. *total* and *points*: the
    averages of a newer driver."""
    def runs(middle):
        return [middle + away for away in SPREAD][:count]

    scores_page(tmp_path)
    data = json.loads((tmp_path / "scores.json").read_text(encoding="utf-8"))
    data["geekbench"] = {"name": "Geekbench 7", "api": "Vulkan", "start": runs(60000),
                         "parts": [{"name": "Up", "start": runs(90000)}, {"name": "Down", "start": runs(40000)}]}
    if total:
        data["geekbench"]["points"] = runs(total)
    for part in data["geekbench"]["parts"]:
        if part["name"] in points:
            part["points"] = runs(points[part["name"]])
    path = tmp_path / "geekbench.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    return article.build(scores_file=path).pages["scores.html"]


def test_geekbench_waits_for_all_runs_of_every_test(tmp_path):
    """The page itself does not wait for it. A test without its five runs holds the part back (owner, 29-12-2026)."""
    assert "Geekbench" not in geekbench_html(tmp_path, count=4) and "Geekbench" in geekbench_html(tmp_path)
    assert "Geekbench" not in geekbench_html(tmp_path, total=61200, Up=94500)


def test_a_score_is_the_average_of_all_runs_with_the_lowest_and_the_highest(tmp_path):
    """No single run is the truth, not the middle one either (owner, 29-12-2026)."""
    assert average([84682, 89891, 88986, 89944, 87646]) == 88230
    html = geekbench_html(tmp_path)
    assert "60,000" in html and "lowest 59,800, highest 60,300" in html and "the average of 5 runs" in html


def test_geekbench_shows_the_strong_and_the_weak_side_first_and_then_the_change(tmp_path):
    html = geekbench_html(tmp_path)
    assert ">+50%</text>" in html and ">−33%</text>" in html and "is good at" in html
    html = geekbench_html(tmp_path, total=61200, Up=94500, Down=39000)
    assert "61,200" in html and "lowest 61,000, highest 61,500" in html and "+2.0% against our start" in html
    assert ">+5.0%</text>" in html and ">−2.5%</text>" in html and "became slower" in html
    assert "as fast as our start" in geekbench_html(tmp_path, total=60000, Up=90000, Down=40000)


def test_the_peaks_go_up_in_green_and_down_in_orange():
    """The owner's design of 29-12-2026, for every page with results that go up or down."""
    drawing = peaks.peaks([peaks.Peak("Path Tracer", 1200, 20.0), peaks.Peak("RAW", 900, -10.0), peaks.Peak("<b>", 5, 0.0)], "Tests")
    up, down, same = [float(y) for y in re.findall(r'<circle cx="\d+" cy="([\d.]+)"', drawing)]
    assert up < peaks.LINE < down and same == peaks.LINE
    assert f'fill:{peaks.UP_INK}">+20%' in drawing and f'fill:{peaks.DOWN_INK}">−10%' in drawing and ">0%</text>" in drawing
    assert "1,200" in drawing and "&lt;b&gt;" in drawing and "<b>" not in drawing
    assert peaks.peaks([], "Tests") == "" and "nan" not in peaks.peaks([peaks.Peak("One", 1, 0.0)], "Tests")


def test_home_has_the_websites_own_license_and_disclaimer():
    """Asked for by the owner, 29-12-2026. The README's texts stay as they are, above it."""
    page = article.build().html
    assert page.index("<h4>Disclaimer</h4>") < page.index("<h4>This website and its design</h4>") < page.index('id="spec-notes"')
    assert "This website and its design are part of the BC250 Windows Suite" in page and (
        "<strong>Disclaimer:</strong> All measurements are independently conducted on a single board. This is a non-commercial project "
        "and is not affiliated with, endorsed by, or sponsored by the developers of 3DMark or Geekbench.") in page


def test_the_legal_texts_use_the_same_terms_on_every_page():
    """The owner's list of 29-12-2026: licensed under, affiliated with, endorsed by, trademarks, respective owners and
    non-commercial project. The words before them do not come back."""
    built = article.build()
    for name, html in {"index.html": built.html, **built.pages}.items():
        for old in ("is under GPL", "belong to their owners", "makers of the games", "maker of 3DMark", "hobby project"):
            assert old not in html, f"{name}: {old}"
    for term in ("licensed under", "affiliated with", "endorsed by", "trademarks", "respective owners", "non-commercial project"):
        assert term in built.html, term


def test_the_trend_and_the_report_end_with_the_disclaimers_line():
    """The line links Home's license and disclaimer (owner, 25-12-2026). Home has them in full."""
    built = article.build()
    assert '<h4 id="license">' in built.html and 'class="sitefoot"' not in built.html
    assert 'href="index.html#license"' in built.pages["trend.html"]
    report = next(html for name, html in built.pages.items() if name.startswith("results/"))
    assert 'href="../index.html#license"' in report
    assert built.html.count('<div class="legal">') == 1
    # one design on every page: Silver and 13 px (owner, 25-12-2026)
    css = article.STYLE.read_text(encoding="utf-8")
    assert re.search(r"\.legal, \.legal h4 \{ color: silver; font-size: 13px; \}", css)
    assert all(re.search(r"\.sitefoot p \{[^}]*color: ?silver; font-size: ?13px;", text) for text in (css, report))
    for html in built.pages.values():
        assert html.count('class="sitefoot"') == 1 and "Nagi logo &copy; 2026 D-Ogi. Used with permission." in html


def test_without_versions_the_trend_says_the_start_is_still_to_be_measured(tmp_path):
    assert "The start is still to be measured." in trend_page(tmp_path, trend_data())[1].pages["trend.html"]

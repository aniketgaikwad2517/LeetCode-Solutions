import html.parser
import json
import os
import re
from pathlib import Path
from urllib.request import Request, urlopen


ROOT = Path(__file__).resolve().parents[2]
README = ROOT / "README.md"
STATS = ROOT / "stats.json"
START = "<!-- SOLVED-PROBLEMS:START -->"
END = "<!-- SOLVED-PROBLEMS:END -->"
FOLDER_PATTERN = re.compile(r"^(?P<number>\d+)-(?P<slug>.+)$")
LANGUAGES = {
    ".py": "Python",
    ".cpp": "C++",
    ".cc": "C++",
    ".c": "C",
    ".java": "Java",
    ".js": "JavaScript",
    ".ts": "TypeScript",
    ".go": "Go",
    ".rs": "Rust",
    ".cs": "C#",
    ".rb": "Ruby",
    ".swift": "Swift",
    ".kt": "Kotlin",
    ".php": "PHP",
    ".sql": "SQL",
}
GRAPHQL_QUERY = """query questionData($titleSlug: String!) {
  question(titleSlug: $titleSlug) {
    questionFrontendId title titleSlug difficulty topicTags { name slug }
  }
}"""


class ProblemReadmeParser(html.parser.HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.heading = None
        self.headings = {"h2": [], "h3": []}
        self.topic_text = None
        self.topics = []

    def handle_starttag(self, tag, attrs):
        if tag in self.headings:
            self.heading = tag
        if tag == "a" and "/tag/" in dict(attrs).get("href", ""):
            self.topic_text = []

    def handle_data(self, data):
        if self.heading:
            self.headings[self.heading].append(data)
        if self.topic_text is not None:
            self.topic_text.append(data)

    def handle_endtag(self, tag):
        if tag == "a" and self.topic_text is not None:
            topic = " ".join("".join(self.topic_text).split())
            if topic:
                self.topics.append(topic)
            self.topic_text = None
        if tag == self.heading:
            self.heading = None

    def text(self, heading):
        return " ".join("".join(self.headings[heading]).split())


def solution_folders():
    return sorted(
        folder
        for folder in ROOT.iterdir()
        if folder.is_dir() and FOLDER_PATTERN.fullmatch(folder.name)
    )


def marked_table(markdown):
    add_markers = START not in markdown or END not in markdown
    if not add_markers:
        start = markdown.index(START) + len(START)
        end = markdown.index(END, start)
    else:
        section = re.search(
            r"^##\s+.*Solved Problems.*$",
            markdown,
            re.I | re.M,
        )
        if not section:
            raise ValueError("README.md has no Solved Problems section")
        header = re.search(
            r"^\|\s*(?:#|Number)\s*\|.*\|\s*Solution\s*\|.*$",
            markdown[section.end():],
            re.I | re.M,
        )
        if not header:
            raise ValueError("Solved Problems section has no solution table")
        start = section.end() + header.start()
        end = start
        for line in markdown[start:].splitlines(keepends=True):
            if not line.lstrip().startswith("|"):
                break
            end += len(line)

    rows = {}
    headers = None

    for line in markdown[start:end].splitlines():
        if not line.strip().startswith("|"):
            continue
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if cells and cells[0].lower() in {"#", "number"}:
            headers = [
                "number" if cell.strip().lower() == "#"
                else re.sub(r"[^a-z]", "", cell.lower())
                for cell in cells
            ]
            continue
        if not headers or len(cells) != len(headers):
            continue

        values = dict(zip(headers, cells))
        if not values.get("number", "").isdigit():
            continue

        solution = values.get("solution", "")
        link_start = solution.find("](")
        link = solution[link_start + 2:].split(")", 1)[0] if link_start >= 0 else ""
        number = int(values["number"])
        rows[number] = {
            "number": number,
            "title": values.get("problem", ""),
            "topic": values.get("topic", ""),
            "difficulty": values.get("difficulty", ""),
            "language": values.get("language", ""),
            "solution": link,
        }

    return rows, start, end, add_markers


def readme_metadata(path):
    if not path.exists():
        return {}
    parser = ProblemReadmeParser()
    parser.feed(path.read_text(encoding="utf-8"))
    return {
        "title": re.sub(r"^\d+\.\s*", "", parser.text("h2")),
        "difficulty": parser.text("h3").title(),
        "topics": list(dict.fromkeys(parser.topics)),
    }


def topics_from_stats(metadata):
    topics = metadata.get("topics") or metadata.get("topic") or []
    if isinstance(topics, str):
        return [topic.strip() for topic in topics.split(",") if topic.strip()]
    if isinstance(topics, list):
        return [
            str(topic.get("name", "")).strip()
            if isinstance(topic, dict)
            else str(topic).strip()
            for topic in topics
            if (topic.get("name") if isinstance(topic, dict) else topic)
        ]
    return []


def topics_from_repository_readme(markdown):
    start_marker = "<!---LeetCode Topics Start-->"
    end_marker = "<!---LeetCode Topics End-->"
    if start_marker not in markdown or end_marker not in markdown:
        return {}

    section = markdown.split(start_marker, 1)[1].split(end_marker, 1)[0]
    current_topic = None
    topics = {}
    for line in section.splitlines():
        heading = re.match(r"^##\s+(.+?)\s*$", line)
        if heading:
            current_topic = heading.group(1)
            continue
        if not current_topic:
            continue
        for folder in re.findall(r"/(\d+-[A-Za-z0-9-]+)(?:/)?\)", line):
            topics.setdefault(folder, []).append(current_topic)

    return {
        folder: list(dict.fromkeys(folder_topics))
        for folder, folder_topics in topics.items()
    }


def fetch_leetcode_metadata(slug):
    payload = json.dumps({
        "query": GRAPHQL_QUERY,
        "variables": {"titleSlug": slug},
    }).encode()
    request = Request(
        "https://leetcode.com/graphql",
        data=payload,
        headers={
            "Accept": "application/json",
            "Content-Type": "application/json",
            "Referer": f"https://leetcode.com/problems/{slug}/",
            "User-Agent": "Mozilla/5.0 (compatible; LeetCode-Solutions-README/1.0)",
        },
    )
    with urlopen(request, timeout=20) as response:
        result = json.load(response)

    if result.get("errors"):
        raise ValueError(f"LeetCode metadata query failed: {result['errors']}")
    question = result.get("data", {}).get("question")
    if not question:
        raise ValueError(f"LeetCode returned no metadata for {slug}")

    number = question.get("questionFrontendId") or question.get("questionId")
    return {
        "number": int(number) if number else None,
        "title": question.get("title", ""),
        "difficulty": question.get("difficulty", ""),
        "topics": [
            tag["name"] for tag in question.get("topicTags", [])
            if tag.get("name")
        ],
    }


def available(value):
    return bool(value and str(value).strip() not in {"—", "-", "N/A"})


def cell(value):
    return str(value).replace("|", r"\|").replace("\n", " ").strip()


def main():
    markdown = README.read_text(encoding="utf-8")
    rows, start, end, add_markers = marked_table(markdown)
    stats = json.loads(STATS.read_text(encoding="utf-8"))
    leetcode = stats.get("leetcode")
    if not isinstance(leetcode, dict):
        raise ValueError("stats.json is missing the leetcode object")
    shas = leetcode.get("shas", {})
    repository_topics = topics_from_repository_readme(markdown)

    for folder in solution_folders():
        match = FOLDER_PATTERN.fullmatch(folder.name)
        number = int(match.group("number"))
        slug = match.group("slug")
        previous = rows.get(number, {})
        stat_metadata = shas.get(folder.name, {})
        local = readme_metadata(folder / "README.md")
        stat_topics = topics_from_stats(stat_metadata)
        repository_folder_topics = repository_topics.get(folder.name, [])
        old_topic = previous.get("topic", "")
        api = {}

        if not (
            stat_topics
            or local.get("topics")
            or repository_folder_topics
            or available(old_topic)
        ):
            try:
                api = fetch_leetcode_metadata(slug)
                if api.get("number") and api["number"] != number:
                    raise ValueError(
                        f"LeetCode metadata ID {api['number']} "
                        f"does not match folder {folder.name}"
                    )
            except (OSError, TimeoutError, ValueError) as error:
                raise RuntimeError(
                    f"Cannot retrieve topic tags for "
                    f"LeetCode problem {number} ({slug})"
                ) from error

        detected_topics = (
            stat_topics
            or local.get("topics")
            or repository_folder_topics
            or api.get("topics")
        )
        topic = old_topic if available(old_topic) else ", ".join(detected_topics)
        if not available(topic):
            raise ValueError(
                f"No topic tags available for LeetCode problem {number} ({slug})"
            )

        language_names = sorted({
            LANGUAGES[file.suffix.lower()]
            for file in folder.rglob("*")
            if file.is_file() and file.suffix.lower() in LANGUAGES
        })
        relative_folder = (
            "./" + folder.relative_to(ROOT).as_posix().rstrip("/") + "/"
        )
        rows[number] = {
            "number": number,
            "title": (
                previous.get("title")
                or local.get("title")
                or api.get("title")
                or slug.replace("-", " ").title()
            ),
            "topic": topic,
            "difficulty": (
                previous.get("difficulty")
                or stat_metadata.get("difficulty", "").title()
                or local.get("difficulty")
                or api.get("difficulty")
                or "—"
            ),
            "language": (
                previous.get("language")
                if available(previous.get("language"))
                else ", ".join(language_names) or "—"
            ),
            "solution": previous.get("solution") or relative_folder,
        }

    lines = [
        "| Number | Problem | Topic | Difficulty | Language | Solution |",
        "|---:|---|---|---|---|---|",
    ]
    for number in sorted(rows):
        row = rows[number]
        lines.append(
            f"| {number} | {cell(row['title'])} | {cell(row['topic'])} | "
            f"{cell(row['difficulty'])} | {cell(row['language'])} | "
            f"[View Code]({row['solution'] or '#'}) |"
        )

    table = "\n".join(lines)
    if add_markers:
        table = f"{START}\n{table}\n{END}"
    updated = markdown[:start] + "\n" + table + "\n" + markdown[end:]
    if updated != markdown:
        README.write_text(updated, encoding="utf-8")


if __name__ == "__main__":
    main()

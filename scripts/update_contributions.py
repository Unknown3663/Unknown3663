"""Refresh the public GitHub calendar; Python standard library only."""

import argparse
from datetime import date, timedelta
from html.parser import HTMLParser
from pathlib import Path
import re
from string import Template
from urllib.request import Request, urlopen

OUTPUT = Path(__file__).resolve().parents[1] / "assets/contrib-heatmap.svg"
SKYLINE = Path(__file__).with_name("skyline.svg")


class Calendar(HTMLParser):
    def __init__(self):
        super().__init__()
        self.days = {}
        self.counts = {}
        self.tooltip = None
        self.label = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "td" and "data-date" in attrs:
            day = date.fromisoformat(attrs["data-date"])
            level = int(attrs["data-level"])
            if not 0 <= level <= 4 or day in self.days:
                raise ValueError("Invalid or duplicate calendar day")
            self.days[day] = (attrs["id"], level)
        if tag == "tool-tip":
            self.tooltip = attrs.get("for")
            self.label = []

    def handle_data(self, data):
        if self.tooltip is not None:
            self.label.append(data)

    def handle_endtag(self, tag):
        if tag == "tool-tip" and self.tooltip is not None:
            match = re.match(r"\s*(No|[\d,]+) contributions? on\b", "".join(self.label))
            if match:
                self.counts[self.tooltip] = 0 if match[1] == "No" else int(match[1].replace(",", ""))
            self.tooltip = None


def parse_calendar(html):
    # ponytail: public HTML parser; switch to GraphQL if GitHub changes this markup.
    calendar = Calendar()
    calendar.feed(html)
    days = sorted(calendar.days)
    if not 365 <= len(days) <= 371 or (days[-1] - days[0]).days + 1 != len(days):
        raise ValueError("Incomplete contribution calendar; keeping the previous SVG")
    result = []
    for day in days:
        identifier, level = calendar.days[day]
        if identifier not in calendar.counts:
            raise ValueError("Missing contribution count; keeping the previous SVG")
        count = calendar.counts[identifier]
        if (count == 0) != (level == 0):
            raise ValueError("Contribution count and level disagree")
        result.append((day, level, count))
    return result


def render(days):
    weeks = {}
    for day, _, count in days:
        sunday = day - timedelta(days=(day.weekday() + 1) % 7)
        weeks[sunday] = weeks.get(sunday, 0) + count

    peak = max(weeks.values())
    buildings = []
    for i, (sunday, count) in enumerate(weeks.items()):
        # Keep the busiest week within 26 floors and every active week visible.
        floors = max(1, round(26 * count / peak)) if count else 0
        x = (i + 0.5) * 860 / len(weeks) - 7
        height = 4 * floors
        buildings.append(
            f'<g class="week" transform="translate({x:.2f} 176)">'
            f'<title>Week of {sunday}: {count:,} contributions</title>'
            f'<rect y="{-height - 2}" width="14" height="{height + 14}" fill="#0a142b"/>'
            f'<rect y="{-height}" width="14" height="{height}" fill="url(#windows)"/>'
            '</g>'
        )

    first, last = days[0][0], days[-1][0]
    return Template(SKYLINE.read_text(encoding="utf-8")).substitute(
        total=f"{sum(weeks.values()):,}",
        span=f"{first:%d %b %Y} – {last:%d %b %Y}",
        buildings="\n".join(buildings),
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--html", type=Path, help="Use a saved GitHub calendar for offline checks")
    args = parser.parse_args()
    if args.html:
        html = args.html.read_text(encoding="utf-8")
    else:
        request = Request("https://github.com/users/Unknown3663/contributions", headers={"User-Agent": "Unknown3663-profile-art"})
        with urlopen(request, timeout=30) as response:
            html = response.read().decode("utf-8")
    artwork = render(parse_calendar(html))
    OUTPUT.write_text(artwork, encoding="utf-8")

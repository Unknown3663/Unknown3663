"""Run with: python3 -m unittest discover -s scripts -p 'test_*.py'."""

from datetime import date, timedelta
import unittest
import xml.etree.ElementTree as ET
from update_contributions import parse_calendar, render


class ProfileArtTest(unittest.TestCase):
    def test_calendar_counts_layout_and_invalid_responses(self):
        start = date(2025, 10, 5)
        html = []
        for i in range(367):
            count, level = (1234, 4) if i == 5 else (0, 0)
            label = "1,234 contributions" if count else "No contributions"
            html.append(f'<td id="day-{i}" data-date="{start + timedelta(days=i)}" data-level="{level}"></td><tool-tip for="day-{i}">{label} on a date.</tool-tip>')
        html = "".join(html)
        days = parse_calendar(html)
        self.assertEqual(sum(count for _, _, count in days), 1234)
        svg = ET.fromstring(render(days))
        weeks = svg.findall('.//{*}g[@class="week"]')
        self.assertEqual(len(weeks), 53)
        self.assertEqual(weeks[0].find('{*}title').text, "Week of 2025-10-05: 1,234 contributions")
        self.assertEqual(weeks[0].find('{*}rect[@fill="url(#windows)"]').get("height"), "104")
        self.assertIn("1,234 contributions", svg.find("{*}desc").text)
        for invalid in ("", html.replace("No contributions", "unknown"), html.replace('data-level="4"', 'data-level="9"'), html + html):
            with self.assertRaises(ValueError):
                parse_calendar(invalid)

    def test_sunday_boundary_and_quiet_year(self):
        saturday = date(2026, 1, 3)
        days = [(saturday + timedelta(days=i), 0, 0) for i in range(371)]
        svg = ET.fromstring(render(days))
        lights = './/{*}rect[@fill="url(#windows)"]'
        self.assertEqual([r.get("height") for r in svg.findall(lights)], ["0"] * 54)
        days[0] = (saturday, 1, 1)
        days[1] = (saturday + timedelta(days=1), 4, 100)
        svg = ET.fromstring(render(days))
        self.assertEqual([r.get("height") for r in svg.findall(lights)[:2]], ["4", "104"])


if __name__ == "__main__":
    unittest.main()

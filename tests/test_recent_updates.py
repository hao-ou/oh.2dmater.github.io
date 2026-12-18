import unittest

from hooks.recent_updates import render_recent_updates


class RecentUpdatesTests(unittest.TestCase):
    def test_latest_five_are_selected_by_date_and_links_are_preserved(self):
        timeline = "\n".join(
            f"   - **2026.12.{day:02}** - [News](https://example.com/{day})"
            for day in (4, 2, 6, 3, 1, 7, 5)
        )
        updates = render_recent_updates(timeline)
        self.assertEqual(
            [line.strip() for line in updates.splitlines() if line.startswith("    ")],
            [
                f"**2026.12.{day:02}** - [News](https://example.com/{day})"
                for day in (7, 6, 5, 4, 3)
            ],
        )

    def test_short_timeline_does_not_pad_entries(self):
        self.assertEqual(
            render_recent_updates("- **2026.12.08** - A paper"),
            '!!! note "Recent Updates"\n\n    **2026.12.08** - A paper',
        )

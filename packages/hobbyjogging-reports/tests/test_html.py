import unittest

from hobbyjogging_report.html import (
    TABLE_COLLAPSE_ROWS,
    collapse_tables,
    mark_current_rows,
    markdown_to_html,
    page,
    section_index,
    table,
)


def rows(count):
    return [[f"r{index}", str(index)] for index in range(count)]


class TableTests(unittest.TestCase):

    def test_a_short_table_stays_plain(self):
        html = table(["Name", "N"], rows(3), numeric=(1,), collapse="log")

        self.assertNotIn("table-toggle", html)
        self.assertNotIn("extra-row", html)
        self.assertIn("<td>r2</td>", html)

    def test_a_long_table_collapses_but_keeps_every_row(self):
        count = TABLE_COLLAPSE_ROWS + 2
        html = table(["Name", "N"], rows(count), numeric=(1,), collapse="log")

        self.assertIn('id="table-log"', html)
        self.assertIn('class="table-toggle"', html)
        self.assertIn(f"Show all {count} rows", html)
        self.assertIn(
            f"Showing the first {TABLE_COLLAPSE_ROWS} of {count} rows.",
            html,
        )
        self.assertEqual(2, html.count('<tr class="extra-row">'))
        # Every row is still in the HTML; only CSS hides the extras.
        self.assertEqual(count, html.count("<td>r"))

    def test_a_long_table_without_a_key_stays_plain(self):
        html = table(
            ["Name", "N"],
            rows(TABLE_COLLAPSE_ROWS + 2),
        )

        self.assertNotIn("table-toggle", html)
        self.assertNotIn("extra-row", html)

    def test_visible_rows_can_be_lowered(self):
        html = table(
            ["Name", "N"],
            rows(8),
            numeric=(1,),
            collapse="subt",
            rows_visible=5,
        )

        self.assertIn("Showing the first 5 of 8 rows.", html)
        self.assertIn("Show all 8 rows", html)
        self.assertEqual(3, html.count('<tr class="extra-row">'))
        self.assertEqual(8, html.count("<td>r"))

    def test_long_markdown_tables_get_the_toggle(self):
        rows = "\n".join(f"| run {index} | {index} |" for index in range(25))
        rendered = collapse_tables(
            markdown_to_html(f"| Name | N |\n|---|---:|\n{rows}\n"),
            prefix="subt",
        )

        self.assertIn('class="table-toggle"', rendered)
        self.assertIn("Show all 25 rows", rendered)
        self.assertEqual(25, rendered.count("<td>run "))
        self.assertIn('<th class="num">N</th>', rendered)

    def test_markdown_tables_can_show_five_rows(self):
        rows = "\n".join(f"| run {index} | {index} |" for index in range(9))
        rendered = collapse_tables(
            markdown_to_html(f"| Name | N |\n|---|---:|\n{rows}\n"),
            prefix="subt",
            rows_visible=5,
        )

        self.assertIn("Showing the first 5 of 9 rows.", rendered)
        self.assertIn("Show all 9 rows", rendered)
        self.assertEqual(9, rendered.count("<td>run "))

    def test_short_markdown_tables_stay_plain(self):
        rendered = collapse_tables(
            markdown_to_html("| Name | N |\n|---|---:|\n| a | 1 |\n"),
            prefix="subt",
        )

        self.assertNotIn("table-toggle", rendered)
        self.assertIn("<td>a</td>", rendered)

    def test_a_wide_table_collapses_columns_and_keeps_every_row(self):
        headers = [f"H{index}" for index in range(6)]
        body = [
            [f"r{row}c{col}" for col in range(6)]
            for row in range(2)
        ]

        html = table(
            headers,
            body,
            columns_visible=3,
            column_key="wide",
        )

        self.assertIn('id="columns-wide"', html)
        self.assertIn('class="column-toggle"', html)
        self.assertIn('class="extra-column"', html)
        self.assertEqual(9, html.count("extra-column"))
        self.assertNotIn("extra-row", html)
        self.assertIn("Showing the first 3 of 6 columns.", html)
        self.assertIn("Show all 6 columns", html)

    def test_current_rows_are_marked(self):
        html = table(
            ["Period", "N"],
            [["Jan", "1"], ["Feb (current)", "2"]],
            current_rows={1},
        )

        self.assertIn('<tr class="current-row"><td>Feb (current)</td>', html)
        self.assertNotIn('<tr class="current-row"><td>Jan</td>', html)

    def test_markdown_current_rows_are_marked(self):
        html = mark_current_rows(
            "<table><tr><td>2025</td></tr><tr><td>2026 (current)</td></tr></table>"
        )

        self.assertIn('<tr class="current-row"><td>2026 (current)</td>', html)
        self.assertIn("<tr><td>2025</td></tr>", html)

    def test_the_key_links_the_toggle_and_its_label(self):
        html = table(["Name"], rows(TABLE_COLLAPSE_ROWS + 1), collapse="races")

        self.assertIn('id="table-races"', html)
        self.assertIn('for="table-races"', html)
        self.assertIn("<span class=\"less\">Show fewer</span>", html)


class SectionIndexTests(unittest.TestCase):

    def test_index_links_and_a_top_link(self):
        html = section_index((("alpha", "Alpha"), ("beta", "Beta")))

        self.assertIn('href="#alpha"', html)
        self.assertIn('href="#beta"', html)
        self.assertIn(
            '<a class="toc-top" href="#main-content">Top</a>',
            html,
        )


class PageThemeTests(unittest.TestCase):

    def render(self, *, plotly: bool = False) -> str:
        return page(
            title="Theme",
            body="",
            generated_at="now",
            health_html="",
            active="overview",
            plotly=plotly,
        )

    def test_page_carries_the_toggle_and_the_prepaint_script(self):
        html = self.render()

        self.assertIn('id="theme-toggle"', html)
        self.assertIn('aria-label="Theme: Auto. Switch to dark."', html)
        self.assertIn(
            'localStorage.getItem("hobbyjogging-theme-preference")',
            html,
        )
        self.assertNotIn('getItem("hobbyjogging-theme")', html)
        self.assertIn('setAttribute("data-theme", resolved)', html)
        self.assertIn('setAttribute(\n    "data-theme-preference"', html)
        self.assertIn("prefers-color-scheme: dark", html)
        self.assertIn('"auto"', html)

    def test_theme_toggle_cycles_back_to_the_system_scheme(self):
        html = self.render()

        self.assertIn('removeItem("hobbyjogging-theme-preference")', html)
        self.assertIn("function next(", html)
        self.assertIn('return value === "light" ? "dark" : "auto";', html)

    def test_page_defines_light_and_dark_variables(self):
        html = self.render()

        self.assertIn(':root[data-theme="dark"]', html)
        self.assertIn("color-scheme: dark", html)
        self.assertIn("--surface: #fff;", html)
        self.assertIn("--surface: #161b22;", html)
        self.assertIn("--text: #1f2933;", html)
        self.assertIn("--text: #d5dde5;", html)
        self.assertIn("--link: #6f9cc2;", html)
        self.assertIn("--text-muted: #8b98a5;", html)

    def test_charts_get_a_relayout_hook(self):
        html = self.render(plotly=True)

        self.assertIn("Plotly.relayout", html)
        self.assertIn('"paper_bgcolor": "#161b22"', html)
        self.assertIn('"plot_bgcolor": "#161b22"', html)
        self.assertIn('"font.color": "#d5dde5"', html)
        self.assertIn('"xaxis.gridcolor": "#2a313a"', html)

    def test_chart_halos_follow_the_theme(self):
        html = self.render(plotly=True)

        self.assertIn("Plotly.restyle", html)
        self.assertIn('data[j].meta === "halo"', html)
        self.assertIn('"rgba(22, 27, 34, 0.65)"', html)

    def test_print_stays_light(self):
        html = self.render()
        print_block = html[html.index("@media print"):]

        self.assertIn("color-scheme: light", print_block)
        self.assertIn("--surface: #fff;", print_block)

    def test_wide_tables_freeze_their_first_column(self):
        html = self.render()

        self.assertIn("th:first-child", html)
        self.assertIn("position: sticky", html)
        self.assertIn("box-shadow: 1px 0 0 var(--border);", html)

    def test_page_carries_the_toc_scrollspy(self):
        html = self.render()

        self.assertIn(".page-toc a.active", html)
        self.assertIn('querySelector(".page-toc")', html)
        self.assertIn('setAttribute("aria-current", "location")', html)
        self.assertIn("toc.scrollLeft", html)

    def test_plotly_pages_carry_the_chart_link_handler(self):
        html = self.render(plotly=True)

        self.assertIn('data-root=""', html)
        self.assertIn("plotly_click", html)
        self.assertIn("__chartLinks", html)
        self.assertIn("activity/", html)
        self.assertIn("race/", html)

    def test_non_plotly_pages_carry_no_chart_link_handler(self):
        html = self.render()

        self.assertNotIn("plotly_click", html)
        self.assertNotIn("__chartLinks", html)

    def test_phone_layout_keeps_controls_usable(self):
        html = self.render()

        self.assertIn("@media (max-width: 800px)", html)
        self.assertIn("@media (max-width: 600px)", html)
        self.assertIn("overflow-x: auto", html)
        self.assertIn("flex-wrap: nowrap", html)
        self.assertIn("position: fixed", html)
        self.assertIn(".grid.cols-4 { grid-template-columns: 1fr; }", html)

    def test_narrow_screens_hide_dense_chart_labels(self):
        html = self.render(plotly=True)

        self.assertIn("window.innerWidth < NARROW", html)
        self.assertIn("var NARROW = 640;", html)
        self.assertIn('next[j].name === "period-label"', html)
        self.assertIn("legend.entrywidth", html)


class PageNavTests(unittest.TestCase):

    def render(self, *, active: str = "overview") -> str:
        return page(
            title="Nav",
            body="",
            generated_at="now",
            health_html="",
            active=active,
        )

    def test_secondary_pages_live_in_a_more_menu(self):
        html = self.render()

        self.assertIn('class="nav-more"', html)
        self.assertIn("<summary>More</summary>", html)
        self.assertIn('class="nav-more-menu"', html)
        menu = html[html.index('class="nav-more-menu"'):]
        self.assertIn('href="docs.html"', menu)
        self.assertIn('href="lab.html"', menu)
        self.assertIn('href="health.html"', menu)

    def test_the_more_summary_is_marked_on_its_pages(self):
        html = self.render(active="health")

        self.assertIn('class="nav-more active"', html)
        self.assertIn(
            'href="health.html" class="active" aria-current="page"',
            html,
        )


if __name__ == "__main__":
    unittest.main()

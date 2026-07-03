"""Base class for all page objects (POM layer).

Page objects own locators and user actions. They never assert — assertions
belong to tests. That keeps one page usable by many tests with different
expectations.
"""

from playwright.sync_api import Page


class BasePage:
    URL: str = ""

    def __init__(self, page: Page):
        self.page = page

    def open(self):
        self.page.goto(self.URL)
        return self

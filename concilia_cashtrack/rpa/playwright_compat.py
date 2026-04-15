from __future__ import annotations

import time
from typing import Any, Callable, Optional

from playwright.sync_api import Error as PlaywrightError
from playwright.sync_api import TimeoutError as PlaywrightTimeoutError
from playwright.sync_api import sync_playwright


class By:
    CSS_SELECTOR = "css selector"
    XPATH = "xpath"
    ID = "id"
    TAG_NAME = "tag name"


class Keys:
    ESCAPE = "__PLAYWRIGHT_ESCAPE__"


class TimeoutException(Exception):
    pass


class WebDriverException(Exception):
    pass


class ElementClickInterceptedException(WebDriverException):
    pass


class StaleElementReferenceException(WebDriverException):
    pass


def _wrap_error(exc: Exception) -> Exception:
    if isinstance(exc, (TimeoutException, WebDriverException)):
        return exc
    if isinstance(exc, PlaywrightTimeoutError):
        return TimeoutException(str(exc))
    if isinstance(exc, PlaywrightError):
        msg = str(exc).lower()
        if "detached from document" in msg or "stale" in msg:
            return StaleElementReferenceException(str(exc))
        return WebDriverException(str(exc))
    return exc


def _selector(by: str, value: str) -> str:
    if by == By.CSS_SELECTOR:
        return value
    if by == By.XPATH:
        return f"xpath={value}"
    if by == By.ID:
        return f"#{value}"
    if by == By.TAG_NAME:
        return value
    raise ValueError(f"Locator strategy not supported: {by}")


def _js_body(script: str) -> str:
    body = script.strip()
    return body.replace("arguments[", "args[")


class WebElement:
    def __init__(self, driver: "PlaywrightDriver", handle):
        self.driver = driver
        self.handle = handle

    @property
    def text(self) -> str:
        try:
            return self.handle.inner_text() or ""
        except Exception as exc:
            raise _wrap_error(exc)

    def click(self) -> None:
        try:
            self.handle.click(timeout=self.driver.default_timeout_ms)
        except Exception as exc:
            raise _wrap_error(exc)

    def clear(self) -> None:
        try:
            self.handle.fill("")
        except Exception:
            try:
                self.handle.evaluate("(el) => { el.value = ''; }")
            except Exception as exc:
                raise _wrap_error(exc)

    def send_keys(self, value: str) -> None:
        try:
            tag_name = (self.handle.evaluate("(el) => el.tagName.toLowerCase()") or "").strip()
            input_type = (self.get_attribute("type") or "").lower()
            if value == Keys.ESCAPE and tag_name == "body":
                self.driver.page.keyboard.press("Escape")
                return
            if input_type == "file":
                self.handle.set_input_files(value)
                return
            self.handle.focus()
            self.handle.type(str(value), delay=20)
        except Exception as exc:
            raise _wrap_error(exc)

    def get_attribute(self, name: str) -> Optional[str]:
        try:
            if name == "outerHTML":
                return self.handle.evaluate("(el) => el.outerHTML")
            return self.handle.get_attribute(name)
        except Exception as exc:
            raise _wrap_error(exc)

    def is_displayed(self) -> bool:
        try:
            return bool(
                self.handle.evaluate(
                    "(el) => !!(el.offsetWidth || el.offsetHeight || el.getClientRects().length)"
                )
            )
        except Exception as exc:
            raise _wrap_error(exc)

    def find_element(self, by: str, value: str) -> "WebElement":
        elements = self.find_elements(by, value)
        if not elements:
            raise TimeoutException(f"Element not found: {by}={value}")
        return elements[0]

    def find_elements(self, by: str, value: str) -> list["WebElement"]:
        try:
            handles = self.handle.query_selector_all(_selector(by, value))
            return [WebElement(self.driver, handle) for handle in handles]
        except Exception as exc:
            raise _wrap_error(exc)


class PlaywrightDriver:
    def __init__(
        self,
        *,
        headless: bool,
        channel: Optional[str],
        page_load_timeout_s: int,
        launch_args: Optional[list[str]] = None,
    ) -> None:
        self._pw = sync_playwright().start()
        self.browser = self._pw.chromium.launch(
            headless=headless,
            channel=channel,
            args=launch_args or [],
        )
        self.context = self.browser.new_context(
            accept_downloads=True,
            no_viewport=True,
        )
        self.context.add_init_script(
            """
            (() => {
                const applyZoom = () => {
                    try {
                        document.documentElement.style.zoom = '80%';
                        if (document.body) document.body.style.zoom = '80%';
                    } catch (e) {}
                };
                applyZoom();
                document.addEventListener('DOMContentLoaded', applyZoom);
                window.addEventListener('load', applyZoom);
            })();
            """
        )
        self.page = self.context.new_page()
        self.default_timeout_ms = max(page_load_timeout_s, 1) * 1000
        self.page.set_default_timeout(self.default_timeout_ms)
        self._apply_window_tuning()

    def _apply_window_tuning(self) -> None:
        try:
            self.page.evaluate(
                """
                () => {
                    try {
                        if (window.outerWidth && window.outerHeight) {
                            window.moveTo(0, 0);
                            window.resizeTo(window.screen.availWidth, window.screen.availHeight);
                        }
                    } catch (e) {}
                    document.documentElement.style.zoom = '80%';
                    if (document.body) document.body.style.zoom = '80%';
                }
                """
            )
        except Exception:
            pass

    @property
    def current_url(self) -> str:
        return self.page.url

    @property
    def title(self) -> str:
        try:
            return self.page.title()
        except Exception as exc:
            raise _wrap_error(exc)

    @property
    def page_source(self) -> str:
        try:
            return self.page.content()
        except Exception as exc:
            raise _wrap_error(exc)

    def set_page_load_timeout(self, seconds: int) -> None:
        self.default_timeout_ms = max(seconds, 1) * 1000
        self.page.set_default_timeout(self.default_timeout_ms)

    def set_script_timeout(self, seconds: int) -> None:
        return None

    def implicitly_wait(self, seconds: int) -> None:
        return None

    def get(self, url: str) -> None:
        try:
            self.page.goto(url, wait_until="domcontentloaded", timeout=self.default_timeout_ms)
            self._apply_window_tuning()
        except Exception as exc:
            raise _wrap_error(exc)

    def find_element(self, by: str, value: str) -> WebElement:
        elements = self.find_elements(by, value)
        if not elements:
            raise TimeoutException(f"Element not found: {by}={value}")
        return elements[0]

    def find_elements(self, by: str, value: str) -> list[WebElement]:
        try:
            handles = self.page.query_selector_all(_selector(by, value))
            return [WebElement(self, handle) for handle in handles]
        except Exception as exc:
            raise _wrap_error(exc)

    def execute_script(self, script: str, *args: Any) -> Any:
        body = _js_body(script)
        try:
            if not args:
                if body.startswith("return "):
                    return self.page.evaluate(body[len("return ") :].rstrip(";"))
                return self.page.evaluate(f"() => {{ {body} }}")

            payload = []
            for arg in args:
                if isinstance(arg, WebElement):
                    payload.append(arg.handle)
                else:
                    payload.append(arg)
            return self.page.evaluate(
                f"(payload) => {{ const args = payload; {body} }}",
                payload,
            )
        except Exception as exc:
            raise _wrap_error(exc)

    def execute_async_script(self, script: str, *args: Any) -> Any:
        body = _js_body(script)
        try:
            payload = []
            for arg in args:
                if isinstance(arg, WebElement):
                    payload.append(arg.handle)
                else:
                    payload.append(arg)

            async_wrapper = f"""
                (payload) => new Promise((resolve, reject) => {{
                    try {{
                        const __args = Array.isArray(payload) ? [...payload] : [];
                        __args.push((value) => resolve(value));
                        const __runner = function() {{
                            {body}
                        }};
                        __runner.apply(null, __args);
                    }} catch (err) {{
                        reject(err);
                    }}
                }})
            """
            return self.page.evaluate(async_wrapper, payload)
        except Exception as exc:
            raise _wrap_error(exc)

    def save_screenshot(self, path: str) -> None:
        try:
            self.page.screenshot(path=path, full_page=True)
        except Exception as exc:
            raise _wrap_error(exc)

    def quit(self) -> None:
        try:
            self.context.close()
            self.browser.close()
        finally:
            self._pw.stop()


class EdgeService:
    def __init__(self, executable_path: Optional[str] = None):
        self.executable_path = executable_path


class EdgeOptions:
    def __init__(self) -> None:
        self.arguments: list[str] = []
        self.capabilities: dict[str, Any] = {}

    def add_argument(self, argument: str) -> None:
        self.arguments.append(argument)

    def set_capability(self, key: str, value: Any) -> None:
        self.capabilities[key] = value


class _WebDriverModule:
    class Edge(PlaywrightDriver):
        def __init__(self, service: Optional[EdgeService] = None, options: Optional[EdgeOptions] = None):
            headless = False
            channel = "msedge"
            launch_args = ["--start-maximized"]
            if options:
                headless = "--headless" in options.arguments
                launch_args = list(
                    dict.fromkeys(
                        (options.arguments or [])
                        + ["--start-maximized"]
                    )
                )
                browser_name = options.capabilities.get("browserName")
                if isinstance(browser_name, str) and browser_name.lower() == "microsoftedge":
                    channel = "msedge"
            super().__init__(
                headless=headless,
                channel=channel,
                page_load_timeout_s=60,
                launch_args=launch_args,
            )


webdriver = _WebDriverModule()


class ActionChains:
    def __init__(self, driver: PlaywrightDriver):
        self.driver = driver
        self._target: Optional[WebElement] = None
        self._pause = 0.0

    def move_to_element(self, element: WebElement) -> "ActionChains":
        self._target = element
        return self

    def pause(self, seconds: float) -> "ActionChains":
        self._pause = seconds
        return self

    def click(self, element: Optional[WebElement] = None) -> "ActionChains":
        if element is not None:
            self._target = element
        return self

    def perform(self) -> None:
        if self._pause:
            time.sleep(self._pause)
        if self._target is not None:
            self._target.click()


class WebDriverWait:
    def __init__(self, driver: PlaywrightDriver, timeout: int, poll_frequency: float = 0.2):
        self.driver = driver
        self.timeout = timeout
        self.poll_frequency = poll_frequency

    def until(self, method: Callable[[PlaywrightDriver], Any]) -> Any:
        end = time.time() + self.timeout
        last_error: Optional[Exception] = None
        while time.time() < end:
            try:
                value = method(self.driver)
                if value:
                    return value
            except Exception as exc:
                last_error = _wrap_error(exc)
            time.sleep(self.poll_frequency)
        if last_error:
            raise TimeoutException(str(last_error))
        raise TimeoutException("Condition not met within timeout")


class EC:
    @staticmethod
    def presence_of_element_located(locator: tuple[str, str]) -> Callable[[PlaywrightDriver], Any]:
        def _predicate(driver: PlaywrightDriver) -> Any:
            try:
                return driver.find_element(*locator)
            except Exception:
                return False

        return _predicate

    @staticmethod
    def visibility_of_element_located(locator: tuple[str, str]) -> Callable[[PlaywrightDriver], Any]:
        def _predicate(driver: PlaywrightDriver) -> Any:
            try:
                element = driver.find_element(*locator)
                return element if element.is_displayed() else False
            except Exception:
                return False

        return _predicate

    @staticmethod
    def element_to_be_clickable(locator: tuple[str, str]) -> Callable[[PlaywrightDriver], Any]:
        return EC.visibility_of_element_located(locator)

    @staticmethod
    def url_contains(text: str) -> Callable[[PlaywrightDriver], bool]:
        return lambda driver: text in (driver.current_url or "")

    @staticmethod
    def any_of(*conditions: Callable[[PlaywrightDriver], Any]) -> Callable[[PlaywrightDriver], Any]:
        def _predicate(driver: PlaywrightDriver) -> Any:
            for condition in conditions:
                try:
                    value = condition(driver)
                    if value:
                        return value
                except Exception:
                    continue
            return False

        return _predicate

    @staticmethod
    def staleness_of(element: WebElement) -> Callable[[PlaywrightDriver], bool]:
        def _predicate(_: PlaywrightDriver) -> bool:
            try:
                return not bool(element.handle.evaluate("(el) => el.isConnected"))
            except Exception:
                return True

        return _predicate


def start_playwright_driver(
    *,
    headless: bool = False,
    channel: Optional[str] = None,
    page_load_timeout_s: int = 60,
    launch_args: Optional[list[str]] = None,
) -> PlaywrightDriver:
    return PlaywrightDriver(
        headless=headless,
        channel=channel,
        page_load_timeout_s=page_load_timeout_s,
        launch_args=launch_args,
    )

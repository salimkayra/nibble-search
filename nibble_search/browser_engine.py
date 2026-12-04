"""Standard Qt WebEngine page and request interceptor enforcing Safety Shield."""

from __future__ import annotations

from typing import Callable, Optional

from PySide6.QtCore import QObject, QTimer, QUrl, Signal
from PySide6.QtWebEngineCore import (
    QWebEnginePage,
    QWebEngineProfile,
    QWebEngineSettings,
    QWebEngineUrlRequestInfo,
    QWebEngineUrlRequestInterceptor,
)

from nibble_search.models import SafetyPolicy
from nibble_search.safety import (
    enforce_safesearch_url,
    evaluate_safety,
    evaluate_subresource_url,
)

PolicyProvider = Callable[[], SafetyPolicy]
NewTabPageFactory = Callable[[bool], Optional["SafeWebPage"]]


class SafeRequestInterceptor(QWebEngineUrlRequestInterceptor):
    """IO-thread request interceptor that blocks sub-resources on blocked domains.

    Uses standard Qt WebEngine networking without modifying OS proxies,
    certificates, or site security headers.
    """

    def __init__(
        self,
        policy_provider: PolicyProvider,
        parent: Optional[QObject] = None,
    ) -> None:
        super().__init__(parent)
        self._policy_provider = policy_provider

    def interceptRequest(self, info: QWebEngineUrlRequestInfo) -> None:
        url_str = info.requestUrl().toString()
        if not url_str:
            return
        policy = self._policy_provider()
        result = evaluate_subresource_url(url_str, policy)
        if result.blocked:
            info.block(True)


class SafeWebPage(QWebEnginePage):
    """QWebEnginePage that checks every top-level navigation, redirect, and popup."""

    navigation_blocked = Signal(str, str, str)  # url, reason, matched_rule

    def __init__(
        self,
        profile: QWebEngineProfile,
        policy_provider: PolicyProvider,
        new_tab_factory: Optional[NewTabPageFactory] = None,
        parent: Optional[QObject] = None,
    ) -> None:
        super().__init__(profile, parent)
        self._policy_provider = policy_provider
        self._new_tab_factory = new_tab_factory

    def acceptNavigationRequest(
        self,
        url: QUrl,
        nav_type: QWebEnginePage.NavigationType,
        is_main_frame: bool,
    ) -> bool:
        url_str = url.toString()
        if url_str in ("", "about:blank", "about:srcdoc"):
            return True

        policy = self._policy_provider()

        if is_main_frame:
            result = evaluate_safety(url_str, policy)
            if result.blocked:
                self.navigation_blocked.emit(url_str, result.reason, result.matched_rule)
                return False

            safe_url = enforce_safesearch_url(url_str, policy)
            if safe_url is not None and safe_url != url_str:
                QTimer.singleShot(0, lambda target=safe_url: self.setUrl(QUrl(target)))
                return False
            return True

        # Embedded subframes (e.g., W3Schools Tryit result pane): allow benign
        # inline frames and CDNs while blocking explicitly restricted domains.
        sub_result = evaluate_subresource_url(url_str, policy)
        return not sub_result.blocked

    def createWindow(
        self,
        win_type: QWebEnginePage.WebWindowType,
    ) -> Optional[QWebEnginePage]:
        """Route target='_blank' links (e.g., Tryit editors) into a filtered tab."""
        if self._new_tab_factory is None:
            return None
        background = win_type == QWebEnginePage.WebWindowType.WebBrowserBackgroundTab
        return self._new_tab_factory(background)


def configure_safe_profile(
    profile: QWebEngineProfile,
    policy_provider: PolicyProvider,
) -> SafeRequestInterceptor:
    """Apply safe default WebEngine settings and attach the request interceptor."""
    interceptor = SafeRequestInterceptor(policy_provider, parent=profile)
    profile.setUrlRequestInterceptor(interceptor)

    settings = profile.settings()
    settings.setAttribute(QWebEngineSettings.WebAttribute.JavascriptEnabled, True)
    settings.setAttribute(QWebEngineSettings.WebAttribute.LocalStorageEnabled, True)
    settings.setAttribute(QWebEngineSettings.WebAttribute.ErrorPageEnabled, True)
    settings.setAttribute(QWebEngineSettings.WebAttribute.PluginsEnabled, False)
    settings.setAttribute(QWebEngineSettings.WebAttribute.JavascriptCanAccessClipboard, False)
    settings.setAttribute(QWebEngineSettings.WebAttribute.LocalContentCanAccessFileUrls, False)
    settings.setAttribute(QWebEngineSettings.WebAttribute.LocalContentCanAccessRemoteUrls, False)
    return interceptor

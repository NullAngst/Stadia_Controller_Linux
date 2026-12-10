"""First page: what the app does and what the user needs."""

from ..core.i18n import _
from .page_base import Page


class PageWelcome(Page):
    def __init__(self, state, nav):
        super().__init__("Stadia Controller Linux", state, nav)
        self.text(_("Switch a Stadia controller to Bluetooth mode, then set it up on Linux."))
        self.text(_("You need the controller, a USB data cable, and about 10 minutes."))
        self.text(
            _("The controller must stay plugged in while the firmware is written. Bluetooth mode cannot be undone with this tool."),
            "Warning",
        )
        self.text(_("Already in Bluetooth mode? Skip ahead to Pair."), "Muted")
        self.button(_("Pair"), lambda: nav("pair"))
        self.button(_("Start"), lambda: nav("setup"), primary=True)

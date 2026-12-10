"""Done: says what build the controller is on and points to pairing."""

from ..core.i18n import _
from .page_base import Page


class PageDone(Page):
    def __init__(self, state, nav):
        super().__init__(_("Done"), state, nav)
        self.result_text = self.text("")
        self.text(_("Next, pair it over Bluetooth, or plug in another controller and flash that one too."), "Muted")
        self.button(_("Flash another controller"), self.again)
        self.button(_("Pair now"), lambda: nav("pair"), primary=True)

    def entered(self) -> None:
        result = self.state.flash_result
        if result is None:
            self.result_text.setText(_("No controller has been flashed in this session yet."))
        elif result.confirmed:
            self.result_text.setText(_("Bluetooth mode, build {build}.").format(build=result.build))
        else:
            self.result_text.setText(_("Flashed. Plug the controller in normally and run Check to confirm the build."))

    def again(self) -> None:
        self.state.set_check(None)
        self.state.flash_result = None
        self.nav("check")
